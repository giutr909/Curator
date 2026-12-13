"""Main window pages: Library, Duplicates, Online, Issues, History.
(The Organise page lives in organize_page.py.)"""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path

from PySide6.QtCore import QObject, QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QFileDialog, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QListWidget, QMenu, QMessageBox, QProgressBar, QPushButton, QSplitter, QTableView, QTableWidget,
    QTableWidgetItem, QTabWidget, QTextBrowser, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from curator.core import actions, duplicates, exchange, organizer
from curator.core.db import Database
from curator.core.organizer import Operation, Plan
from curator.core.scanner import scan
from curator.core.settings import Settings
from curator.i18n import tr
from curator.ui.common import (
    ConfirmDialog, FitScroll, GripSplitter, SafeTextBrowser, Task, WaveformView, copyable_table, error, esc_html,
    fmt_dur, fmt_size, info, menu_button, open_in_explorer, polish_view, safe_href,
)
from curator.ui.dialogs import MetadataDialog, PropertiesDialog, ScopeWidget, lossy_explanation
from curator.ui.filters import FilterBar, display
from curator.ui.models import COLUMNS, TrackFilter, TrackModel
from curator.ui.player import PlayerBar
from curator.ui.spectrogram import SpectrogramView


class Context:
    """Shared state for all pages."""

    def __init__(self, db: Database, settings: Settings):
        self.db = db
        self.settings = settings
        self.listeners: list = []             # library contents changed
        self.selection_listeners: list = []   # selection in the Library tab changed
        self.selected_ids: list[int] = []
        self.player = None                    # PlayerBar shared by every tab (set by the main window)

    def play(self, path: str | None) -> None:
        """Play a file from any tab (compare versions, check a move…)."""
        if self.player and path:
            self.player.load(path, autoplay=True)

    def release(self, paths) -> None:
        """Close the player's file before an operation touches it."""
        if self.player and self.player.path and self.player.path in set(paths):
            self.player.shutdown()
            self.player.path = None

    def library_changed(self) -> None:
        for fn in self.listeners:
            fn()

    def selection_changed(self) -> None:
        for fn in self.selection_listeners:
            fn()


def run_plan(parent: QWidget, ctx: Context, plan: Plan, done=None) -> None:
    """Show the confirmation now, on the GUI thread; run only if accepted."""
    summary = actions.summarize(plan)
    if not summary.operations:
        info(parent, tr("plan.empty"))
        return
    if ConfirmDialog(summary, parent, ctx.settings).exec() != ConfirmDialog.Accepted:
        return
    # a file open in the player cannot be moved, deleted or retagged on Windows
    ctx.release([op.src for op in summary.operations])

    def work(progress):
        # the user has just approved exactly these operations
        return actions.apply_plan(ctx.db, ctx.settings, plan, confirm=lambda s: True, progress=progress)

    def finished(res: actions.ApplyResult):
        win.show_progress(0, 0, "")
        msg = tr("apply.done", done=res.done, failed=len(res.failed), batch=res.batch)
        if res.failed:
            msg += "\n\n" + "\n".join(f"{op.src}: {err}" for op, err in res.failed[:20])
        info(parent, msg)
        ctx.library_changed()
        if done:
            done(res)

    def failed(e):
        win.show_progress(0, 0, "")
        error(parent, e)

    win = parent.window()
    Task(work, finished, failed, getattr(win, "show_progress", None), with_progress=True)


def _btn(text: str, slot, tip: str | None = None) -> QPushButton:
    b = QPushButton(text)
    b.clicked.connect(slot)
    if tip:
        b.setToolTip(tip)
    return b


def quarantine_path(qdir: str, path: str) -> str:
    drive, rest = os.path.splitdrive(path)
    return os.path.join(qdir, drive.rstrip(":\\/"), rest.lstrip("\\/"))


def removal_plan(parent, ctx: Context, items: list[tuple[str, int | None]], kind: str, reason: str = "user"):
    """Plan to send files to the duplicates folder, the recycle bin or delete them."""
    qdir = ctx.settings.get("organize.duplicates_folder")
    if kind == "quarantine" and not qdir:
        info(parent, tr("settings.need_dupes_folder"))
        return None
    ops = [Operation(kind, p, quarantine_path(qdir, p) if kind == "quarantine" else None, reason, tid)
           for p, tid in items]
    return Plan(title=reason, operations=ops)


class _WatchBridge(QObject):
    """Brings the watcher's reports (worker thread) to the GUI thread."""
    found = Signal(list, list)


