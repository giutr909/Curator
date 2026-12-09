"""Table model for tracks."""

from __future__ import annotations

import unicodedata
from functools import lru_cache

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QSortFilterProxyModel, Qt
from PySide6.QtGui import QColor

from curator.i18n import tr
from curator.ui.common import fmt_dur, fmt_size

COLUMNS = ["artist", "title", "album", "albumartist", "year", "track_no", "genre", "duration",
           "codec", "bitrate", "sample_rate", "bit_depth", "size", "quality_score", "path"]


def _runs(sorted_ints: list[int]) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for i in sorted_ints:
        if out and i == out[-1][1] + 1:
            out[-1] = (out[-1][0], i)
        else:
            out.append((i, i))
    return out


def _red() -> QColor:
    """Red that reads well on the current (light or dark) background."""
    from PySide6.QtWidgets import QApplication
    base = QApplication.palette().base().color()
    return QColor(192, 40, 30) if base.lightness() > 128 else QColor(255, 105, 97)


class TrackModel(QAbstractTableModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows: list[dict] = []
        self.red = _red()

    def refresh_colors(self) -> None:
        """After a theme change."""
        self.red = _red()
        if self.rows:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.rows) - 1, len(COLUMNS) - 1))

    def set_rows(self, rows: list[dict]) -> None:
        self.beginResetModel()
        self.rows = rows
        self._index = {r["path"]: i for i, r in enumerate(rows)}
        self.endResetModel()

    def apply_rows(self, rows: list[dict]) -> None:
        """Insert new tracks, refresh changed ones and drop removed ones,
        without resetting the view (selection and scroll are kept)."""
        index = getattr(self, "_index", None)
        if index is None:
            index = self._index = {r["path"]: i for i, r in enumerate(self.rows)}
        new, gone = [], set()
        for r in rows:
            i = index.get(r["path"])
            if r.get("removed"):
                if i is not None:
                    gone.add(i)
            elif i is not None:
                self.rows[i] = r
                self.dataChanged.emit(self.index(i, 0), self.index(i, len(COLUMNS) - 1))
            else:
                new.append(r)
        if gone:
            # remove contiguous runs from the end, then rebuild the index once
            for start, end in reversed(_runs(sorted(gone))):
                self.beginRemoveRows(QModelIndex(), start, end)
                del self.rows[start:end + 1]
                self.endRemoveRows()
            index = self._index = {x["path"]: j for j, x in enumerate(self.rows)}
        if new:
            start = len(self.rows)
            self.beginInsertRows(QModelIndex(), start, start + len(new) - 1)
            for k, r in enumerate(new):
                self.rows.append(r)
                index[r["path"]] = start + k
            self.endInsertRows()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return len(COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return tr("field." + COLUMNS[section])
        return None

    def data(self, index, role=Qt.DisplayRole):
        t = self.rows[index.row()]
        col = COLUMNS[index.column()]
        v = t.get(col)
        if role == Qt.DisplayRole:
            if col == "duration":
                return fmt_dur(v)
            if col == "size":
                return fmt_size(v or 0)
            if col == "bitrate":
                return f"{(v or 0) // 1000} kbps" if v else ""
            if col == "sample_rate":
                return f"{v / 1000:g} kHz" if v else ""
            if col == "codec" and t.get("suspect_lossy"):
                return f"{v} ⚠"
            return "" if v is None else str(v)
        if role == Qt.UserRole:  # sort key
            return v
        if role == Qt.ForegroundRole and (t.get("error") or t.get("corrupt")):
            return self.red                       # damaged or unreadable: red
        if role == Qt.ToolTipRole:
            if t.get("error"):
                return t["error"]
            if t.get("corrupt"):
                return tr("detail.corrupt") + " " + (t.get("decode_warnings") or "")
            if t.get("suspect_lossy"):
                return tr("detail.suspect_lossy", hz=int(t.get("spectral_cutoff_hz") or 0))
        return None

    def track(self, row: int) -> dict:
        return self.rows[row]


_HAY = ("artist", "title", "album", "albumartist", "genre", "subgenre", "path")


class TrackFilter(QSortFilterProxyModel):
    """Free words (all must appear), ``field:value`` terms and filter chips."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.text = ""
        self.words: list[str] = []
        self.preds: list = []           # from the search box
        self.extra: list = []           # from the filter chips
        self.setSortRole(Qt.UserRole)

    def _changed(self, fn) -> None:
        if hasattr(self, "beginFilterChange"):  # Qt >= 6.9
            self.beginFilterChange()
            fn()
            self.endFilterChange()
        else:
            fn()
            self.invalidateFilter()

    def set_text(self, text: str) -> None:
        from curator.ui.filters import parse_search

        def f():
            self.text = text.lower().strip()
            self.words, self.preds = parse_search(self.text)
        self._changed(f)

    def set_filters(self, preds: list) -> None:
        self._changed(lambda: setattr(self, "extra", list(preds)))

    def active(self) -> bool:
        return bool(self.words or self.preds or self.extra)

    def filterAcceptsRow(self, row, parent):
        if not (self.words or self.preds or self.extra):
            return True
        t = self.sourceModel().rows[row]
        if self.words:
            hay = " ".join(str(t.get(k) or "") for k in _HAY).lower()
            if not all(w in hay for w in self.words):
                return False
        return all(p(t) for p in self.preds) and all(p(t) for p in self.extra)

    def lessThan(self, a, b):
        """Numbers as numbers, text alphabetically ignoring case and accents;
        empty values always go to the end."""
        va, vb = self.sourceModel().data(a, Qt.UserRole), self.sourceModel().data(b, Qt.UserRole)
        ea, eb = va in (None, ""), vb in (None, "")
        if ea or eb:
            if ea and eb:
                return False
            # the proxy reverses lessThan for descending order: keep blanks last both ways
            return (not ea) if self.sortOrder() == Qt.AscendingOrder else ea
        if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
            return va < vb
        return _key(va) < _key(vb)


@lru_cache(maxsize=300_000)        # sorting compares the same values many times
def _key(v) -> str:
    s = unicodedata.normalize("NFKD", str(v).casefold())
    return "".join(c for c in s if not unicodedata.combining(c))
