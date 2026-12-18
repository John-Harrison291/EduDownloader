"""Integração exclusiva da montagem Windows. Não restringe cópias de estudo."""

from pathlib import Path
import shutil
import sys
import sysconfig

from production_contract import ROOT, digest, directory, ordinary, require, strict

LOCK = ROOT / "docs/compliance/python/QT_WINDOWS_RUNTIME.json"
LOCK_SHA256 = "133d2b4f33a971ab9186898e201a69defeb723e776dc350ba1cc0c5d31c94df2"
BUILD_ONLY = {"Qt6SvgWidgets.dll", "Qt6Test.dll"}


def payloads():
    require(digest(LOCK) == LOCK_SHA256, "Inventário Qt divergente")
    manifest = strict(LOCK.read_bytes())
    runtime = manifest["runtime"]
    require(
        manifest["version"] == "6.12.1"
        and manifest["patch"]["sha256"]
        == "812f1e21def071abf5289fb6a117c055bafcbece00c1b7a16426d5a32cae1e40"
        and len(runtime) == 27
        and BUILD_ONLY <= runtime.keys()
        and not any(Path(k).name.lower() == "opengl32sw.dll" for k in runtime),
        "Composição Qt incompatível",
    )
    return runtime, manifest["retained"]


def input_files():
    runtime, _ = payloads()
    return {"qt-windows/" + name: pin for name, pin in runtime.items()}


def verify_runtime(folder, expected):
    """Rejeita desvios de nome, DLLs do wheel original e plugins adicionais."""
    found = {}
    for f in ordinary(folder).rglob("*"):
        ordinary(f)
        name = f.name.lower()
        if f.is_file() and (
            name.startswith("qt6")
            and name.endswith(".dll")
            or name == "opengl32sw.dll"
            or f.relative_to(folder).parts[0].lower() == "plugins"
        ):
            found[f.relative_to(folder).as_posix()] = digest(f)
    require(found == expected, "Bibliotecas ou plugins Qt divergentes")


def verify_payload(portable):
    runtime, retained = payloads()
    shipped = {k: v for k, v in runtime.items() if k not in BUILD_ONLY}
    root = ordinary(portable / "_internal/PySide6")
    verify_runtime(root, shipped)
    expected = {**retained, **{"_internal/PySide6/" + k: v for k, v in shipped.items()}}
    protected = {Path(k).name.casefold() for k in expected} | {
        s.casefold() for s in BUILD_ONLY
    }
    measured = {}
    for path in ordinary(portable).rglob("*"):
        ordinary(path)
        if not path.is_file():
            continue
        name = path.name.casefold()
        relative = path.relative_to(portable).as_posix()
        if (
            relative.casefold().startswith(
                ("_internal/pyside6/", "_internal/shiboken6/")
            )
            or name in protected
            or name == "opengl32sw.dll"
            or (name.startswith("qt6") and name.endswith(".dll"))
        ):
            measured[relative] = digest(path)
    require(measured == expected, "Qt do produto ausente, duplicado ou alterado")


def prepare(inputs, venv):
    """Separa o Qt original antes do primeiro import no venv descartável."""
    run = ordinary(venv.parent)
    base = ordinary(venv)
    site = ordinary(base / "Lib/site-packages")
    require(
        base.name == "venv"
        and run.name.startswith("community-")
        and (base / "pyvenv.cfg").is_file()
        and sys.prefix != sys.base_prefix
        and base.resolve() == Path(sys.prefix).resolve()
        and site.resolve() == Path(sysconfig.get_path("platlib")).resolve()
        and (run / "evidence/wheel-integrity.log").is_file()
        and not any(n.startswith(("PySide6", "shiboken6")) for n in sys.modules),
        "Qt exige ambiente novo e exclusivo da compilação",
    )
    package = ordinary(site / "PySide6")
    runtime, retained = payloads()
    staged = ordinary(inputs / "qt-windows")
    require(directory(staged) == runtime, "Entrada Qt inválida")
    for filename, pin in retained.items():
        require(
            digest(site / filename.removeprefix("_internal/")) == pin,
            "Binding ou tradução Qt divergente",
        )
    # Remover da busca somente os arquivos originais da instalação isolada.
    old = run / "wheel-qt-original"
    old.mkdir()
    plugins = ordinary(package / "plugins")
    directory(plugins)
    plugins.rename(old / "plugins")
    for path in list(package.rglob("*.dll")):
        if path.name.lower().startswith("qt6") or path.name.lower() == "opengl32sw.dll":
            ordinary(path)
            require(path.parent == package, "Caminho de biblioteca Qt inesperado")
            path.rename(old / path.name)
    for filename, pin in runtime.items():
        destination = package / filename
        destination.parent.mkdir(exist_ok=True, parents=True)
        ordinary(destination.parent)
        with (
            ordinary(staged / filename).open("rb") as stream,
            destination.open("xb") as out,
        ):
            shutil.copyfileobj(stream, out)
        require(digest(destination) == pin, "Falha ao integrar Qt")
    verify_runtime(package, runtime)
    print("Qt 6.12.1 com correção CVE-2026-124650", LOCK_SHA256)


def verify_environment(venv):
    runtime, _ = payloads()
    verify_runtime(venv / "Lib/site-packages/PySide6", runtime)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("venv", type=Path)
    args = parser.parse_args()
    prepare(args.inputs, args.venv)
