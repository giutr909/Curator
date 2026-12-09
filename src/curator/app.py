"""GUI entry point."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal

from curator import APP_NAME

TERMS_VERSION = "1.0"


def _resource(name: str) -> Path | None:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    for cand in (base / name, base / "docs" / name):
        if cand.is_file():
            return cand
    return None


def _terms_dialog_cls():
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QTextBrowser, QVBoxLayout

    from curator.i18n import tr

    class TermsDialog(QDialog):
        def __init__(self, parent=None, accept_mode: bool = True):
            super().__init__(parent)
            self.setWindowTitle(tr("terms.title"))
            self.resize(820, 640)
            lay = QVBoxLayout(self)
            view = QTextBrowser()
            view.setOpenExternalLinks(True)
            p = _resource("TERMS_OF_USE.md")
            view.setMarkdown(p.read_text(encoding="utf-8") if p else tr("terms.missing"))
            lay.addWidget(view)
            if accept_mode:
                bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
                bb.button(QDialogButtonBox.Ok).setText(tr("terms.accept"))
                bb.button(QDialogButtonBox.Cancel).setText(tr("terms.decline"))
            else:
                bb = QDialogButtonBox(QDialogButtonBox.Close)
            bb.accepted.connect(self.accept)
            bb.rejected.connect(self.reject)
            lay.addWidget(bb)

    return TermsDialog


def __getattr__(name):  # lazy so the CLI never imports Qt
    if name == "TermsDialog":
        return _terms_dialog_cls()
    raise AttributeError(name)


def main() -> int:
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from curator.core.db import Database
    from curator.core.paths import default_db_file
    from curator.core.settings import Settings
    from curator.i18n import set_language
    from curator.ui.main_window import MainWindow
    from curator.ui.pages import Context

    from curator.core import safety

    safety.enable_crash_log()
    settings = Settings.load()
    set_language(settings.get("language"))
    app = QApplication(sys.argv)
    _install_error_dialog()
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    from curator.ui.common import apply_theme
    apply_theme(app, settings.get("ui.theme") or "system")
    app.setQuitOnLastWindowClosed(False)   # closing the window keeps Curator in the tray
    icon = _resource("curator.png") or Path(__file__).parent / "assets" / "curator.png"
    if icon.is_file():
        app.setWindowIcon(QIcon(str(icon)))

    if settings.get("terms_accepted") != TERMS_VERSION:
        if _terms_dialog_cls()(accept_mode=True).exec() != 1:
            return 0
        settings.set("terms_accepted", TERMS_VERSION)
        settings.save()

    db_file = default_db_file()
    db = _open_catalog(db_file)
    if db is None:
        return 1
    marker = db_file.with_name("running.lock")
    try:
        marker.write_text(str(os.getpid()), encoding="utf-8")
    except OSError:
        pass
    safety.backup_in_background(db_file)
    win = MainWindow(Context(db, settings))
    win.show()
    QTimer.singleShot(400, lambda: _offer_resume(win))
    QTimer.singleShot(3000, win.library.start_watcher)       # detect files added to the library folders
    code = app.exec()
    db.close()
    try:
        marker.unlink()                     # clean exit
    except OSError:
        pass
    return code


class _ErrorBridge(QObject):
    """Shows unexpected errors from any thread on the GUI thread, at most one
    dialog every few seconds, and keeps Curator running."""
    show = Signal(str, str)

    def __init__(self):
        super().__init__()
        self._last = 0.0
        self.show.connect(self._show)

    def _show(self, msg: str, log: str):
        import time
        from PySide6.QtWidgets import QMessageBox
        from curator.i18n import tr
        if time.monotonic() - self._last < 5:
            return
        self._last = time.monotonic()
        QMessageBox.warning(None, APP_NAME, tr("crash.error", msg=msg[:500], log=log))


_bridge = None


def _install_error_dialog() -> None:
    global _bridge
    from curator.core import safety
    _bridge = _ErrorBridge()
    safety.install_excepthook(lambda msg, path: _bridge.show.emit(msg, str(path)))


def _open_catalog(db_file: Path):
    """Open the catalogue; after an unclean exit check it and, if damaged,
    offer the latest backup."""
    import sqlite3
    from PySide6.QtWidgets import QMessageBox
    from curator.core import safety
    from curator.core.db import Database
    from curator.i18n import tr

    crashed = db_file.with_name("running.lock").exists()
    damaged = crashed and db_file.exists() and not safety.catalog_is_healthy(db_file)
    for attempt in range(2):
        if not damaged:
            try:
                return Database(db_file)
            except sqlite3.DatabaseError:
                safety.log_exception("open catalogue")
        if attempt:
            break
        if safety.backups():
            if QMessageBox.question(None, APP_NAME, tr("crash.catalog_damaged_restore")) != QMessageBox.Yes:
                return None
            safety.restore_latest(db_file)
        else:
            QMessageBox.warning(None, APP_NAME, tr("crash.catalog_damaged_new"))
            os.replace(db_file, db_file.with_suffix(".damaged"))
        damaged = False
    QMessageBox.critical(None, APP_NAME, tr("crash.catalog_unusable", path=str(db_file)))
    return None


def _offer_resume(win) -> None:
    from PySide6.QtWidgets import QMessageBox
    from curator.core import safety
    from curator.i18n import tr
    sess = safety.interrupted_session()
    if not sess:
        return
    win.restore()
    text = tr("crash.resume", done=sess.get("done", 0), total=sess.get("total", 0))
    if QMessageBox.question(win, APP_NAME, text) == QMessageBox.Yes:
        targets = [t for t in sess["targets"] if os.path.exists(t)]
        if targets:
            win.tabs.setCurrentWidget(win.library)
            # incremental: files already written by the interrupted session are skipped
            win.library.start_scan(False, targets)
            return
    safety.discard_session()


if __name__ == "__main__":
    sys.exit(main())