# ---------------------------------------------------------------------------
class LibraryPage(QWidget):
    def __init__(self, ctx: Context):
        super().__init__()
        self.ctx = ctx
        self.cancel = threading.Event()
        self.pause = threading.Event()
        self._scanning = False
        lay = QVBoxLayout(self)

        src = self.src_box = QGroupBox(tr("library.sources"))
        sl = QHBoxLayout(src)
        self.folders = QListWidget()
        self.folders.setMaximumHeight(90)
        self.folders.addItems(ctx.settings.get("library.folders", []))
        polish_view(self.folders)
        sl.addWidget(self.folders, 1)
        col = QVBoxLayout()
        col.addWidget(_btn(tr("library.add_folder"), self.add_folder))
        col.addWidget(_btn(tr("library.remove_folder"), self.remove_folder))
        col.addWidget(_btn(tr("library.add_files"), self.add_files))
        sl.addLayout(col)
        col2 = QVBoxLayout()
        self.scan_btn = _btn(tr("library.scan"), lambda: self.start_scan(False), tr("library.scan_tip"))
        self.scan_btn.setDefault(True)
        col2.addWidget(self.scan_btn)
        col2.addWidget(_btn(tr("library.rescan"), lambda: self.start_scan(True), tr("library.rescan_tip")))
        row = QHBoxLayout()
        self.pause_btn = _btn(tr("library.pause"), self.toggle_pause)
        self.pause_btn.setEnabled(False)
        row.addWidget(self.pause_btn)
        self.stop_btn = _btn(tr("library.stop"), self.stop_scan)
        self.stop_btn.setEnabled(False)
        row.addWidget(self.stop_btn)
        col2.addLayout(row)
        self.perf = QCheckBox(tr("library.high_performance"))
        self.perf.setToolTip(tr("library.high_performance_tip"))
        self.perf.setChecked(ctx.settings.get("analysis.performance") == "high")
        self.perf.toggled.connect(self._perf_toggled)
        col2.addWidget(self.perf)
        sl.addLayout(col2)
        lay.addWidget(src)

        # progress panel, visible while analysing
        self.panel = QGroupBox(tr("scan.title"))
        pl = QVBoxLayout(self.panel)
        self.pbar = QProgressBar()
        self.pbar.setTextVisible(True)
        pl.addWidget(self.pbar)
        prow = QHBoxLayout()
        self.plabel = QLabel()
        self.plabel.setTextFormat(Qt.PlainText)
        self.plabel.setTextInteractionFlags(Qt.TextSelectableByMouse)
        prow.addWidget(self.plabel, 1)
        self.peta = QLabel()
        prow.addWidget(self.peta)
        pl.addLayout(prow)
        self.panel.setVisible(False)
        lay.addWidget(self.panel)

        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("library.search"))
        self.search.setClearButtonEnabled(True)
        bar.addWidget(self.search, 1)
        bar.addWidget(QLabel(tr("library.sort_by")))
        self.sort_field = QComboBox()
        for c in COLUMNS:
            self.sort_field.addItem(tr("field." + c), c)
        self.sort_field.setToolTip(tr("library.sort_tip"))
        bar.addWidget(self.sort_field)
        self.sort_order = QToolButton()
        self.sort_order.setCheckable(True)
        self.sort_order.setToolTip(tr("library.sort_order_tip"))
        bar.addWidget(self.sort_order)
        bar.addWidget(_btn(tr("menu.edit_tags"), self.edit_tags, tr("library.edit_tip")))
        bar.addWidget(_btn(tr("menu.properties"), self.properties))
        self.expand_btn = QToolButton()
        self.expand_btn.setCheckable(True)
        self.expand_btn.setText(tr("library.expand"))
        self.expand_btn.setToolTip(tr("library.expand_tip"))
        self.expand_btn.toggled.connect(self.set_expanded)
        bar.addWidget(self.expand_btn)
        self.count = QLabel()
        bar.addWidget(self.count)
        lay.addLayout(bar)
        self.filters = FilterBar(self._values_for, ctx.db, self._tag_names)
        self.filters.changed.connect(self._apply_filters)
        lay.addWidget(self.filters)

        split = GripSplitter(Qt.Vertical)
        self.model = TrackModel(self)
        self.proxy = TrackFilter(self)
        self.proxy.setSourceModel(self.model)
        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        polish_view(self.table)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(22)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)   # lets the view stay put
        self.table.horizontalHeader().setSectionsMovable(True)
        self.table.horizontalHeader().sortIndicatorChanged.connect(self._sort_changed)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.menu)
        self.table.selectionModel().selectionChanged.connect(lambda *_: self.show_detail())
        self.table.doubleClicked.connect(lambda *_: self.play_selected())
        split.addWidget(self.table)

        detail = self.detail = QWidget()
        dl = QVBoxLayout(detail)
        dl.setContentsMargins(0, 0, 0, 0)
        self.wave = WaveformView()
        self.wave.setToolTip(tr("player.wave_tip"))
        dl.addWidget(self.wave)
        if ctx.player is None:
            ctx.player = PlayerBar(ctx.settings)
        self.player = ctx.player
        self.player.position_changed.connect(self._playhead)
        self.wave.seek.connect(self._seek)
        self.tabs = QTabWidget()
        self.info = SafeTextBrowser()
        self.info.setOpenExternalLinks(True)
        self.tabs.addTab(self.info, tr("detail.tab_info"))
        self.spectro = SpectrogramView(ctx.settings)
        self.tabs.addTab(self.spectro, tr("detail.tab_spectrogram"))
        self.meta_holder = QWidget()
        QVBoxLayout(self.meta_holder).setContentsMargins(0, 0, 0, 0)
        self.tabs.addTab(self.meta_holder, tr("detail.tab_metadata"))
        self.tabs.currentChanged.connect(lambda *_: self._tab_shown())
        dl.addWidget(self.tabs, 1)
        split.addWidget(detail)
        split.setSizes([460, 340])
        lay.addWidget(split, 1)

        # Space = play/pause anywhere on this page except in text boxes
        sc = QShortcut(QKeySequence(Qt.Key_Space), self, context=Qt.WidgetWithChildrenShortcut)
        sc.activated.connect(self.toggle_play)

        # typing in the search box and moving through the list must never stall
        # the window: filtering and detail loading wait until input settles
        self._search_timer = QTimer(self, singleShot=True, interval=250)
        self._search_timer.timeout.connect(lambda: self._filter(self.search.text()))
        self.search.textChanged.connect(lambda *_: self._search_timer.start())
        self._detail_timer = QTimer(self, singleShot=True, interval=90)
        self._detail_timer.timeout.connect(self._show_detail_now)
        self._reload_gen = 0
        ctx.listeners.append(self.reload)
        self._current: dict | None = None
        col, order = ctx.settings.get("ui.library_sort") or ["artist", "asc"]
        self._set_sort(col if col in COLUMNS else "artist", Qt.DescendingOrder if order == "desc" else Qt.AscendingOrder)
        self.sort_field.currentIndexChanged.connect(lambda *_: self._sort_from_controls())
        self.sort_order.toggled.connect(lambda *_: self._sort_from_controls())
        if ctx.settings.get("ui.library_expanded"):
            self.expand_btn.setChecked(True)
        self.watcher = None
        self._queued: set[str] = set()
        self.reload()

    # -- automatic detection of new files ----------------------------------------
    def start_watcher(self) -> None:
        """Watch the library folders (Settings › Library › detect new files)."""
        from curator.core.watcher import LibraryWatcher
        if self.watcher:
            return
        self._bridge = _WatchBridge()
        self._bridge.found.connect(self._watch_found)

        def known():
            return self.ctx.db.scan_state()
        self.watcher = LibraryWatcher(self.ctx.settings, known, lambda a, r: self._bridge.found.emit(a, r))
        self.watcher.start()

    def stop_watcher(self) -> None:
        if self.watcher:
            self.watcher.stop()

    def _watch_found(self, added: list, removed: list):
        win = self.window()
        if removed:
            self.ctx.db.remove_paths(removed)          # the catalogue only: the files are already gone
            self._keep_view(lambda: self.model.apply_rows([{"path": p, "removed": True} for p in removed]))
            self._update_count()
        if added:
            self._queued.update(added)
            msg = tr("watch.found", n=len(added))
            win.statusBar().showMessage(msg, 8000)
            win.notify(msg)
            self._run_queued()

    def _run_queued(self):
        if self._queued and not self._scanning:
            paths, self._queued = sorted(self._queued), set()
            self.start_scan(False, paths, quiet=True)

    # -- view: sorting, filters, expanded list ------------------------------------
    def _set_sort(self, col: str, order) -> None:
        self.table.sortByColumn(COLUMNS.index(col), order)

    def _sort_from_controls(self):
        order = Qt.DescendingOrder if self.sort_order.isChecked() else Qt.AscendingOrder
        self._set_sort(self.sort_field.currentData(), order)

    def _sort_changed(self, section: int, order):
        """Header click or the controls: keep both in step and remember."""
        col = COLUMNS[section] if 0 <= section < len(COLUMNS) else "artist"
        desc = order == Qt.DescendingOrder
        for w, fn in ((self.sort_field, lambda: self.sort_field.setCurrentIndex(COLUMNS.index(col))),
                      (self.sort_order, lambda: self.sort_order.setChecked(desc))):
            w.blockSignals(True)
            fn()
            w.blockSignals(False)
        self.sort_order.setText("▼ " + tr("library.desc") if desc else "▲ " + tr("library.asc"))
        self.ctx.settings.set("ui.library_sort", [col, "desc" if desc else "asc"])

    def _values_for(self, key: str) -> list[str]:
        """Distinct values present in the catalogue, for the filter value lists."""
        vals = {display(key, t.get(key)) for t in self.model.rows}
        vals.discard("")
        try:
            return sorted(vals, key=lambda v: float(v))
        except ValueError:
            return sorted(vals, key=str.casefold)

    def _tag_names(self) -> list[str]:
        """Custom tag names (read from the catalogue on demand)."""
        import json
        names: set[str] = set()
        for row in self.ctx.db.query("SELECT tags FROM tracks WHERE tags IS NOT NULL LIMIT 20000"):
            try:
                names.update(json.loads(row["tags"] or "{}").keys())
            except ValueError:
                pass
        return sorted(names, key=str.casefold)

    def _apply_filters(self):
        self._keep_view(lambda: self.proxy.set_filters(self.filters.predicates()))
        self._update_count()

    def _update_count(self):
        self.count.setText(tr("library.count", shown=self.proxy.rowCount(), total=self.model.rowCount()))

    def set_expanded(self, on: bool):
        """Only the list (with search and filters) and the player."""
        self.src_box.setVisible(not on)
        self.detail.setVisible(not on)
        self.expand_btn.setText(tr("library.collapse") if on else tr("library.expand"))
        if self.expand_btn.isChecked() != on:
            self.expand_btn.setChecked(on)
        self.ctx.settings.set("ui.library_expanded", bool(on))
        win = self.window()
        if hasattr(win, "expand_action") and win.expand_action.isChecked() != on:
            win.expand_action.setChecked(on)

    def _anchor(self):
        """Track at the top of the visible list and its pixel offset."""
        idx = self.table.indexAt(QPoint(2, 2))
        if not idx.isValid():
            return None
        row = self.proxy.mapToSource(idx).row()
        if row < 0 or row >= len(self.model.rows):
            return None
        return self.model.rows[row]["path"], self.table.rowViewportPosition(idx.row())

    def _restore(self, anchor) -> None:
        if not anchor:
            return
        path, offset = anchor
        r = getattr(self.model, "_index", {}).get(path)
        if r is None:
            return
        prow = self.proxy.mapFromSource(self.model.index(r, 0)).row()
        if prow < 0:
            return
        bar = self.table.verticalScrollBar()
        bar.setValue(bar.value() + self.table.rowViewportPosition(prow) - offset)

    def _keep_view(self, fn) -> None:
        """Run ``fn`` (which may insert, update or re-sort rows) without moving
        what the user is looking at."""
        anchor = self._anchor()
        fn()
        self._restore(anchor)

    # -- player ------------------------------------------------------------
    def toggle_play(self):
        sel = self.selected_tracks()
        if sel and sel[0]["path"] != self.player.path:
            self.player.load(sel[0]["path"], autoplay=True)
        else:
            self.player.toggle()

    def play_selected(self):
        sel = self.selected_tracks()
        if sel:
            self.player.load(sel[0]["path"], autoplay=True)

    def _playhead(self, frac: float):
        cur = self._current
        self.wave.set_position(frac if cur and cur["path"] == self.player.path else -1.0)

    def _seek(self, frac: float):
        cur = self._current
        if not cur:
            return
        if cur["path"] != self.player.path:
            self.player.load(cur["path"], autoplay=True, start=frac)   # seeks once it is loaded
        else:
            self.player.seek_fraction(frac)

    # -- scanning ------------------------------------------------------------
    def _perf_toggled(self, on: bool):
        self.ctx.settings.set("analysis.performance", "high" if on else "balanced")
        self.ctx.settings.save()

    def toggle_pause(self):
        if self.pause.is_set():
            self.pause.clear()
            self.pause_btn.setText(tr("library.pause"))
            self.panel.setTitle(tr("scan.title"))
        else:
            self.pause.set()
            self.pause_btn.setText(tr("library.resume"))
            self.panel.setTitle(tr("scan.paused_title"))

    def stop_scan(self):
        self.cancel.set()
        self.pause.clear()
        self.stop_btn.setEnabled(False)
        self.pause_btn.setEnabled(False)
        self.plabel.setText(tr("scan.stopping"))

    def _filter(self, text):
        self._keep_view(lambda: self.proxy.set_text(text))
        self._update_count()

    def reload(self):
        """Read the catalogue on a worker thread; only the (fast) model reset
        happens on the GUI thread. A newer reload supersedes an older one."""
        self._reload_gen += 1
        gen = self._reload_gen
        selected = list(self.ctx.selected_ids)

        def done(rows):
            if gen != self._reload_gen:
                return
            first = not self.model.rows
            anchor = self._anchor()
            self.model.set_rows(rows)
            self.proxy.set_text(self.search.text())
            if selected:
                self.select_ids(selected[:500], scroll=first)
            self._restore(anchor)              # the list does not jump after an update
            self._update_count()
            self.show_detail()

        def work():
            try:
                checked = {r[0] for r in self.ctx.db.query("SELECT DISTINCT track_id FROM online")}
                rows = list(self.ctx.db.tracks(light=True))
                for r in rows:
                    r["online_checked"] = r["id"] in checked
                return rows
            finally:
                self.ctx.db.release_thread()

        Task(work, done, lambda e: error(self, e))

    def _save_folders(self):
        self.ctx.settings.set("library.folders", [self.folders.item(i).text() for i in range(self.folders.count())])
        self.ctx.settings.save()
        if self.watcher:
            self.watcher.poke()
        for fn in self.ctx.listeners:           # scope pickers list the folders
            if getattr(fn, "__name__", "") == "refresh_folders":
                fn()

    def add_folder(self):
        d = QFileDialog.getExistingDirectory(self, tr("library.add_folder"))
        if d:
            d = os.path.normpath(d)
            if not self.folders.findItems(d, Qt.MatchExactly):
                self.folders.addItem(d)
                self._save_folders()
            self.start_scan(False, [d])

    def remove_folder(self):
        for it in self.folders.selectedItems():
            self.folders.takeItem(self.folders.row(it))
        self._save_folders()

    def add_files(self):
        exts = " ".join("*" + e for e in self.ctx.settings.get("library.extensions", []))
        files, _ = QFileDialog.getOpenFileNames(self, tr("library.add_files"), "", f"{tr('library.audio_files')} ({exts})")
        if files:
            self.start_scan(False, [os.path.normpath(f) for f in files])

    def start_scan(self, force: bool, targets: list[str] | None = None, then=None, quiet: bool = False):
        """``then()`` runs after a scan that was not cancelled. ``quiet``: started
        by the folder watcher (no messages if there is nothing to do)."""
        if self._scanning:
            if quiet:
                self._queued.update(targets or [])
                return
            info(self, tr("scan.already_running"))
            return
        targets = targets or [self.folders.item(i).text() for i in range(self.folders.count())]
        if not targets:
            info(self, tr("cli.no_targets"))
            return
        self._scanning = True
        self.cancel.clear()
        self.pause.clear()
        self.scan_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.pause_btn.setEnabled(True)
        self.pause_btn.setText(tr("library.pause"))
        self.panel.setTitle(tr("scan.title"))
        self.panel.setVisible(True)
        self.pbar.setRange(0, 0)          # busy until files are counted
        self.plabel.setText(tr("scan.discovering", n=0))
        self.peta.clear()
        self._t0 = time.monotonic()
        self._phase_t0 = None
        self._paused_for = 0.0
        win = self.window()

        def work(progress, emit):
            try:
                return scan(self.ctx.db, self.ctx.settings, targets, force=force, progress=progress,
                            cancel=self.cancel, on_rows=emit, pause=self.pause, session=True)
            finally:
                self.ctx.db.release_thread()

        def finish():
            self._scanning = False
            self.scan_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            self.pause_btn.setEnabled(False)
            self.pause.clear()
            self.panel.setVisible(False)
            win.show_progress(0, 0, "")

        def done(r):
            finish()
            key = "scan.cancelled" if r.cancelled else "scan.done"
            msg = tr(key, found=r.found, analysed=r.analysed, skipped=r.skipped, removed=r.removed,
                     errors=len(r.errors)) + "  " + tr("scan.elapsed", t=fmt_dur(r.seconds) or "0:00")
            win.statusBar().showMessage(msg)
            win.notify(msg)
            self.ctx.library_changed()
            if then and not r.cancelled:
                then()
            QTimer.singleShot(500, self._run_queued)     # files the watcher found meanwhile

        def failed(e):
            finish()
            error(self, e)

        Task(work, done, failed, self._on_progress, with_progress=True, on_event=self._live_rows)

    def _live_rows(self, rows: list[dict]):
        self._keep_view(lambda: self.model.apply_rows(rows))
        self._update_count()
        sel = self.ctx.selected_ids
        if sel and any(r.get("id") == sel[0] for r in rows):
            self.show_detail()

    def _on_progress(self, done: int, total: int, path: str):
        win = self.window()
        name = os.path.basename(path)
        if total < 0:                                   # discovering files
            self.pbar.setRange(0, 0)
            self.plabel.setText(tr("scan.discovering", n=done) + (f"  —  {path}" if path else ""))
            win.show_progress(0, -1, tr("scan.discovering", n=done))
            return
        if self._phase_t0 is None:
            self._phase_t0 = time.monotonic()
        if total == 0:
            self.pbar.setRange(0, 1)
            self.pbar.setValue(1)
            self.plabel.setText(tr("scan.nothing_new"))
            return
        self.pbar.setRange(0, total)
        self.pbar.setValue(done)
        self.pbar.setFormat("%v / %m  (%p%)")
        if self.pause.is_set():
            self.plabel.setText(tr("scan.paused"))
        else:
            self.plabel.setText(tr("scan.analysing", file=name) if name else tr("scan.preparing"))
        elapsed = time.monotonic() - self._phase_t0
        if done > 0 and elapsed > 1:
            rate = done / elapsed
            self.peta.setText(tr("scan.eta", rate=f"{rate:.1f}", eta=fmt_dur((total - done) / rate) or "0:00"))
        win.show_progress(done, total, name)

    # -- selection & details --------------------------------------------------
    def selected_tracks(self) -> list[dict]:
        rows = {self.proxy.mapToSource(i).row() for i in self.table.selectionModel().selectedRows()}
        return [self.model.track(r) for r in sorted(rows)]

    def select_ids(self, ids: list[int], scroll: bool = True) -> None:
        want = set(ids)
        sm = self.table.selectionModel()
        sm.clearSelection()
        from PySide6.QtCore import QItemSelectionModel
        from PySide6.QtCore import QItemSelection
        sel = QItemSelection()
        first = None
        for r, t in enumerate(self.model.rows):
            if t["id"] in want:
                idx = self.proxy.mapFromSource(self.model.index(r, 0))
                if idx.isValid():
                    sel.select(idx, idx)
                    first = first or idx
        if first is not None:
            sm.select(sel, QItemSelectionModel.Select | QItemSelectionModel.Rows)   # one signal, not one per row
            if scroll:
                self.table.scrollTo(first)

    def show_detail(self, *_):
        self._detail_timer.start()

    def _show_detail_now(self):
        sel = self.selected_tracks()
        ids = [t["id"] for t in sel]
        if ids != self.ctx.selected_ids:
            self.ctx.selected_ids = ids
            self.ctx.selection_changed()
        if not sel:
            self._current = None
            self.wave.set_peaks([])
            self.info.clear()
            self.spectro.clear()
            self._set_meta_table([])
            return
        t = self.ctx.db.track(sel[0]["id"])
        if not t:
            return
        changed = not self._current or self._current["path"] != t["path"]
        self._current = t
        if changed:
            self.wave.set_peaks(t.get("waveform"))
            if (len(sel) == 1 and self.player.is_playing() and self.player.path != t["path"]
                    and self.ctx.settings.get("ui.play_follows_selection", True)):
                self.player.load(t["path"], autoplay=True)     # playback follows the clicked track
            self._playhead(self.player.player.position() / max(1, self.player.player.duration())
                           if self.player.player and self.player.path == t["path"] else -1)
        self.info.setHtml(self._info_html(t, len(sel)))
        online = self.ctx.db.online(t["id"])
        from curator.ui.dialogs import property_rows
        rows = []
        for key, items in property_rows(t, online).items():
            rows += [(f"{tr(key)} › {k}", v) for k, v in items if v != ""]
        self._set_meta_table(rows)
        if changed:
            self.spectro.clear(tr("spectro.hint"))
        self._tab_shown()

    def _set_meta_table(self, rows):
        lay = self.meta_holder.layout()
        while lay.count():
            w = lay.takeAt(0).widget()
            if w:
                w.deleteLater()
        lay.addWidget(copyable_table(rows))

    def _tab_shown(self):
        if self.tabs.currentWidget() is self.spectro and self._current:
            self.spectro.request(self._current)

    def _info_html(self, t: dict, n_selected: int) -> str:
        rows = []

        def add(k, v):
            if v not in (None, "", 0) or k in ("lossless",):
                rows.append(f"<tr><td><b>{esc_html(tr('field.' + k))}</b></td><td>{esc_html(v)}</td></tr>")

        for k in ("title", "artist", "albumartist", "album", "year", "track_no", "disc_no", "genre", "subgenre",
                  "isrc"):
            add(k, t.get(k))
        add("duration", fmt_dur(t.get("duration")))
        add("codec", t.get("codec"))
        add("container", t.get("container"))
        add("lossless", tr("common.yes") if t.get("lossless") else tr("common.no"))
        add("bitrate", f"{(t.get('bitrate') or 0) // 1000} kbps")
        add("sample_rate", t.get("sample_rate"))
        add("bit_depth", t.get("bit_depth"))
        add("channels", t.get("channels"))
        add("size", fmt_size(t.get("size") or 0))
        add("quality_score", t.get("quality_score"))
        add("has_cover", tr("common.yes") if t.get("has_cover") else None)
        add("path", t.get("path"))
        html = ""
        if n_selected > 1:
            html += f"<p><i>{esc_html(tr('detail.n_selected', n=n_selected))}</i></p>"
        if t.get("error"):
            html += f"<p style='color:#c0392b'><b>{esc_html(tr('detail.unreadable'))}</b> {esc_html(t['error'])}</p>"
        if t.get("corrupt"):
            html += (f"<p style='color:#c0392b'><b>{esc_html(tr('detail.corrupt'))}</b> "
                     f"{esc_html(t.get('decode_warnings') or '')}</p>")
        html += "<table cellspacing=4>" + "".join(rows) + "</table>"
        html += f"<a name='lossy'></a><h4>{esc_html(tr('detail.lossy_check'))}</h4>" + lossy_explanation(t)
        online = self.ctx.db.online(t["id"])
        if online.get("wikipedia"):
            w = online["wikipedia"]
            href = safe_href(w.get("url"))
            link = f"<a href='{href}'>{href}</a>" if href else ""
            html += f"<h4>{esc_html(w.get('title'))}</h4><p>{esc_html(w.get('extract') or '')}</p>{link}"
        return html

    # -- actions ---------------------------------------------------------------
    def properties(self):
        sel = self.selected_tracks()
        if not sel:
            info(self, tr("library.select_first"))
            return
        t = self.ctx.db.track(sel[0]["id"])
        PropertiesDialog(t, self.ctx.db.online(t["id"]), self).exec()

    def edit_tags(self):
        sel = self.selected_tracks()
        if not sel:
            info(self, tr("library.select_first"))
            return
        tracks = [self.ctx.db.track(t["id"]) for t in sel]
        dlg = MetadataDialog(tracks, self.ctx.settings, self.ctx.db, self)
        if dlg.exec() == MetadataDialog.Accepted:
            if any(t["path"] == self.player.path for t in tracks):
                self.player.shutdown()            # the file must not be open while writing tags
                self.player.path = None
            run_plan(self, self.ctx, dlg.plan())

    def reanalyse(self, paths: list[str]):
        self.start_scan(True, paths)

    def menu(self, pos):
        sel = self.selected_tracks()
        if not sel:
            return
        ids = [t["id"] for t in sel]
        m = QMenu(self)
        m.addAction(tr("menu.play"), self.play_selected)
        m.addAction(tr("menu.show_in_explorer"), lambda: open_in_explorer(sel[0]["path"]))
        m.addAction(tr("menu.properties"), self.properties)
        m.addAction(tr("menu.edit_tags"), self.edit_tags)
        m.addSeparator()
        m.addAction(tr("menu.find_dupes"), lambda: self.window().find_dupes_of(ids))
        m.addAction(tr("menu.lookup"), lambda: self.window().lookup(ids))
        m.addAction(tr("menu.organize"), lambda: self.window().organize(ids))
        m.addAction(tr("menu.reanalyse"), lambda: self.reanalyse([t["path"] for t in sel]))
        m.addSeparator()
        m.addAction(tr("menu.to_dupes_folder"), lambda: self._remove(sel, "quarantine"))
        m.addAction(tr("menu.trash"), lambda: self._remove(sel, "trash"))
        m.addAction(tr("menu.delete"), lambda: self._remove(sel, "delete"))
        m.exec(self.table.viewport().mapToGlobal(pos))

    def _remove(self, sel, kind):
        if any(t["path"] == self.player.path for t in sel):
            self.player.shutdown()
            self.player.path = None
        plan = removal_plan(self, self.ctx, [(t["path"], t["id"]) for t in sel], kind)
        if plan:
            run_plan(self, self.ctx, plan)


