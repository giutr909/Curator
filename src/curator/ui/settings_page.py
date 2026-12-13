"""Settings page: every option as a form."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QPushButton, QScrollArea, QSpinBox, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from curator.core import exchange
from curator.core.paths import find_tool
from curator.i18n import LANGUAGES, tr
from curator.ui.common import error, info


class ReplaceTable(QWidget):
    """Edits ``organize.replace_chars``: character → replacement, one per row."""

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels([tr("settings.replace_char"), tr("settings.replace_with")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setMinimumHeight(140)
        self.table.setMaximumHeight(220)
        lay.addWidget(self.table)
        row = QHBoxLayout()
        add = QPushButton(tr("settings.replace_add"))
        add.clicked.connect(lambda: self._add_row("", ""))
        row.addWidget(add)
        rem = QPushButton(tr("settings.replace_remove"))
        rem.clicked.connect(self._remove_rows)
        row.addWidget(rem)
        row.addStretch(1)
        lay.addLayout(row)

    def _add_row(self, bad: str, good: str):
        r = self.table.rowCount()
        self.table.insertRow(r)
        self.table.setItem(r, 0, QTableWidgetItem(bad))
        self.table.setItem(r, 1, QTableWidgetItem(good))

    def _remove_rows(self):
        for r in sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True):
            self.table.removeRow(r)

    def set_value(self, value) -> None:
        self.table.setRowCount(0)
        for bad, good in (value or {}).items():
            self._add_row(str(bad), str(good))

    def value(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for r in range(self.table.rowCount()):
            bad = self.table.item(r, 0).text() if self.table.item(r, 0) else ""
            good = self.table.item(r, 1).text() if self.table.item(r, 1) else ""
            if bad:
                out[bad] = good
        return out


class SettingsPage(QWidget):
    def __init__(self, ctx, on_saved=None):
        super().__init__()
        self.ctx = ctx
        self.on_saved = on_saved
        self.fields: dict[str, QWidget] = {}
        lay = QVBoxLayout(self)
        form_host = QWidget()
        fl = QVBoxLayout(form_host)
        fl.addWidget(self._general())
        fl.addWidget(self._analysis())
        fl.addWidget(self._dupes())
        fl.addWidget(self._organize())
        fl.addWidget(self._online())
        fl.addWidget(self._security())
        fl.addWidget(self._tools())
        fl.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(form_host)
        lay.addWidget(scroll, 1)

        bar = QHBoxLayout()
        b = QPushButton(tr("settings.export"))
        b.clicked.connect(self.export)
        bar.addWidget(b)
        b = QPushButton(tr("settings.import"))
        b.clicked.connect(self.import_)
        bar.addWidget(b)
        b = QPushButton(tr("settings.export_library"))
        b.clicked.connect(self.export_library)
        bar.addWidget(b)
        b = QPushButton(tr("settings.import_library"))
        b.clicked.connect(self.import_library)
        bar.addWidget(b)
        bar.addStretch(1)
        b = QPushButton(tr("settings.save"))
        b.setDefault(True)
        b.clicked.connect(self.save)
        bar.addWidget(b)
        lay.addLayout(bar)
        self.load()

    # -- building ----------------------------------------------------------
    def _box(self, title: str) -> tuple[QGroupBox, QFormLayout]:
        g = QGroupBox(title)
        return g, QFormLayout(g)

    def _add(self, form: QFormLayout, key: str, widget: QWidget, label: str | None = None) -> None:
        self.fields[key] = widget
        if isinstance(widget, QCheckBox):
            widget.setText(label or tr("set." + key))
            form.addRow("", widget)
        else:
            form.addRow(label or tr("set." + key), widget)

    def _path(self, form, key, folder=True):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        e = QLineEdit()
        h.addWidget(e, 1)
        b = QPushButton("…")
        b.clicked.connect(lambda: self._pick(e, folder))
        h.addWidget(b)
        self.fields[key] = e
        form.addRow(tr("set." + key), w)

    def _pick(self, edit: QLineEdit, folder: bool):
        if folder:
            d = QFileDialog.getExistingDirectory(self)
        else:
            d, _ = QFileDialog.getOpenFileName(self, "", "", "*.exe" if os.name == "nt" else "*")
        if d:
            edit.setText(os.path.normpath(d))

    def _combo(self, items: dict[str, str]) -> QComboBox:
        c = QComboBox()
        for k, v in items.items():
            c.addItem(v, k)
        return c

    def _general(self):
        g, f = self._box(tr("settings.general"))
        self._add(f, "language", self._combo({"": tr("settings.system_language"), **LANGUAGES}))
        sp = QSpinBox()
        sp.setRange(0, 32)
        sp.setSpecialValueText(tr("settings.auto"))
        self._add(f, "library.workers", sp)
        self._add(f, "library.follow_symlinks", QCheckBox())
        self._add(f, "ui.theme", self._combo({"system": tr("theme.system"), "light": tr("theme.light"),
                                              "dark": tr("theme.dark")}))
        self._add(f, "ui.close_to_tray", QCheckBox())
        self._add(f, "ui.play_follows_selection", QCheckBox())
        self._add(f, "library.watch", QCheckBox())
        wi = QSpinBox()
        wi.setRange(5, 3600)
        wi.setSuffix(" s")
        self._add(f, "library.watch_interval_s", wi)
        self._add(f, "library.extensions", QLineEdit())
        self._add(f, "library.exclude_patterns", QLineEdit())
        return g

    def _analysis(self):
        g, f = self._box(tr("settings.analysis"))
        for k in ("audio_hash", "fingerprint", "waveform", "spectral_check"):
            self._add(f, f"analysis.{k}", QCheckBox())
        sp = QSpinBox()
        sp.setRange(15, 900)
        self._add(f, "analysis.fingerprint_seconds", sp)
        self._add(f, "analysis.performance", self._combo({"balanced": tr("settings.perf_balanced"),
                                                          "high": tr("settings.perf_high")}))
        wp = QSpinBox()
        wp.setRange(200, 8000)
        wp.setSingleStep(100)
        self._add(f, "analysis.waveform_points", wp)
        return g

    def _dupes(self):
        g, f = self._box(tr("settings.duplicates"))
        for k in ("match_file_hash", "match_audio_hash", "match_fingerprint", "match_metadata"):
            self._add(f, f"duplicates.{k}", QCheckBox())
        for k, lo, hi, step in (("fingerprint_threshold", 0.5, 1.0, 0.01), ("metadata_threshold", 0.5, 1.0, 0.01),
                                ("duration_tolerance_s", 0.0, 60.0, 0.5)):
            d = QDoubleSpinBox()
            d.setRange(lo, hi)
            d.setSingleStep(step)
            d.setDecimals(2)
            self._add(f, f"duplicates.{k}", d)
        self._add(f, "duplicates.keep_preference", QLineEdit())
        kp = QLabel(tr("settings.keep_preference_help"))
        kp.setWordWrap(True)
        f.addRow("", kp)
        self._add(f, "duplicates.keep_complete_albums", QCheckBox())
        mt = QSpinBox()
        mt.setRange(2, 50)
        self._add(f, "duplicates.album_min_tracks", mt)
        return g

    def _organize(self):
        g, f = self._box(tr("settings.organize"))
        self._path(f, "organize.destination")
        self._path(f, "organize.duplicates_folder")
        self._add(f, "organize.delete_mode", self._combo({
            "recycle": tr("delete_mode.recycle"), "quarantine": tr("delete_mode.quarantine"),
            "permanent": tr("delete_mode.permanent")}))
        self._add(f, "organize.pattern", QLineEdit())
        self._add(f, "organize.compilation_pattern", QLineEdit())
        self._add(f, "organize.unknown_value", QLineEdit())
        self._add(f, "organize.move_companions", QCheckBox())
        self._add(f, "organize.remove_empty_folders", QCheckBox())
        mc = QSpinBox()
        mc.setRange(20, 255)
        self._add(f, "organize.max_component_length", mc)
        self._add(f, "organize.replace_chars", ReplaceTable())
        f.addRow("", QLabel(tr("organize.pattern_help")))
        return g

    def _online(self):
        g, f = self._box(tr("settings.online"))
        lbl = QLabel(tr("settings.online_privacy"))
        lbl.setWordWrap(True)
        f.addRow(lbl)
        self._add(f, "online.enabled", QCheckBox())
        for k in ("musicbrainz", "acoustid", "coverartarchive", "discogs", "wikipedia"):
            self._add(f, f"online.{k}", QCheckBox())
        key = QLineEdit()
        key.setEchoMode(QLineEdit.Password)
        self._add(f, "online.acoustid_key", key)
        tok = QLineEdit()
        tok.setEchoMode(QLineEdit.Password)
        self._add(f, "online.discogs_token", tok)
        self._add(f, "online.wikipedia_language", self._combo({"auto": tr("settings.system_language"),
                                                               "pt": "pt", "en": "en", "es": "es"}))
        sp = QSpinBox()
        sp.setRange(0, 365)
        self._add(f, "online.cache_days", sp)
        to = QSpinBox()
        to.setRange(3, 120)
        to.setSuffix(" s")
        self._add(f, "online.timeout_s", to)
        return g

    def _security(self):
        from curator.core import pin
        g, f = self._box(tr("settings.security"))
        self._add(f, "security.pin_scope", self._combo({
            "trash_and_delete": tr("settings.pin_trash_and_delete"),
            "delete": tr("settings.pin_delete_only"),
            "off": tr("settings.pin_off")}))
        row = QHBoxLayout()
        self.pin_state = QLabel()
        row.addWidget(self.pin_state, 1)
        b = QPushButton(tr("pin.title_reset"))
        b.setToolTip(tr("pin.reset_note"))
        b.clicked.connect(self._reset_pin)
        row.addWidget(b)
        f.addRow(tr("settings.pin"), row)
        note = QLabel(tr("settings.pin_note"))
        note.setWordWrap(True)
        f.addRow("", note)
        row2 = QHBoxLayout()
        for text, slot in ((tr("settings.open_backups"), self._open_backups),
                           (tr("settings.open_logs"), self._open_logs)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row2.addWidget(b)
        row2.addStretch(1)
        f.addRow(tr("settings.safety"), row2)
        note2 = QLabel(tr("settings.safety_note"))
        note2.setWordWrap(True)
        f.addRow("", note2)
        self._pin_state()
        return g

    def _pin_state(self):
        from curator.core import pin
        self.pin_state.setText(tr("settings.pin_set") if pin.is_set(self.ctx.settings) else tr("settings.pin_unset"))

    def _reset_pin(self):
        from curator.ui.common import PinDialog
        from curator.core import pin
        if PinDialog(self.ctx.settings, self, first=not pin.is_set(self.ctx.settings)).exec():
            self._pin_state()

    def _open_backups(self):
        from curator.core import safety
        os.startfile(str(safety.backup_dir()))  # type: ignore[attr-defined]

    def _open_logs(self):
        from curator.core import safety
        os.startfile(str(safety.log_dir()))  # type: ignore[attr-defined]

    def _tools(self):
        g, f = self._box(tr("settings.tools"))
        for k in ("ffmpeg", "ffprobe", "fpcalc"):
            self._path(f, f"tools.{k}", folder=False)
        found = ", ".join(f"{k}: {find_tool(k, self.ctx.settings.get('tools.' + k, '')) or tr('settings.not_found')}"
                          for k in ("ffmpeg", "ffprobe", "fpcalc"))
        lbl = QLabel(found)
        lbl.setWordWrap(True)
        f.addRow(lbl)
        return g

    # -- data --------------------------------------------------------------
    def load(self):
        s = self.ctx.settings
        for key, w in self.fields.items():
            v = s.get(key)
            if isinstance(w, ReplaceTable):
                w.set_value(v)
            elif isinstance(w, QCheckBox):
                w.setChecked(bool(v))
            elif isinstance(w, QComboBox):
                w.setCurrentIndex(max(0, w.findData(v if v is not None else "")))
            elif isinstance(w, (QSpinBox, QDoubleSpinBox)):
                w.setValue(v or 0)
            elif isinstance(w, QLineEdit):
                w.setText(", ".join(v) if isinstance(v, list) else str(v or ""))

    def _from_form(self):
        s = self.ctx.settings
        for key, w in self.fields.items():
            if isinstance(w, ReplaceTable):
                s.set(key, w.value())
            elif isinstance(w, QCheckBox):
                s.set(key, w.isChecked())
            elif isinstance(w, QComboBox):
                s.set(key, w.currentData())
            elif isinstance(w, (QSpinBox, QDoubleSpinBox)):
                s.set(key, w.value())
            elif isinstance(w, QLineEdit):
                txt = w.text().strip()
                s.set(key, [x.strip() for x in txt.split(",") if x.strip()]
                       if isinstance(s.get(key), list) else txt)

    def save(self):
        old_lang = self.ctx.settings.get("language")
        self._from_form()
        self.ctx.settings.save()
        msg = tr("settings.saved")
        if self.ctx.settings.get("language") != old_lang:
            msg += "\n" + tr("settings.restart_language")
        info(self, msg)
        win = self.window()
        if hasattr(win, "set_theme"):
            win.set_theme(self.ctx.settings.get("ui.theme") or "system", save=False)
        if self.on_saved:
            self.on_saved()

    def export(self):
        f, _ = QFileDialog.getSaveFileName(self, tr("settings.export"), "curator-settings.json", "JSON (*.json)")
        if f:
            exchange.export_settings(self.ctx.settings, Path(f))

    def import_(self):
        f, _ = QFileDialog.getOpenFileName(self, tr("settings.import"), "", "JSON (*.json)")
        if f:
            try:
                exchange.import_settings(self.ctx.settings, Path(f))
            except (ValueError, OSError) as exc:
                error(self, str(exc))
                return
            self.load()
            info(self, tr("settings.imported"))

    def export_library(self):
        f, _ = QFileDialog.getSaveFileName(self, tr("settings.export_library"), "curator-library.json",
                                           "JSON (*.json);;CSV (*.csv)")
        if not f:
            return
        n = exchange.export_csv(self.ctx.db, Path(f)) if f.lower().endswith(".csv") \
            else exchange.export_library(self.ctx.db, Path(f), include_waveform=True)
        info(self, tr("export.done", n=n, path=f))

    def import_library(self):
        f, _ = QFileDialog.getOpenFileName(self, tr("settings.import_library"), "", "JSON (*.json)")
        if not f:
            return
        try:
            n = exchange.import_library(self.ctx.db, Path(f))
        except (ValueError, OSError) as exc:
            error(self, str(exc))
            return
        info(self, tr("import.done", n=n))
        self.ctx.library_changed()
