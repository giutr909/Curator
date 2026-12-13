"""Builds the Linux release: PyInstaller folder + Debian package (.deb) for Ubuntu/Debian.

Runs on Linux (see scripts/build_linux.ps1 to build from Windows through Docker):

    python3 scripts/build_deb.py

Layout of the package:
    /opt/curator/                       PyInstaller folder (Curator, curator-cli, _internal/)
    /usr/bin/curator, curator-cli       launchers
    /usr/share/applications/curator.desktop
    /usr/share/icons/hicolor/256x256/apps/curator.png
    /usr/share/doc/curator/             copyright, terms, third-party notices and licences

FFmpeg and fpcalc come from the distribution (Depends: ffmpeg, libchromaprint-tools).
"""

from __future__ import annotations

import gzip
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402  (version(), collect_licenses())

BUILD = ROOT / "build"
DIST = ROOT / "dist"
LINUX = ROOT / "packaging" / "linux"

DEPENDS = [
    "ffmpeg", "libchromaprint-tools",
    "libgl1", "libegl1", "libfontconfig1", "libdbus-1-3", "libglib2.0-0",
    "libxkbcommon0", "libxkbcommon-x11-0", "libxcb-cursor0", "libxcb-icccm4", "libxcb-image0",
    "libxcb-keysyms1", "libxcb-randr0", "libxcb-render-util0", "libxcb-shape0",
    "libxcb-xinerama0", "libxcb-xkb1",
]
RECOMMENDS = ["xdg-utils", "libpulse0"]

LAUNCHER = """#!/bin/sh
exec /opt/curator/{exe} "$@"
"""


def arch() -> str:
    return subprocess.run(["dpkg", "--print-architecture"], capture_output=True, text=True,
                          check=True).stdout.strip()


def du_kib(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file() and not f.is_symlink()) // 1024 + 1


def write(path: Path, text: str, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(mode)


def main() -> int:
    ver = build.version()
    BUILD.mkdir(exist_ok=True)
    (BUILD / "TERMS_OF_USE.txt").write_text((ROOT / "TERMS_OF_USE.md").read_text(encoding="utf-8"),
                                           encoding="utf-8")
    build.collect_licenses()
    print("== User manual (HTML)")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_manual.py")], check=True)

    print(f"== PyInstaller (Curator {ver}, Linux)")
    app_dist = BUILD / "linux" / "dist"
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                    "--distpath", str(app_dist), "--workpath", str(BUILD / "linux" / "pyinstaller"),
                    str(ROOT / "packaging" / "curator.spec")], check=True, cwd=ROOT)

    print("== Debian package")
    a = arch()
    pkg = BUILD / "linux" / f"curator_{ver}_{a}"
    shutil.rmtree(pkg, ignore_errors=True)
    shutil.copytree(app_dist / "Curator", pkg / "opt" / "curator", symlinks=True)

    write(pkg / "usr/bin/curator", LAUNCHER.format(exe="Curator"), 0o755)
    write(pkg / "usr/bin/curator-cli", LAUNCHER.format(exe="curator-cli"), 0o755)
    apps = pkg / "usr/share/applications"
    apps.mkdir(parents=True)
    shutil.copy(LINUX / "curator.desktop", apps / "curator.desktop")
    icons = pkg / "usr/share/icons/hicolor/256x256/apps"
    icons.mkdir(parents=True)
    shutil.copy(ROOT / "src/curator/assets/curator.png", icons / "curator.png")

    doc = pkg / "usr/share/doc/curator"
    (doc / "licenses").mkdir(parents=True)
    shutil.copy(ROOT / "LICENSE", doc / "copyright")
    shutil.copy(BUILD / "TERMS_OF_USE.txt", doc / "TERMS_OF_USE.txt")
    shutil.copy(ROOT / "THIRD_PARTY_NOTICES.txt", doc / "THIRD_PARTY_NOTICES.txt")
    for f in sorted((BUILD / "licenses").glob("*")):
        shutil.copy(f, doc / "licenses" / f.name)
    with gzip.GzipFile(doc / "changelog.gz", "wb", mtime=0) as gz:
        gz.write((ROOT / "CHANGELOG.md").read_bytes())

    # permissions: dirs 755, files 644, executables 755
    for p in pkg.rglob("*"):
        if p.is_symlink():
            continue
        if p.is_dir():
            p.chmod(0o755)
        elif os.access(p, os.X_OK) or p.parent == pkg / "usr" / "bin":
            p.chmod(0o755)
        else:
            p.chmod(0o644)

    md5 = []
    for f in sorted(pkg.rglob("*")):
        if f.is_file() and not f.is_symlink():
            md5.append(f"{hashlib.md5(f.read_bytes()).hexdigest()}  {f.relative_to(pkg).as_posix()}")
    debian = pkg / "DEBIAN"
    write(debian / "md5sums", "\n".join(md5) + "\n")
    write(debian / "control", f"""Package: curator
Version: {ver}
Section: sound
Priority: optional
Architecture: {a}
Maintainer: Curator contributors <noreply@github.com>
Installed-Size: {du_kib(pkg)}
Depends: {", ".join(DEPENDS)}
Recommends: {", ".join(RECOMMENDS)}
Homepage: https://github.com/giutr909/Curator
Description: Audio library analyser, duplicate finder and organiser
 Curator scans a music library, checks audio quality (including lossy
 transcodes), finds duplicates, fixes tags with online sources and
 organises the files into folders, with a reversible history of every change.
""")
    postinst = """#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then update-desktop-database -q /usr/share/applications || true; fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true; fi
exit 0
"""
    write(debian / "postinst", postinst, 0o755)
    write(debian / "postrm", postinst, 0o755)

    DIST.mkdir(exist_ok=True)
    out = DIST / f"curator_{ver}_{a}.deb"
    out.unlink(missing_ok=True)
    subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", str(pkg), str(out)], check=True)

    # portable tarball as well (any glibc >= 2.35 distribution)
    tar = DIST / f"Curator-{ver}-linux-{a}.tar.gz"
    tar.unlink(missing_ok=True)
    subprocess.run(["tar", "-C", str(app_dist), "--owner=0", "--group=0", "-czf", str(tar), "Curator"], check=True)
    print(f"Done: {out}\n      {tar}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
