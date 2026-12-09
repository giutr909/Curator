"""Screenshots for the user manual, in every language.

Builds a small fictional demo library (synthetic audio, invented artists) under
build/demo, analyses it with a throw-away settings folder and saves PNGs to
docs/images/<lang>/. Nothing of the user's own library or settings is used.

    python scripts/make_screenshots.py
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "build" / "demo" / "Music"
OUT = ROOT / "docs" / "images"
os.environ["CURATOR_HOME"] = tempfile.mkdtemp(prefix="curator-shots-")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.name == "nt":                       # the offscreen platform needs to be told where fonts are
    os.environ.setdefault("QT_QPA_FONTDIR", os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"))
sys.path.insert(0, str(ROOT / "src"))

RATE = 44100


def song(seed: int, seconds: float = 24.0, lowpass: float | None = None) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * RATE)) / RATE
    out = np.zeros_like(t)
    for start in np.arange(0, seconds, 0.4):
        f0 = 110 * 2 ** (rng.integers(0, 24) / 12)
        seg = (t >= start) & (t < start + 0.8)
        env = np.exp(-(t[seg] - start) * 3)
        for h, amp in ((1, 0.5), (2, 0.25), (3, 0.15), (5, 0.08), (8, 0.04)):
            out[seg] += amp * env * np.sin(2 * np.pi * f0 * h * t[seg])
    # cymbal-like noise bursts give energy up to the top of the spectrum
    noise = rng.standard_normal(len(t)) * 0.05
    noise *= (np.sin(2 * np.pi * 2 * t) > 0.6)
    out += noise + 0.004 * rng.standard_normal(len(t))
    out *= 0.6 + 0.4 * np.sin(2 * np.pi * t / seconds * 3) ** 2
    if lowpass:
        spec = np.fft.rfft(out)
        spec[np.fft.rfftfreq(len(out), 1 / RATE) > lowpass] = 0
        out = np.fft.irfft(spec, len(out))
    return (out / np.abs(out).max() * 0.85).astype(np.float32)


def write(path: Path, x: np.ndarray, **tags) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    stereo = np.stack([x, np.roll(x, 40) * 0.95], axis=1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(stereo, -1, 1) * 32767).astype("<i2").tobytes())
    from mutagen.id3 import TALB, TCON, TDRC, TIT2, TPE1, TPE2, TRCK, TXXX
    from mutagen.wave import WAVE
    f = WAVE(str(path))
    f.add_tags()
    frames = {"title": TIT2, "artist": TPE1, "albumartist": TPE2, "album": TALB, "genre": TCON,
              "year": TDRC, "track": TRCK}
    for k, v in tags.items():
        if k == "style":
            f.tags.add(TXXX(encoding=3, desc="STYLE", text=str(v)))
        else:
            f.tags.add(frames[k](encoding=3, text=str(v)))
    f.save()


def build_demo() -> None:
    if DEMO.exists():
        shutil.rmtree(DEMO)
    albums = [
        ("Aurora Vale", "Northern Lights", 2019, "Electronic", "Ambient", ["Polar Dawn", "Glass Fjord", "Quiet Ice", "Magnetic"]),
        ("Aurora Vale", "Tidal Hearts", 2022, "Electronic", "Downtempo", ["Low Tide", "Saltwater", "Harbour"]),
        ("The Night Owls", "Moonlit Avenue", 2015, "Rock", "Indie Rock", ["Streetlights", "Midnight Bus", "Neon Rain", "Last Call"]),
        ("Rio Sereno", "Brisa", 2008, "Jazz", "Bossa Nova", ["Manhã", "Areia", "Saudade Leve"]),
    ]
    seed = 1
    for artist, album, year, genre, style, titles in albums:
        folder = DEMO / artist / f"{album} ({year})"
        for i, title in enumerate(titles, 1):
            write(folder / f"{i:02} - {title}.wav", song(seed, lowpass=16000 if title == "Neon Rain" else None),
                  title=title, artist=artist, albumartist=artist, album=album, year=year, track=i, genre=genre,
                  style=style)
            seed += 1
    # a duplicate in a downloads folder, a misplaced track and a file with loose tags
    shutil.copy(DEMO / "Rio Sereno" / "Brisa (2008)" / "02 - Areia.wav", DEMO / "Downloads" / "areia (copy).wav") \
        if (DEMO / "Downloads").mkdir(parents=True, exist_ok=True) is None else None
    write(DEMO / "Aurora Vale" / "Northern Lights (2019)" / "Streetlights (live).wav", song(77),
          title="Streetlights (live)", artist="The Night Owls", albumartist="The Night Owls", album="Live Session",
          year=2016, track=1, genre="Rock")
    write(DEMO / "Downloads" / "track03.wav", song(91), title="Harbour Lights", artist="aurora vale")
    # a damaged file: valid header, truncated body
    good = DEMO / "Downloads" / "broken.wav"
    shutil.copy(DEMO / "Rio Sereno" / "Brisa (2008)" / "01 - Manhã.wav", good)
    data = good.read_bytes()
    good.write_bytes(data[: len(data) // 3] + os.urandom(4096))


def wait(app, cond, timeout=60.0):
    end = time.monotonic() + timeout
    while not cond() and time.monotonic() < end:
        app.processEvents()
        time.sleep(0.02)


def main() -> int:
    build_demo()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication, QGroupBox, QScrollArea

    from curator.core import duplicates, organizer
    from curator.core.db import Database
    from curator.core.paths import default_db_file
    from curator.core.scanner import scan
    from curator.core.settings import Settings
    from curator.i18n import LANGUAGES, set_language
    from curator.ui import pages
    from curator.ui.common import ConfirmDialog, apply_theme
    from curator.core import actions
    from curator.ui.dialogs import MetadataDialog, PropertiesDialog
    from curator.ui.main_window import MainWindow
    from curator.ui.spectrogram import compute

    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    apply_theme(app, "light")
    font = app.font()
    font.setPointSize(9)
    app.setFont(font)

    settings = Settings.load()
    settings.set("library.folders", [str(DEMO)])
    settings.set("terms_accepted", "1.0")
    settings.set("organize.duplicates_folder", str(DEMO.parent / "Duplicates"))
    db = Database(default_db_file())
    scan(db, settings, [str(DEMO)])
    for mod in (pages,):
        mod.info = lambda *a, **k: None
        mod.error = lambda parent, text: print("ERROR", text)

    for lang in LANGUAGES:
        set_language(lang)
        settings.set("language", lang)
        out = OUT / lang
        out.mkdir(parents=True, exist_ok=True)
        win = MainWindow(pages.Context(db, settings))
        win.tray = None
        win.resize(1280, 820)
        win.settings_page.save = lambda: None

        def shot(widget, name):
            widget.grab().save(str(out / f"{name}.png"))

        lib = win.library
        wait(app, lambda: lib.model.rowCount() > 0)          # the list loads in the background
        rows = {t["title"]: r for r, t in enumerate(lib.model.rows)}
        lib.table.sortByColumn(0, Qt.AscendingOrder)

        def select(title):
            src = lib.model.index(rows[title], 0)
            lib.table.selectRow(lib.proxy.mapFromSource(src).row())
            wait(app, lambda: lib._current is not None and lib._current["title"] == title)   # debounced

        select("Glass Fjord")
        lib.wave.set_position(0.37)
        shot(win, "library")
        # expanded list with filters
        win.expand_action.setChecked(True)
        chip = lib.filters.add("genre")
        chip.value.setEditText("Electronic")
        st = lib.filters.add("sample_rate")
        st.op.setCurrentIndex(st.op.findData("ge"))
        st.value.setEditText("44.1")
        wait(app, lambda: lib.proxy.rowCount() < lib.model.rowCount())
        shot(win, "library_filters")
        lib.filters.clear()
        win.expand_action.setChecked(False)
        # dark theme
        win.set_theme("dark", save=False)
        app.processEvents()
        shot(win, "library_dark")
        win.set_theme("light", save=False)
        app.processEvents()
        select("Neon Rain")
        lib.tabs.setCurrentWidget(lib.spectro)
        t = db.track(win.ctx.selected_ids[0])
        lib.spectro._wanted = None
        lib.spectro.cutoff = t.get("spectral_cutoff_hz")
        lib.spectro._set(*compute(t["path"], t.get("sample_rate"), t.get("duration"), None))
        shot(win, "library_spectrogram")
        lib.tabs.setCurrentWidget(lib.info)
        from PySide6.QtWidgets import QTextBrowser
        tb = QTextBrowser()
        from curator.i18n import tr
        from curator.ui.dialogs import lossy_explanation
        tb.setHtml(f"<h4>{t['title']} — {tr('detail.lossy_check')}</h4>" + lossy_explanation(t)
                   + f"<p style='color:gray'>{tr('metric.how')}</p>")
        tb.resize(760, 330)
        shot(tb, "lossy_check")

        d = PropertiesDialog(t, db.online(t["id"]), win)
        d.resize(760, 560)
        shot(d, "properties")
        select("Streetlights")
        md = MetadataDialog([db.track(win.ctx.selected_ids[0])], settings, db, win)
        md.resize(680, 760)
        shot(md, "metadata")

        win.tabs.setCurrentWidget(win.dupes)
        win.dupes._found(duplicates.find_duplicates(db, settings))
        shot(win, "duplicates")

        org = win.organize_page
        win.tabs.setCurrentWidget(org)
        org.in_place.setChecked(True)
        org.plan = None
        org.run_auto()
        wait(app, lambda: org.isEnabled() and org.plan is not None)
        shot(win, "organize_auto")
        org.modes.setCurrentIndex(1)
        for f, c in org.mis_fields.items():
            c.setChecked(f in ("artist", "album", "genre"))
        org.plan = None
        org.run_misplaced()
        wait(app, lambda: org.plan is not None)
        shot(win, "organize_misplaced")
        org.modes.setCurrentIndex(2)
        org.diagnosis = organizer.diagnose(db, settings)
        org._show_diagnosis(org.diagnosis)
        org.diag_tree.topLevelItem(0).setExpanded(True)
        org.show_plan(organizer.Plan())
        shot(win, "organize_diagnosis")
        org.modes.setCurrentIndex(3)
        org.man_src.setText(str(DEMO / "Downloads"))
        org.man_dst.setText(str(DEMO / "Inbox"))
        org.run_manual()
        wait(app, lambda: org.isEnabled() and org.plan is not None and org.plan.title == "manual")
        shot(win, "organize_manual")

        win.tabs.setCurrentWidget(win.online)
        win.online.scope.r_folder.setChecked(True)
        win.online.scope.folder.setEditText(str(DEMO / "Aurora Vale"))
        # illustrative results for the fictional demo library (no network is used)
        from curator.online.lookup import Report, confront
        demo = []
        for tr_ in [t for t in db.tracks(light=True) if t.get("artist") == "Aurora Vale"][:3]:
            local = {**tr_, "genre": None if tr_.get("track_no") in (1, 2) else tr_.get("genre")}
            c = [{"source": "musicbrainz", "score": 0.95, "title": tr_.get("title"), "artist": tr_.get("artist"),
                  "album": tr_.get("album"), "year": tr_.get("year"),
                  "genre": "Ambient" if tr_.get("track_no") == 1 else None}]
            demo.append((local, Report(tr_["id"], confront(local, c), c, None, [])))
        win.online.show(demo)
        shot(win, "online")

        win.tabs.setCurrentWidget(win.issues)
        win.issues.reload()
        shot(win, "issues")

        win.tabs.setCurrentWidget(win.settings_page)
        shot(win, "settings")
        for box in win.settings_page.findChildren(QGroupBox):
            if box.title() in (__import__("curator.i18n", fromlist=["tr"]).tr("settings.online"),):
                box.resize(box.sizeHint().width() + 200, box.sizeHint().height())
                shot(box, "settings_online")

        plan = organizer.duplicates_plan(duplicates.find_duplicates(db, settings), settings, "trash")
        from curator.core import pin
        if not pin.is_set(settings):
            pin.set_pin(settings, "0000")              # demo profile only: shows the PIN field
        cd = ConfirmDialog(actions.summarize(plan), win, settings)
        cd.resize(860, 420)
        shot(cd, "confirm")
        win.close()
        print("saved", out)
    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
