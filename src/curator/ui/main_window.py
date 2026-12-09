"""Main window."""

from __future__ import annotations

from PySide6.QtCore import QUrl
from PySide6.QtGui import QAction, QActionGroup, QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QApplication, QFrame, QLabel, QMainWindow, QMenu, QMessageBox, QProgressBar, QSystemTrayIcon, QTabWidget,
    QVBoxLayout, QWidget,
)

from curator import APP_NAME, PROJECT_URL, __version__
from curator.i18n import tr
from curator.ui.organize_page import OrganizePage
from curator.ui.player import PlayerBar
from curator.ui.pages import Context, DuplicatesPage, HistoryPage, IssuesPage, LibraryPage, OnlinePage
from curator.ui.settings_page import SettingsPage


class MainWindow(QMainWindow):
    def __init__(self, ctx: Context):
        super().__init__()
        self.ctx = ctx
        self.setWindowTitle(f"{APP_NAME} {__version__}")
        self.resize(1360, 860)
        self.tabs = QTabWidget()
        # one player for every tab (except Settings): compare duplicates, check moves…
        ctx.player = PlayerBar(ctx.settings)
        self.library = LibraryPage(ctx)
        self.dupes = DuplicatesPage(ctx)
        self.organize_page = OrganizePage(ctx)
        self.online = OnlinePage(ctx)
        self.issues = IssuesPage(ctx)
        self.history = HistoryPage(ctx)
        self.settings_page = SettingsPage(ctx, on_saved=self.online.refresh_note)
        for w, key in ((self.library, "tab.library"), (self.dupes, "tab.duplicates"),
                       (self.organize_page, "tab.organize"), (self.online, "tab.online"),
                       (self.issues, "tab.issues"), (self.history, "tab.history"),
                       (self.settings_page, "tab.settings")):
            self.tabs.addTab(w, tr(key))
        central = QWidget()
        cl = QVBoxLayout(central)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(2)
        cl.addWidget(self.tabs, 1)
        self.player_box = QFrame()
        self.player_box.setFrameShape(QFrame.StyledPanel)
        pl = QVBoxLayout(self.player_box)
        pl.setContentsMargins(6, 3, 6, 3)
        pl.addWidget(ctx.player)
        cl.addWidget(self.player_box)
        self.setCentralWidget(central)
        self.tabs.currentChanged.connect(
            lambda *_: self.player_box.setVisible(self.tabs.currentWidget() is not self.settings_page))

        self.bar = QProgressBar()
        self.bar.setMaximumWidth(320)
        self.bar.setVisible(False)
        self.statusBar().addPermanentWidget(self.bar)
        self.status_label = QLabel()
        self.statusBar().addWidget(self.status_label, 1)
        self.statusBar().showMessage(tr("status.tracks", n=ctx.db.count()))

        view = self.menuBar().addMenu(tr("menu.view"))
        self.expand_action = QAction(tr("library.expand_menu"), self, checkable=True)
        self.expand_action.setShortcut("F11")
        self.expand_action.setChecked(bool(ctx.settings.get("ui.library_expanded")))
        self.expand_action.toggled.connect(self._expand)
        view.addAction(self.expand_action)
        theme_menu = view.addMenu(tr("menu.theme"))
        group = QActionGroup(self)
        self.theme_actions = {}
        for key in ("system", "light", "dark"):
            a = QAction(tr("theme." + key), self, checkable=True)
            a.setChecked((ctx.settings.get("ui.theme") or "system") == key)
            a.triggered.connect(lambda _=False, k=key: self.set_theme(k))
            group.addAction(a)
            theme_menu.addAction(a)
            self.theme_actions[key] = a
        help_menu = self.menuBar().addMenu(tr("menu.help"))
        for text, slot in ((tr("menu.manual"), self.open_manual),
                           (tr("menu.guide"), lambda: QDesktopServices.openUrl(QUrl(PROJECT_URL + "#readme"))),
                           (tr("menu.terms"), self.show_terms),
                           (tr("menu.about"), self.about)):
            a = QAction(text, self)
            a.triggered.connect(slot)
            help_menu.addAction(a)
        self._quitting = False
        self._setup_tray()

    # -- system tray ---------------------------------------------------------
    def _setup_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        icon = QApplication.windowIcon()
        self.tray = QSystemTrayIcon(icon if not icon.isNull() else QIcon(), self)
        self.tray.setToolTip(APP_NAME)
        menu = QMenu(self)
        menu.addAction(tr("tray.open"), self.restore)
        menu.addAction(tr("library.scan"), lambda: (self.restore(), self.library.start_scan(False)))
        self.tray_stop = menu.addAction(tr("library.stop"), self.library.stop_scan)
        menu.addSeparator()
        menu.addAction(tr("tray.quit"), self.quit_app)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

    def _tray_activated(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.restore()

    def restore(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def notify(self, text: str):
        """Balloon message when the window is hidden in the tray."""
        if self.tray and not self.isVisible():
            self.tray.showMessage(APP_NAME, text, QSystemTrayIcon.Information, 8000)

    def closeEvent(self, event):
        s = self.ctx.settings
        if not self._quitting and self.tray and s.get("ui.close_to_tray", True):
            event.ignore()
            self.hide()
            if not s.get("ui.tray_notice_shown"):
                self.tray.showMessage(APP_NAME, tr("tray.still_running"), QSystemTrayIcon.Information, 8000)
                s.set("ui.tray_notice_shown", True)
                s.save()
            return
        if getattr(self.library, "_scanning", False):
            if QMessageBox.question(self, APP_NAME, tr("tray.quit_while_scanning")) != QMessageBox.Yes:
                self._quitting = False
                event.ignore()
                return
            self.library.cancel.set()
        self.library.stop_watcher()
        self.library.player.shutdown()
        if self.tray:
            self.tray.hide()
        event.accept()
        QApplication.quit()

    def quit_app(self):
        self._quitting = True
        self.restore() if getattr(self.library, "_scanning", False) else None
        self.close()

    def show_progress(self, done: int, total: int, msg: str) -> None:
        """total > 0: determinate; total < 0: busy; total == 0: hide."""
        tray = getattr(self, "tray", None)
        if total == 0:
            self.bar.setVisible(False)
            self.status_label.clear()
            if tray:
                tray.setToolTip(APP_NAME)
            return
        self.statusBar().clearMessage()     # temporary messages would overlap the progress text
        self.bar.setVisible(True)
        if total < 0:
            self.bar.setRange(0, 0)
        else:
            self.bar.setRange(0, total)
            self.bar.setValue(done)
        self.status_label.setText(msg)
        if tray:
            pct = f" — {done * 100 // total}% ({done}/{total})" if total > 0 else ""
            tray.setToolTip(f"{APP_NAME}{pct}\n{msg}"[:120])

    def _expand(self, on: bool):
        if on:
            self.tabs.setCurrentWidget(self.library)
        self.library.set_expanded(on)

    def set_theme(self, theme: str, save: bool = True) -> None:
        from curator.ui.common import apply_theme
        apply_theme(QApplication.instance(), theme)
        if theme in self.theme_actions:
            self.theme_actions[theme].setChecked(True)
        self.library.model.refresh_colors()
        if save:
            self.ctx.settings.set("ui.theme", theme)
            self.ctx.settings.save()
            self.settings_page.load()

    # actions requested from the library context menu
    def find_dupes_of(self, ids):
        self.tabs.setCurrentWidget(self.dupes)
        self.dupes.find(ids)

    def lookup(self, ids):
        self.tabs.setCurrentWidget(self.online)
        self.online.lookup(ids)

    def organize(self, ids):
        self.tabs.setCurrentWidget(self.organize_page)
        self.organize_page.preview(ids)

    def show_in_library(self, ids):
        self.tabs.setCurrentWidget(self.library)
        self.library.search.clear()
        self.library.select_ids(ids)

    def open_manual(self):
        """The manual in the interface language: the local copy when installed
        with it, otherwise the project page."""
        import sys
        from pathlib import Path
        from curator.i18n import current
        lang = current()
        base = Path(getattr(sys, "_MEIPASS", "")) if getattr(sys, "frozen", False) else             Path(__file__).resolve().parents[3]
        for cand in (base / "docs" / lang / "MANUAL.html", base.parent / "docs" / lang / "MANUAL.html"):
            if cand.is_file():
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(cand)))
                return
        QDesktopServices.openUrl(QUrl(f"{PROJECT_URL}/blob/main/docs/{lang}/MANUAL.md"))

    def show_terms(self):
        from curator.app import TermsDialog
        TermsDialog(self, accept_mode=False).exec()

    def about(self):
        QMessageBox.about(self, APP_NAME, tr("about.text", version=__version__, url=PROJECT_URL))
