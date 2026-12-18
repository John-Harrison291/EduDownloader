"""Fluxo interativo do fornecedor. Não concede aprovações ao catálogo Community."""

import json
import platform
import re
import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from component_catalog import version_key
from component_transactions import ordinary_component_path
from yt_dlp_update import (
    LATEST_RELEASE_URL,
    MAX_METADATA_BYTES,
    MAX_BINARY_BYTES,
    RELEASE_ROOT,
    SOURCE_ROOT,
    UpdateCancelled,
    UpdateError,
    _ASSET_HOSTS,
    _component_dir,
    _read_json,
    _required_asset,
    _unique_fields,
    _version_tuple,
    parse_official_release,
)
from yt_vendor_proof import (
    NOTICES,
    PROOF,
    PUBLIC_KEY_SHA256,
    authenticate,
    require,
    sha,
    signature,
    signed_pair,
)

API = LATEST_RELEASE_URL.removesuffix("/latest")
RAW = "https://" + "raw.githubusercontent.com/yt-dlp/yt-dlp/"
LIMITS = {"yt-dlp.exe": MAX_BINARY_BYTES, **PROOF, "_update_spec": 65536}
FLOOR = "vendor-floor.json"
AUTHORITY = "yt-dlp/stable-openpgp-v1"


class Cancellable:
    def __init__(self, transport, cancel):
        self.transport = transport
        self.cancel = cancel

    def check(self):
        if self.cancel is not None and self.cancel.is_set():
            raise UpdateCancelled

    def read_bytes(self, *args, **kwargs):
        self.check()
        raw = self.transport.read_bytes(*args, **kwargs)
        self.check()
        return raw

    def download(self, *args, **kwargs):
        self.check()
        return self.transport.download(*args, **kwargs)


def check_platform(spec):
    # Nunca execute expressões regulares recebidas da rede. Recuse regras desconhecidas.
    require(
        sys.platform == "win32"
        and sys.maxsize > 2**32
        and platform.machine().lower() in {"amd64", "x86_64"}
        and sys.getwindowsversion().major >= 10,
        "incompatible_platform",
    )
    recognized = {
        ".+ Python 3\\.6",
        "zip Python 3\\.7",
        "win_x86_exe .+ Windows-(?:Vista|2008Server)",
        "py2exe .+",
        "zip Python 3\\.8",
        "win(?:_x86)?_exe Python 3\\.[78].+ Windows-(?:7-|2008ServerR2)",
        "darwin_legacy_exe .+",
        "linux_armv7l_exe .+",
        "zip Python 3\\.9",
        "zip Python 3\\.10",
        "win(?:_x86)?_exe Python .+ Windows-(?:8|2012Server)",
    }
    rules = []
    for line in spec.decode("ascii").splitlines():
        if not line or line.startswith(("#", "lock ")):
            continue
        require(line.startswith("lockV2 "), "unknown_update_spec")
        _, repo, ceiling, pattern = line.split(" ", 3)
        if repo == "yt-dlp/yt-dlp":
            _version_tuple(ceiling)
            require(pattern in recognized, "unknown_compatibility_rule")
            rules.append(pattern)
    require(rules, "missing_update_spec")


def publication(raw):
    release = parse_official_release(raw)
    row = json.loads(raw, object_pairs_hook=_unique_fields)
    rid = row["id"]
    require(
        type(rid) is int
        and rid > 0
        and row["url"] == f"{API}/{rid}"
        and row["html_url"] == release.release_url
        and row["immutable"] is True,
        "wrong_repository",
    )
    instant = datetime.strptime(row["published_at"], "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=UTC
    )
    issued = datetime.strptime(release.version[:10], "%Y.%m.%d").date()
    require(
        issued <= instant.date() <= issued + timedelta(days=3)
        and instant <= datetime.now(UTC) + timedelta(minutes=5),
        "publication_time",
    )
    ids = set()
    assets = []
    for name, limit in LIMITS.items():
        item = _required_asset(row, name, release.version)
        aid = item["id"]
        size = item["size"]
        require(
            type(size) is int
            and 0 < size <= limit
            and type(aid) is int
            and aid > 0
            and aid not in ids
            and item["state"] == "uploaded"
            and item["url"] == f"{API}/assets/{aid}",
            "invalid_asset",
        )
        ids.add(aid)
        assets.append((name, aid, size, item["digest"][7:]))
    return replace(release, publication=(rid, row["published_at"], tuple(assets)))


