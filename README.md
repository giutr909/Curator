# Curator

🇧🇷 [Português](README.pt-BR.md) · 🇺🇸 English · 🇪🇸 [Español](README.es.md)

**Audio library analyser, duplicate finder and organiser.** Free software (GPL-3.0-or-later), built for Windows x64 first and designed to be ported to Linux and macOS.

Curator reads every track in your library — metadata, duration, technical quality, waveform, size, cover art and an acoustic fingerprint — and uses that to find duplicates, triplicates and so on, even across different formats, bitrates or tags. It also checks the data against public online sources and reorganises folders the way you define. **Nothing is moved, deleted or rewritten without your consent at that moment.**

![Curator](docs/images/en/library.png)

## Features

**Analysis**
- All common formats: MP3, FLAC, ALAC/AAC/M4A, Ogg Vorbis, Opus, WMA, WAV, AIFF, APE, WavPack, Musepack, DSF/DFF, TTA and more (through FFmpeg when needed).
- Metadata (every tag, including cover art), codec, container, bitrate, sample rate, bit depth, channels, duration and size.
- Waveform, file hash, decoded-audio hash (ignores tags) and acoustic fingerprint.
- Detection of fake lossless files (FLAC/WAV made from MP3/AAC) by spectral analysis, with a plain explanation of the result and a **spectrogram**.
- Detailed waveform (peak + RMS) and a built-in **player** on every tab except Settings: Space to play/pause, timeline and waveform seeking, playback follows the selected track, so versions can be compared by ear from any list.
- **Search, filters and sorting**: `field:value` search syntax (`genre:rock year:>=2000 format:flac`), filter chips for any field (format, sample rate, codec, bit depth, genre, artist, year, status, custom tags…), ascending/descending sorting on any column.
- **Expanded list view** (F11) showing only the list and the player; **light and dark themes** (or follow Windows).
- **Automatic detection** of files added to or removed from the library folders.
- History of **damaged** or truncated files (shown **in red** in the list); **pause** the analysis; **high performance** mode; the list updates during analysis without moving the view; keeps running in the notification area when closed.
- Full **properties** and a **metadata editor** (one or many tracks, custom fields, cover, fill from the internet).
- Quality score from 0 to 100 for every track — the formula is documented in the manual.
- Incremental analysis: only changed files are processed again. Whole folders, several folders or single files.
- Crash protection: results saved continuously, resumable analysis, daily catalogue backup.

**Duplicates** — in batch (whole library) or individually (selected tracks), on four levels:
1. identical file; 2. identical audio with different tags; 3. same recording in another encoding (fingerprint); 4. similar metadata (no acoustic confirmation).

Listen to any copy straight from the list and decide one by one or in batches (select all, only kept, only to remove). The best copy of each group is suggested as the keeper (configurable preference order, including the **spectral cut-off**). Copies that complete **another album** or another **official release** of the artist are kept. The others can go to a **duplicates folder**, to the **Recycle Bin** or, if you want, be deleted permanently.

**Organisation**
- **Automatic**: choose the scope (library, folder, tracks) and a cataloguing standard — artist/album, artist/year, genre/subgenre, initial, album, year or your own pattern (`{albumartist}/{album} ({year})/{track:02} - {title}`).
- **Diagnosis**: a 0–100 score and a list of what does not follow the standard (paths, split albums, artist spellings, inconsistent years/genres, unmarked compilations…), with a fix plan.
- **Manual**: move or copy one folder to another.
- Separate pattern for compilations.
- **Misplaced**: finds tracks whose artist, album, year, genre or subgenre does not match their folder and proposes the right place.
- Move or copy; covers, cue sheets and lyrics travel with the album.
- Full preview, per-item selection, history and **undo**.

**Online check** (off until you enable it) — for the whole library, one folder (with or without sub-folders) or the selected tracks
- MusicBrainz, AcoustID (fingerprint recognition), Cover Art Archive, Discogs and Wikipedia.
- Two simple steps: choose what to check, then review and write. Empty fields are always listed (as *missing* or *not found*), suggestions can be edited before writing, and the table shows the new values after writing.
- Shows the local value next to what each source says, with the level of agreement; only what you tick is written. Genre falls back to MusicBrainz recording, album and artist genres.
- Local cache; each service's rate limits are respected.

> **Shazam:** commercial song-recognition services of that kind offer no public, open API, so Curator uses AcoustID (Chromaprint), which is open and does the same job.

**Open, structured data**
- SQLite catalogue; export/import as **documented JSON** (`curator-library`, JSON Schema in [`schemas/`](schemas/)), CSV for spreadsheets, operation plans as JSON and settings as JSON.
- Everything configurable in the interface or in the JSON settings editor.

## Installation

Download `Curator-<version>-win64-setup.exe` from [Releases](https://github.com/giutr909/Curator/releases). A portable `Curator-<version>-win64-portable.zip` is also available (no installation; data stays in the program folder). The installer shows the licence and terms of use and runs in Portuguese, English or Spanish.

The installer ships **FFmpeg 9.1** (every audio decoder: MP3, AAC, ALAC, FLAC, Vorbis, Opus, WMA/WMA Lossless, APE, WavPack, Musepack, DSD, TTA, TAK, AC-3/E-AC-3, DTS, TrueHD/MLP, Speex, AMR, PCM…) and **fpcalc 1.6.2** (Chromaprint, used by AcoustID). Nothing else needs to be installed.

## Quick start

1. **Library** › *Add folder…* › *Analyse library*.
2. **Duplicates** › *Find in the whole library* › review › *Move marked to duplicates folder…*.
3. **Organise** › *Automatic* (scope and cataloguing standard) or *Diagnosis* › *Build plan* › untick what you don't want › *Run ticked operations…*.
4. **History** › select a batch › *Undo batch…* if needed.

Command line: `curator-cli scan D:\Music`, `curator-cli dupes --plan plan.json`, `curator-cli apply plan.json` (always asks for a typed confirmation).

**User manual (with screenshots): [docs/en/MANUAL.md](docs/en/MANUAL.md)** · Data format: [docs/en/DATA_FORMAT.md](docs/en/DATA_FORMAT.md) · Architecture: [docs/en/ARCHITECTURE.md](docs/en/ARCHITECTURE.md) · Security: [docs/en/SECURITY.md](docs/en/SECURITY.md)

## Building from source

Requires Python 3.11+ (64-bit).

```powershell
python -m venv .venv
.venv\Scripts\pip install -e .[dev]
.venv\Scripts\python -m curator          # GUI
python scripts\build.py                  # executable (PyInstaller) + installer (Inno Setup 6)
```

## Why Python

Curator's job is reading many tag formats, storing and querying structured data, and signal analysis. Python has the most complete tag library (mutagen), NumPy for audio analysis, built-in SQLite and Qt (PySide6) for a native cross-platform interface — which also makes the Linux and macOS ports straightforward.

## Licence

[GPL-3.0-or-later](LICENSE). Terms of use and privacy: [TERMS_OF_USE.md](TERMS_OF_USE.md). Third-party components: [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt). Contributing: [CONTRIBUTING.md](CONTRIBUTING.md).
