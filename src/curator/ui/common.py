"""Shared widgets: background worker, waveform view, confirmation dialog."""

from __future__ import annotations

import html
import os
import traceback
from typing import Any, Callable

from PySide6.QtCore import QEvent, QObject, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFrame, QHeaderView, QLabel, QLineEdit, QMessageBox, QScrollArea,
    QSplitter, QSplitterHandle, QTabWidget, QTableWidget, QTableWidgetItem, QTextBrowser, QToolButton, QVBoxLayout, QWidget,
)

from curator.core.actions import Summary, same_word
from curator.i18n import tr


def fmt_size(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def fmt_dur(s: float | None) -> str:
    if not s:
        return ""
    s = int(round(s))
    return f"{s // 3600}:{s % 3600 // 60:02}:{s % 60:02}" if s >= 3600 else f"{s // 60}:{s % 60:02}"


def esc_html(v: Any) -> str:
    return html.escape("" if v is None else str(v), quote=True)


def safe_href(url: Any) -> str:
    if not isinstance(url, str):
        return ""
    u = url.strip()
    if not u.startswith(("http://", "https://")):
        return ""
    return html.escape(u, quote=True)


class SafeTextBrowser(QTextBrowser):
    """QTextBrowser that never fetches external, local or UNC resources."""

    def loadResource(self, type_, name):  # noqa: N802
        return None


class Task(QObject):
    """Runs ``fn`` on a worker thread; callbacks always run on the GUI thread.

    ``fn(progress)`` when with_progress, else ``fn()``. Progress updates are
    throttled to ~20 per second (the last one is always delivered).
    """

    _done = Signal(object)
    _fail = Signal(str)
    _prog = Signal(int, int, str)
    _event = Signal(object)
    _alive: set["Task"] = set()

    def __init__(self, fn, on_done=None, on_error=None, on_progress=None, with_progress=False,
                 on_event=None):
        super().__init__()  # lives in the GUI thread
        self._cb_done, self._cb_error, self._cb_progress = on_done, on_error, on_progress
        self._cb_event = on_event
        self._event.connect(self._on_event)
        self._done.connect(self._on_done)
        self._fail.connect(self._on_fail)
        self._prog.connect(self._on_prog)
        self._last = 0.0
        Task._alive.add(self)
        import threading

        def run():
            try:
                if with_progress and on_event:
                    res = fn(self._progress, self.emit)
                else:
                    res = fn(self._progress) if with_progress else fn()
                self._done.emit(res)
            except Exception as exc:  # shown to the user
                self._fail.emit(f"{exc}\n\n{traceback.format_exc(limit=4)}")

        threading.Thread(target=run, daemon=True, name="curator-task").start()

    def emit(self, obj) -> None:
        """Send any object from the worker to ``on_event`` on the GUI thread."""
        self._event.emit(obj)

    def _progress(self, done: int, total: int, msg: str = "") -> None:
        import time
        now = time.monotonic()
        if now - self._last >= 0.05 or (total > 0 and done >= total):
            self._last = now
            self._prog.emit(int(done), int(total), str(msg))

    def _on_event(self, obj):
        if self._cb_event:
            self._cb_event(obj)

    def _on_prog(self, d, t, m):
        if self._cb_progress:
            self._cb_progress(d, t, m)

    def _on_done(self, res):
        Task._alive.discard(self)
        if self._cb_done:
            self._cb_done(res)

    def _on_fail(self, err):
        Task._alive.discard(self)
        if self._cb_error:
            self._cb_error(err)


class WaveformView(QWidget):
    """Peak + RMS envelope. Click or drag to seek; ``position`` (0..1) draws
    the playhead. Accepts the current {"peak", "rms"} format and old lists."""

    seek = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.peak: list[float] = []
        self.rms: list[float] = []
        self.position = -1.0
        self.setMinimumHeight(90)
        self.setCursor(Qt.PointingHandCursor)
        self.setMouseTracking(False)

    def set_peaks(self, data) -> None:
        if isinstance(data, dict):
            self.peak, self.rms = list(data.get("peak") or []), list(data.get("rms") or [])
        else:
            self.peak, self.rms = list(data or []), []
        self.position = -1.0
        self.update()

    def set_position(self, frac: float) -> None:
        if getattr(self, "_dragging", False):
            return                      # the user is choosing a position
        self.position = frac
        self.update()

    def _frac(self, e) -> float:
        return max(0.0, min(1.0, e.position().x() / max(1, self.width())))

    # dragging only moves the marker; the player seeks once, on release
    # (a seek per mouse move made the playback stutter or stop)
    def mousePressEvent(self, e):
        if self.peak and e.button() == Qt.LeftButton:
            self._dragging = True
            self.position = self._frac(e)
            self.update()

    def mouseMoveEvent(self, e):
        if self.peak and getattr(self, "_dragging", False) and e.buttons() & Qt.LeftButton:
            self.position = self._frac(e)
            self.update()

    def mouseReleaseEvent(self, e):
        if getattr(self, "_dragging", False) and e.button() == Qt.LeftButton:
            self._dragging = False
            self.seek.emit(self._frac(e))

    @staticmethod
    def _columns(values: list[float], width: int) -> list[float]:
        """Max of the values falling in each pixel column."""
        n = len(values)
        if n <= width:
            return values
        out = []
        for x in range(width):
            a, b = x * n // width, max(x * n // width + 1, (x + 1) * n // width)
            out.append(max(values[a:b]))
        return out

    def _path(self, values: list[float], w: float, mid: float, h: float) -> QPainterPath:
        step = w / max(1, len(values) - 1)
        path = QPainterPath()
        path.moveTo(0, mid)
        for i, v in enumerate(values):
            path.lineTo(i * step, mid - min(1.0, v) * h)
        for i in range(len(values) - 1, -1, -1):
            path.lineTo(i * step, mid + min(1.0, values[i]) * h)
        path.closeSubpath()
        return path

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        p.fillRect(r, self.palette().base())
        if not self.peak:
            p.setPen(self.palette().placeholderText().color())
            p.drawText(r, Qt.AlignCenter, tr("detail.no_waveform"))
            return
        w = int(r.width())
        mid, h = r.height() / 2, r.height() / 2 - 3
        accent = self.palette().highlight().color()
        p.setPen(QColor(128, 128, 128, 90))
        p.drawLine(0, int(mid), w, int(mid))
        peaks = self._columns(self.peak, w)
        fill = QColor(accent)
        fill.setAlpha(110)
        p.fillPath(self._path(peaks, r.width(), mid, h), fill)
        if self.rms:
            fill = QColor(accent).darker(135)
            fill.setAlpha(235)
            p.fillPath(self._path(self._columns(self.rms, w), r.width(), mid, h), fill)
        step = r.width() / max(1, len(peaks) - 1)
        p.setPen(QColor(220, 50, 50))
        for i, v in enumerate(peaks):
            if v >= 0.999:
                p.drawLine(int(i * step), 0, int(i * step), 5)
        if self.position >= 0:
            x = int(self.position * r.width())
            shade = QColor(0, 0, 0, 40)
            p.fillRect(QRectF(0, 0, x, r.height()), shade)
            p.setPen(QColor(255, 140, 0))
            p.drawLine(x, 0, x, int(r.height()))


def _pin_edit(placeholder: str) -> QLineEdit:
    from PySide6.QtCore import QRegularExpression
    from PySide6.QtGui import QRegularExpressionValidator
    e = QLineEdit()
    e.setEchoMode(QLineEdit.Password)
    e.setMaxLength(4)
    e.setValidator(QRegularExpressionValidator(QRegularExpression(r"\d{0,4}")))
    e.setPlaceholderText(placeholder)
    e.setFixedWidth(160)
    return e


class PinDialog(QDialog):
    """Create or redefine the 4-digit deletion PIN. The old PIN is not asked:
    it only protects against deleting by mistake."""

    def __init__(self, settings, parent=None, first: bool = False):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle(tr("pin.title_create") if first else tr("pin.title_reset"))
        lay = QVBoxLayout(self)
        note = QLabel(tr("pin.create_note") if first else tr("pin.reset_note"))
        note.setWordWrap(True)
        lay.addWidget(note)
        self.a = _pin_edit(tr("pin.new"))
        self.b = _pin_edit(tr("pin.repeat"))
        lay.addWidget(self.a)
        lay.addWidget(self.b)
        self.msg = QLabel()
        self.msg.setStyleSheet("color:#c0392b")
        lay.addWidget(self.msg)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText(tr("pin.save"))
        self.buttons.button(QDialogButtonBox.Cancel).setText(tr("common.cancel"))
        self.buttons.accepted.connect(self._save)
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)
        for e in (self.a, self.b):
            e.textChanged.connect(self._check)
        self._check()

    def _check(self, *_):
        a, b = self.a.text(), self.b.text()
        ok = len(a) == 4 and a == b
        self.msg.setText(tr("pin.mismatch") if len(b) == 4 and a != b else "")
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(ok)

    def _save(self):
        from curator.core import pin
        pin.set_pin(self.settings, self.a.text())
        self.accept()


