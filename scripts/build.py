"""Builds the Windows release: PyInstaller folder + Inno Setup installer.

    python scripts/build.py              # exe + installer (if Inno Setup 6 is installed)
    python scripts/build.py --no-installer

FFmpeg (ffmpeg/ffprobe + DLLs) and fpcalc are bundled from packaging/third_party/,
fetched and SHA-256-verified by scripts/fetch_tools.py when missing.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
DIST = ROOT / "dist"
PACKAGES = ["PySide6", "shiboken6", "mutagen", "numpy", "requests", "urllib3", "certifi", "idna",
            "charset-normalizer", "Send2Trash", "platformdirs"]


def version() -> str:
    text = (ROOT / "src" / "curator" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'__version__ = "([^"]+)"', text).group(1)


def write_version_info(ver: str) -> None:
    nums = [int(x) for x in re.findall(r"\d+", ver)[:3]] + [0]
    while len(nums) < 4:
        nums.append(0)
    t = tuple(nums[:4])
    (BUILD / "version_info.txt").write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={t}, prodvers={t}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'Curator contributors'),
    StringStruct('FileDescription', 'Curator - audio library analyser and organiser'),
    StringStruct('FileVersion', '{ver}'),
    StringStruct('LegalCopyright', 'GPL-3.0-or-later'),
    StringStruct('ProductName', 'Curator'),
    StringStruct('ProductVersion', '{ver}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)
""", encoding="utf-8")


def collect_licenses() -> None:
    out = BUILD / "licenses"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for name in PACKAGES:
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        for f in dist.files or []:
            if re.search(r"(LICEN[CS]E|COPYING|NOTICE)", f.name, re.I) and "commercial" not in f.name.lower():
                src = Path(dist.locate_file(f))
                if src.is_file():
                    shutil.copy(src, out / f"{name}-{f.name}")
    for f in (ROOT / "packaging" / "licenses").glob("*"):
        shutil.copy(f, out / f.name)
    extra = ROOT / "packaging" / "third_party" / "FFMPEG_BUILD.txt"
    if extra.is_file():
        shutil.copy(extra, out / "FFMPEG_BUILD.txt")


PORTABLE_NOTE = """Curator — portable / portátil

pt-BR: Versão portátil. Não precisa instalar: extraia a pasta e abra Curator.exe.
Configurações, catálogo e histórico ficam na pasta "data" ao lado do programa.
Apague este arquivo (portable.txt) para usar a pasta de dados do usuário do Windows.

en: Portable version. No installation needed: extract the folder and run Curator.exe.
Settings, catalogue and history are kept in the "data" folder next to the program.
Delete this file (portable.txt) to use the Windows user data folder instead.

es: Versión portátil. No requiere instalación: extraiga la carpeta y abra Curator.exe.
Los ajustes, el catálogo y el historial se guardan en la carpeta "data" junto al programa.
Elimine este archivo (portable.txt) para usar la carpeta de datos del usuario de Windows.
"""


def build_portable(ver: str) -> Path:
    import zipfile
    out = DIST / f"Curator-{ver}-win64-portable.zip"
    out.unlink(missing_ok=True)
    app = DIST / "Curator"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in sorted(app.rglob("*")):
            if f.is_file():
                z.write(f, Path("Curator") / f.relative_to(app))
        z.writestr("Curator/portable.txt", PORTABLE_NOTE.encode("utf-8-sig"))
        z.write(ROOT / "LICENSE", "Curator/LICENSE.txt")
        z.write(BUILD / "TERMS_OF_USE.txt", "Curator/TERMS_OF_USE.txt")
        z.write(ROOT / "THIRD_PARTY_NOTICES.txt", "Curator/THIRD_PARTY_NOTICES.txt")
        for f in sorted((BUILD / "licenses").glob("*")):
            z.write(f, Path("Curator/licenses") / f.name)
    return out


def find_iscc() -> str | None:
    import os
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe"
    for cand in (Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"), Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"), local):
        if cand.is_file():
            return str(cand)
    return shutil.which("ISCC") or shutil.which("iscc")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-installer", action="store_true")
    ap.add_argument("--no-tools", action="store_true", help="do not bundle FFmpeg/fpcalc")
    ap.add_argument("--no-portable", action="store_true", help="do not build the portable zip")
    a = ap.parse_args()
    ver = version()
    BUILD.mkdir(exist_ok=True)
    write_version_info(ver)
    (BUILD / "TERMS_OF_USE.txt").write_text((ROOT / "TERMS_OF_USE.md").read_text(encoding="utf-8"),
                                           encoding="utf-8-sig")
    tools = ROOT / "packaging" / "third_party"
    if not a.no_tools and not (tools / "ffmpeg.exe").is_file():
        subprocess.run([sys.executable, str(ROOT / "scripts" / "fetch_tools.py")], check=True)
    collect_licenses()
    print("== User manual (HTML)")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_manual.py")], check=True)

    print(f"== PyInstaller (Curator {ver})")
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                    "--distpath", str(DIST), "--workpath", str(BUILD / "pyinstaller"),
                    str(ROOT / "packaging" / "curator.spec")], check=True, cwd=ROOT)

    if not a.no_portable:
        print(f"== Portable: {build_portable(ver)}")
    if a.no_installer:
        print(f"Done: {DIST / 'Curator'}")
        return 0
    iscc = find_iscc()
    if not iscc:
        print("Inno Setup 6 not found — install it from https://jrsoftware.org/isinfo.php "
              "and run this script again to build the installer.")
        return 0
    print("== Inno Setup")
    subprocess.run([iscc, f"/DAppVersion={ver}", str(ROOT / "packaging" / "windows" / "curator.iss")], check=True)
    print(f"Done: {DIST / f'Curator-{ver}-win64-setup.exe'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