# ---------------------------------------------------------------------------
class DuplicatesPage(QWidget):
    """Duplicate groups. The tick in the first column means "remove this
    copy"; the Decision column always shows what will happen to each file.
    Rows can be selected in batches (Ctrl/Shift+click or the Select buttons)
    and marked to keep or remove together."""

    COLS = ["col.file", "dupes.col_decision", "field.quality_score", "field.codec", "field.bitrate", "col.cutoff",
            "field.duration", "field.size", "field.album", "field.artist", "field.title"]
    C_KEEP = 1
    NUMERIC = (2, 4, 5, 6, 7)

    def __init__(self, ctx: Context):
        super().__init__()
        self.ctx = ctx
        self.groups: list[duplicates.Group] = []
        self._filling = False
        lay = QVBoxLayout(self)
        bar = QHBoxLayout()
        bar.addWidget(_btn(tr("dupes.find_all"), lambda: self.find(None)))
        bar.addWidget(_btn(tr("dupes.find_selected"), lambda: self.find(self.ctx.selected_ids or None),
                           tr("dupes.find_selected_tip")))
        self.level = QComboBox()
        self.level.addItem(tr("dupes.all_levels"), "")
        for lv in duplicates.LEVELS:
            self.level.addItem(tr("level." + lv), lv)
        self.level.currentIndexChanged.connect(self.populate)
        bar.addWidget(QLabel(tr("dupes.show")))
        bar.addWidget(self.level)
        bar.addStretch(1)
        self.summary = QLabel()
        bar.addWidget(self.summary)
        lay.addLayout(bar)

        rules = QLabel(tr("dupes.rules", prefs=", ".join(tr("pref." + p) for p in
                                                          ctx.settings.get("duplicates.keep_preference", []))))
        rules.setWordWrap(True)
        rules.setStyleSheet("color:gray")
        self.rules = rules
        lay.addWidget(rules)

        # batch decisions
        sel = QHBoxLayout()
        sel.addWidget(QLabel(tr("dupes.select")))
        for key, mode in (("dupes.sel_all", "all"), ("dupes.sel_keep", "keep"),
                          ("dupes.sel_remove", "remove"), ("dupes.sel_none", "none")):
            sel.addWidget(_btn(tr(key), lambda _=False, m=mode: self._select(m)))
        sel.addSpacing(18)
        sel.addWidget(QLabel(tr("dupes.for_selected")))
        sel.addWidget(_btn(tr("dupes.mark_remove"), lambda: self._mark_selected(True), tr("dupes.mark_remove_tip")))
        sel.addWidget(_btn(tr("dupes.mark_keep"), lambda: self._mark_selected(False), tr("dupes.mark_keep_tip")))
        sel.addSpacing(18)
        sel.addWidget(_btn(tr("dupes.restore"), self._restore, tr("dupes.restore_tip")))
        sel.addStretch(1)
        self.marked = QLabel()
        f = QFont(self.font())
        f.setBold(True)
        self.marked.setFont(f)
        sel.addWidget(self.marked)
        lay.addLayout(sel)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([tr(c) for c in self.COLS])
        self.tree.headerItem().setToolTip(0, tr("dupes.check_tip"))
        self.tree.headerItem().setToolTip(self.C_KEEP, tr("dupes.decision_tip"))
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tree.setTextElideMode(Qt.ElideMiddle)
        self.tree.setRootIsDecorated(False)         # groups are always open: no arrows, no indentation,
        self.tree.setItemsExpandable(False)         # so every row lines up with the header
        self.tree.setIndentation(0)
        self.tree.setUniformRowHeights(True)
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tree.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.menu)
        self.tree.itemDoubleClicked.connect(
            lambda it, col: (it.data(0, Qt.UserRole) or {}).get("path") and self.ctx.play(it.data(0, Qt.UserRole)["path"]))
        self.tree.itemChanged.connect(self._item_changed)
        self.tree.itemSelectionChanged.connect(self._update_marked)
        lay.addWidget(self.tree, 1)

        act = QHBoxLayout()
        hint = QLabel(tr("dupes.hint"))
        hint.setWordWrap(True)
        act.addWidget(hint, 1)
        act.addWidget(_btn(tr("dupes.export_plan"), self.export_plan, tr("dupes.export_plan_tip")))
        act.addWidget(_btn(tr("dupes.move_extras"), lambda: self.apply("quarantine")))
        act.addWidget(_btn(tr("dupes.trash_extras"), lambda: self.apply("trash")))
        act.addWidget(_btn(tr("dupes.delete_extras"), lambda: self.apply("delete")))
        lay.addLayout(act)
        ctx.listeners.append(self._refresh_rules)

    def _refresh_rules(self):
        self.rules.setText(tr("dupes.rules", prefs=", ".join(
            tr("pref." + p) for p in self.ctx.settings.get("duplicates.keep_preference", []))))

    def find(self, ids):
        win = self.window()
        win.show_progress(0, -1, tr("dupes.searching"))
        win.statusBar().showMessage(tr("dupes.searching"))

        def failed(e):
            win.show_progress(0, 0, "")
            error(self, e)

        Task(lambda: duplicates.find_duplicates(self.ctx.db, self.ctx.settings, only_ids=ids),
             self._found, failed)

    def _found(self, groups):
        self.window().show_progress(0, 0, "")
        self.groups = groups
        self.populate()
        self.window().statusBar().showMessage(self.summary.text())

    def populate(self, *_):
        lv = self.level.currentData()
        self.tree.setUpdatesEnabled(False)
        self._filling = True
        try:
            self._populate(lv)
        finally:
            self._filling = False
            self.tree.setUpdatesEnabled(True)
        self._update_marked()

    def _populate(self, lv):
        self.tree.clear()
        shown = [g for g in self.groups if not lv or g.level == lv]
        head_bg = QBrush(self.palette().midlight())
        bold = QFont(self.font())
        bold.setBold(True)
        for i, g in enumerate(shown, 1):
            top = QTreeWidgetItem([f"#{i}   {tr('level.' + g.level)}   ·   {tr('dupes.copies', n=len(g.members))}"])
            top.setFont(0, bold)
            top.setFlags(Qt.ItemIsEnabled)          # a heading: not selectable, no tick
            for c in range(len(self.COLS)):
                top.setBackground(c, head_bg)
            for j, t in enumerate(g.members):
                reason = g.keep.get(t.get("id"))
                suggest_keep = j == 0 or bool(reason)
                cut = t.get("spectral_cutoff_hz")
                it = QTreeWidgetItem([
                    t["path"], "", f"{t.get('quality_score') or 0:.1f}",
                    (t.get("codec") or "") + (" ⚠" if t.get("suspect_lossy") else ""),
                    f"{(t.get('bitrate') or 0) // 1000} kbps", f"{cut / 1000:.1f} kHz" if cut else "",
                    fmt_dur(t.get("duration")), fmt_size(t.get("size") or 0), t.get("album") or "",
                    t.get("artist") or "", t.get("title") or "",
                ])
                it.setData(0, Qt.UserRole, t)
                it.setData(self.C_KEEP, Qt.UserRole, {"keep": suggest_keep, "reason": reason or ""})
                it.setToolTip(0, t["path"])
                if t.get("suspect_lossy"):
                    it.setToolTip(3, tr("detail.suspect_lossy", hz=int(cut or 0)))
                for c in self.NUMERIC:
                    it.setTextAlignment(c, Qt.AlignRight | Qt.AlignVCenter)
                it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
                it.setCheckState(0, Qt.Unchecked if suggest_keep else Qt.Checked)
                self._decorate(it)
                top.addChild(it)
            self.tree.addTopLevelItem(top)
            top.setFirstColumnSpanned(True)         # only works once the item is in the tree
            top.setExpanded(True)
        extras = sum(len(g.extras) for g in shown)
        kept = sum(len(g.keep) for g in shown)
        self.summary.setText(tr("dupes.summary", groups=len(shown), extras=extras) +
                             (("  " + tr("dupes.kept_releases", n=kept)) if kept else ""))
        self.tree.resizeColumnToContents(self.C_KEEP)
        self.tree.setColumnWidth(self.C_KEEP, self.tree.columnWidth(self.C_KEEP) + 24)

    # -- decisions -------------------------------------------------------------
    def _kids(self, top=None):
        tops = [top] if top is not None else [self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())]
        for t in tops:
            for j in range(t.childCount()):
                yield t.child(j)

    def _decorate(self, it) -> None:
        """Decision text and colour from the tick (and the suggestion)."""
        from curator.ui.models import _red
        remove = it.checkState(0) == Qt.Checked
        sug = it.data(self.C_KEEP, Qt.UserRole) or {}
        reason = sug.get("reason") or ""
        if remove:
            text, color = tr("dupes.remove"), _red()
        else:
            text = tr("dupes.keep_" + reason) if reason else tr("dupes.keep")
            light = self.palette().base().color().lightness() > 128
            color = QColor(30, 130, 60) if light else QColor(110, 210, 130)
        changed = remove == bool(sug.get("keep"))
        tip = tr("dupes.keep_" + reason + "_tip") if reason and not remove else ""
        if changed:
            text += "  ✎"
            tip = (tip + "\n" if tip else "") + tr("dupes.changed_tip")
        it.setText(self.C_KEEP, text)
        it.setForeground(self.C_KEEP, QBrush(color))
        it.setToolTip(self.C_KEEP, tip)

    def _guard(self, top) -> bool:
        """Never every copy of a group: keep the suggested one if all are ticked."""
        kids = list(self._kids(top))
        if kids and all(k.checkState(0) == Qt.Checked for k in kids):
            kids[0].setCheckState(0, Qt.Unchecked)
            return True
        return False

    def _after_change(self, tops) -> None:
        fixed = False
        for top in tops:
            fixed |= self._guard(top)
            for k in self._kids(top):
                self._decorate(k)
        if fixed:
            self.window().statusBar().showMessage(tr("dupes.kept_one"), 6000)
        self._update_marked()

    def _item_changed(self, it, col):
        if self._filling or col != 0 or it.parent() is None:
            return
        self._filling = True
        try:
            self._after_change([it.parent()])
        finally:
            self._filling = False

    def _set_ticks(self, items, remove: bool) -> None:
        self._filling = True
        try:
            tops = []
            for it in items:
                it.setCheckState(0, Qt.Checked if remove else Qt.Unchecked)
                if it.parent() not in tops:
                    tops.append(it.parent())
            self._after_change(tops)
        finally:
            self._filling = False

    def _select(self, mode: str) -> None:
        self.tree.clearSelection()
        for k in self._kids():
            ticked = k.checkState(0) == Qt.Checked
            if mode == "all" or (mode == "keep" and not ticked) or (mode == "remove" and ticked):
                k.setSelected(True)

    def _mark_selected(self, remove: bool) -> None:
        items = [i for i in self.tree.selectedItems() if i.parent() is not None]
        if not items:
            info(self, tr("dupes.select_first"))
            return
        self._set_ticks(items, remove)

    def _restore(self) -> None:
        self._filling = True
        try:
            for k in self._kids():
                k.setCheckState(0, Qt.Unchecked if (k.data(self.C_KEEP, Qt.UserRole) or {}).get("keep")
                                else Qt.Checked)
                self._decorate(k)
        finally:
            self._filling = False
        self._update_marked()

    def _update_marked(self) -> None:
        n = sum(1 for k in self._kids() if k.checkState(0) == Qt.Checked)
        s = sum(1 for i in self.tree.selectedItems() if i.parent() is not None)
        self.marked.setText(tr("dupes.marked", n=n) + (f"   ·   {tr('dupes.selected', n=s)}" if s else ""))

    def checked(self) -> list[dict]:
        out = []
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            kids = [top.child(j) for j in range(top.childCount())]
            marked = [k for k in kids if k.checkState(0) == Qt.Checked]
            if len(marked) == len(kids):   # never remove every copy of a group
                marked = marked[1:]
            out += [k.data(0, Qt.UserRole) for k in marked]
        return out

    def _plan(self, kind: str) -> Plan | None:
        qdir = self.ctx.settings.get("organize.duplicates_folder")
        if kind == "quarantine" and not qdir:
            info(self, tr("settings.need_dupes_folder"))
            return None
        fake = [duplicates.Group("user", [{"path": ""}, t]) for t in self.checked()]
        return organizer.duplicates_plan(fake, self.ctx.settings, kind)

    def apply(self, kind):
        plan = self._plan(kind)
        if plan:
            run_plan(self, self.ctx, plan, lambda _r: self.find(None))

    def export_plan(self):
        """Writes the ticked copies and what to do with them to a JSON file;
        nothing is changed now. It can be reviewed and run later in Organise
        (Open plan…) or with ``curator-cli apply``."""
        if not self.checked():
            info(self, tr("dupes.nothing_marked"))
            return
        plan = self._plan(self.ctx.settings.get("organize.delete_mode") == "quarantine" and "quarantine" or "trash")
        if not plan:
            return
        f, _ = QFileDialog.getSaveFileName(self, tr("dupes.export_plan"), "curator-plan.json", "JSON (*.json)")
        if f:
            exchange.export_plan(plan, Path(f))
            self.window().statusBar().showMessage(tr("dupes.plan_saved", n=len(plan.operations), path=f), 8000)

    def menu(self, pos):
        it = self.tree.itemAt(pos)
        t = it.data(0, Qt.UserRole) if it else None
        if not t:
            return
        if not it.isSelected():
            self.tree.clearSelection()
            it.setSelected(True)
        n = sum(1 for i in self.tree.selectedItems() if i.parent() is not None)
        m = QMenu(self)
        m.addAction(tr("dupes.menu_remove", n=n), lambda: self._mark_selected(True))
        m.addAction(tr("dupes.menu_keep", n=n), lambda: self._mark_selected(False))
        m.addAction(tr("dupes.make_keeper"), lambda: self._make_keeper(it))
        m.addSeparator()
        m.addAction(tr("menu.play"), lambda: self.ctx.play(t["path"]))
        m.addAction(tr("menu.show_in_explorer"), lambda: open_in_explorer(t["path"]))
        m.addAction(tr("menu.properties"), lambda: PropertiesDialog(
            self.ctx.db.track(t["id"]) or t, self.ctx.db.online(t["id"]), self).exec())
        m.addAction(tr("menu.show_in_library"), lambda: self.window().show_in_library([t["id"]]))
        m.exec(self.tree.viewport().mapToGlobal(pos))

    def _make_keeper(self, item):
        top = item.parent()
        self._filling = True
        try:
            for c in self._kids(top):
                c.setCheckState(0, Qt.Unchecked if c is item else Qt.Checked)
            self._after_change([top])
        finally:
            self._filling = False


# ---------------------------------------------------------------------------
class OnlinePage(QWidget):
    """Online check in two steps: choose what to check, then review and
    apply the suggested tags."""

    FIELDS = ["title", "artist", "albumartist", "album", "year", "genre", "track_no"]
    C_CHECK, C_FILE, C_FIELD, C_LOCAL, C_SUG, C_AGREE, C_SRC, C_STATUS = range(8)
    SHOW = ["attention", "missing", "differs", "all"]

    def __init__(self, ctx: Context):
        super().__init__()
        self.ctx = ctx
        self.reports: list = []
        self.cancel = threading.Event()
        self._filling = False
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        self.note = QLabel()
        self.note.setWordWrap(True)
        top.addWidget(self.note, 1)
        self.open_settings = _btn(tr("online.open_settings"), self._goto_settings)
        top.addWidget(self.open_settings)
        lay.addLayout(top)

        # step 1: what to check
        step1 = QGroupBox(tr("online.step1"))
        s1 = QVBoxLayout(step1)
        self.scope = ScopeWidget(ctx, tr("scope.title"))
        s1.addWidget(self.scope)
        frow = QHBoxLayout()
        frow.addWidget(QLabel(tr("online.fields")))
        self.field_boxes: dict[str, QCheckBox] = {}
        for f in self.FIELDS:
            cb = QCheckBox(tr("field." + f))
            cb.setChecked(True)
            cb.toggled.connect(lambda *_: self._refill())
            self.field_boxes[f] = cb
            frow.addWidget(cb)
        frow.addStretch(1)
        s1.addLayout(frow)
        bar = QHBoxLayout()
        self.only_missing = QCheckBox(tr("online.only_incomplete"))
        self.only_missing.setToolTip(tr("online.only_incomplete_tip"))
        bar.addWidget(self.only_missing)
        bar.addStretch(1)
        self.go = _btn(tr("online.check"), self.run)
        self.go.setDefault(True)
        bar.addWidget(self.go)
        self.stop = _btn(tr("library.stop"), self.cancel.set)
        self.stop.setEnabled(False)
        bar.addWidget(self.stop)
        s1.addLayout(bar)
        self.split = GripSplitter(Qt.Vertical)
        self.split.addWidget(FitScroll(step1))     # scrolls when squeezed, never grows into empty space
        lay.addWidget(self.split, 1)

        # step 2: review and apply
        step2 = QGroupBox(tr("online.step2"))
        s2 = QVBoxLayout(step2)
        srow = QHBoxLayout()
        self.summary = QLabel(tr("online.no_results"))
        self.summary.setWordWrap(True)
        srow.addWidget(self.summary, 1)
        srow.addWidget(QLabel(tr("online.show")))
        self.show_combo = QComboBox()
        for k in self.SHOW:
            self.show_combo.addItem(tr("online.show_" + k), k)
        self.show_combo.currentIndexChanged.connect(lambda *_: self._apply_visibility())
        srow.addWidget(self.show_combo)
        s2.addLayout(srow)
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(["", tr("col.file"), tr("col.field"), tr("col.local"),
                                              tr("col.suggestion"), tr("col.agreement"), tr("col.sources"),
                                              tr("col.status")])
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(self.C_FILE, QHeaderView.Stretch)
        hh.setSectionResizeMode(self.C_CHECK, QHeaderView.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setToolTip(tr("online.table_tip"))
        polish_view(self.table)
        self.table.itemChanged.connect(self._item_changed)
        self.table.itemDoubleClicked.connect(self._double_clicked)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._menu)
        s2.addWidget(self.table, 1)
        legend = QLabel(tr("online.legend"))
        legend.setWordWrap(True)
        legend.setStyleSheet("color:gray")
        s2.addWidget(legend)
        act = QHBoxLayout()
        act.addWidget(_btn(tr("online.check_recommended"), self._check_recommended, tr("online.check_recommended_tip")))
        act.addWidget(_btn(tr("online.check_all"), lambda: self._check_all(True)))
        act.addWidget(_btn(tr("online.uncheck_all"), lambda: self._check_all(False)))
        act.addStretch(1)
        self.apply_btn = _btn(tr("online.apply_tags"), self.apply)
        act.addWidget(self.apply_btn)
        s2.addLayout(act)
        self.split.addWidget(step2)
        self.split.setStretchFactor(0, 0)
        self.split.setStretchFactor(1, 1)
        self.artist = SafeTextBrowser()
        self.artist.setOpenExternalLinks(True)
        self.artist.setMaximumHeight(120)
        self.artist.setVisible(False)            # artist notes and errors, when there are any
        lay.addWidget(self.artist)
        self.refresh_note()
        self._update_apply()

    # -- setup -------------------------------------------------------------------
    def refresh_note(self):
        on = bool(self.ctx.settings.get("online.enabled"))
        self.note.setText(tr("online.enabled_note") if on else tr("online.disabled_note"))
        self.open_settings.setVisible(not on)

    def _goto_settings(self):
        win = self.window()
        if hasattr(win, "settings_page"):
            win.tabs.setCurrentWidget(win.settings_page)

    def _fields(self) -> list[str]:
        return [f for f, cb in self.field_boxes.items() if cb.isChecked()]

    def lookup(self, ids):
        """From the Library context menu: check exactly these tracks."""
        self.scope.select_tracks()
        self.run()

    # -- step 1 -------------------------------------------------------------------
    def run(self):
        self.refresh_note()
        if not self.ctx.settings.get("online.enabled"):
            info(self, tr("online.disabled_note"))
            return
        scope = self.scope.scope()
        if scope is None:
            return
        fields = self._fields()
        if not fields:
            info(self, tr("online.no_fields"))
            return
        tracks = scope.tracks(self.ctx.db)
        if self.only_missing.isChecked():
            tracks = [t for t in tracks if not all(t.get(k) for k in fields)]
        if not tracks:
            info(self, tr("online.nothing_in_scope"))
            return
        if len(tracks) > 50:
            est = fmt_dur(len(tracks) * 2.5) or "0:01"
            if QMessageBox.question(self, "Curator", tr("online.many", n=len(tracks), t=est)) != QMessageBox.Yes:
                return
        from curator.online.lookup import Lookup
        lk = Lookup(self.ctx.db, self.ctx.settings)
        self.cancel.clear()
        self.go.setEnabled(False)
        self.stop.setEnabled(True)
        ids = [t["id"] for t in tracks]

        def work(progress):
            out = []
            try:
                for i, tid in enumerate(ids, 1):
                    if self.cancel.is_set():
                        break
                    t = self.ctx.db.track(tid)
                    if not t:
                        continue
                    progress(i, len(ids), t["path"])
                    out.append((t, lk.track(t)))
            finally:
                self.ctx.db.release_thread()
            return out

        def failed(e):
            self._finish()
            error(self, e)

        Task(work, self.show, failed, self.window().show_progress, with_progress=True)

    def _finish(self):
        self.go.setEnabled(True)
        self.stop.setEnabled(False)
        self.window().show_progress(0, 0, "")

    # -- step 2 -------------------------------------------------------------------
    def show(self, results):
        self._finish()
        self.reports = results
        self._refill()
        html = ""
        seen = set()
        for t, rep in results:
            if rep.artist_info and rep.artist_info.get("title") not in seen:
                a = rep.artist_info
                seen.add(a.get("title"))
                href = safe_href(a.get("url"))
                link = f"<a href='{href}'>{href}</a>" if href else ""
                html += (f"<b>{esc_html(a.get('title'))}</b> — {esc_html(a.get('description') or '')}<br>"
                         f"{esc_html(a.get('extract') or '')}<br>{link}<hr>")
            for e in rep.errors:
                html += f"<span style='color:#c0392b'>{esc_html(t['filename'])}: {esc_html(e)}</span><br>"
        self.artist.setHtml(html)
        self.artist.setVisible(bool(html))

    def _status_color(self, status: str):
        from PySide6.QtGui import QColor
        from PySide6.QtWidgets import QApplication
        dark = QApplication.palette().base().color().lightness() < 128
        return {"missing": QColor(230, 150, 40) if dark else QColor(200, 110, 0),
                "not_found": QColor(255, 105, 97) if dark else QColor(192, 40, 30),
                "differs": QColor(110, 170, 255) if dark else QColor(20, 90, 200),
                "applied": QColor(90, 200, 120) if dark else QColor(20, 130, 50)}.get(status)

    def _refill(self):
        """Rebuild the table from the reports (field choice changed, new results)."""
        fields = set(self._fields())
        rows = [(t, f) for t, rep in self.reports for f in rep.fields if f.field in fields]
        self._filling = True
        self.table.setRowCount(len(rows))
        counts = {"missing": 0, "missing_sug": 0, "not_found": 0, "differs": 0, "ok": 0}
        for i, (t, f) in enumerate(rows):
            chk = QTableWidgetItem()
            chk.setData(Qt.UserRole, (t, f))
            chk.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable | Qt.ItemIsSelectable)
            recommended = f.status == "missing" and f.suggestion not in (None, "") and f.agreement >= 0.5
            chk.setCheckState(Qt.Checked if recommended else Qt.Unchecked)
            self.table.setItem(i, self.C_CHECK, chk)
            name = QTableWidgetItem(t["filename"])
            name.setToolTip(t["path"])
            self.table.setItem(i, self.C_FILE, name)
            self.table.setItem(i, self.C_FIELD, QTableWidgetItem(tr("field." + f.field)))
            self.table.setItem(i, self.C_LOCAL, QTableWidgetItem("" if f.local in (None, "") else str(f.local)))
            sug = QTableWidgetItem("" if f.suggestion is None else str(f.suggestion))
            sug.setToolTip(tr("online.edit_tip"))
            self.table.setItem(i, self.C_SUG, sug)                 # editable: type your own value
            self.table.setItem(i, self.C_AGREE, QTableWidgetItem(
                f"{f.agreement * 100:.0f}%" if f.suggestion not in (None, "") else ""))
            srcs = "; ".join(f"{v}: {', '.join(s)}" for v, s in f.candidates.items())
            src_item = QTableWidgetItem(srcs)
            src_item.setToolTip(srcs)
            self.table.setItem(i, self.C_SRC, src_item)
            st = QTableWidgetItem(tr("status." + f.status))
            color = self._status_color(f.status)
            if color is not None:
                st.setForeground(color)
            self.table.setItem(i, self.C_STATUS, st)
            for c in (self.C_FILE, self.C_FIELD, self.C_LOCAL, self.C_AGREE, self.C_SRC, self.C_STATUS):
                it = self.table.item(i, c)
                it.setFlags(it.flags() & ~Qt.ItemIsEditable)
            if f.status in counts:
                counts[f.status] += 1
            if f.status == "missing":
                counts["missing_sug"] += 1
        self._filling = False
        self.summary.setText(tr("online.summary", n=len(self.reports),
                                missing=counts["missing"] + counts["not_found"], sug=counts["missing_sug"],
                                not_found=counts["not_found"], differs=counts["differs"], ok=counts["ok"])
                             if self.reports else tr("online.no_results"))
        self._apply_visibility()
        self._update_apply()

    def _apply_visibility(self):
        mode = self.show_combo.currentData()
        for i in range(self.table.rowCount()):
            it = self.table.item(i, self.C_CHECK)
            if it is None:
                continue
            status = it.data(Qt.UserRole + 1) or it.data(Qt.UserRole)[1].status
            show = {"attention": status in ("missing", "not_found", "differs", "applied"),
                    "missing": status in ("missing", "not_found"),
                    "differs": status == "differs", "all": True}[mode]
            self.table.setRowHidden(i, not show)

    def _item_changed(self, item):
        if self._filling:
            return
        if item.column() == self.C_SUG:            # a typed value is meant to be applied
            self._filling = True
            self.table.item(item.row(), self.C_CHECK).setCheckState(
                Qt.Checked if item.text().strip() else Qt.Unchecked)
            self._filling = False
        self._update_apply()

    def _double_clicked(self, item):
        if item.column() in (self.C_FILE, self.C_LOCAL, self.C_FIELD):
            t, _ = self.table.item(item.row(), self.C_CHECK).data(Qt.UserRole)
            self.ctx.play(t["path"])

    def _menu(self, pos):
        it = self.table.itemAt(pos)
        if not it:
            return
        t, _ = self.table.item(it.row(), self.C_CHECK).data(Qt.UserRole)
        m = QMenu(self)
        m.addAction(tr("menu.play"), lambda: self.ctx.play(t["path"]))
        m.addAction(tr("menu.show_in_explorer"), lambda: open_in_explorer(t["path"]))
        m.addAction(tr("menu.show_in_library"), lambda: self.window().show_in_library([t["id"]]))
        m.exec(self.table.viewport().mapToGlobal(pos))

    def _checked_rows(self) -> list[int]:
        out = []
        for i in range(self.table.rowCount()):
            chk, sug = self.table.item(i, self.C_CHECK), self.table.item(i, self.C_SUG)
            if chk and chk.checkState() == Qt.Checked and sug and sug.text().strip() \
                    and not self.table.isRowHidden(i):
                out.append(i)
        return out

    def _update_apply(self):
        n = len(self._checked_rows())
        self.apply_btn.setText(tr("online.apply_n", n=n))
        self.apply_btn.setEnabled(n > 0)

    def _check_recommended(self):
        self._filling = True
        for i in range(self.table.rowCount()):
            t, f = self.table.item(i, self.C_CHECK).data(Qt.UserRole)
            ok = f.status == "missing" and f.suggestion not in (None, "") and f.agreement >= 0.5
            self.table.item(i, self.C_CHECK).setCheckState(Qt.Checked if ok else Qt.Unchecked)
        self._filling = False
        self._update_apply()

    def _check_all(self, on: bool):
        self._filling = True
        for i in range(self.table.rowCount()):
            if self.table.isRowHidden(i):
                continue
            has = bool(self.table.item(i, self.C_SUG).text().strip())
            self.table.item(i, self.C_CHECK).setCheckState(Qt.Checked if on and has else Qt.Unchecked)
        self._filling = False
        self._update_apply()

    def _value(self, field: str, text: str):
        text = text.strip()
        if field in ("year", "track_no") and text.isdigit():
            return int(text)
        return text

    def apply(self):
        rows = self._checked_rows()
        changes: dict[int, tuple[dict, dict]] = {}
        for i in rows:
            t, f = self.table.item(i, self.C_CHECK).data(Qt.UserRole)
            changes.setdefault(t["id"], (t, {}))[1][f.field] = self._value(f.field, self.table.item(i, self.C_SUG).text())
        if not changes:
            info(self, tr("online.nothing_checked"))
            return
        ops = [Operation("retag", t["path"], None, "online", t["id"], c) for t, c in changes.values()]
        run_plan(self, self.ctx, Plan(title="online", operations=ops), done=lambda res: self._applied(rows, res))

    def _applied(self, rows: list[int], res):
        """Show the values now in the files: re-read the catalogue."""
        failed = {op.src for op, _ in res.failed}
        self._filling = True
        cache: dict[int, dict] = {}
        for i in rows:
            chk = self.table.item(i, self.C_CHECK)
            t, f = chk.data(Qt.UserRole)
            if t["path"] in failed:
                continue
            fresh = cache.get(t["id"]) or self.ctx.db.track(t["id"]) or t
            cache[t["id"]] = fresh
            v = fresh.get(f.field)
            self.table.item(i, self.C_LOCAL).setText("" if v in (None, "") else str(v))
            st = self.table.item(i, self.C_STATUS)
            st.setText(tr("status.applied"))
            st.setForeground(self._status_color("applied"))
            chk.setData(Qt.UserRole + 1, "applied")
            chk.setCheckState(Qt.Unchecked)
        self._filling = False
        self._update_apply()