class ConfirmDialog(QDialog):
    """Lists every operation that is about to run. Deleting (Recycle Bin or
    permanent) asks for the 4-digit PIN; without a PIN configured permanent
    deletion needs a typed word and the Recycle Bin a tick box."""

    def __init__(self, summary: Summary, parent=None, settings=None):
        super().__init__(parent)
        self.summary = summary
        self.settings = settings
        from curator.core import pin as _pin
        self.need_pin = bool(settings is not None and _pin.required(settings, summary))
        self.setWindowTitle(tr("confirm.title"))
        self.resize(900, 520)
        lay = QVBoxLayout(self)
        counts = ", ".join(f"{tr('op.' + k)}: {v}" for k, v in summary.counts.items())
        lay.addWidget(QLabel(tr("confirm.totals", counts=counts, size=fmt_size(summary.bytes_affected))))
        table = QTableWidget(len(summary.operations), 3)
        table.setHorizontalHeaderLabels([tr("col.action"), tr("col.source"), tr("col.destination")])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        for i, op in enumerate(summary.operations):
            table.setItem(i, 0, QTableWidgetItem(tr("op." + op.kind)))
            table.setItem(i, 1, QTableWidgetItem(op.src))
            table.setItem(i, 2, QTableWidgetItem(op.dst or ("; ".join(f"{k}={v}" for k, v in op.tags.items()))))
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        lay.addWidget(table)
        self.check = None
        self.word = None
        self.pin = None
        if summary.permanent:
            warn = QLabel(tr("confirm.permanent_warning"))
            warn.setStyleSheet("color:#c0392b;font-weight:bold")
            warn.setWordWrap(True)
            lay.addWidget(warn)
            if not self.need_pin:
                self.word = QLineEdit()
                self.word.setPlaceholderText(tr("confirm.type_word", word=tr("confirm.word_delete")))
                lay.addWidget(self.word)
        elif summary.destructive:
            self.check = QCheckBox(tr("confirm.understand_trash"))
            lay.addWidget(self.check)
        if self.need_pin:
            from PySide6.QtWidgets import QHBoxLayout, QPushButton
            row = QHBoxLayout()
            row.addWidget(QLabel(tr("pin.enter")))
            self.pin = _pin_edit("••••")
            row.addWidget(self.pin)
            self.pin_msg = QLabel()
            self.pin_msg.setStyleSheet("color:#c0392b")
            row.addWidget(self.pin_msg, 1)
            reset = QPushButton(tr("pin.forgot"))
            reset.setFlat(True)
            reset.setStyleSheet("color:palette(link);text-decoration:underline")
            reset.clicked.connect(self._reset_pin)
            row.addWidget(reset)
            lay.addLayout(row)
            self.pin.textChanged.connect(self._validate)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText(tr("confirm.run"))
        self.buttons.button(QDialogButtonBox.Cancel).setText(tr("common.cancel"))
        self.buttons.button(QDialogButtonBox.Cancel).setDefault(True)
        self.buttons.accepted.connect(self._accept)
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)
        if self.word:
            self.word.textChanged.connect(self._validate)
        if self.check:
            self.check.toggled.connect(self._validate)
        self._validate()

    def showEvent(self, e):
        super().showEvent(e)
        from curator.core import pin as _pin
        if self.need_pin and not _pin.is_set(self.settings):
            # first deletion: the PIN is created now
            if PinDialog(self.settings, self, first=True).exec() != QDialog.Accepted:
                from PySide6.QtCore import QTimer
                QTimer.singleShot(0, self.reject)
                return
        if self.pin is not None:
            self.pin.setFocus()

    def _reset_pin(self):
        if PinDialog(self.settings, self).exec() == QDialog.Accepted:
            self.pin.clear()
            self.pin_msg.setText(tr("pin.reset_done"))
            self.pin.setFocus()

    def _validate(self, *_):
        ok = True
        if self.word is not None:
            ok = same_word(self.word.text(), tr("confirm.word_delete"))
        if self.check is not None:
            ok = ok and self.check.isChecked()
        if self.pin is not None:
            ok = ok and len(self.pin.text()) == 4
            if len(self.pin.text()) < 4:
                self.pin_msg.setText("")
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(ok)

    def _accept(self):
        if self.pin is not None:
            from curator.core import pin as _pin
            if not _pin.check(self.settings, self.pin.text()):
                self.pin_msg.setText(tr("pin.wrong"))
                self.pin.selectAll()
                self.pin.setFocus()
                return
        self.accept()


def ask_confirm(parent, settings=None) -> Callable[[Summary], bool]:
    """A confirm callback for actions.apply_plan, run on the GUI thread."""
    return lambda summary: ConfirmDialog(summary, parent, settings).exec() == QDialog.Accepted


def error(parent, text: str) -> None:
    QMessageBox.critical(parent, "Curator", text)


def info(parent, text: str) -> None:
    QMessageBox.information(parent, "Curator", text)


def open_in_explorer(path: str) -> None:
    """Open the folder in the file manager with the file selected."""
    import subprocess
    path = os.path.normpath(path)
    if os.name == "nt":
        if os.path.exists(path):
            # explorer needs the whole switch as one argument: /select,"C: b\c.flac"
            subprocess.Popen(f'explorer /select,"{path}"')
        else:
            folder = os.path.dirname(path)
            if os.path.isdir(folder):
                os.startfile(folder)  # type: ignore[attr-defined]
    else:
        open_folder(path if os.path.isdir(path) else os.path.dirname(path))


def open_folder(folder: str) -> None:
    """Open a folder in the system file manager (Windows Explorer / xdg-open)."""
    folder = os.path.normpath(str(folder))
    if not os.path.isdir(folder):
        return
    if os.name == "nt":
        os.startfile(folder)  # type: ignore[attr-defined]
    else:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))


def polish_view(view) -> None:
    """Alternating row colours and whole-row selection for tables and trees."""
    view.setAlternatingRowColors(True)
    if hasattr(view, "setSelectionBehavior"):
        from PySide6.QtWidgets import QAbstractItemView
        view.setSelectionBehavior(QAbstractItemView.SelectRows)


class _GripHandle(QSplitterHandle):
    """Splitter handle drawn as a visible grip (a line plus a pill), lit on hover."""

    def __init__(self, orientation, parent):
        super().__init__(orientation, parent)
        self._hover = False
        self.setToolTip(tr("ui.splitter_tip"))

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def paintEvent(self, e):
        from PySide6.QtGui import QPalette
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        pal = self.palette()
        col = QColor(pal.color(QPalette.Highlight)) if self._hover else QColor(pal.color(QPalette.WindowText))
        r = self.rect()
        horizontal_bar = self.orientation() == Qt.Vertical       # splitter stacks widgets vertically
        line = QColor(col)
        line.setAlpha(110 if self._hover else 45)
        p.setPen(Qt.NoPen)
        p.setBrush(line)
        if horizontal_bar:
            p.drawRect(QRectF(0, r.height() / 2 - 0.5, r.width(), 1))
            pill = QRectF(r.width() / 2 - 30, r.height() / 2 - 3, 60, 6)
        else:
            p.drawRect(QRectF(r.width() / 2 - 0.5, 0, 1, r.height()))
            pill = QRectF(r.width() / 2 - 3, r.height() / 2 - 30, 6, 60)
        col.setAlpha(255 if self._hover else 150)
        p.setBrush(col)
        p.drawRoundedRect(pill, 3, 3)


class GripSplitter(QSplitter):
    """QSplitter with a wider, clearly visible handle."""

    def __init__(self, orientation=Qt.Vertical, parent=None):
        super().__init__(orientation, parent)
        self.setHandleWidth(12)
        self.setChildrenCollapsible(False)

    def createHandle(self):
        return _GripHandle(self.orientation(), self)


QWIDGETSIZE_MAX = 16777215


class FitScroll(QScrollArea):
    """Holds a form above a splitter. Squeezed, it scrolls instead of crushing
    its widgets; with ``fit`` it never grows taller than its content, so the
    splitter (and a growing window) hand the extra room to the pane below
    instead of to empty space."""

    fit_changed = Signal()

    def __init__(self, content: QWidget, fit: bool = True, parent=None):
        super().__init__(parent)
        self.fit = fit
        self.setWidget(content)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        content.installEventFilter(self)
        self._refit()

    def content_height(self) -> int:
        w = self.widget()
        width = max(1, self.viewport().width())
        h = w.heightForWidth(width) if w.hasHeightForWidth() else -1     # includes a group box's title
        return max(h, w.minimumSizeHint().height()) if h > 0 else w.sizeHint().height()

    def wanted_height(self) -> int:
        """Tallest useful height, or QWIDGETSIZE_MAX when the content can use any room."""
        if not self.fit:
            return QWIDGETSIZE_MAX
        return self.content_height() + 2 * self.frameWidth()

    def _refit(self):
        h = self.wanted_height()
        if h != self.maximumHeight():
            self.setMaximumHeight(h)
            self.fit_changed.emit()

    def eventFilter(self, obj, e):
        if obj is self.widget() and e.type() in (QEvent.LayoutRequest, QEvent.Show, QEvent.Hide):
            self._refit()
        return False

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if e.oldSize().width() != e.size().width():     # wrapped text changes height with width
            self._refit()


