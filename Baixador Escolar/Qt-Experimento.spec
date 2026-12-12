"""Pacote descartável para homologação da composição Qt no Windows."""

from pathlib import Path

root = Path(SPECPATH)
resources = [
    ("docs/GOAL_05_DESIGN_TOKENS.json", "docs"),
    ("ui_qt/fonts", "ui_qt/fonts"),
    ("installer/community-components-v1.json", "installer"),
    ("installer/libreoffice-image.json", "installer"),
    ("installer/libreoffice-signatures.json", "installer"),
    ("installer/libreoffice-ui-resources.txt", "installer"),
    ("installer/component-assets", "installer/component-assets"),
    ("Licencas", "Licencas"),
    ("../LICENSE", "Licencas"),
]
resources.extend((str(path), "installer") for path in
                 (root / "installer").glob("libreoffice-execution-*.json"))
analysis = Analysis(
    [str(root / "frozen_qt_experiment.py")],
    pathex=[str(root)],
    datas=[(str(root / source), folder) for source, folder in resources],
    hiddenimports=["pypdfium2", "pypdfium2.raw", "pypdfium2_raw"],
    excludes=["tkinter", "_tkinter", "customtkinter", "app", "ui_qt.demo", "ui_qt.shell",
              "ui_qt.catalog", "ui_qt.tasks", "ui_qt.gallery", "tests"],
)
archive = PYZ(analysis.pure)
executable = EXE(archive, analysis.scripts, [], exclude_binaries=True,
                 name="EduDownloader-Qt-Experimento", console=True, upx=False)
distribution = COLLECT(executable, analysis.binaries, analysis.datas,
                       name="EduDownloader-Qt-Experimento", upx=False)
