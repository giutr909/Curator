"""Spectrogram view, computed in the background on demand.

The whole file is analysed (streamed through ffmpeg, constant memory); each
column averages the energy of its stretch of audio, so short events are not
skipped. Axes (kHz, mm:ss) and a dB legend sit in margins outside the image,
so no label covers or clips the picture."""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QDialog, QVBoxLayout, QWidget

from curator.core import audio
from curator.core.paths import find_tool
from curator.i18n import tr
from curator.ui.common import Task

COLUMNS = 1800
N_FFT = 4096
RANGE_DB = 120.0


def _lut() -> np.ndarray:
    """Black → purple → red → yellow → white (an 'inferno'-like ramp)."""
    stops = [(0.0, (0, 0, 4)), (0.25, (60, 15, 110)), (0.5, (185, 50, 85)),
             (0.75, (250, 140, 10)), (1.0, (252, 255, 164))]
    xs = np.linspace(0, 1, 256)
    out = np.zeros((256, 3), np.uint8)
    for c in range(3):
        out[:, c] = np.interp(xs, [s[0] for s in stops], [s[1][c] for s in stops]).astype(np.uint8)
    return out


_LUT = _lut()


def compute(path: str, sample_rate: int | None, duration: float | None,
            ffmpeg: str | None) -> tuple[np.ndarray, int, float]:
    """(spectrogram dB, analysis rate, seconds covered) of the whole file."""
    rate = int(sample_rate or 44100)
    rate = max(8000, min(rate, 96000))
    if duration and duration > 0:
        total = int(duration * rate)
        spec = audio.spectrogram_stream(audio.iter_decode(path, rate, ffmpeg), total,
                                        columns=COLUMNS, n_fft=N_FFT, sub=24)
        hop = max(1, max(total, N_FFT) // COLUMNS)
        seconds = min(float(duration), spec.shape[1] * hop / rate) if spec.shape[1] else 0.0
    else:   # unknown length: decode once, then analyse
        x = audio.decode_mono(path, rate, ffmpeg)
        spec = audio.spectrogram_stream([x], len(x), columns=COLUMNS, n_fft=N_FFT, sub=24)
        seconds = len(x) / rate
    return spec, rate, seconds


def _mmss(s: float) -> str:
    s = int(round(s))
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


class SpectrogramView(QWidget):
    LEFT, RIGHT, TOP, BOTTOM = 46, 58, 10, 24     # margins for the axes and the legend

    def __init__(self, settings, parent=None, popup: bool = True):
        super().__init__(parent)
        self.settings = settings
        self.popup = popup
        self.image: QImage | None = None
        self.rate = 0
        self.seconds = 0.0
        self.top_db = 0.0
        self.cutoff: float | None = None
        self.message = tr("spectro.hint")
        self._path: str | None = None
        self._wanted: tuple | None = None
        self._scaled: QPixmap | None = None
        self.setMinimumHeight(120)     # small windows must still fit the Library page
        self.setMouseTracking(True)

    # ---- data -----------------------------------------------------------
    def clear(self, message: str | None = None) -> None:
        self.image, self._scaled, self._path, self._wanted = None, None, None, None
        self.message = message or tr("spectro.hint")
        self.setToolTip("")
        self.update()

    def request(self, track: dict) -> None:
        """Compute for ``track`` (skipped if it is already shown)."""
        if track["path"] == self._path:
            return
        self._path = track["path"]
        self.image, self._scaled = None, None
        self.cutoff = track.get("spectral_cutoff_hz")
        self.message = tr("spectro.computing")
        self.update()
        key = (track["path"], track.get("sample_rate"), track.get("duration"))
        self._wanted = key
        ffmpeg = find_tool("ffmpeg", self.settings.get("tools.ffmpeg"))

        def done(res):
            if self._wanted != key:
                return          # another track was selected meanwhile
            self._set(*res)

        def failed(err):
            if self._wanted == key:
                self.message = tr("spectro.failed") + "\n" + err.splitlines()[0][:200]
                self.update()

        Task(lambda: compute(key[0], key[1], key[2], ffmpeg), done, failed)

    def _set(self, spec: np.ndarray, rate: int, seconds: float) -> None:
        self.rate, self.seconds = rate, seconds
        self._scaled = None
        if spec.size == 0:
            self.message = tr("spectro.too_short")
            self.image = None
            self.update()
            return
        self.top_db = float(np.percentile(spec, 99.9))
        norm = np.clip((spec - (self.top_db - RANGE_DB)) / RANGE_DB, 0, 1)
        idx = (norm[::-1] * 255).astype(np.uint8)                    # high frequencies on top
        rgb = np.ascontiguousarray(_LUT[idx])
        h, w = idx.shape
        self.image = QImage(rgb.data, w, h, w * 3, QImage.Format_RGB888).copy()
        self.update()

    def share_from(self, other: "SpectrogramView") -> None:
        self.image, self.rate, self.seconds = other.image, other.rate, other.seconds
        self.top_db, self.cutoff, self.message = other.top_db, other.cutoff, other.message
        self._path, self._scaled = other._path, None
        self.update()

    # ---- geometry -------------------------------------------------------
    def _area(self) -> QRectF:
        r = self.rect()
        return QRectF(self.LEFT, self.TOP, max(10, r.width() - self.LEFT - self.RIGHT),
                      max(10, r.height() - self.TOP - self.BOTTOM))

    def resizeEvent(self, e):
        self._scaled = None
        super().resizeEvent(e)

    def _pixmap(self, size: QSize) -> QPixmap:
        """Image scaled once per size with smoothing (keeps thin lines visible)."""
        if self._scaled is None or self._scaled.size() != size:
            self._scaled = QPixmap.fromImage(
                self.image.scaled(size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
        return self._scaled

    # ---- painting -------------------------------------------------------
    def paintEvent(self, _):
        p = QPainter(self)
        r = QRectF(self.rect())
        p.fillRect(r, self.palette().window())
        if self.image is None:
            p.fillRect(r, QColor(0, 0, 4))
            p.setPen(QColor(200, 200, 200))
            p.drawText(r.adjusted(8, 8, -8, -8), Qt.AlignCenter | Qt.TextWordWrap, self.message)
            return
        area = self._area()
        p.drawPixmap(area.topLeft(), self._pixmap(area.size().toSize()))
        fg = self.palette().windowText().color()
        fm = p.fontMetrics()
        half = fm.height() / 2
        p.setPen(fg)
        # frequency axis (labels kept inside the widget)
        nyq = self.rate / 2
        step = 1000 if nyq <= 6000 else 2000 if nyq <= 12000 else 4000 if nyq <= 24000 else 8000
        for f in range(0, int(nyq) + 1, step):
            y = area.bottom() - f / nyq * area.height()
            p.drawLine(int(area.left() - 4), int(y), int(area.left()), int(y))
            ty = min(max(y - half, 0), r.height() - fm.height())
            p.drawText(QRectF(0, ty, self.LEFT - 6, fm.height()), Qt.AlignRight | Qt.AlignVCenter,
                       f"{f // 1000}k")
        # time axis
        if self.seconds > 0:
            px_per_label = max(60, fm.horizontalAdvance("00:00:00") + 16)
            n = max(1, int(area.width() // px_per_label))
            raw = self.seconds / n
            nice = next((s for s in (1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600)
                         if s >= raw), 3600 * max(1, round(raw / 3600)))
            t = 0.0
            while t <= self.seconds + 1e-6:
                x = area.left() + t / self.seconds * area.width()
                p.drawLine(int(x), int(area.bottom()), int(x), int(area.bottom() + 4))
                label = _mmss(t)
                w = fm.horizontalAdvance(label) + 4
                lx = min(max(x - w / 2, 0), r.width() - w)
                p.drawText(QRectF(lx, area.bottom() + 5, w, fm.height()), Qt.AlignCenter, label)
                t += nice
        # dB legend
        bar = QRectF(area.right() + 8, area.top(), 10, area.height())
        g = QLinearGradient(bar.topLeft(), bar.bottomLeft())
        for i in range(0, 256, 32):
            c = _LUT[255 - i]
            g.setColorAt(i / 255, QColor(int(c[0]), int(c[1]), int(c[2])))
        c = _LUT[0]
        g.setColorAt(1.0, QColor(int(c[0]), int(c[1]), int(c[2])))
        p.fillRect(bar, g)
        p.setPen(fg)
        for db in range(0, int(RANGE_DB) + 1, 20):
            y = bar.top() + db / RANGE_DB * bar.height()
            ty = min(max(y - half, 0), r.height() - fm.height())
            p.drawText(QRectF(bar.right() + 3, ty, self.RIGHT - 22, fm.height()),
                       Qt.AlignLeft | Qt.AlignVCenter, f"-{db}" if db else "0 dB")
        # lossy cut-off
        if self.cutoff and self.cutoff < nyq:
            y = area.bottom() - self.cutoff / nyq * area.height()
            pen = QPen(QColor(0, 220, 255))
            pen.setStyle(Qt.DashLine)
            p.setPen(pen)
            p.drawLine(int(area.left()), int(y), int(area.right()), int(y))
            ty = y - fm.height() - 2 if y - fm.height() - 2 > area.top() else y + 2
            p.drawText(QRectF(area.left() + 6, ty, area.width() - 12, fm.height()), Qt.AlignLeft,
                       tr("spectro.cutoff", khz=f"{self.cutoff / 1000:.1f}"))

    # ---- interaction ----------------------------------------------------
    def mouseMoveEvent(self, e):
        area = self._area()
        pos = e.position()
        if self.image is None or not area.contains(pos):
            self.setToolTip(tr("spectro.enlarge") if self.image is not None and self.popup else "")
            return
        t = (pos.x() - area.left()) / area.width() * self.seconds
        f = (area.bottom() - pos.y()) / area.height() * self.rate / 2
        tip = f"{_mmss(t)} · {f / 1000:.2f} kHz"
        if self.popup:
            tip += "\n" + tr("spectro.enlarge")
        self.setToolTip(tip)

    def mouseDoubleClickEvent(self, e):
        if self.image is None or not self.popup:
            return
        dlg = QDialog(self.window())
        dlg.setWindowTitle(tr("detail.tab_spectrogram") + " — " + (self._path or ""))
        big = SpectrogramView(self.settings, dlg, popup=False)
        big.share_from(self)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.addWidget(big)
        screen = self.screen().availableGeometry()
        dlg.resize(int(screen.width() * 0.8), int(screen.height() * 0.7))
        dlg.setAttribute(Qt.WA_DeleteOnClose)
        dlg.show()