class FitTabs(QTabWidget):
    """Tab widget of FitScroll pages: never taller than the current page needs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.currentChanged.connect(lambda *_: self._refit())

    def add_page(self, content: QWidget, label: str, fit: bool = True) -> FitScroll:
        page = FitScroll(content, fit)
        page.fit_changed.connect(self._refit)
        self.addTab(page, label)
        self._refit()
        return page

    def _refit(self):
        page = self.currentWidget()
        if not isinstance(page, FitScroll) or not page.fit:
            self.setMaximumHeight(QWIDGETSIZE_MAX)
            return
        chrome = self.tabBar().sizeHint().height() + 2 * self.style().pixelMetric(
            self.style().PixelMetric.PM_DefaultFrameWidth, None, self) + 2
        self.setMaximumHeight(page.wanted_height() + chrome)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._refit()


MENU_BUTTON_STYLE = (
    "QToolButton { border: 1px solid palette(highlight); border-radius: 4px; padding: 3px 10px;"
    " font-weight: bold; }"
    "QToolButton:hover { background: palette(highlight); color: palette(highlighted-text); }"
    "QToolButton::menu-indicator { image: none; width: 0px; }"
)


def menu_button(text: str, tip: str = "") -> QToolButton:
    """Prominent button that opens a menu, with a large ▾ in its text."""
    b = QToolButton()
    b.setText(f"{text}  ▼")
    b.setToolTip(tip)
    b.setPopupMode(QToolButton.InstantPopup)
    b.setStyleSheet(MENU_BUTTON_STYLE)
    b.setCursor(Qt.PointingHandCursor)
    return b


def _themed_palette(dark: bool):
    from PySide6.QtGui import QPalette
    P = QPalette
    pal = QPalette()
    if dark:
        c = {P.Window: (37, 38, 41), P.WindowText: (224, 224, 224), P.Base: (27, 28, 30),
             P.AlternateBase: (44, 46, 50), P.ToolTipBase: (50, 52, 56), P.ToolTipText: (230, 230, 230),
             P.Text: (224, 224, 224), P.Button: (48, 50, 54), P.ButtonText: (224, 224, 224),
             P.BrightText: (255, 90, 90), P.Highlight: (52, 120, 200), P.HighlightedText: (255, 255, 255),
             P.Link: (110, 170, 255), P.LinkVisited: (170, 140, 255), P.PlaceholderText: (140, 140, 140),
             P.Light: (70, 72, 76), P.Midlight: (58, 60, 64), P.Mid: (40, 41, 44),
             P.Dark: (22, 23, 25), P.Shadow: (10, 10, 10)}
        disabled = (120, 120, 120)
    else:
        c = {P.Window: (240, 240, 240), P.WindowText: (20, 20, 20), P.Base: (255, 255, 255),
             P.AlternateBase: (235, 238, 242), P.ToolTipBase: (255, 255, 220), P.ToolTipText: (20, 20, 20),
             P.Text: (20, 20, 20), P.Button: (240, 240, 240), P.ButtonText: (20, 20, 20),
             P.BrightText: (200, 0, 0), P.Highlight: (48, 140, 198), P.HighlightedText: (255, 255, 255),
             P.Link: (0, 90, 200), P.LinkVisited: (110, 60, 180), P.PlaceholderText: (128, 128, 128),
             P.Light: (255, 255, 255), P.Midlight: (227, 227, 227), P.Mid: (160, 160, 160),
             P.Dark: (160, 160, 160), P.Shadow: (105, 105, 105)}
        disabled = (150, 150, 150)
    for role, rgb in c.items():
        pal.setColor(role, QColor(*rgb))
    if hasattr(P, "Accent"):
        pal.setColor(P.Accent, pal.color(P.Highlight))
    for role in (P.WindowText, P.Text, P.ButtonText):
        pal.setColor(P.Disabled, role, QColor(*disabled))
    return pal


def system_is_dark(app) -> bool:
    try:
        return app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except AttributeError:                     # Qt < 6.5
        return app.palette().window().color().lightness() < 128


def apply_theme(app, theme: str = "system") -> None:
    """``theme``: system (follows Windows), light or dark."""
    dark = system_is_dark(app) if theme not in ("light", "dark") else theme == "dark"
    app.setPalette(_themed_palette(dark))
    app.setProperty("curator_dark", dark)
    if not app.property("curator_theme_hooked"):
        app.setProperty("curator_theme_hooked", True)
        try:   # follow Windows when it switches between light and dark
            app.styleHints().colorSchemeChanged.connect(
                lambda *_: app.property("curator_theme") == "system" and apply_theme(app, "system"))
        except AttributeError:
            pass
    app.setProperty("curator_theme", theme)


def apply_palette(app) -> None:
    """Fusion's alternate colour is almost the same as the base colour; make
    the alternation visible in light and dark themes."""
    from PySide6.QtGui import QPalette
    pal = app.palette()
    for group in (QPalette.Active, QPalette.Inactive, QPalette.Disabled):
        base = pal.color(group, QPalette.Base)
        alt = base.darker(108) if base.lightness() > 128 else base.lighter(135)
        pal.setColor(group, QPalette.AlternateBase, alt)
    app.setPalette(pal)


def copyable_table(rows: list[tuple[str, str]], parent=None) -> QTableWidget:
    t = QTableWidget(len(rows), 2, parent)
    t.setHorizontalHeaderLabels([tr("col.field"), tr("col.value")])
    t.verticalHeader().setVisible(False)
    t.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
    t.setEditTriggers(QTableWidget.NoEditTriggers)
    polish_view(t)
    for i, (k, v) in enumerate(rows):
        t.setItem(i, 0, QTableWidgetItem(k))
        it = QTableWidgetItem(v)
        it.setToolTip(v)
        t.setItem(i, 1, it)
    t.resizeColumnToContents(0)
    return t
