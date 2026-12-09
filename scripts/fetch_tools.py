"""Downloads the external tools bundled with the Windows build, verifies their
SHA-256 and extracts them to packaging/third_party/.

    python scripts/fetch_tools.py [--cache DIR]

FFmpeg: BtbN/FFmpeg-Builds, release branch, GPL "shared" variant (ffmpeg.exe and
ffprobe.exe share the same DLLs). Every FFmpeg decoder is included, so all audio
formats Curator reads are covered. Chromaprint: official fpcalc release.
To update, change the pins below (version, URL, SHA-256) and run again.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "packaging" / "third_party"

FFMPEG = {
    "name": "FFmpeg",
    "version": "n9.1-15-gf808c539ae (9.1 release branch)",
    "file": "ffmpeg-n9.1-15-gf808c539ae-win64-gpl-shared-9.1.zip",
    "url": "https://github.com/BtbN/FFmpeg-Builds/releases/download/autobuild-2026-12-08-12-40/"
           "ffmpeg-n9.1-15-gf808c539ae-win64-gpl-shared-9.1.zip",
    "sha256": "b980c29cc433fc5de5a43439092e3abde01ee4845c6e825c19e3188eb883ff81",
    "take": lambda n: n.startswith("bin/") and n.lower().endswith((".exe", ".dll")) and not n.endswith("ffplay.exe"),
    "licence": "GNU GPL v3 (build configured with --enable-gpl --enable-version3)",
    "source": "https://github.com/FFmpeg/FFmpeg/tree/f808c539ae (FFmpeg source) and "
              "https://github.com/BtbN/FFmpeg-Builds (build scripts and library versions)",
}
FPCALC = {
    "name": "Chromaprint fpcalc",
    "version": "1.6.2",
    "file": "chromaprint-fpcalc-1.6.2-windows-x86_64.zip",
    "url": "https://github.com/acoustid/chromaprint/releases/download/v1.6.2/chromaprint-fpcalc-1.6.2-windows-x86_64.zip",
    "sha256": "b74369726676670af3ab0eadff45f960cf969fdf4a87a971ba37eaf8d530e874",
    "take": lambda n: n.lower().endswith("fpcalc.exe"),
    "licence": "GNU LGPL v2.1 or later (statically includes FFmpeg libraries)",
    "source": "https://github.com/acoustid/chromaprint/tree/v1.6.2",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def fetch(tool: dict, cache: Path) -> Path:
    dst = cache / tool["file"]
    if not dst.is_file() or sha256(dst) != tool["sha256"]:
        print(f"downloading {tool['url']}")
        tmp = dst.with_suffix(".part")
        with urllib.request.urlopen(tool["url"], timeout=120) as r, tmp.open("wb") as f:
            shutil.copyfileobj(r, f)
        tmp.replace(dst)
    digest = sha256(dst)
    if digest != tool["sha256"]:
        dst.unlink()
        raise SystemExit(f"{tool['file']}: SHA-256 mismatch ({digest}); refusing to use it")
    return dst


def extract(zip_path: Path, take) -> list[str]:
    names = []
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            # paths inside the archive are reduced to a bare file name (no zip-slip)
            inner = info.filename.split("/", 1)[1] if "/" in info.filename else info.filename
            if info.is_dir() or not take(inner):
                continue
            name = Path(info.filename).name
            with z.open(info) as src, (OUT / name).open("wb") as out:
                shutil.copyfileobj(src, out)
            names.append(name)
    return names


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(ROOT / "build" / "downloads"))
    a = ap.parse_args()
    cache = Path(a.cache)
    cache.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    report = ["Third-party executables bundled with this build of Curator", ""]
    for tool in (FFMPEG, FPCALC):
        files = extract(fetch(tool, cache), tool["take"])
        if not files:
            raise SystemExit(f"{tool['name']}: nothing extracted")
        print(f"{tool['name']}: {', '.join(files)}")
        report += [f"{tool['name']} {tool['version']}", f"  Licence: {tool['licence']}",
                   f"  Binary:  {tool['url']}", f"  SHA-256: {tool['sha256']}",
                   f"  Source:  {tool['source']}", f"  Files:   {', '.join(files)}", ""]
    report += ["They run as separate processes; Curator does not link to them.",
               "Written offer: the corresponding source code is available at the URLs above."]
    (OUT / "FFMPEG_BUILD.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
