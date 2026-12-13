"""Organise page: automatic, misplaced tracks, diagnosis and manual moves.
Every mode produces a plan that is shown, edited (tick boxes) and only then
applied after the confirmation dialog."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QMenu, QPushButton, QRadioButton, QSplitter, QTableWidget, QTableWidgetItem, QTabWidget, QToolButton,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from curator.core import exchange, organizer
from curator.core.organizer import Plan, Scope
from curator.i18n import tr
from curator.ui.common import FitTabs, GripSplitter, Task, error, info, open_in_explorer, polish_view
from curator.ui.dialogs import ScopeWidget
from curator.ui.pages import Context, _btn, run_plan

PRESET_KEYS = ["artist", "artist_year", "albumartist", "genre", "genre_subgenre", "initial", "album", "year",
               "pattern"]


def _folder_row(edit: QLineEdit, parent: QWidget, title: str) -> QHBoxLayout:
    row = QHBoxLayout()
    row.addWidget(edit, 1)

    def pick():
        d = QFileDialog.getExistingDirectory(parent, title, edit.text())
        if d:
            edit.setText(os.path.normpath(d))

    b = QPushButton("…")
    b.setFixedWidth(32)
    b.clicked.connect(pick)
    row.addWidget(b)
    return row


class StandardBox(QGroupBox):
    """The cataloguing standard: a preset or the user's own pattern, with a
    live example. Shared by the automatic mode and the diagnosis."""

    def __init__(self, ctx: Context, parent=None):
        super().__init__(tr("organize.standard"), parent)
        self.ctx = ctx
        s = ctx.settings.section("organize")
        form = QFormLayout(self)
        self.preset = QComboBox()
        for k in PRESET_KEYS:
            self.preset.addItem(tr("organize.by_" + k), k)
        self.preset.setCurrentIndex(max(0, self.preset.findData(s.get("group_by", "artist"))))
        form.addRow(tr("organize.group_by"), self.preset)
        self.pattern = QLineEdit(s.get("pattern", ""))
        self.pattern.setToolTip(tr("organize.pattern_help"))
        form.addRow(tr("organize.pattern"), self.pattern)
        self.comp = QLineEdit(s.get("compilation_pattern", ""))
        self.comp.setToolTip(tr("organize.compilation_help"))
        form.addRow(tr("organize.compilation_pattern"), self.comp)
        self.example = QLabel()
        self.example.setTextFormat(Qt.PlainText)
        self.example.setWordWrap(True)
        self.example.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.example.setStyleSheet("color:gray")
        form.addRow(tr("organize.example"), self.example)
        help_lbl = QLabel(tr("organize.pattern_help"))
        help_lbl.setWordWrap(True)
        help_lbl.setStyleSheet("color:gray")
        form.addRow("", help_lbl)
        self.preset.currentIndexChanged.connect(self._changed)
        self.pattern.textChanged.connect(self._example)
        self.comp.textChanged.connect(self._example)
        ctx.selection_listeners.append(self._example)
        self._changed()

    def _changed(self, *_):
        custom = self.preset.currentData() == "pattern"
        self.pattern.setReadOnly(not custom)
        if not custom:
            self.pattern.setText(organizer.PRESETS[self.preset.currentData()])
        self._example()

    def sync(self) -> None:
        s = self.ctx.settings
        s.set("organize.group_by", self.preset.currentData())
        if self.preset.currentData() == "pattern":
            s.set("organize.pattern", self.pattern.text().strip())
        s.set("organize.compilation_pattern", self.comp.text().strip())

    def _example(self, *_):
        ids = self.ctx.selected_ids
        if not ids:
            first = self.ctx.db.query("SELECT id FROM tracks ORDER BY path LIMIT 1")
            ids = [first[0]["id"]] if first else []
        t = self.ctx.db.track(ids[0]) if ids else None
        if not t:
            self.example.setText(tr("organize.example_none"))
            return
        cfg = dict(self.ctx.settings.section("organize"))
        cfg["group_by"] = self.preset.currentData()
        cfg["pattern"] = self.pattern.text().strip()
        cfg["compilation_pattern"] = self.comp.text().strip()
        try:
            rel = organizer.render_path(t, organizer.pattern_for(t, cfg), "", cfg).lstrip("\\/")
        except (KeyError, ValueError, IndexError) as exc:
            rel = f"⚠ {exc}"
        self.example.setText(f"{t.get('filename')}  →  {rel}")


class OrganizePage(QWidget):
    def __init__(self, ctx: Context):
        super().__init__()
        self.ctx = ctx
        self.plan: Plan | None = None
        self.reasons: dict[str, str] = {}
        self.diagnosis: organizer.Diagnosis | None = None
        lay = QVBoxLayout(self)
        split = GripSplitter(Qt.Vertical)
        # each mode scrolls when squeezed and takes no more height than it uses,
        # so the splitter and a growing window give the room to the plan table
        self.modes = FitTabs()
        self.modes.add_page(self._auto_tab(), tr("organize.mode_auto"))
        self.modes.add_page(self._misplaced_tab(), tr("organize.mode_misplaced"))
        self.modes.add_page(self._diagnosis_tab(), tr("organize.mode_diagnosis"), fit=False)   # its tree uses any room
        self.modes.add_page(self._manual_tab(), tr("organize.mode_manual"))
        split.addWidget(self.modes)

        planw = QWidget()
        pl = QVBoxLayout(planw)
        pl.setContentsMargins(0, 0, 0, 0)
        head = QHBoxLayout()
        self.plan_title = QLabel(tr("organize.plan_empty"))
        f = QFont(self.font())
        f.setBold(True)
        self.plan_title.setFont(f)
        head.addWidget(self.plan_title, 1)
        head.addWidget(_btn(tr("online.check_all"), lambda: self._check_all(True)))
        head.addWidget(_btn(tr("online.uncheck_all"), lambda: self._check_all(False)))
        self.expand_btn = QToolButton()
        self.expand_btn.setCheckable(True)
        self.expand_btn.setText(tr("library.expand"))
        self.expand_btn.setToolTip(tr("organize.expand_tip"))
        self.expand_btn.toggled.connect(self.set_expanded)
        head.addWidget(self.expand_btn)
        pl.addLayout(head)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([tr("col.action"), tr("col.source"), tr("col.destination"),
                                              tr("col.reason")])
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setTextElideMode(Qt.ElideMiddle)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._menu)
        self.table.itemDoubleClicked.connect(lambda it: self.ctx.play(self.table.item(it.row(), 1).text()))
        polish_view(self.table)
        pl.addWidget(self.table, 1)
        act = QHBoxLayout()
        self.summary = QLabel()
        act.addWidget(self.summary, 1)
        act.addWidget(_btn(tr("organize.save_plan"), self.save_plan))
        act.addWidget(_btn(tr("organize.load_plan"), self.load_plan))
        self.apply_btn = _btn(tr("organize.apply"), self.apply)
        act.addWidget(self.apply_btn)
        pl.addLayout(act)
        split.addWidget(planw)
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        split.setSizes([400, 360])
        lay.addWidget(split, 1)
        if ctx.settings.get("ui.organize_expanded"):
            self.expand_btn.setChecked(True)

    def set_expanded(self, on: bool):
        """Only the plan table: the mode tabs above it are hidden."""
        self.modes.setVisible(not on)
        self.expand_btn.setText(tr("organize.collapse") if on else tr("library.expand"))
        if self.expand_btn.isChecked() != on:
            self.expand_btn.setChecked(on)
        self.ctx.settings.set("ui.organize_expanded", bool(on))

    # -- tabs ----------------------------------------------------------------
    def _auto_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        intro = QLabel(tr("organize.auto_intro"))
        intro.setWordWrap(True)
        lay.addWidget(intro)
        row = QHBoxLayout()
        self.auto_scope = ScopeWidget(self.ctx)
        row.addWidget(self.auto_scope, 1)
        dest = QGroupBox(tr("organize.where"))
        dl = QVBoxLayout(dest)
        self.in_place = QRadioButton(tr("organize.in_place"))
        self.in_place.setToolTip(tr("organize.in_place_tip"))
        self.to_dest = QRadioButton(tr("organize.to_folder"))
        grp = QButtonGroup(dest)
        grp.addButton(self.in_place)
        grp.addButton(self.to_dest)
        s = self.ctx.settings.section("organize")
        self.dest = QLineEdit(s.get("destination", ""))
        (self.to_dest if s.get("destination") else self.in_place).setChecked(True)
        dl.addWidget(self.in_place)
        dl.addWidget(self.to_dest)
        dl.addLayout(_folder_row(self.dest, self, tr("organize.destination")))
        mrow = QHBoxLayout()
        mrow.addWidget(QLabel(tr("organize.mode")))
        self.mode = QComboBox()
        self.mode.addItem(tr("op.move"), "move")
        self.mode.addItem(tr("op.copy"), "copy")
        self.mode.setCurrentIndex(max(0, self.mode.findData(s.get("mode", "move"))))
        mrow.addWidget(self.mode, 1)
        dl.addLayout(mrow)
        self.rescan = QCheckBox(tr("organize.rescan_first"))
        self.rescan.setToolTip(tr("organize.rescan_first_tip"))
        dl.addWidget(self.rescan)
        dl.addStretch(1)
        row.addWidget(dest, 1)
        lay.addLayout(row)
        self.standard = StandardBox(self.ctx)
        lay.addWidget(self.standard)
        b = QHBoxLayout()
        b.addStretch(1)
        go = _btn(tr("organize.preview"), self.run_auto)
        go.setDefault(True)
        b.addWidget(go)
        lay.addLayout(b)
        lay.addStretch(1)
        return w

    def _misplaced_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        intro = QLabel(tr("organize.misplaced_intro"))
        intro.setWordWrap(True)
        lay.addWidget(intro)
        self.mis_scope = ScopeWidget(self.ctx)
        lay.addWidget(self.mis_scope)
        box = QGroupBox(tr("organize.misplaced_by"))
        bl = QHBoxLayout(box)
        self.mis_fields: dict[str, QCheckBox] = {}
        for f in organizer.MISPLACED_FIELDS:
            c = QCheckBox(tr("field." + f))
            c.setChecked(f in ("artist", "album"))
            self.mis_fields[f] = c
            bl.addWidget(c)
        bl.addStretch(1)
        lay.addWidget(box)
        opts = QHBoxLayout()
        opts.addWidget(QLabel(tr("organize.dominance")))
        self.dominance = QComboBox()
        for v in (0.5, 0.6, 0.7, 0.8, 0.9):
            self.dominance.addItem(f"{int(v * 100)} %", v)
        self.dominance.setCurrentIndex(1)
        self.dominance.setToolTip(tr("organize.dominance_tip"))
        opts.addWidget(self.dominance)
        self.mis_dest = QLineEdit()
        self.mis_dest.setPlaceholderText(tr("organize.misplaced_dest_hint"))
        opts.addWidget(QLabel(tr("organize.destination")))
        opts.addLayout(_folder_row(self.mis_dest, self, tr("organize.destination")), 1)
        self.mis_retag = QCheckBox(tr("organize.misplaced_retag"))
        opts.addWidget(self.mis_retag)
        lay.addLayout(opts)
        b = QHBoxLayout()
        b.addStretch(1)
        b.addWidget(_btn(tr("organize.find_misplaced"), self.run_misplaced))
        lay.addLayout(b)
        lay.addStretch(1)
        return w

    def _diagnosis_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        intro = QLabel(tr("organize.diag_intro"))
        intro.setWordWrap(True)
        lay.addWidget(intro)
        top = QHBoxLayout()
        self.diag_scope = ScopeWidget(self.ctx, allow_tracks=False)
        top.addWidget(self.diag_scope, 1)
        side = QVBoxLayout()
        side.addWidget(_btn(tr("organize.diagnose"), self.run_diagnosis))
        self.score = QLabel()
        f = QFont(self.font())
        f.setPointSize(f.pointSize() + 4)
        f.setBold(True)
        self.score.setFont(f)
        self.score.setAlignment(Qt.AlignCenter)
        side.addWidget(self.score)
        self.score_detail = QLabel()
        self.score_detail.setWordWrap(True)
        self.score_detail.setAlignment(Qt.AlignCenter)
        side.addWidget(self.score_detail)
        side.addStretch(1)
        top.addLayout(side)
        lay.addLayout(top)
        std = QLabel(tr("organize.diag_standard"))
        std.setWordWrap(True)
        std.setStyleSheet("color:gray")
        lay.addWidget(std)
        self.diag_tree = QTreeWidget()
        self.diag_tree.setHeaderLabels([tr("organize.finding"), tr("col.detail")])
        self.diag_tree.header().setSectionResizeMode(0, QHeaderView.Interactive)
        self.diag_tree.header().resizeSection(0, 420)
        self.diag_tree.setAlternatingRowColors(True)
        self.diag_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.diag_tree.customContextMenuRequested.connect(self._diag_menu)
        lay.addWidget(self.diag_tree, 1)
        b = QHBoxLayout()
        b.addWidget(QLabel(tr("organize.diag_hint")))
        b.addStretch(1)
        b.addWidget(_btn(tr("organize.fix_plan"), self.run_fix))
        lay.addLayout(b)
        return w

    def _manual_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        intro = QLabel(tr("organize.manual_intro"))
        intro.setWordWrap(True)
        lay.addWidget(intro)
        form = QFormLayout()
        self.man_src = QLineEdit()
        form.addRow(tr("organize.from"), _folder_row(self.man_src, self, tr("organize.from")))
        self.man_dst = QLineEdit()
        form.addRow(tr("organize.to"), _folder_row(self.man_dst, self, tr("organize.to")))
        self.man_keep = QCheckBox(tr("organize.keep_structure"))
        self.man_keep.setChecked(True)
        self.man_keep.setToolTip(tr("organize.keep_structure_tip"))
        form.addRow("", self.man_keep)
        self.man_rec = QCheckBox(tr("scope.recursive"))
        self.man_rec.setChecked(True)
        form.addRow("", self.man_rec)
        self.man_audio = QCheckBox(tr("organize.only_audio"))
        form.addRow("", self.man_audio)
        self.man_mode = QComboBox()
        self.man_mode.addItem(tr("op.move"), "move")
        self.man_mode.addItem(tr("op.copy"), "copy")
        form.addRow(tr("organize.mode"), self.man_mode)
        lay.addLayout(form)
        b = QHBoxLayout()
        b.addStretch(1)
        b.addWidget(_btn(tr("organize.preview"), self.run_manual))
        lay.addLayout(b)
        lay.addStretch(1)
        return w

    # -- runs ----------------------------------------------------------------
    def _save_settings(self):
        s = self.ctx.settings
        self.standard.sync()
        s.set("organize.mode", self.mode.currentData())
        if self.to_dest.isChecked():
            s.set("organize.destination", self.dest.text().strip())
        s.save()

    def run_auto(self):
        scope = self.auto_scope.scope()
        if scope is None:
            return
        if self.to_dest.isChecked() and not self.dest.text().strip():
            info(self, tr("organize.need_destination"))
            return
        self._save_settings()
        if self.rescan.isChecked():
            targets = self._scope_targets(scope)
            if targets:
                win = self.window()
                win.library.start_scan(False, targets, then=lambda: (win.tabs.setCurrentWidget(self),
                                                                     self._auto_plan(scope)))
                win.tabs.setCurrentWidget(win.library)
                return
        self._auto_plan(scope)

    def _scope_targets(self, scope: Scope) -> list[str]:
        if scope.kind == "folder":
            return [scope.folder]
        if scope.kind == "tracks":
            return [t["path"] for t in scope.tracks(self.ctx.db)]
        return list(self.ctx.settings.get("library.folders", []))

    def _background(self, work, done, busy: str):
        """Plans for large libraries are built on a worker thread."""
        win = self.window()
        win.show_progress(0, -1, busy)
        self.setEnabled(False)

        def finish():
            self.setEnabled(True)
            win.show_progress(0, 0, "")

        def ok(res):
            finish()
            done(res)

        def failed(e):
            finish()
            error(self, e.split("\n\n")[0])      # the message, without the traceback

        def run():
            try:
                return work()
            finally:
                self.ctx.db.release_thread()

        Task(run, ok, failed)

    def _auto_plan(self, scope: Scope):
        dest = self.dest.text().strip() if self.to_dest.isChecked() else None
        in_place = self.in_place.isChecked()
        desc = self.auto_scope.describe()
        self._background(
            lambda: organizer.organize_plan(self.ctx.db, self.ctx.settings, scope=scope, destination=dest,
                                            in_place=in_place),
            lambda plan: self.show_plan(plan, tr("organize.plan_auto", scope=desc),
                                        {op.src: tr("reason.organize") for op in plan.operations}),
            tr("organize.building"))

    def run_misplaced(self):
        scope = self.mis_scope.scope()
        if scope is None:
            return
        fields = [f for f, c in self.mis_fields.items() if c.isChecked()]
        if not fields:
            info(self, tr("organize.pick_field"))
            return
        self.standard.sync()
        dom = self.dominance.currentData()
        dest = self.mis_dest.text().strip() or None
        retag = self.mis_retag.isChecked()

        def work():
            found = organizer.misplaced(self.ctx.db, self.ctx.settings, dominance=dom, fields=fields, scope=scope)
            plan = organizer.misplaced_plan(self.ctx.db, self.ctx.settings, dest, retag=retag, fields=fields,
                                            scope=scope)
            return found, plan

        def done(res):
            found, plan = res
            reasons = {}
            for t in found:
                reasons[t["path"]] = "; ".join(
                    tr("organize.reason_line", field=tr("field." + r["field"]), track=r["track_value"],
                       folder=r["folder_value"]) for r in t["reasons"])
            # with a different pattern some tracks are already at their right place
            self.show_plan(plan, tr("organize.plan_misplaced", n=len(found)), reasons)
            if found and not plan.operations:
                info(self, tr("organize.misplaced_no_moves", n=len(found)))

        Task(work, done, lambda e: error(self, e))

    def run_diagnosis(self):
        scope = self.diag_scope.scope()
        if scope is None:
            return
        self.standard.sync()
        self.score.setText("…")
        win = self.window()
        win.show_progress(0, -1, tr("organize.diagnosing"))

        def done(d):
            win.show_progress(0, 0, "")
            self.diagnosis = d
            self._show_diagnosis(d)

        def failed(e):
            win.show_progress(0, 0, "")
            error(self, e)

        Task(lambda: organizer.diagnose(self.ctx.db, self.ctx.settings, scope), done, failed)

    def _show_diagnosis(self, d: organizer.Diagnosis):
        color = "#27ae60" if d.score >= 90 else "#e67e22" if d.score >= 60 else "#c0392b"
        self.score.setText(f"<span style='color:{color}'>{d.score:.0f} / 100</span>")
        self.score_detail.setText(tr("organize.score_detail", clean=d.clean, total=d.total,
                                     bad=len(d.tracks_with_issues)))
        self.diag_tree.clear()
        bold = QFont(self.font())
        bold.setBold(True)
        for kind in organizer.DIAGNOSIS_KINDS:
            items = d.issues.get(kind) or []
            top = QTreeWidgetItem([f"{tr('diag.' + kind)}  ({len(items)})", tr("diag." + kind + "_help")])
            top.setData(0, Qt.UserRole, kind)
            top.setFont(0, bold)
            top.setToolTip(1, tr("diag." + kind + "_help"))
            if kind in organizer.FIXABLE and items:
                top.setFlags(top.flags() | Qt.ItemIsUserCheckable)
                top.setCheckState(0, Qt.Checked if kind not in ("mixed_albums_folder", "mixed_artists_folder")
                                  else Qt.Unchecked)
            elif not items:
                top.setForeground(0, QBrush(QColor(120, 160, 120)))
            for item in items[:500]:
                label, detail, path = self._describe(kind, item)
                c = QTreeWidgetItem([label, detail])
                c.setToolTip(0, label)
                c.setToolTip(1, detail)
                c.setData(0, Qt.UserRole + 1, path)
                top.addChild(c)
            if len(items) > 500:
                top.addChild(QTreeWidgetItem([tr("organize.more", n=len(items) - 500), ""]))
            self.diag_tree.addTopLevelItem(top)

    def _describe(self, kind: str, item: dict) -> tuple[str, str, str | None]:
        t = item.get("track")
        if kind in ("path_mismatch", "loose_files"):
            fields = ", ".join(tr("field." + f) if f not in ("structure", "filename", "disc")
                               else tr("diag.part_" + f) for f in item.get("fields", []))
            return t["path"], tr("diag.expected", path=item["expected"]) + (f"  [{fields}]" if fields else ""), t["path"]
        if kind == "missing_tags":
            miss = [tr("field." + f) for f in ("title", "artist", "album") if not t.get(f)]
            return t["path"], ", ".join(miss), t["path"]
        if kind == "album_split":
            return item["album"], tr("diag.split_detail", n=len(item["folders"]), target=item["target"]), item["target"]
        if kind in ("inconsistent_year", "inconsistent_genre"):
            vals = ", ".join(f"{k} ×{v}" for k, v in item["values"].items())
            return item["album"], tr("diag.values_detail", values=vals, majority=item["majority"]), None
        if kind == "compilation_unmarked":
            return item["album"], tr("diag.artists_detail", n=item["artists"]), None
        if kind == "missing_track_numbers":
            return item["album"], tr("diag.tracks_detail", n=len(item["tracks"])), None
        if kind == "mixed_albums_folder":
            return item["folder"], tr("diag.albums_detail", n=item["albums"]), item["folder"]
        if kind == "mixed_artists_folder":
            return item["folder"], tr("diag.artists_detail", n=item["artists"]), item["folder"]
        if kind == "artist_spelling":
            vals = ", ".join(f"“{k}” ×{v}" for k, v in item["variants"].items())
            return item["canonical"], vals, None
        return kind, str(item)[:200], None

    def run_fix(self):
        if not self.diagnosis:
            info(self, tr("organize.diagnose_first"))
            return
        kinds = []
        for i in range(self.diag_tree.topLevelItemCount()):
            top = self.diag_tree.topLevelItem(i)
            if top.flags() & Qt.ItemIsUserCheckable and top.checkState(0) == Qt.Checked:
                kinds.append(top.data(0, Qt.UserRole))
        if not kinds:
            info(self, tr("organize.pick_kind"))
            return
        d = self.diagnosis
        self._background(
            lambda: organizer.fix_plan(self.ctx.db, self.ctx.settings, d, kinds),
            lambda plan: self.show_plan(plan, tr("organize.plan_fix", kinds=", ".join(tr("diag." + k) for k in kinds)),
                                        {op.src: tr("reason.fix") for op in plan.operations}),
            tr("organize.building"))

    def run_manual(self):
        src, dst = self.man_src.text().strip(), self.man_dst.text().strip()
        if not src or not os.path.isdir(src):
            info(self, tr("organize.need_source"))
            return
        if not dst:
            info(self, tr("organize.need_destination"))
            return
        keep, rec, only = self.man_keep.isChecked(), self.man_rec.isChecked(), self.man_audio.isChecked()
        mode = self.man_mode.currentData()

        def work():
            try:
                return organizer.manual_plan(src, dst, self.ctx.settings, keep_structure=keep, recursive=rec,
                                             only_audio=only, mode=mode, db=self.ctx.db)
            except (ValueError, OSError) as exc:
                raise RuntimeError(tr("organize.manual_error", err=str(exc))) from None

        self._background(work, lambda plan: self.show_plan(plan, tr("organize.plan_manual", src=src, dst=dst),
                                                           {op.src: tr("reason.manual") for op in plan.operations}),
                         tr("organize.building"))

    # -- called from other pages ----------------------------------------------
    def preview(self, ids):
        """Library context menu: organise exactly these tracks."""
        self.modes.setCurrentIndex(0)
        self.auto_scope.select_tracks()
        self.run_auto()

    # -- plan table ------------------------------------------------------------
    def show_plan(self, plan: Plan, title: str = "", reasons: dict[str, str] | None = None):
        self.plan = plan
        self.reasons = reasons or {}
        self.plan_title.setText(title or (tr("organize.plan_loaded") if plan.operations else tr("organize.plan_empty")))
        self.table.setRowCount(len(plan.operations))
        for i, op in enumerate(plan.operations):
            a = QTableWidgetItem(tr("op." + op.kind))
            a.setFlags(a.flags() | Qt.ItemIsUserCheckable)
            a.setCheckState(Qt.Checked if op.selected else Qt.Unchecked)
            self.table.setItem(i, 0, a)
            s = QTableWidgetItem(op.src)
            s.setToolTip(op.src)
            self.table.setItem(i, 1, s)
            dst = op.dst or "; ".join(f"{k} = {v}" for k, v in (op.tags or {}).items())
            d = QTableWidgetItem(dst)
            d.setToolTip(dst)
            self.table.setItem(i, 2, d)
            why = self.reasons.get(op.src) or (tr("reason." + op.reason.split(":")[0]) if op.reason else "")
            r = QTableWidgetItem(why)
            r.setToolTip(why)
            self.table.setItem(i, 3, r)
        self.table.resizeColumnToContents(0)
        self.table.setColumnWidth(3, 340 if self.reasons and any(len(v) > 30 for v in self.reasons.values()) else 160)
        n_move = sum(1 for o in plan.operations if o.kind in ("move", "copy"))
        n_tag = sum(1 for o in plan.operations if o.kind == "retag")
        if plan.operations:
            self.summary.setText(tr("organize.plan_summary", n=len(plan.operations), moves=n_move, tags=n_tag))
        else:
            self.summary.setText(tr("organize.nothing_to_do") if title and title != tr("organize.plan_empty") else "")

    def _check_all(self, on: bool):
        for i in range(self.table.rowCount()):
            self.table.item(i, 0).setCheckState(Qt.Checked if on else Qt.Unchecked)

    def _collect(self) -> Plan | None:
        if not self.plan:
            return None
        for i, op in enumerate(self.plan.operations):
            op.selected = self.table.item(i, 0).checkState() == Qt.Checked
        return self.plan

    def apply(self):
        plan = self._collect()
        if not plan or not plan.selected():
            info(self, tr("plan.empty"))
            return
        lib = self.window().library
        if lib.player.path and any(op.src == lib.player.path for op in plan.selected()):
            lib.player.shutdown()
            lib.player.path = None
        run_plan(self, self.ctx, plan, lambda _r: self.show_plan(Plan(), tr("organize.plan_empty")))

    def save_plan(self):
        plan = self._collect()
        if not plan:
            return
        f, _ = QFileDialog.getSaveFileName(self, tr("organize.save_plan"), "curator-plan.json", "JSON (*.json)")
        if f:
            exchange.export_plan(plan, Path(f))

    def load_plan(self):
        f, _ = QFileDialog.getOpenFileName(self, tr("organize.load_plan"), "", "JSON (*.json)")
        if f:
            try:
                self.show_plan(exchange.import_plan(Path(f)), tr("organize.plan_loaded"))
            except (ValueError, KeyError, OSError) as exc:
                error(self, str(exc))

    def _menu(self, pos):
        it = self.table.itemAt(pos)
        if not it:
            return
        src = self.table.item(it.row(), 1).text()
        m = QMenu(self)
        m.addAction(tr("menu.play"), lambda: self.ctx.play(src))
        m.addAction(tr("menu.show_in_explorer"), lambda: open_in_explorer(src))
        m.exec(self.table.viewport().mapToGlobal(pos))

    def _diag_menu(self, pos):
        it = self.diag_tree.itemAt(pos)
        path = it.data(0, Qt.UserRole + 1) if it else None
        if not path:
            return
        m = QMenu(self)
        if os.path.isdir(path):
            m.addAction(tr("menu.open_folder"), lambda: os.startfile(path))  # type: ignore[attr-defined]
        else:
            m.addAction(tr("menu.play"), lambda: self.ctx.play(path))
            m.addAction(tr("menu.show_in_explorer"), lambda: open_in_explorer(path))
        m.exec(self.diag_tree.viewport().mapToGlobal(pos))
