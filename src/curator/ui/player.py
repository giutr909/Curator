"""Audio player bar: play/pause, timeline, volume.

Qt Multimedia (FFmpeg backend) plays most formats directly. When it cannot
open a file, the bundled ffmpeg converts it to a temporary WAV, which is then
played instead (the original file is never changed).
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import time

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSlider, QStyle, QToolButton, QWidget

from curator.core.paths import find_tool, is_safe_local_path
from curator.i18n import tr
from curator.ui.common import Task, fmt_dur

try:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
    HAVE_MULTIMEDIA = True
except ImportError:          # pragma: no cover - depends on the Qt build
    HAVE_MULTIMEDIA = False


def _clock(ms: int) -> str:
    return fmt_dur(ms / 1000) or "0:00"


class SeekSlider(QSlider):
    """A click anywhere on the groove jumps there (instead of paging), and
    the seek happens once, on release."""

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.maximum() > 0:
            from PySide6.QtWidgets import QStyleOptionSlider
            opt = QStyleOptionSlider()
            self.initStyleOption(opt)
            handle = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderHandle, self)
            if not handle.contains(e.position().toPoint()):
                groove = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderGroove, self)
                x = int(e.position().x()) - groove.x() - handle.width() // 2
                span = max(1, groove.width() - handle.width())
                self.setValue(QStyle.sliderValueFromPosition(self.minimum(), self.maximum(), x, span))
                self.setSliderDown(True)          # treated like a drag until released
                self.sliderPressed.emit()
                self.sliderMoved.emit(self.value())
                return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self.isSliderDown() and not (e.buttons() & Qt.LeftButton):
            return
        if self.isSliderDown() and self.maximum() > 0:
            from PySide6.QtWidgets import QStyleOptionSlider
            opt = QStyleOptionSlider()
            self.initStyleOption(opt)
            groove = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderGroove, self)
            handle = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderHandle, self)
            x = int(e.position().x()) - groove.x() - handle.width() // 2
            span = max(1, groove.width() - handle.width())
            self.setValue(QStyle.sliderValueFromPosition(self.minimum(), self.maximum(), x, span))
            self.sliderMoved.emit(self.value())
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self.isSliderDown():
            self.setSliderDown(False)
            self.sliderReleased.emit()
            return
        super().mouseReleaseEvent(e)


class PlayerBar(QWidget):
    """``position_changed(frac)`` drives the waveform playhead."""

    position_changed = Signal(float)

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.path: str | None = None
        self._temp: str | None = None
        self._converting = False
        self._seeking = False
        self._pending: float | None = None     # seek (0..1) waiting for the file to load
        self._pending_ms: int | None = None    # or an absolute position
        self._guard_until = 0.0                 # ignore stale positions right after a seek
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        st = self.style()
        self.play_btn = QToolButton()
        self.play_btn.setIcon(st.standardIcon(QStyle.SP_MediaPlay))
        self.play_btn.setToolTip(tr("player.play_pause"))
        self.play_btn.clicked.connect(self.toggle)
        lay.addWidget(self.play_btn)
        self.stop_btn = QToolButton()
        self.stop_btn.setIcon(st.standardIcon(QStyle.SP_MediaStop))
        self.stop_btn.setToolTip(tr("player.stop"))
        self.stop_btn.clicked.connect(self.stop)
        lay.addWidget(self.stop_btn)
        self.pos_lbl = QLabel("0:00")
        lay.addWidget(self.pos_lbl)
        self.slider = SeekSlider(Qt.Horizontal)
        self.slider.setRange(0, 0)
        self.slider.setToolTip(tr("player.timeline"))
        self.slider.sliderPressed.connect(lambda: setattr(self, "_seeking", True))
        self.slider.sliderReleased.connect(self._slider_released)
        self.slider.sliderMoved.connect(lambda v: self.pos_lbl.setText(_clock(v)))
        lay.addWidget(self.slider, 1)
        self.dur_lbl = QLabel("0:00")
        lay.addWidget(self.dur_lbl)
        vol_icon = QLabel()
        vol_icon.setPixmap(st.standardIcon(QStyle.SP_MediaVolume).pixmap(16, 16))
        lay.addWidget(vol_icon)
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setFixedWidth(90)
        self.volume.setValue(int(settings.get("ui.volume", 80) or 80))
        self.volume.setToolTip(tr("player.volume"))
        lay.addWidget(self.volume)
        self.name = QLabel()
        self.name.setTextFormat(Qt.PlainText)
        self.name.setMinimumWidth(120)
        self.name.setMaximumWidth(360)
        lay.addWidget(self.name)

        self.player = None
        if HAVE_MULTIMEDIA:
            self.player = QMediaPlayer(self)
            self.audio = QAudioOutput(self)
            self.player.setAudioOutput(self.audio)
            self.audio.setVolume(self.volume.value() / 100)
            self.volume.valueChanged.connect(self._volume)
            self.player.positionChanged.connect(self._position)
            self.player.durationChanged.connect(self._duration)
            self.player.playbackStateChanged.connect(self._state)
            self.player.errorOccurred.connect(self._error)
            self.player.mediaStatusChanged.connect(self._status)
            self.player.seekableChanged.connect(lambda ok: ok and self._apply_pending())
        else:
            self.setEnabled(False)
            self.name.setText(tr("player.unavailable"))

    # -- public --------------------------------------------------------------
    def is_playing(self) -> bool:
        return bool(self.player) and self.player.playbackState() == QMediaPlayer.PlayingState

    def load(self, path: str, autoplay: bool = False, start: float | None = None) -> None:
        """``start`` (0..1): position to jump to once the file is ready."""
        if not self.player or not is_safe_local_path(path):
            return
        if path == self.path and not autoplay and start is None:
            return
        if path == self.path:
            if start is not None:
                self.seek_fraction(start)
            else:
                self.player.play()
            return
        self.stop()
        self._cleanup()
        self.path = path
        self._pending = start
        self._pending_ms = None
        self._autoplay = autoplay
        self.name.setText(os.path.basename(path))
        self.name.setToolTip(path)
        self.player.setSource(QUrl.fromLocalFile(path))
        if autoplay:
            self.player.play()

    def toggle(self) -> None:
        if not self.player or not self.path:
            return
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def stop(self) -> None:
        if self.player:
            self.player.stop()

    def seek_fraction(self, frac: float, play: bool = True) -> None:
        if not self.player or not self.path:
            return
        d = self.player.duration()
        if d <= 0:                         # still loading: applied when ready
            self._pending = frac
            if play and not self.is_playing():
                self.player.play()
            return
        self._seek_ms(int(max(0.0, min(1.0, frac)) * d), play)

    def _seek_ms(self, ms: int, play: bool) -> None:
        # playing first: a seek issued while stopped is lost by some backends
        if play and not self.is_playing():
            self.player.play()
        self._guard_until = time.monotonic() + 0.35
        self.player.setPosition(ms)
        self.slider.setValue(ms)
        self.pos_lbl.setText(_clock(ms))
        d = self.player.duration()
        self.position_changed.emit(ms / d if d > 0 else -1.0)

    def shutdown(self) -> None:
        self.stop()
        if self.player:
            self.player.setSource(QUrl())
        self._cleanup()

    # -- internals -----------------------------------------------------------
    def _volume(self, v: int) -> None:
        self.audio.setVolume(v / 100)
        self.settings.set("ui.volume", v)

    def _slider_released(self) -> None:
        self._seeking = False
        if self.player and self.path and self.player.duration() > 0:
            # keep the state: a paused track stays paused at the new position
            self._seek_ms(self.slider.value(), play=self.is_playing())

    def _position(self, ms: int) -> None:
        if self._seeking or time.monotonic() < self._guard_until:
            return
        self.slider.setValue(ms)
        self.pos_lbl.setText(_clock(ms))
        d = self.player.duration()
        self.position_changed.emit(ms / d if d > 0 else -1.0)

    def _duration(self, ms: int) -> None:
        self.slider.setRange(0, max(0, ms))
        self.dur_lbl.setText(_clock(ms))
        self._apply_pending()

    def _apply_pending(self) -> None:
        if self._pending_ms is not None and self.player.duration() > 0 and self.player.isSeekable():
            ms, self._pending_ms = self._pending_ms, None
            self._seek_ms(min(ms, self.player.duration() - 1), play=True)
            return
        if self._pending is not None and self.player.duration() > 0 and self.player.isSeekable():
            frac, self._pending = self._pending, None
            self._seek_ms(int(frac * self.player.duration()), play=True)

    def _state(self, state) -> None:
        icon = QStyle.SP_MediaPause if state == QMediaPlayer.PlayingState else QStyle.SP_MediaPlay
        self.play_btn.setIcon(self.style().standardIcon(icon))
        if state == QMediaPlayer.StoppedState:
            self.position_changed.emit(-1.0)

    def _status(self, status) -> None:
        if status in (QMediaPlayer.LoadedMedia, QMediaPlayer.BufferedMedia):
            self._apply_pending()
        elif status == QMediaPlayer.EndOfMedia:
            self.player.setPosition(0)

    def _error(self, *_):
        """Qt could not open the file: convert it to a temporary WAV once."""
        if self._converting or self._temp or not self.path:
            self.name.setText(tr("player.cannot_play", name=os.path.basename(self.path or "")))
            return
        ffmpeg = find_tool("ffmpeg", self.settings.get("tools.ffmpeg"))
        if not ffmpeg or not is_safe_local_path(self.path) or not os.path.isfile(self.path):
            self.name.setText(tr("player.cannot_play", name=os.path.basename(self.path)))
            return
        self._converting = True
        src = self.path
        self.name.setText(tr("player.converting", name=os.path.basename(src)))
        fd, tmp = tempfile.mkstemp(prefix="curator-play-", suffix=".wav")
        os.close(fd)

        def work():
            r = subprocess.run([ffmpeg, "-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe",
                                "-y", "-i", os.path.abspath(src), "-vn", "-c:a", "pcm_s16le", tmp],
                               capture_output=True, stdin=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=900)
            if r.returncode != 0:
                raise RuntimeError(r.stderr.decode("utf-8", "replace")[:300])
            return tmp

        def done(path):
            self._converting = False
            if self.path != src:          # the user moved on meanwhile
                _remove(path)
                return
            self._temp = path
            self.name.setText(os.path.basename(src))
            self.player.setSource(QUrl.fromLocalFile(path))
            self.player.play()

        def failed(err):
            self._converting = False
            _remove(tmp)
            self.name.setText(tr("player.cannot_play", name=os.path.basename(src)))
            self.name.setToolTip(err)

        Task(work, done, failed)

    def _cleanup(self) -> None:
        if self._temp:
            if self.player:
                self.player.setSource(QUrl())
            _remove(self._temp)
            self._temp = None


def _remove(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass
