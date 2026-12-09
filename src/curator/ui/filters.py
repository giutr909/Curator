"""Library filters: any data or metadata field, combined with AND.

Filters are added from the "+ Filter" menu as small chips (field, operator,
value); the search box also accepts ``field:value`` terms, e.g.
``genre:rock year:>=2000 status:corrupt``.
"""

from __future__ import annotations

import json
import re
from typing import Any, Callable

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QMenu, QSizePolicy, QToolButton, QWidget,
)

from curator.i18n import tr

# key -> (kind, unit scale, unit label). kind: text | num | status | tag
FIELDS: dict[str, tuple[str, float, str]] = {
    "status": ("status", 1, ""),
    "artist": ("text", 1, ""), "albumartist": ("text", 1, ""), "title": ("text", 1, ""),
    "album": ("text", 1, ""), "genre": ("text", 1, ""), "subgenre": ("text", 1, ""),
    "year": ("num", 1, ""), "track_no": ("num", 1, ""), "disc_no": ("num", 1, ""),
    "ext": ("text", 1, ""), "container": ("text", 1, ""), "codec": ("text", 1, ""),
    "sample_rate": ("num", 1000, "kHz"), "bit_depth": ("num", 1, "bit"), "bitrate": ("num", 1000, "kbps"),
    "channels": ("num", 1, ""), "duration": ("num", 1, "s"), "size": ("num", 1024 * 1024, "MB"),
    "quality_score": ("num", 1, ""), "spectral_cutoff_hz": ("num", 1000, "kHz"),
    "isrc": ("text", 1, ""), "folder": ("text", 1, ""), "filename": ("text", 1, ""),
    "tag": ("tag", 1, ""),
}
STATUSES = ["analysed", "pending", "corrupt", "unreadable", "suspect_lossy", "lossless", "lossy",
            "online_checked", "online_unchecked", "no_cover", "missing_tags"]
TEXT_OPS = ["contains", "equals", "not_contains", "empty", "filled"]
NUM_OPS = ["eq", "ne", "gt", "ge", "lt", "le", "empty"]
_SYMBOL = {"eq": "=", "ne": "≠", "gt": ">", "ge": "≥", "lt": "<", "le": "≤"}
_TAG_FIELDS = ("title", "artist", "album", "albumartist", "genre", "year", "track_no")


def statuses(t: dict) -> set[str]:
    out = set()
    if t.get("error"):
        out.add("unreadable")
    if t.get("corrupt"):
        out.add("corrupt")
    if not t.get("error") and t.get("quality_score") is not None and t.get("scanned_at"):
        out.add("analysed")
    elif not t.get("error"):
        out.add("pending")
    if t.get("suspect_lossy"):
        out.add("suspect_lossy")
    out.add("lossless" if t.get("lossless") and not t.get("suspect_lossy") else "lossy")
    out.add("online_checked" if t.get("online_checked") else "online_unchecked")
    if not t.get("has_cover"):
        out.add("no_cover")
    if not all(t.get(k) for k in _TAG_FIELDS):
        out.add("missing_tags")
    return out


def field_label(key: str) -> str:
    if key == "status":
        return tr("filter.status")
    if key == "tag":
        return tr("filter.tag")
    if key in ("ext", "folder", "filename", "spectral_cutoff_hz"):
        return tr("filter." + {"ext": "format", "spectral_cutoff_hz": "cutoff"}.get(key, key))
    return tr("field." + key)


def _num(text: str, key: str) -> float | None:
    """User value (in the field's unit) -> stored value."""
    text = text.strip().replace(",", ".")
    if not text:
        return None
    if key == "duration" and ":" in text:
        parts = [float(p or 0) for p in text.split(":")]
        sec = 0.0
        for p in parts:
            sec = sec * 60 + p
        return sec
    m = re.match(r"^-?\d+(\.\d+)?", text)
    if not m:
        return None
    v = float(m.group(0))
    scale = FIELDS[key][1]
    if key == "sample_rate" and v >= 1000:      # 44100 typed instead of 44.1
        return v
    if key == "bitrate" and v >= 10000:
        return v
    return v * scale


def display(key: str, v: Any) -> str:
    if v in (None, ""):
        return ""
    kind, scale, _ = FIELDS.get(key, ("text", 1, ""))
    if kind == "num" and scale != 1:
        x = float(v) / scale
        return f"{x:g}" if key != "size" else f"{x:.0f}"
    if key == "ext":
        return str(v).lstrip(".").lower()
    return str(v)


def make_predicate(key: str, op: str, value: str, tag_ids: set[int] | None = None) -> Callable[[dict], bool] | None:
    kind = FIELDS.get(key, ("text",))[0]
    if kind == "status":
        if not value:
            return None
        neg = op == "not"
        return lambda t: (value in statuses(t)) != neg
    if kind == "tag":
        if tag_ids is None:
            return None
        return lambda t: t.get("id") in tag_ids
    if kind == "num":
        if op == "empty":
            return lambda t: t.get(key) in (None, "")
        x = _num(value, key)
        if x is None:
            return None
        tol = 0.5 if key in ("size",) else 1e-6
        if key == "sample_rate" or key == "bitrate":
            tol = 500              # 44.1 kHz matches 44100, 320 kbps matches 319.8
        cmp = {"eq": lambda v: abs(v - x) <= tol, "ne": lambda v: abs(v - x) > tol,
               "gt": lambda v: v > x, "ge": lambda v: v >= x - tol, "lt": lambda v: v < x,
               "le": lambda v: v <= x + tol}[op]

        def f(t):
            v = t.get(key)
            try:
                return v not in (None, "") and cmp(float(v))
            except (TypeError, ValueError):
                return False
        return f
    # text
    if op == "empty":
        return lambda t: not t.get(key)
    if op == "filled":
        return lambda t: bool(t.get(key))
    w = value.strip().lower().lstrip(".") if key == "ext" else value.strip().lower()
    if not w:
        return None
    get = (lambda t: display(key, t.get(key)).lower()) if key == "ext" else (lambda t: str(t.get(key) or "").lower())
    if op == "equals":
        return lambda t: get(t) == w
    if op == "not_contains":
        return lambda t: w not in get(t)
    return lambda t: w in get(t)


# ---- search box syntax ------------------------------------------------------------
_TERM = re.compile(r'^([a-z_]+):(>=|<=|!=|>|<|=)?(.*)$')
_OPS = {">=": "ge", "<=": "le", "!=": "ne", ">": "gt", "<": "lt", "=": "eq"}


def parse_search(text: str) -> tuple[list[str], list[Callable[[dict], bool]]]:
    """Free words + predicates from ``field:value`` terms (quotes allowed)."""
    words, preds = [], []
    for tok in re.findall(r'[a-z_]+:"[^"]*"|"[^"]*"|\S+', text):
        m = _TERM.match(tok.lower())
        key = m.group(1) if m else None
        if key == "format":
            key = "ext"
        if m and key in FIELDS and FIELDS[key][0] != "tag":
            sym, val = m.group(2), m.group(3).strip('"')
            kind = FIELDS[key][0]
            if kind == "status":
                p = make_predicate(key, "not" if sym == "!=" else "is", val)
            elif kind == "num":
                p = make_predicate(key, _OPS.get(sym or "=", "eq"), val)
            else:
                p = make_predicate(key, "not_contains" if sym == "!=" else ("equals" if sym == "=" else "contains"), val)
            if p:
                preds.append(p)
        else:
            words.append(tok.strip('"').lower())
    return words, preds


# ---- widgets --------------------------------------------------------------------
class FilterChip(QFrame):
    changed = Signal()
    removed = Signal(object)

    def __init__(self, key: str, values: list[str], db=None, parent=None):
        super().__init__(parent)
        self.key = key
        self.db = db
        self.kind = FIELDS[key][0]
        self.tag_ids: set[int] | None = None
        self.setFrameShape(QFrame.StyledPanel)
        self.setObjectName("chip")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 1, 2, 1)
        lay.setSpacing(4)
        unit = FIELDS[key][2]
        lay.addWidget(QLabel(f"<b>{field_label(key)}</b>" + (f" ({unit})" if unit else "")))
        self.op = QComboBox()
        if self.kind == "status":
            for o in ("is", "not"):
                self.op.addItem(tr("filter.op_" + o), o)
        elif self.kind == "num":
            for o in NUM_OPS:
                self.op.addItem(_SYMBOL.get(o) or tr("filter.op_" + o), o)
        elif self.kind == "text":
            for o in TEXT_OPS:
                self.op.addItem(tr("filter.op_" + o), o)
        if self.kind != "tag":
            lay.addWidget(self.op)
        self.name = None
        if self.kind == "tag":
            self.name = QComboBox()
            self.name.setEditable(True)
            self.name.lineEdit().setPlaceholderText(tr("filter.tag_name"))
            self.name.setMinimumWidth(110)
            lay.addWidget(self.name)
            lay.addWidget(QLabel("="))
        self.value = QComboBox()
        self.value.setEditable(self.kind != "status")
        self.value.setMinimumWidth(120)
        self.value.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        if self.kind == "status":
            for s in STATUSES:
                self.value.addItem(tr("status_f." + s), s)
        else:
            self.value.addItem("")
            self.value.addItems(values)
            self.value.setCurrentIndex(0)
            if self.kind == "tag":
                self.value.lineEdit().setPlaceholderText(tr("filter.tag_value"))
        lay.addWidget(self.value)
        close = QToolButton()
        close.setText("×")
        close.setAutoRaise(True)
        close.setToolTip(tr("filter.remove"))
        close.clicked.connect(lambda: self.removed.emit(self))
        lay.addWidget(close)
        self._timer = QTimer(self, singleShot=True, interval=300)
        self._timer.timeout.connect(self._settled)
        self.op.currentIndexChanged.connect(lambda *_: self._sync())
        if self.kind == "status":
            self.value.currentIndexChanged.connect(lambda *_: self.changed.emit())
        else:
            self.value.currentTextChanged.connect(lambda *_: self._timer.start())
        if self.name is not None:
            self.name.currentTextChanged.connect(lambda *_: self._timer.start())
        self._sync(emit=False)

    def _sync(self, emit: bool = True):
        op = self.op.currentData()
        self.value.setVisible(op not in ("empty", "filled"))
        if emit:
            self.changed.emit()

    def _settled(self):
        if self.kind == "tag":
            self._query_tags()
        else:
            self.changed.emit()

    def _query_tags(self):
        """Custom tags are not kept in memory: ask the catalogue."""
        name = (self.name.currentText() if self.name else "").strip().lower()
        val = self.value.currentText().strip().lower()
        if not name or self.db is None:
            self.tag_ids = None
            self.changed.emit()
            return
        from curator.ui.common import Task
        db = self.db

        def work():
            try:
                out = set()
                like = f"%{name}%"
                for row in db.query("SELECT id, tags FROM tracks WHERE lower(tags) LIKE ?", (like,)):
                    try:
                        tags = json.loads(row["tags"] or "{}")
                    except ValueError:
                        continue
                    for k, v in tags.items():
                        if k.lower() == name and (not val or val in str(v).lower()):
                            out.add(row["id"])
                            break
                return out
            finally:
                db.release_thread()

        def done(ids):
            self.tag_ids = ids
            self.changed.emit()

        Task(work, done, lambda e: None)

    def predicate(self):
        if self.kind == "status":
            return make_predicate(self.key, self.op.currentData(), self.value.currentData())
        if self.kind == "tag":
            return make_predicate("tag", "", "", self.tag_ids)
        return make_predicate(self.key, self.op.currentData(), self.value.currentText())


class FilterBar(QWidget):
    """'+ Filter' button followed by the active chips."""

    changed = Signal()

    def __init__(self, values_for: Callable[[str], list[str]], db=None, tag_names=None, parent=None):
        super().__init__(parent)
        self.values_for = values_for
        self.tag_names = tag_names
        self.db = db
        self.chips: list[FilterChip] = []
        self.lay = QHBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(6)
        from curator.ui.common import menu_button
        self.add_btn = menu_button("+ " + tr("filter.add"), tr("filter.add_tip"))
        menu = QMenu(self)
        for key in FIELDS:
            menu.addAction(field_label(key), lambda k=key: self.add(k))
        self.add_btn.setMenu(menu)
        self.lay.addWidget(self.add_btn)
        self.clear_btn = QToolButton()
        self.clear_btn.setText(tr("filter.clear"))
        self.clear_btn.setAutoRaise(True)
        self.clear_btn.clicked.connect(self.clear)
        self.clear_btn.setVisible(False)
        self.lay.addWidget(self.clear_btn)
        self.lay.addStretch(1)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)

    def add(self, key: str) -> FilterChip:
        values = [] if FIELDS[key][0] in ("status",) else self.values_for(key)
        chip = FilterChip(key, values, self.db, self)
        if key == "tag" and self.tag_names:
            chip.name.addItem("")
            chip.name.addItems(self.tag_names())
        chip.changed.connect(self.changed)
        chip.removed.connect(self._remove)
        self.chips.append(chip)
        self.lay.insertWidget(self.lay.count() - 2, chip)
        self.clear_btn.setVisible(True)
        if chip.kind == "status":
            self.changed.emit()
        chip.value.setFocus()
        return chip

    def _remove(self, chip):
        self.chips.remove(chip)
        chip.setParent(None)
        chip.deleteLater()
        self.clear_btn.setVisible(bool(self.chips))
        self.changed.emit()

    def clear(self):
        for c in list(self.chips):
            self.chips.remove(c)
            c.setParent(None)
            c.deleteLater()
        self.clear_btn.setVisible(False)
        self.changed.emit()

    def predicates(self) -> list[Callable[[dict], bool]]:
        return [p for p in (c.predicate() for c in self.chips) if p]
