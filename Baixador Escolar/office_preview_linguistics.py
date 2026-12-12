"""Registros linguísticos da imagem aprovada para a primeira página do Writer."""

import hashlib
import json
from xml.etree import ElementTree
from pathlib import Path

from component_transactions import ordinary_component_path
from libreoffice_image import approved_office_msi, profile_directory


_INDEX_SIZE = 41_322
_INDEX_SHA256 = "3ef5363278f3012c3c5588f76edd2a5e95e1ffbd5f75ec4250068b98c42f10e8"


def _approved_index(component, component_roots):
    path = profile_directory() / "libreoffice-preview-dictionaries.json"
    if not ordinary_component_path(path) or path.stat().st_size != _INDEX_SIZE:
        raise ValueError("office_preview_dictionary_index_unavailable")
    with path.open("rb") as source:
        data = source.read(_INDEX_SIZE + 1)
    if hashlib.sha256(data).hexdigest() != _INDEX_SHA256:
        raise ValueError("office_preview_dictionary_index_mismatch")
    index = json.loads(data)
    _, msi = approved_office_msi(component.engine_version, component_roots)
    identity = (index["engine_version"], index["source_msi_sha256"])
    if identity != (component.engine_version, msi.sha256):
        # Outra versão conserva o bootstrap original com as próprias extensões.
        return None
    return index


def _copy_presets(image: Path, destination: Path, presets) -> None:
    """Copia o mesmo conjunto de arquivos iniciais que o Writer instala em user."""
    for preset in presets:
        relative = Path(preset["path"])
        source = image / relative
        target = destination / relative.relative_to("presets")
        if not ordinary_component_path(source) or not ordinary_component_path(target):
            raise ValueError("office_preview_preset_redirected")
        with source.open("rb") as stream:
            raw = stream.read(preset["size_bytes"] + 1)
        if (
            len(raw) != preset["size_bytes"]
            or hashlib.sha256(raw).hexdigest() != preset["sha256"]
        ):
            raise ValueError("office_preview_preset_mismatch")
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(raw)


def _dictionary_configuration(component, dictionaries) -> str:
    item = ElementTree.Element(
        "item",
        {"oor:path": "/org.openoffice.Office.Linguistic/ServiceManager/Dictionaries"},
    )
    for row in dictionaries:
        # Só a hifenização participa da quebra de linhas no PDF. Ortografia
        # e sinônimos continuam registrados no índice de procedência.
        if row["format"] != "DICT_HYPH":
            continue
        node = ElementTree.SubElement(
            item, "node", {"oor:name": row["name"], "oor:op": "replace"}
        )
        locations = [
            (component.engine_root / relative).as_uri() for relative in row["files"]
        ]
        properties = (
            ("Format", row["format"]),
            ("Locales", " ".join(row["locales"])),
            ("Locations", " ".join(locations)),
        )
        for name, value in properties:
            prop = ElementTree.SubElement(
                node, "prop", {"oor:name": name, "oor:op": "fuse"}
            )
            ElementTree.SubElement(prop, "value").text = value
    return ElementTree.tostring(item, encoding="unicode")


def prepare_preview_profile(component, component_roots, profile: Path) -> str:
    """Prepara o perfil privativo com os dados do MSI antes de aplicar sua política."""
    index = _approved_index(component, component_roots)
    if index is None:
        return ""
    _copy_presets(component.engine_root, profile / "user", index["presets"])
    setup = (
        '<item oor:path="/org.openoffice.Setup/Office">'
        '<prop oor:name="ooSetupInstCompleted" oor:op="fuse"><value>true</value></prop>'
        '<prop oor:name="MigrationCompleted" oor:op="fuse"><value>true</value></prop></item>'
    )
    return setup + _dictionary_configuration(component, index["dictionaries"])