def assets(release):
    return {name: (size, digest) for name, _, size, digest in release.publication[2]}


def fetch(transport, release, name):
    size, digest = assets(release)[name]
    raw = transport.read_bytes(
        f"{RELEASE_ROOT}/{release.version}/{name}",
        limit=size,
        allowed_hosts=_ASSET_HOSTS,
    )
    require((len(raw), sha(raw)) == (size, digest), "asset_mismatch")
    return raw


def floor(base):
    path = _component_dir(base) / FLOOR
    require(ordinary_component_path(path), "invalid_floor")
    if not path.exists():
        return None
    value = _read_json(path)
    require(
        value.get("authority") == AUTHORITY
        and value.get("component") == "yt-dlp"
        and isinstance(value.get("operation_id"), str)
        and re.fullmatch(r"[0-9a-f]{32}", value["operation_id"])
        and isinstance(value.get("version"), str)
        and isinstance(value.get("sha256"), str)
        and re.fullmatch(r"[a-f0-9]{64}", value["sha256"])
        and value.get("relative_path") == f"{value['version']}/yt-dlp.exe",
        "invalid_floor",
    )
    return _version_tuple(value["version"]), value["sha256"]


def guard(base, version, digest, size, sums, notices=None):
    from component_updates import _yt_files, builtin_catalogue, effective_catalogue

    catalogue = effective_catalogue(base, for_execution=True)
    require(not catalogue.is_revoked("yt-dlp", version), "component_release_revoked")
    builtin = [
        a
        for a in builtin_catalogue().approvals
        if a.component == "yt-dlp" and a.compatible()
    ]
    key = version_key(version)
    require(
        builtin and key >= min(version_key(a.version) for a in builtin), "below_base"
    )
    prior = floor(base)
    if prior:
        require(
            _version_tuple(version) > prior[0]
            or (_version_tuple(version), digest) == prior,
            "vendor_downgrade",
        )
    for a in catalogue.approvals:
        if a.component != "yt-dlp" or version_key(a.version) != key:
            continue
        pins = _yt_files(a)
        exe = pins["yt-dlp.exe"]
        require(
            a.version == version
            and (exe.size, exe.sha256) == (size, digest)
            and pins["SHA2-256SUMS"].sha256 == sums
            and (notices is None or notices == {n: pins[n].sha256 for n in NOTICES}),
            "component_approval_changed",
        )


def permitted(base, release):
    require(release.publication, "missing_publication")
    guard(
        base,
        release.version,
        release.binary_digest,
        release.binary_size,
        release.sums_digest,
    )
    return True


def refresh(transport, release):
    latest = transport.read_bytes(
        LATEST_RELEASE_URL,
        limit=MAX_METADATA_BYTES,
        allowed_hosts=frozenset({"api.github.com"}),
    )
    require(publication(latest) == release, "offer_changed")
    check_key(transport)


def check_key(transport):
    key = transport.read_bytes(
        RAW + "master/public.key",
        limit=65536,
        allowed_hosts=frozenset({"raw.githubusercontent.com"}),
    )
    require(sha(key) == PUBLIC_KEY_SHA256, "key_changed")


def validate_offer(base, transport, release):
    permitted(base, release)
    check_key(transport)
    sums = fetch(transport, release, "SHA2-256SUMS")
    sig = fetch(transport, release, "SHA2-256SUMS.sig")
    signed = signature(release.version, sums, sig)
    published = datetime.fromisoformat(release.publication[1])
    require(signed <= published + timedelta(minutes=5), "signature_time")
    require(
        signed_pair(sums)
        == (release.binary_digest, assets(release)["yt-dlp.tar.gz"][1]),
        "wrong_signed_pair",
    )
    check_platform(fetch(transport, release, "_update_spec"))