# ---------------------------------------------------------------------------
class IssuesPage(QWidget):
    """History of damaged and unreadable files found by the analysis."""

    COLS = ["col.status", "col.kind", "col.file", "col.detail", "issues.first_seen", "issues.last_seen"]

    def __init__(self, ctx: Context):
        super().__init__()
        self.ctx = ctx
        lay = QVBoxLayout(self)
        note = QLabel(tr("issues.note"))
        note.setWordWrap(True)
        lay.addWidget(note)
        bar = QHBoxLayout()
        self.show_resolved = QCheckBox(tr("issues.show_resolved"))
        self.show_resolved.setChecked(True)
        self.show_resolved.toggled.connect(self.reload)
        bar.addWidget(self.show_resolved)
        bar.addStretch(1)
        self.count = QLabel()
        bar.addWidget(self.count)
        lay.addLayout(bar)
        self.table = QTableWidget(0, len(self.COLS))
        self.table.setHorizontalHeaderLabels([tr(c) for c in self.COLS])
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSortingEnabled(True)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.menu)
        self.table.doubleClicked.connect(lambda *_: self._each(self.ctx.play, first=True))
        polish_view(self.table)
        lay.addWidget(self.table, 1)
        act = QHBoxLayout()
        act.addWidget(_btn(tr("menu.show_in_explorer"), lambda: self._each(open_in_explorer, first=True)))
        act.addWidget(_btn(tr("menu.reanalyse"), self.reanalyse))
        act.addStretch(1)
        act.addWidget(_btn(tr("issues.clear_resolved"), self.clear_resolved))
        act.addWidget(_btn(tr("menu.to_dupes_folder"), lambda: self.remove("quarantine")))
        act.addWidget(_btn(tr("menu.trash"), lambda: self.remove("trash")))
        lay.addLayout(act)
        ctx.listeners.append(self.reload)
        self.reload()

    def reload(self):
        rows = self.ctx.db.issues(include_resolved=self.show_resolved.isChecked())
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(rows))
        fmt = lambda x: time.strftime("%Y-%m-%d %H:%M", time.localtime(x)) if x else ""   # noqa: E731
        open_n = 0
        for i, r in enumerate(rows):
            resolved = r.get("resolved_at")
            open_n += 0 if resolved else 1
            vals = [tr("issues.resolved") if resolved else tr("issues.open"), tr("issue." + r["kind"]),
                    r["path"], r.get("message") or "", fmt(r.get("first_seen")), fmt(r.get("last_seen"))]
            for j, v in enumerate(vals):
                it = QTableWidgetItem(v)
                it.setToolTip(v)
                if j == 0:
                    it.setData(Qt.UserRole, r)
                    if not resolved:
                        it.setForeground(QBrush(Qt.red))
                self.table.setItem(i, j, it)
        self.table.setSortingEnabled(True)
        self.table.resizeColumnToContents(0)
        self.table.resizeColumnToContents(1)
        self.count.setText(tr("issues.count", open=open_n, total=len(rows)))

    def selected(self) -> list[dict]:
        rows = sorted({i.row() for i in self.table.selectionModel().selectedRows()})
        return [self.table.item(r, 0).data(Qt.UserRole) for r in rows]

    def _each(self, fn, first=False):
        sel = self.selected()
        if not sel:
            info(self, tr("issues.select_first"))
            return
        for r in sel[:1] if first else sel:
            fn(r["path"])

    def reanalyse(self):
        paths = [r["path"] for r in self.selected() if os.path.exists(r["path"])]
        if not paths:
            info(self, tr("issues.select_first"))
            return
        from curator.core.safety import forget_suspect
        for p in paths:                 # asked on purpose: no longer skipped as a crash suspect
            forget_suspect(p)
        win = self.window()
        win.tabs.setCurrentWidget(win.library)
        win.library.reanalyse(paths)

    def remove(self, kind):
        sel = [r for r in self.selected() if os.path.exists(r["path"])]
        if not sel:
            info(self, tr("issues.select_first"))
            return
        items = []
        for r in sel:
            t = self.ctx.db.track_by_path(r["path"])
            items.append((r["path"], t["id"] if t else None))
        plan = removal_plan(self, self.ctx, items, kind, reason="issue")
        if plan:
            run_plan(self, self.ctx, plan)

    def clear_resolved(self):
        self.ctx.db.clear_resolved_issues()
        self.reload()

    def menu(self, pos):
        if not self.selected():
            return
        m = QMenu(self)
        m.addAction(tr("menu.play"), lambda: self._each(self.ctx.play, first=True))
        m.addAction(tr("menu.show_in_explorer"), lambda: self._each(open_in_explorer, first=True))
        m.addAction(tr("menu.reanalyse"), self.reanalyse)
        m.addSeparator()
        m.addAction(tr("menu.to_dupes_folder"), lambda: self.remove("quarantine"))
        m.addAction(tr("menu.trash"), lambda: self.remove("trash"))
        m.exec(self.table.viewport().mapToGlobal(pos))


