# PyInstaller spec — builds dist/Curator/ with Curator.exe (GUI) and curator-cli.exe (console).
# Run through scripts/build.py.
import os
from pathlib import Path

ROOT = Path(SPECPATH).parent
SRC = ROOT / "src"
TOOLS = ROOT / "packaging" / "third_party"

datas = [
    (str(SRC / "curator" / "i18n" / "*.json"), "curator/i18n"),
    (str(SRC / "curator" / "assets" / "*"), "curator/assets"),
    (str(ROOT / "TERMS_OF_USE.md"), "."),
    (str(ROOT / "LICENSE"), "."),
    (str(ROOT / "THIRD_PARTY_NOTICES.txt"), "."),
]
# the user manual (HTML built by scripts/build_manual.py) and its screenshots
for html in (ROOT / "build" / "manual").glob("*/MANUAL.html"):
    datas.append((str(html), f"docs/{html.parent.name}"))
for img in (ROOT / "docs" / "images").glob("*/*.png"):
    datas.append((str(img), f"docs/images/{img.parent.name}"))
binaries = []
# FFmpeg (exe + shared DLLs) and fpcalc, fetched by scripts/fetch_tools.py. Shipped as plain
# data files in _internal/bin so they stay together, unmodified and replaceable.
# Windows only: on Linux the .deb depends on the distribution's ffmpeg and fpcalc instead.
if TOOLS.is_dir() and os.name == "nt":
    for f in TOOLS.iterdir():
        if f.suffix.lower() in (".exe", ".dll"):
            datas.append((str(f), "bin"))

excludes = ["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtQuick",
            "PySide6.QtQml", "PySide6.Qt3DCore", "PySide6.QtCharts",
            "PySide6.QtDataVisualization", "PySide6.QtPdf", "PySide6.QtBluetooth", "PySide6.QtSql",
            "matplotlib", "scipy", "pytest",
            "setuptools", "pkg_resources", "distutils", "pip", "wheel"]   # build tools, not used at run time

common = dict(pathex=[str(SRC)], binaries=binaries, datas=datas, excludes=excludes,
              hiddenimports=["curator.cli", "curator.app"])

gui = Analysis([str(ROOT / "packaging" / "entry_gui.py")], **common)
cli = Analysis([str(ROOT / "packaging" / "entry_cli.py")], **common)

gui_pyz = PYZ(gui.pure)
cli_pyz = PYZ(cli.pure)

icon = str(ROOT / "packaging" / "curator.ico")
version_file = str(ROOT / "build" / "version_info.txt") if (ROOT / "build" / "version_info.txt").is_file() else None

gui_exe = EXE(gui_pyz, gui.scripts, [], exclude_binaries=True, name="Curator", console=False,
              icon=icon, version=version_file, upx=False)
cli_exe = EXE(cli_pyz, cli.scripts, [], exclude_binaries=True, name="curator-cli", console=True,
              icon=icon, version=version_file, upx=False)

coll = COLLECT(gui_exe, gui.binaries, gui.datas, cli_exe, cli.binaries, cli.datas,
               name="Curator", upx=False)
