"""Draws the Curator icon (PNG + multi-size ICO) with Qt. Run once; output is committed."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen

ROOT = Path(__file__).resolve().parents[1]


def draw(size: int) -> QImage:
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 256
    bg = QLinearGradient(0, 0, size, size)
    bg.setColorAt(0, QColor("#1e2a3a"))
    bg.setColorAt(1, QColor("#0d1520"))
    path = QPainterPath()
    path.addRoundedRect(QRectF(8 * s, 8 * s, 240 * s, 240 * s), 52 * s, 52 * s)
    p.fillPath(path, bg)
    # stacked "copies" — three bars of waveform, the front one highlighted
    heights = [40, 90, 140, 70, 160, 110, 60, 130, 80, 44]
    for layer, (dx, alpha) in enumerate(((-14, 70), (-7, 130), (0, 255))):
        col = QColor("#35d0ba") if layer == 2 else QColor("#5a7fa8")
        col.setAlpha(alpha)
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        for i, h in enumerate(heights):
            x = (48 + i * 17 + dx) * s
            hh = h * 0.8 * s
            p.drawRoundedRect(QRectF(x, 128 * s - hh / 2 + dx * s, 10 * s, hh), 5 * s, 5 * s)
    # check mark: "curated"
    pen = QPen(QColor("#ffd166"), 16 * s, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    check = QPainterPath(QPointF(150 * s, 196 * s))
    check.lineTo(172 * s, 216 * s)
    check.lineTo(214 * s, 168 * s)
    p.drawPath(check)
    p.end()
    return img


def png_bytes(img: QImage) -> bytes:
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    return bytes(ba)


def write_ico(path: Path, sizes=(16, 24, 32, 48, 64, 128, 256)) -> None:
    images = [png_bytes(draw(n)) for n in sizes]
    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = b""
    for n, data in zip(sizes, images):
        entries += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    path.write_bytes(header + entries + b"".join(images))


def main() -> int:
    QGuiApplication(sys.argv)
    assets = ROOT / "src" / "curator" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    draw(256).save(str(assets / "curator.png"))
    (ROOT / "packaging").mkdir(exist_ok=True)
    write_ico(ROOT / "packaging" / "curator.ico")
    print("icon written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