# ---------------------------------------------------------------------------
class HistoryPage(QWidget):
    def __init__(self, ctx: Context):
        super().__init__()
        self.ctx = ctx
        lay = QVBoxLayout(self)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([tr("history.batch"), tr("history.when"), tr("history.count"),
                                              tr("history.actions")])
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        polish_view(self.table)
        split = GripSplitter(Qt.Vertical)
        split.addWidget(self.table)
        self.details = QTableWidget(0, 5)
        self.details.setHorizontalHeaderLabels([tr("col.action"), tr("col.source"), tr("col.destination"),
                                                tr("col.status"), tr("col.detail")])
        self.details.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.details.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.details.verticalHeader().setVisible(False)
        self.details.setEditTriggers(QTableWidget.NoEditTriggers)
        polish_view(self.details)
        split.addWidget(self.details)
        lay.addWidget(split, 1)
        act = QHBoxLayout()
        act.addWidget(QLabel(tr("history.undo_note")))
        act.addStretch(1)
        act.addWidget(_btn(tr("history.refresh"), self.reload))
        act.addWidget(_btn(tr("history.undo"), self.undo))
        lay.addLayout(act)
        self.table.itemSelectionChanged.connect(self.show_batch)
        self.details.setToolTip(tr("history.play_tip"))
        self.details.itemDoubleClicked.connect(self._play_entry)
        ctx.listeners.append(self.reload)
        self.reload()

    def reload(self):
        b = self.ctx.db.batches()
        self.table.setRowCount(len(b))
        for i, r in enumerate(b):
            self.table.setItem(i, 0, QTableWidgetItem(r["batch"]))
            self.table.setItem(i, 1, QTableWidgetItem(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r["at"]))))
            self.table.setItem(i, 2, QTableWidgetItem(str(r["n"])))
            self.table.setItem(i, 3, QTableWidgetItem(", ".join(tr("op." + a) for a in (r["actions"] or "").split(","))))

    def _batch(self) -> str | None:
        rows = self.table.selectionModel().selectedRows()
        return self.table.item(rows[0].row(), 0).text() if rows else None

    def show_batch(self):
        b = self._batch()
        entries = self.ctx.db.journal(b) if b else []
        self.details.setRowCount(len(entries))
        for i, e in enumerate(entries):
            for j, v in enumerate((tr("op." + e["action"]), e["src"], e["dst"], e["status"], e["detail"])):
                self.details.setItem(i, j, QTableWidgetItem("" if v is None else str(v)))

    def _play_entry(self, item):
        """The file where it is now: the destination, or the source if it stayed."""
        r = item.row()
        for col in (2, 1):
            it = self.details.item(r, col)
            if it and it.text() and os.path.isfile(it.text()):
                self.ctx.play(it.text())
                return

    def undo(self):
        b = self._batch()
        if not b:
            return
        plan = actions.undo_plan(self.ctx.db, b)
        if not plan.operations:
            info(self, tr("history.nothing_to_undo"))
            return
        run_plan(self, self.ctx, plan)
