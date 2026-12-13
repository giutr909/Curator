<p align="center">
  <img src="src/curator/assets/curator.png" width="88" alt="Curator">
</p>

<h1 align="center">Curator</h1>

<p align="center">
  <strong>Offline-first audio library analyser, 4-level duplicate finder, fake lossless detector and folder organiser.</strong><br>
  Free software (GPL-3.0-or-later) for Windows x64 and Linux x64 (Ubuntu/Debian), designed for macOS.
</p>

<p align="center">
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <strong>English</strong> ·
  <a href="README.es.md">Español</a>
</p>

<p align="center">
  <strong>Documentation:</strong>
  <a href="docs/en/MANUAL.md">User manual</a> ·
  <a href="docs/en/SECURITY.md">Security</a> ·
  <a href="docs/en/DATA_FORMAT.md">Data format</a> ·
  <a href="docs/en/ARCHITECTURE.md">Architecture</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

![Curator — Library view with waveform, detail panel and shared player](docs/images/en/library.png)

> **Nothing changes on disk without your consent.** Every action — organising, moving, copying, quarantining, sending to the Recycle Bin, deleting or rewriting tags — first produces a reviewable plan and then asks for your confirmation with the full list of affected files, including companion files (covers, `.lrc`, `.cue`, `.txt`) and empty folders to be removed. There is no option to skip it, not even on the command line.

