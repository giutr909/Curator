"""Dialogs: track properties, metadata editor; the scope picker widget."""

from __future__ import annotations

import json
import os
import time

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QGridLayout,
    QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton, QRadioButton, QScrollArea,
    QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from curator.core import quality
from curator.core.organizer import Operation, Plan, Scope
from curator.core.tagger import STANDARD_FIELDS
from curator.i18n import tr
from curator.ui.common import Task, copyable_table, error, fmt_dur, fmt_size, info, polish_view


# -- lossy-source explanation (shared with the detail panel) ----------------
def lossy_explanation(t: dict) -> str:
    """Plain-language explanation of the spectral check for one track (HTML)."""
    cut, steep, sr = t.get("spectral_cutoff_hz"), t.get("spectral_steep_db"), t.get("sample_rate") or 0
    if not cut:
        return f"<p>{tr('metric.not_measured')}</p>"
    limit = min(20500.0, sr / 2 * 0.93) if sr else 20500.0
    parts = [tr("metric.cutoff_line", khz=f"{cut / 1000:.1f}", limit=f"{limit / 1000:.1f}")]
    if steep is not None:
        parts.append(tr("metric.steep_line", db=f"{steep:.0f}", min=f"{quality.STEEP_DB:.0f}"))
    cls = quality.lowpass_class(cut)
    if not t.get("lossless"):
        parts.append(tr("metric.lossy_file"))
    elif t.get("suspect_lossy"):
        parts.append("<b style='color:#c0392b'>" + tr("metric.verdict_suspect") + "</b>")
        if cls:
            parts.append(tr("metric.typical", cls=tr("lowpass." + cls)))
    elif cut < limit:
        parts.append("<b>" + tr("metric.verdict_soft") + "</b>")
    else:
        parts.append("<b style='color:#27ae60'>" + tr("metric.verdict_ok") + "</b>")
    return "<p>" + "<br>".join(parts) + "</p>"


# -- properties ----------------------------------------------------------------
def property_rows(t: dict, online: dict) -> dict[str, list[tuple[str, str]]]:
    def v(x):
        if x is None or x == "":
            return ""
        if isinstance(x, float):
            return f"{x:g}"
        return str(x)

    yes = lambda b: tr("common.yes") if b else tr("common.no")   # noqa: E731
    file_rows = [
        (tr("field.path"), v(t.get("path"))),
        (tr("field.size"), f"{fmt_size(t.get('size') or 0)} ({t.get('size') or 0} B)"),
        (tr("prop.mtime"), time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t["mtime"])) if t.get("mtime") else ""),
        (tr("field.container"), v(t.get("container"))),
        (tr("prop.analysed_at"), time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t["scanned_at"]))
         if t.get("scanned_at") else ""),
    ]
    audio_rows = [
        (tr("field.codec"), v(t.get("codec"))),
        (tr("field.lossless"), yes(t.get("lossless"))),
        (tr("field.duration"), f"{fmt_dur(t.get('duration'))} ({v(t.get('duration'))} s)"),
        (tr("field.bitrate"), f"{(t.get('bitrate') or 0) // 1000} kbps" if t.get("bitrate") else ""),
        (tr("field.sample_rate"), f"{t['sample_rate']} Hz" if t.get("sample_rate") else ""),
        (tr("field.bit_depth"), v(t.get("bit_depth"))),
        (tr("field.channels"), v(t.get("channels"))),
    ]
    analysis_rows = [
        (tr("field.quality_score"), v(t.get("quality_score"))),
        (tr("field.spectral_cutoff_hz"), f"{t['spectral_cutoff_hz']:.0f} Hz" if t.get("spectral_cutoff_hz") else ""),
        (tr("field.spectral_steep_db"), f"{t['spectral_steep_db']:.1f} dB" if t.get("spectral_steep_db") is not None
         else ""),
        (tr("field.suspect_lossy"), yes(t.get("suspect_lossy"))),
        (tr("field.corrupt"), yes(t.get("corrupt"))),
        (tr("field.decode_warnings"), v(t.get("decode_warnings"))),
        (tr("field.has_cover"), yes(t.get("has_cover"))),
        (tr("field.fingerprint_kind"), v(t.get("fingerprint_kind"))),
        (tr("prop.file_hash"), v(t.get("file_hash"))),
        (tr("prop.audio_hash"), v(t.get("audio_hash"))),
        (tr("prop.error"), v(t.get("error"))),
    ]
    tag_rows = [(tr("field." + k), v(t.get(k))) for k in
                ("title", "artist", "albumartist", "album", "year", "track_no", "disc_no", "genre", "subgenre",
                 "isrc", "mb_recording_id")]
    tag_rows += [(k, v(val)) for k, val in sorted((t.get("tags") or {}).items())]
    online_rows = []
    for src, data in sorted((online or {}).items()):
        if isinstance(data, dict):
            for k, val in data.items():
                if val not in (None, "", [], {}):
                    online_rows.append((f"{src}.{k}", val if isinstance(val, str) else json.dumps(val, ensure_ascii=False)))
    return {"prop.file": file_rows, "prop.audio": audio_rows, "prop.analysis": analysis_rows,
            "prop.tags": tag_rows, "prop.online": online_rows}