def prepare(base, transport, release, folder, sums, cancel):
    permitted(base, release)
    wanted = assets(release)
    require(len(sums) == wanted["SHA2-256SUMS"][0], "bad_sums_size")
    (folder / "SHA2-256SUMS").write_bytes(sums)
    sig = fetch(transport, release, "SHA2-256SUMS.sig")
    signed = signature(release.version, sums, sig)
    require(
        signed <= datetime.fromisoformat(release.publication[1]) + timedelta(minutes=5),
        "signature_time",
    )
    (folder / "SHA2-256SUMS.sig").write_bytes(sig)
    require(
        signed_pair(sums) == (release.binary_digest, wanted["yt-dlp.tar.gz"][1]),
        "wrong_signed_pair",
    )
    if cancel.is_set():
        raise UpdateCancelled
    name = "yt-dlp.tar.gz"
    transport.download(
        release.source_url,
        folder / name,
        expected_size=wanted[name][0],
        cancel=cancel,
        progress=None,
        maximum_size=PROOF[name],
    )
    require((folder / name).stat().st_size == wanted[name][0], "bad_source_size")
    notices = {}
    for name in NOTICES:
        if cancel.is_set():
            raise UpdateCancelled
        raw = transport.read_bytes(
            f"{RAW}{release.version}/{name}",
            limit=MAX_METADATA_BYTES,
            allowed_hosts=frozenset({"raw.githubusercontent.com"}),
        )
        (folder / name).write_bytes(raw)
        notices[name] = sha(raw)
    proof = {name: wanted[name][1] for name in PROOF}
    return {"authority": AUTHORITY, "proof": proof, "notices": notices}


def verify(base, binary, meta, *, preparing=False):
    names = {*PROOF, *NOTICES, "yt-dlp.exe"}
    allowed = names | {"metadata.json"}
    if preparing:
        allowed.update({"operation.json", ".owner.lock"})
    else:
        names.add("metadata.json")
    actual = set()
    for item in binary.parent.iterdir():
        require(
            item.name in allowed and ordinary_component_path(item) and item.is_file(),
            "unexpected_file",
        )
        actual.add(item.name)
    require(names <= actual, "incomplete_package")
    version = meta["version"]
    _version_tuple(version)
    proof = meta["proof"]
    notices = meta["notices"]
    require(
        meta.get("authority") == AUTHORITY
        and meta.get("release_tag") == version
        and meta.get("release_url") == f"{SOURCE_ROOT}/{version}"
        and meta.get("source_url") == f"{RELEASE_ROOT}/{version}/yt-dlp.tar.gz"
        and isinstance(proof, dict)
        and set(proof) == set(PROOF)
        and set(notices) == set(NOTICES),
        "invalid_proof",
    )
    guard(
        base,
        version,
        meta["sha256"],
        binary.stat().st_size,
        proof["SHA2-256SUMS"],
        notices,
    )
    authenticate(version, binary, {**proof, **notices}, meta["sha256"])


def prune(directory, active_version):
    """Só pacotes anteriores inteiramente reconhecidos, após o commit do ponteiro."""
    for folder in directory.iterdir():
        try:
            if (
                not ordinary_component_path(folder)
                or not folder.is_dir()
                or _version_tuple(folder.name) >= _version_tuple(active_version)
            ):
                continue
            names = {"metadata.json", "yt-dlp.exe", *PROOF, *NOTICES}
            if {item.name for item in folder.iterdir()} != names:
                continue
            meta = _read_json(folder / "metadata.json")
            if (
                meta.get("authority") != AUTHORITY
                or meta.get("component") != "yt-dlp"
                or meta.get("version") != folder.name
                or set(meta["proof"]) != set(PROOF)
                or set(meta["notices"]) != set(NOTICES)
            ):
                continue
            authenticate(
                folder.name,
                folder / "yt-dlp.exe",
                {**meta["proof"], **meta["notices"]},
                meta["sha256"],
            )
            for name in names:
                (folder / name).unlink()
            folder.rmdir()
        except (OSError, ValueError, KeyError, TypeError, UpdateError):
            continue
