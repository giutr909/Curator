# Architecture — Curator

🇧🇷 [Português](../pt-BR/ARQUITETURA.md) · 🇺🇸 English · 🇪🇸 [Español](../es/ARQUITECTURA.md)

```
src/curator/
  core/            no Qt, no network — usable from GUI, CLI and tests
    settings.py    every option, JSON file, defaults merged with user values
    db.py          SQLite catalogue (tracks, online, http_cache, journal), WAL mode,
                   one connection per thread (workers call release_thread())
    paths.py       data, cache and log folders (installed, portable, CURATOR_HOME)
    probe.py       tags + technical properties (mutagen; ffprobe fallback)
    audio.py       decoding (WAV native, others via ffmpeg process), audio hash,
                   chroma32 fingerprint, similarity, waveform, spectral cut-off
    quality.py     0-100 quality score
    scanner.py     folder walk, incremental analysis, thread pool
    duplicates.py  four-level duplicate grouping, keeper choice
    organizer.py   path patterns, organise / misplaced / duplicates plans
    actions.py     the only module that changes files; consent + journal + undo
    tagger.py      tag and cover writing (called only by actions.py)
    exchange.py    JSON / CSV export and import
    safety.py      resumable analysis sessions, crash-loop skip list, catalogue
                   integrity check, daily backups, error log
    keystore.py    API keys encrypted at rest (Windows DPAPI); secrets redacted from logs
    pin.py         4-digit deletion PIN (salted hash; redefinable without the old one)
    watcher.py     polls the library folders for added / removed files
  online/
    http.py        HTTPS-only to trusted hosts (redirects checked), size limits,
                   rate limit per host, SQLite cache, app-only User-Agent
    sources.py     MusicBrainz, AcoustID, Discogs, Wikipedia
    lookup.py      orchestration and confrontation of answers vs local tags
  ui/              PySide6 (Qt 6) widgets
    main_window.py tabs, menus (View: expanded list, theme), the shared player
    pages.py       Library, Duplicates, Online check, Issues, History
    organize_page.py, settings_page.py, dialogs.py
    models.py      track table model, sort/filter proxy
    filters.py     filter chips and the field:value search syntax
    player.py      player bar (QtMultimedia; ffmpeg conversion for other formats)
    spectrogram.py spectrogram computation and view
    common.py      shared widgets (waveform, background tasks), light/dark theme
  i18n/            en.json, pt-BR.json, es.json
  cli.py           command line
  app.py           GUI entry, terms acceptance
```

## Principles

1. **Proposal, then consent, then action.** Every change is first an `Operation` inside a `Plan`. `actions.apply_plan` requires a `confirm` callback, calls it with the exact list of operations immediately before running, and does nothing if it returns false. The GUI shows `ConfirmDialog`; the CLI requires a typed word and refuses without an interactive terminal. There is no bypass flag.
2. **Reversible by default.** Moves and tag edits are journaled with enough data to reverse them. Default removal goes to the Recycle Bin or to a duplicates folder.
3. **Core independent of the UI.** `core/` does not import Qt, so it can be reused by another front end (the same Qt UI already runs on Windows and Linux).
4. **External binaries as processes.** FFmpeg and fpcalc are run as separate executables, never linked.
5. **Offline first.** Online lookups are opt-in; requests identify the application only.

## Duplicate detection

- `file_hash` and `audio_hash` buckets give exact matches in O(n).
- Fingerprints (`chroma32` or Chromaprint): candidate pairs come from an inverted index of the first 300 sub-fingerprints of each track (pairs sharing ≥ 3 exact values and within the duration tolerance), then a full comparison over ±80 frame offsets computes the bit error rate. Similarity = 1 − 2·BER.
- Metadata: tracks bucketed by the first letters of the normalised title, compared within the duration tolerance using normalised artist/title similarity.
- Union-find joins the links into groups; a group's level is that of its weakest link.

### chroma32 fingerprint
Mono 11 025 Hz, 4096-point FFT, hop 1024 (~93 ms). Energy 80–4000 Hz folded into 12 pitch classes, normalised per frame, smoothed over 8 frames. 16 bits compare fixed pairs of pitch classes; 16 bits compare their changes over time. Robust to codec, bitrate, volume, EQ and moderate noise.

### Fake lossless detection
30 s from the middle of a lossless file at its native rate; averaged power spectrum; the highest frequency within 60 dB of the 1–4 kHz median. Below ~20.5 kHz (or 93 % of Nyquist) **and** with a drop of 25 dB or more across the cut-off (median 1.5–0.5 kHz below minus median 0.2–1.2 kHz above) the file is flagged; gradual roll-offs are not.

## Threads and responsiveness

Analysis, list loading, details, spectrogram, plans and online lookups run in background `Task`s; only widget updates happen on the GUI thread. SQLite runs in WAL mode with one connection per thread, so reads never wait for the scanner's writes. Scan results are committed every half second.

## Shared player

A single `PlayerBar` belongs to the main window and is shown below every tab except Settings; pages reach it through `Context.player`. Seeks are applied once (on release) and are held until the media reports its duration, which avoids stacked seeks while a file loads. Before any plan runs, `Context.release` makes the player let go of files it is about to change.

## Library watcher

`LibraryWatcher` polls rather than using OS notifications, so it behaves the same on local, external and network drives. Each round only `stat`s known folders; a folder whose modification time changed is listed again. New or changed files are reported only once their size and mtime are stable across two looks (copies in progress are skipped); files gone from changed or vanished folders are reported as removed. The library page queues the files for an incremental scan.

## Porting

Paths come from `platformdirs`; recycling from `send2trash`; Qt is cross-platform. Opening folders goes through `ui.common.open_folder` (Explorer on Windows, `QDesktopServices` elsewhere); API-key encryption (DPAPI) is Windows-only.

- **Windows:** `packaging/curator.spec` + `scripts/build.py` → portable zip and Inno Setup installer, with FFmpeg/fpcalc bundled in `_internal/bin`.
- **Linux:** the same spec, run by `scripts/build_deb.py` inside an Ubuntu 22.04 container (`packaging/linux/Dockerfile`, started from Windows by `scripts/build_linux.ps1`) → `curator_<ver>_amd64.deb` (installed in `/opt/curator`, launchers in `/usr/bin`, `packaging/linux/curator.desktop` and icon) and a portable `.tar.gz`. FFmpeg and fpcalc are not bundled: the package depends on the distribution's `ffmpeg` and `libchromaprint-tools`, and `paths.find_tool` finds them on `PATH`. Building on glibc 2.35 keeps the binaries compatible with Ubuntu 22.04+ / Debian 12+.
- **macOS:** not yet packaged (needs a `.app` bundle and `.dmg`).