class PropertiesDialog(QDialog):
    def __init__(self, t: dict, online: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("prop.title", name=t.get("filename") or os.path.basename(t["path"])))
        self.resize(820, 620)
        lay = QVBoxLayout(self)
        tabs = QTabWidget()
        self.sections = property_rows(t, online)
        for key, rows in self.sections.items():
            if rows:
                tabs.addTab(copyable_table(rows), tr(key))
        expl = QLabel(lossy_explanation(t))
        expl.setWordWrap(True)
        expl.setTextFormat(Qt.RichText)
        w = QWidget()
        wl = QVBoxLayout(w)
        wl.addWidget(expl)
        wl.addWidget(QLabel(tr("metric.how")))
        wl.itemAt(1).widget().setWordWrap(True)
        wl.addStretch(1)
        tabs.addTab(w, tr("prop.lossy_tab"))
        lay.addWidget(tabs, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        copy = bb.addButton(tr("prop.copy_all"), QDialogButtonBox.ActionRole)
        copy.clicked.connect(self.copy_all)
        bb.rejected.connect(self.reject)
        bb.button(QDialogButtonBox.Close).setText(tr("common.close"))
        lay.addWidget(bb)

    def text(self) -> str:
        out = []
        for key, rows in self.sections.items():
            if rows:
                out.append(f"[{tr(key)}]")
                out += [f"{k}: {v}" for k, v in rows]
        return "\n".join(out)

    def copy_all(self):
        QGuiApplication.clipboard().setText(self.text())


# -- metadata editor --------------------------------------------------------
EDIT_FIELDS = ["title", "artist", "albumartist", "album", "year", "track_no", "disc_no", "genre", "subgenre",
               "composer", "label", "bpm", "isrc", "compilation", "comment"]
ALBUM_FIELDS = {"albumartist", "album", "year", "genre", "subgenre", "label", "compilation"}
_HIGHLIGHT = "background:#fff3b0;color:#000"


class MetadataDialog(QDialog):
    """Edit tags of one or many tracks. With several tracks a blank field keeps
    each track's own value. ``plan()`` gives the retag operations."""

    def __init__(self, tracks: list[dict], settings, db, parent=None):
        super().__init__(parent)
        self.tracks, self.settings, self.db = tracks, settings, db
        self.multi = len(tracks) > 1
        self.cover_file: str | None = None
        self.setWindowTitle(tr("meta.title_many", n=len(tracks)) if self.multi
                            else tr("meta.title_one", name=tracks[0].get("filename") or ""))
        self.resize(720, 720)
        lay = QVBoxLayout(self)
        if self.multi:
            note = QLabel(tr("meta.multi_note"))
            note.setWordWrap(True)
            lay.addWidget(note)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        form = QFormLayout(body)
        self.edits: dict[str, QLineEdit] = {}
        self.common: dict[str, str] = {}
        for f in EDIT_FIELDS:
            vals = {self._val(t, f) for t in tracks}
            e = QLineEdit()
            if len(vals) == 1:
                self.common[f] = vals.pop()
                e.setText(self.common[f])
            else:
                self.common[f] = ""
                e.setPlaceholderText(tr("meta.various"))
            if f == "compilation":
                e.setToolTip(tr("meta.compilation_help"))
            self.edits[f] = e
            form.addRow(tr("field." + f), e)
        scroll.setWidget(body)
        lay.addWidget(scroll, 1)

        custom = QGroupBox(tr("meta.custom"))
        cl = QVBoxLayout(custom)
        hint = QLabel(tr("meta.custom_help"))
        hint.setWordWrap(True)
        cl.addWidget(hint)
        self.custom = QTableWidget(0, 2)
        self.custom.setHorizontalHeaderLabels([tr("meta.key"), tr("col.value")])
        self.custom.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.custom.verticalHeader().setVisible(False)
        self.custom.setMaximumHeight(110)
        polish_view(self.custom)
        cl.addWidget(self.custom)
        row = QHBoxLayout()
        add = QPushButton(tr("meta.add_field"))
        add.clicked.connect(lambda: self.custom.insertRow(self.custom.rowCount()))
        rem = QPushButton(tr("meta.remove_field"))
        rem.clicked.connect(lambda: [self.custom.removeRow(i.row()) for i in
                                     sorted(self.custom.selectionModel().selectedRows(), key=lambda i: -i.row())])
        row.addWidget(add)
        row.addWidget(rem)
        row.addStretch(1)
        cl.addLayout(row)
        lay.addWidget(custom)

        cover = QHBoxLayout()
        self.cover_lbl = QLabel(tr("meta.cover_has") if all(t.get("has_cover") for t in tracks)
                                else tr("meta.cover_none"))
        self.cover_lbl.setTextFormat(Qt.PlainText)
        cover.addWidget(self.cover_lbl, 1)
        pick = QPushButton(tr("meta.cover_pick"))
        pick.clicked.connect(self.pick_cover)
        cover.addWidget(pick)
        lay.addLayout(cover)

        online = QHBoxLayout()
        self.online_btn = QPushButton(tr("meta.fill_online"))
        self.online_btn.setToolTip(tr("meta.fill_online_multi") if self.multi else tr("meta.fill_online_help"))
        self.online_btn.clicked.connect(self.fill_online)
        online.addWidget(self.online_btn)
        self.online_status = QLabel()
        self.online_status.setWordWrap(True)
        online.addWidget(self.online_status, 1)
        lay.addLayout(online)

        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Save).setText(tr("meta.save"))
        bb.button(QDialogButtonBox.Cancel).setText(tr("common.cancel"))
        bb.accepted.connect(self._accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    @staticmethod
    def _val(t: dict, f: str) -> str:
        v = t.get(f)
        if v is None:
            v = (t.get("tags") or {}).get(f)
        if f == "compilation":
            return "1" if v in (1, True, "1") else ""
        return "" if v is None else str(v)

    def pick_cover(self):
        f, _ = QFileDialog.getOpenFileName(self, tr("meta.cover_pick"), "", "Images (*.jpg *.jpeg *.png)")
        if f:
            self.cover_file = f
            self.cover_lbl.setText(tr("meta.cover_new", name=os.path.basename(f)))

    def fill_online(self):
        if not self.settings.get("online.enabled"):
            info(self, tr("online.disabled_note"))
            return
        from curator.online.lookup import Lookup
        lk = Lookup(self.db, self.settings)
        t = self.db.track(self.tracks[0]["id"]) or self.tracks[0]
        self.online_btn.setEnabled(False)
        self.online_status.setText(tr("meta.searching"))

        def done(rep):
            self.online_btn.setEnabled(True)
            n = 0
            for fr in rep.fields:
                if fr.suggestion in (None, "") or (self.multi and fr.field not in ALBUM_FIELDS):
                    continue
                e = self.edits.get(fr.field)
                if e is None or e.text() == str(fr.suggestion):
                    continue
                e.setText(str(fr.suggestion))
                e.setStyleSheet(_HIGHLIGHT)
                srcs = "; ".join(f"{v}: {', '.join(s)}" for v, s in fr.candidates.items())
                e.setToolTip(tr("meta.from_online", sources=srcs))
                n += 1
            msg = tr("meta.filled", n=n) if n else tr("meta.nothing_found")
            if rep.errors:
                msg += "  " + " | ".join(rep.errors)
            self.online_status.setText(msg)

        def failed(err):
            self.online_btn.setEnabled(True)
            self.online_status.setText(err.splitlines()[0])

        Task(lambda: lk.track(t), done, failed)

    def changes_for(self, t: dict) -> dict:
        ch: dict = {}
        for f, e in self.edits.items():
            text = e.text().strip()
            if self.multi and not text:
                continue                       # keep each track's own value
            if text != self._val(t, f):
                ch[f] = text
        for r in range(self.custom.rowCount()):
            k = self.custom.item(r, 0)
            v = self.custom.item(r, 1)
            key = (k.text().strip() if k else "")
            if key:
                ch[key.lower() if key.lower() in STANDARD_FIELDS else key] = v.text().strip() if v else ""
        if self.cover_file:
            ch["cover_file"] = self.cover_file
        return ch

    def plan(self) -> Plan:
        ops = []
        for t in self.tracks:
            ch = self.changes_for(t)
            if ch:
                ops.append(Operation("retag", t["path"], None, "edit", t["id"], ch))
        return Plan(title="edit", operations=ops)

    def _accept(self):
        if self.multi and self.edits["title"].text().strip():
            from PySide6.QtWidgets import QMessageBox
            if QMessageBox.question(self, "Curator", tr("meta.same_title_warning")) != QMessageBox.Yes:
                return
        if not self.plan().operations:
            info(self, tr("meta.no_changes"))
            return
        self.accept()


# -- scope picker -------------------------------------------------------------
class ScopeWidget(QGroupBox):
    """Whole library / one folder (± sub-folders) / tracks selected in the
    Library tab."""

    changed = Signal()

    def __init__(self, ctx, title: str | None = None, parent=None, allow_tracks: bool = True):
        super().__init__(title or tr("scope.title"), parent)
        self.ctx = ctx
        grid = QGridLayout(self)
        self.group = QButtonGroup(self)
        self.r_lib = QRadioButton(tr("scope.library"))
        self.r_folder = QRadioButton(tr("scope.folder"))
        self.r_tracks = QRadioButton(tr("scope.tracks"))
        for i, r in enumerate((self.r_lib, self.r_folder, self.r_tracks)):
            self.group.addButton(r, i)
        self.r_lib.setChecked(True)
        grid.addWidget(self.r_lib, 0, 0)
        grid.addWidget(self.r_folder, 1, 0)
        self.folder = QComboBox()
        self.folder.setEditable(True)
        self.folder.setInsertPolicy(QComboBox.NoInsert)
        self.folder.setMinimumWidth(320)
        self.folder.lineEdit().setPlaceholderText(tr("scope.folder_hint"))
        grid.addWidget(self.folder, 1, 1)
        browse = QPushButton("…")
        browse.setFixedWidth(32)
        browse.clicked.connect(self.browse)
        grid.addWidget(browse, 1, 2)
        self.recursive = QCheckBox(tr("scope.recursive"))
        self.recursive.setChecked(True)
        grid.addWidget(self.recursive, 1, 3)
        grid.addWidget(self.r_tracks, 2, 0)
        self.tracks_lbl = QLabel()
        self.tracks_lbl.setWordWrap(True)
        grid.addWidget(self.tracks_lbl, 2, 1, 1, 3)
        grid.setColumnStretch(1, 1)
        if not allow_tracks:
            self.r_tracks.setVisible(False)
            self.tracks_lbl.setVisible(False)
        self.group.idToggled.connect(lambda *_: self._sync())
        self.folder.currentTextChanged.connect(lambda *_: (self.r_folder.setChecked(True) if self.folder.hasFocus()
                                                           else None, self.changed.emit()))
        self.recursive.toggled.connect(lambda *_: self.changed.emit())
        ctx.selection_listeners.append(self.refresh)
        ctx.listeners.append(self.refresh_folders)
        self.refresh_folders()
        self.refresh()
        self._sync()

    def refresh_folders(self):
        current = self.folder.currentText()
        self.folder.blockSignals(True)
        self.folder.clear()
        self.folder.addItems(self.ctx.settings.get("library.folders", []))
        self.folder.setEditText(current)
        self.folder.blockSignals(False)

    def refresh(self):
        n = len(self.ctx.selected_ids)
        self.tracks_lbl.setText(tr("scope.tracks_count", n=n) if n else tr("scope.tracks_none"))
        self.r_tracks.setEnabled(bool(n) or self.r_tracks.isChecked())

    def browse(self):
        d = QFileDialog.getExistingDirectory(self, tr("scope.folder"), self.folder.currentText())
        if d:
            self.folder.setEditText(os.path.normpath(d))
            self.r_folder.setChecked(True)

    def _sync(self):
        folder = self.r_folder.isChecked()
        self.folder.setEnabled(folder)
        self.recursive.setEnabled(folder)
        self.changed.emit()

    def select_tracks(self):
        self.refresh()
        self.r_tracks.setEnabled(True)
        self.r_tracks.setChecked(True)

    def scope(self) -> Scope | None:
        """None (after telling the user) when the choice is incomplete."""
        if self.r_folder.isChecked():
            folder = self.folder.currentText().strip()
            if not folder or not os.path.isdir(folder):
                info(self, tr("scope.need_folder"))
                return None
            return Scope("folder", os.path.normpath(folder), self.recursive.isChecked())
        if self.r_tracks.isChecked():
            if not self.ctx.selected_ids:
                info(self, tr("scope.tracks_none"))
                return None
            return Scope("tracks", ids=list(self.ctx.selected_ids))
        return Scope()

    def describe(self) -> str:
        if self.r_folder.isChecked():
            return self.folder.currentText()
        if self.r_tracks.isChecked():
            return tr("scope.tracks_count", n=len(self.ctx.selected_ids))
        return tr("scope.library")