> **New: Linux release.** Curator 1.0.1 is now available for Linux as a `.deb` package (Ubuntu 22.04+ / Debian 12+) and a portable `.tar.gz` — see [Platforms & installation](#platforms--installation).
>
> **Version 1.0.0 — first stable release.** Full security hardening: imported settings never overwrite local executable paths (`ffmpeg`, `ffprobe`, `fpcalc`) or the deletion PIN; track tags and online snippets are strictly HTML-escaped and external/UNC resource loading is blocked; imported libraries reject URLs/protocols and FFmpeg/ffprobe are locked to local protocols; confirmation is complete in both GUI and CLI. See the [CHANGELOG](CHANGELOG.md).

Curator has two parts:

- a **desktop application** (`Curator.exe` on Windows, `curator` on Linux) with a shared player on every tab, waveform, whole-file spectrogram, 4-level duplicate finder, folder organiser, library diagnosis and optional online metadata check;
- a **command-line tool** (`curator-cli.exe` / `curator-cli`) for batch scanning, duplicate reports, diagnosis, plan generation, confirmed execution and undo.

## Overview

| | |
|---|---|
| **Analysis** | Tags (all fields + embedded cover), codec, container, bitrate, sample rate, bit depth, channels, duration, size, peak+RMS waveform, file hash, decoded-audio hash, acoustic fingerprint (`chroma32` / Chromaprint), 0–100 quality score |
| **Audio formats** | MP3, FLAC, ALAC/AAC/M4A, Ogg Vorbis, Opus, WMA/WMA Lossless, WAV, AIFF, APE, WavPack, Musepack, DSD (`DSF`/`DFF`), TTA, TAK, AC-3, DTS, PCM and more (bundled **FFmpeg 9.1**) |
| **Fake lossless** | Spectral cut-off and steepness analysis flags lossy-sourced FLAC/WAV files with a plain-language explanation and a constant-memory whole-file spectrogram |
| **Duplicates** | 4 levels: 1. identical file · 2. identical decoded audio · 3. acoustic fingerprint · 4. similar metadata. Configurable keeper order, album-completeness protection, batch decisions, duplicates folder / Recycle Bin / permanent delete |
| **Organisation** | Automatic (presets or custom pattern, separate compilation pattern), misplaced track detection, 0–100 library diagnosis with fix plans, manual folder move/copy, companion files, empty-folder cleanup, full history and undo |
| **Online check** | Off by default. MusicBrainz, AcoustID (`fpcalc 1.6.2`), Cover Art Archive, Discogs and Wikipedia — two-step review, editable suggestions, local SQLite cache, HTTPS-only to trusted hosts |
| **Safety** | Mandatory confirmation (GUI & CLI), 4-digit deletion PIN (PBKDF2-SHA256), DPAPI-encrypted API keys, incremental saves every 0.5 s, resumable scans, daily catalogue backups |
| **Open data** | Local SQLite catalogue (WAL), documented JSON (`curator-library` with JSON Schema in [`schemas/`](schemas/)), plans (`curator-plan`), settings JSON and spreadsheet CSV |
| **Platforms** | **Windows 10/11 x64** (installer & portable with bundled FFmpeg/fpcalc) · **Linux x64** (`.deb` for Ubuntu 22.04+ / Debian 12+ and portable `.tar.gz`, with system FFmpeg/fpcalc) · **macOS** runs from source; `.dmg` planned |
| **UI languages** | Português (Brasil) · English · Español |
| **Licence** | [GPL-3.0-or-later](LICENSE) · [Terms of use](TERMS_OF_USE.md) |

## Screenshots

Version 1.0.0, interface in English (Portuguese and Spanish are also available in *Settings → Language*).

| Light mode | Dark mode |
|---|---|
| ![Library, light mode](docs/images/en/library.png) | ![Library, dark mode](docs/images/en/library_dark.png) |

| Search syntax & filter chips | Whole-file spectrogram |
|---|---|
| ![Search and filter chips](docs/images/en/library_filters.png) | ![Whole-file spectrogram](docs/images/en/library_spectrogram.png) |

| Fake lossless check | 4-level duplicate finder |
|---|---|
| ![Fake lossless check](docs/images/en/lossy_check.png) | ![Duplicate finder](docs/images/en/duplicates.png) |

| Library diagnosis (0–100 score) | Automatic organisation |
|---|---|
| ![Library diagnosis](docs/images/en/organize_diagnosis.png) | ![Automatic organisation](docs/images/en/organize_auto.png) |

| Mandatory confirmation & deletion PIN | Two-step online check (opt-in) |
|---|---|
| ![Confirmation dialog with PIN](docs/images/en/confirm.png) | ![Online metadata check](docs/images/en/online.png) |

<details>
<summary>More screenshots (metadata editor, misplaced tracks, manual move, properties, issues, settings)</summary>

| Batch metadata & cover editor | Full track properties |
|---|---|
| ![Metadata editor](docs/images/en/metadata.png) | ![Track properties](docs/images/en/properties.png) |

| Misplaced tracks | Manual folder move |
|---|---|
| ![Misplaced tracks](docs/images/en/organize_misplaced.png) | ![Manual folder move](docs/images/en/organize_manual.png) |

| Damaged & unreadable files | Settings & online privacy |
|---|---|
| ![Issues tab](docs/images/en/issues.png) | ![Settings](docs/images/en/settings.png) |

</details>

## Features in detail

**Analysis & playback**
- **Shared player** on every tab except Settings: Space to play/pause, timeline and waveform seeking, playback follows the selected track so versions can be compared by ear from any list.
- **Search, filters and sorting:** `field:value` syntax (`genre:rock year:>=2000 format:flac`), filter chips for any field, status or custom tag, ascending/descending sorting on every column (blanks always last), expanded list view (`F11`).
- **Automatic watcher:** detects files added to or removed from library folders (local, external or network drives) and analyses only changed files incrementally.
- **Damaged file tracking:** truncated or corrupt audio files are highlighted in red and logged in **Issues**; files that crash the decoder twice are skipped automatically instead of blocking a scan.

**Duplicates & organisation**
- **Keeper rules:** configurable preference order (lossless, spectral cut-off, bitrate, sample rate, bit depth, tags, cover, path length, quality, newest/oldest). Copies that complete another album or official release are preserved automatically.
- **Organise modes:** *Automatic* (scope + preset or custom pattern), *Misplaced* (artist, album, year, genre, subgenre), *Diagnosis* (0–100 score with one-click fix plans) and *Manual* (folder-to-folder move/copy).
- **Undoable history:** every applied plan is recorded as a batch in **History**; moves, copies and tag edits can be reversed with the same confirmation flow.

**Online check (opt-in)**
- Disabled until enabled in *Settings → Online*. Queries MusicBrainz, AcoustID, Cover Art Archive, Discogs and Wikipedia, showing local values alongside online candidates and source agreement.
- *Note on Shazam:* commercial recognition services offer no public open API, so Curator uses **AcoustID (Chromaprint)**, which is open and does the same job.

## Privacy & security

Curator runs locally on your computer with **no server, no accounts and no telemetry**.

- **Offline by default:** nothing leaves your computer until you explicitly enable online lookups. When enabled, only HTTPS connections to a fixed allow-list of trusted hosts (`musicbrainz.org`, `acoustid.org`, `discogs.com`, `coverartarchive.org`, `archive.org`, `wikipedia.org`, `wikimedia.org`) are permitted, with response size limits and no personal data sent.
- **Local-only decoding:** FFmpeg and ffprobe accept real local files only and run with `-protocol_whitelist file,pipe` / `file`, preventing any network access even from imported libraries or crafted files.
- **Protected secrets & PIN:** optional AcoustID/Discogs keys are encrypted on disk via Windows DPAPI (on Linux, protected by your user folder's permissions) and redacted from logs; the 4-digit deletion PIN is stored only as a salted PBKDF2-SHA256 hash; neither keys, PIN settings nor local executable paths are exported or overwritten by imported settings.
- **Safe HTML rendering:** all tags, filenames and online snippets are HTML-escaped, links allow only `http://`/`https://`, and the detail panel blocks external and SMB/UNC resource loading.

Full security model: [docs/en/SECURITY.md](docs/en/SECURITY.md) · Reporting a vulnerability: [SECURITY.md](SECURITY.md)

## Platforms & installation

### Windows 10 / 11 (x64)
Download from [Releases](https://github.com/giutr909/Curator/releases):

- **Installer:** `Curator-1.0.1-win64-setup.exe` — installs Curator in Portuguese, English or Spanish.
- **Portable:** `Curator-1.0.1-win64-portable.zip` — no installation needed; extract and run `Curator.exe` (settings, catalogue and logs stay in `./data` next to the executable).

Both packages ship **FFmpeg 9.1** and **fpcalc 1.6.2** (SHA-256 verified during build). Nothing else needs to be installed.

### Linux (x64)
Download from [Releases](https://github.com/giutr909/Curator/releases):

- **Debian package:** `curator_1.0.1_amd64.deb` — for Ubuntu 22.04+, Debian 12+ and derivatives (Linux Mint, Pop!_OS, elementary OS…). Install with
  ```bash
  sudo apt install ./curator_1.0.1_amd64.deb
  ```
  `apt` also installs the dependencies, including the distribution's **FFmpeg** and **fpcalc** (`libchromaprint-tools`). Curator appears in the applications menu; `curator` and `curator-cli` are available in the terminal. Remove with `sudo apt remove curator`.
- **Portable:** `Curator-1.0.1-linux-amd64.tar.gz` — any x64 distribution with glibc 2.35+. Extract and run `Curator/Curator`. FFmpeg and fpcalc are not bundled: install them from your distribution (e.g. `sudo apt install ffmpeg libchromaprint-tools`). To keep settings, catalogue and logs next to the program, create an empty `portable.txt` file beside `Curator`.

Settings, catalogue and logs live in `~/.local/share/curator/` (cache in `~/.cache/curator/`).

### macOS
The core (`src/curator/core/`) and Qt 6 interface (`PySide6`) are cross-platform and run from source on macOS with Python 3.11+ and `ffmpeg` / `chromaprint` (`fpcalc`) from Homebrew. A `.dmg` package is planned.

## Quick start & command line

1. **Library** › *Add folder…* › *Analyse library*.
2. **Duplicates** › *Find in the whole library* › review › *Move marked to duplicates folder…*.
3. **Organise** › *Automatic* or *Diagnosis* › *Build plan* › untick what you want to skip › *Run ticked operations…*.
4. **History** › select a batch › *Undo batch…* if needed.

```powershell
curator-cli scan "D:\Music"
curator-cli dupes --plan dupes.json
curator-cli diagnose --fix all --plan fix.json
curator-cli organize --in-place --group-by artist --plan org.json
curator-cli apply org.json        # lists every operation and requires typed confirmation
curator-cli history
curator-cli undo <batch-id>
curator-cli pin
```

## Build from source

Requirements: Python 3.11+ (64-bit).

```powershell
python -m venv .venv
.venv\Scripts\pip install -e .[dev]
.venv\Scripts\python -m curator          # desktop app
.venv\Scripts\python -m pytest           # test suite
.venv\Scripts\python scripts\build.py    # PyInstaller bundle + portable zip + Inno Setup installer
```

Linux packages (`.deb` + `.tar.gz`) are built inside an Ubuntu 22.04 container, so they run on Ubuntu 22.04+ / Debian 12+:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_linux.ps1   # from Windows, through Docker
```
```bash
python3 scripts/build_deb.py                                       # directly on Ubuntu/Debian
```

## Documentation

- User manual (with screenshots): [English](docs/en/MANUAL.md) · [Português](docs/pt-BR/MANUAL.md) · [Español](docs/es/MANUAL.md)
- Security: [English](docs/en/SECURITY.md) · [Português](docs/pt-BR/SEGURANCA.md) · [Español](docs/es/SEGURIDAD.md)
- Data formats & JSON Schema: [English](docs/en/DATA_FORMAT.md) · [Português](docs/pt-BR/FORMATO_DE_DADOS.md) · [Español](docs/es/FORMATO_DE_DATOS.md) · [`schemas/`](schemas/)
- Architecture: [English](docs/en/ARCHITECTURE.md) · [Português](docs/pt-BR/ARQUITETURA.md) · [Español](docs/es/ARQUITECTURA.md)
- [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Terms of use](TERMS_OF_USE.md) · [Third-party notices](THIRD_PARTY_NOTICES.txt)

## Licence

Copyright © the Curator contributors.

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version. It is distributed WITHOUT ANY WARRANTY. See [LICENSE](LICENSE).
