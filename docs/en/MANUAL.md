# User manual — Curator

🇧🇷 [Português](../pt-BR/MANUAL.md) · 🇺🇸 English · 🇪🇸 [Español](../es/MANUAL.md)

Curator analyses audio libraries, finds duplicates, checks the data online and organises folders. It **never deletes, moves or changes a file without first showing the exact list of what it will do and asking for your authorisation at that moment**.

## Contents

1. [Installation and first run](#1-installation-and-first-run)
2. [The main window](#2-the-main-window)
3. [Library: analysing tracks](#3-library-analysing-tracks)
4. [Finding tracks: search, filters and sorting](#4-finding-tracks-search-filters-and-sorting)
5. [Listening (player)](#5-listening-player)
6. [Details, waveform and spectrogram](#6-details-waveform-and-spectrogram)
7. [Quality score and the “truly lossless” metric](#7-quality-score-and-the-truly-lossless-metric)
8. [Properties and metadata editing](#8-properties-and-metadata-editing)
9. [Duplicates](#9-duplicates)
10. [Organise](#10-organise)
11. [Online check](#11-online-check)
12. [Linking the online services — step by step](#12-linking-the-online-services--step-by-step)
13. [Issues: damaged files](#13-issues-damaged-files)
14. [History and undo](#14-history-and-undo)
15. [Safety: confirmations, PIN and crash protection](#15-safety-confirmations-pin-and-crash-protection)
16. [Settings, import and export](#16-settings-import-and-export)
17. [Command line](#17-command-line)
18. [Where data lives and privacy](#18-where-data-lives-and-privacy)
19. [FAQ and troubleshooting](#19-faq-and-troubleshooting)

---

## 1. Installation and first run

**Installer** (`Curator-<version>-win64-setup.exe`): installs for your user, without administrator rights, and adds Start menu shortcuts. The licence (GPL-3.0) and the terms of use are shown during setup.

**Portable version** (`Curator-<version>-win64-portable.zip`): extract anywhere (or to a USB stick) and run `Curator.exe`. With the `portable.txt` file next to the program, all data stays in the `data` sub-folder and nothing is written to the computer.

FFmpeg (every audio format) and `fpcalc` (the AcoustID acoustic fingerprint) are bundled — nothing else to install.

**Linux — Debian package** (`curator_<version>_amd64.deb`, Ubuntu 22.04+ / Debian 12+ and derivatives): install with `sudo apt install ./curator_<version>_amd64.deb`. `apt` also installs the distribution's FFmpeg and `fpcalc` (`libchromaprint-tools`). Curator appears in the applications menu, and `curator` / `curator-cli` can be run from the terminal. To remove: `sudo apt remove curator`.

**Linux — portable** (`Curator-<version>-linux-amd64.tar.gz`, any x64 distribution with glibc 2.35+): extract and run `Curator/Curator`. FFmpeg and `fpcalc` are not included: install them from your distribution (for example `sudo apt install ffmpeg libchromaprint-tools`). As on Windows, an empty `portable.txt` next to the program keeps all data in the `data` sub-folder.

On Linux, where this manual says *Explorer* or *Recycle Bin*, read your desktop's file manager and Trash.

The terms of use appear on the first run; after accepting them the main window opens.

## 2. The main window

| Tab | Purpose |
|---|---|
| **Library** | Music folders, analysis, track list, filters and details. |
| **Duplicates** | Find and resolve repeated copies. |
| **Organise** | Automatic organisation, misplaced tracks, diagnosis and manual moves. |
| **Online check** | Compare tags with MusicBrainz, AcoustID, Discogs and Wikipedia. |
| **Issues** | History of damaged or unreadable files. |
| **History** | Everything that was run, with undo. |
| **Settings** | Every option, import and export. |

**Player:** the player bar sits at the bottom of the window and is available on **every tab except Settings** — you can listen to a duplicate, a track in an organisation plan or an online result without going back to the Library (section 5).

**View menu:**
- **Expanded library list** (**F11**): shows only the list — with search, filters and sorting — and the player; the folders and the details are hidden. Press F11 again (or **Show details**) to go back. The **Organise** tab has the same kind of button (**Expand list**) above its plan table.
- **Resizing areas:** the bar with a grip between two areas (for example the list and the waveform, the two Online check steps, or the two History tables) can be dragged to give more room to either side; it lights up under the mouse.
- **Theme**: *Follow Windows* (default; changes when Windows switches between light and dark — on Linux it follows the desktop's light/dark preference), *Light* or *Dark*. Also under *Settings › General › Theme*.

![Dark theme](../images/en/library_dark.png)

**Background:** closing the window keeps Curator in the notification area (next to the clock) so an analysis can finish. Click the icon to reopen; right-click › **Quit** to exit. Turn this off under *Settings › General*.

## 3. Library: analysing tracks

![Library](../images/en/library.png)

1. Click **Add folder…** and choose a music folder. Analysis starts by itself. You can add several folders, on different drives.
2. **Analyse library** analyses only new or changed files (fast). **Re-analyse everything** redoes all files — useful after changing analysis options.
3. **Analyse files…** analyses loose files without adding them to the library folders.

While analysing, a panel shows the progress bar, the current file, the speed (files/s) and the time left. **The track list updates while the analysis runs**: new tracks appear, changed ones are refreshed and missing ones disappear — **without moving what you are looking at**: the selected track and the scroll position stay where they are.

- **Pause / Resume** freezes the analysis without losing work (the computer is left free); **Stop** ends it safely.
- **High performance** uses every processor core and more memory at normal priority. Without it (*Balanced* mode) Curator uses about half the cores at low priority so you can keep working normally.

**New files are detected automatically.** While Curator is open it looks at the library folders every 30 seconds (adjustable). Files that were added or replaced are analysed by themselves, and files that were deleted leave the list. A file still being copied is only analysed once its size stops changing. Turn it off or change the interval under *Settings › General*. (Editing a file's tags in another program does not change its folder, so for that case use **Analyse library**.)

For each track Curator records: every tag, cover, codec, container, lossless or not, bitrate, sample rate, bit depth, channels, duration, size, audio hash, acoustic fingerprint, waveform, spectral cut-off, damage signs and the quality score. Each file is decoded **only once** to compute all of this.

**Damaged or unreadable tracks are shown in red** in the list; hover to see the reason. They are also listed in the Issues tab (section 13).

Select several tracks with **Ctrl+click** or **Shift+click** — the other tabs use this selection (“Selected tracks”). Rows alternate colours; drag a column header to reorder columns.

**Right-click menu:** Play · **Show in File Explorer** (opens the folder with the file selected) · Properties · Edit metadata · Find duplicates · Check online · Organise · Analyse again · Move to duplicates folder · Recycle Bin · Delete.

## 4. Finding tracks: search, filters and sorting

![Expanded list with filters](../images/en/library_filters.png)

**Search box:** every word typed must appear in the artist, title, album, album artist, genre, subgenre or path. It also understands `field:value` terms, which can be combined with words:

| Example | Shows |
|---|---|
| `genre:rock` | genre contains “rock” |
| `genre:=Rock` | genre is exactly “Rock” |
| `year:>=2000` · `year:<1980` | year from 2000 · before 1980 (also `>`, `<=`, `!=`) |
| `format:flac` · `codec:mp3` | by extension · by codec |
| `sample_rate:96` · `bit_depth:24` | 96 kHz · 24 bits |
| `bitrate:<192` | under 192 kbps |
| `status:corrupt` · `status:!=analysed` | damaged · not analysed |
| `artist:"pink floyd" live` | artist contains “pink floyd” and the word “live” anywhere |

Field names: `artist albumartist title album genre subgenre year track_no disc_no format codec container sample_rate bit_depth bitrate channels duration size quality_score spectral_cutoff_hz isrc folder filename status`. Statuses for `status:`: `analysed pending corrupt unreadable suspect_lossy lossless lossy online_checked online_unchecked no_cover missing_tags`. Units: sample rate and cut-off in kHz, bitrate in kbps, size in MB, duration in seconds or `m:ss`.

**Filters:** **+ Filter** adds a filter for any field — format, sample rate, codec, bit depth, genre, artist, year, size, quality, cut-off, folder… — or for the **status**, or for **any custom tag** (*Other tag*: tag name and value, e.g. `MOOD` = `calm`). Each filter has an operator (*contains, is exactly, does not contain, is empty, is filled* for text; `= ≠ > ≥ < ≤` and *is empty* for numbers) and a value; the value list offers the values that exist in your library. Filters add up (all must match); **×** removes one and **Clear filters** removes all. The counter on the right shows *shown of total*.

| Status | Meaning |
|---|---|
| Analysed | analysis complete |
| Pending (analysis incomplete) | found but not fully analysed yet |
| Damaged · Unreadable | decoding errors · could not be read |
| Suspected fake lossless (⚠) | see section 7 |
| Lossless · Lossy | real lossless format · lossy (or fake lossless) |
| Checked online · Not checked online | has (or not) results from the online check |
| Without cover · Missing tags | no embedded cover · some of title, artist, album, album artist, genre, year, track is empty |

**Sorting:** choose the column in **Sort:** and the order with the button next to it (**▲ A→Z** ascending, **▼ Z→A** descending), or click a column header — both stay in step. Every column can be used: artist, title, album, album artist, year, track, genre, duration, codec, bitrate, sample rate, bit depth, size, quality, path. Text is sorted alphabetically ignoring case and accents, numbers by value, and **empty values always go last**. The choice is remembered.

## 5. Listening (player)

The player bar at the bottom works on every tab except Settings.

- **Space** plays/pauses the selected track in the Library (except while typing in a text box).
- **Double-click** a track to play it — in the Library, Duplicates, Organise, Online check (file column), Issues and History (the file where it is now). Right-click › **Play** also works.
- **While a track is playing, clicking another track in the list plays the new one** right away. To keep listening to the first one while browsing, untick *Settings › General › While playing, clicking another track plays it*.
- **Timeline:** click anywhere on it to jump there, or drag the handle; the position changes when you release the mouse. A paused track stays paused at the new position.
- **Waveform** (Library): click or drag to choose the point; playback starts there when you release the mouse. The played part is shaded and an orange line marks the position.
- The volume control is next to the timeline.

Formats the system cannot play directly (APE, WavPack, Musepack, DSD, TTA…) are converted temporarily with the bundled FFmpeg; the original file is never changed. Before an operation changes a file that is playing (tags, move, deletion), the player releases it automatically.

## 6. Details, waveform and spectrogram

The waveform shows **peaks** (light colour) and the **RMS average** (dark colour) in high resolution (1,500 points by default, up to 8,000 under *Settings › Analysis*). Red marks at the top show clipping.

Below there are three tabs:

- **Information**: main tags, technical data, damage warnings and the explanation of the lossless metric (section 7).
- **Spectrogram**: frequency on the vertical axis (kHz), time on the horizontal one (min:s), intensity in colour (black → purple → red → orange → yellow) with a dB scale on the right. Axes and legend sit outside the picture, so nothing is covered. Hover to read time and frequency; **double-click** to open it enlarged. The dashed blue line marks the measured spectral cut-off.
- **All metadata**: every technical field, every tag and the online data, in a table you can copy.

![Spectrogram of a WAV made from an MP3](../images/en/library_spectrogram.png)

*Above: a WAV whose content stops abruptly at 16 kHz — a typical sign that it came from a 128 kbps MP3.*

### How the spectrogram is calculated

It is computed when you open the tab, in the background, from the **whole file**:

1. The audio is decoded to mono at the file's own sample rate (between 8 and 96 kHz) and read in blocks, so even hour-long mixes use little memory.
2. The duration is divided into **1,800 columns**. For each column Curator takes up to **24 analysis windows of 4,096 samples** spread across that stretch of audio, applies a Hann window and computes the FFT (fast Fourier transform) of each.
3. The **power** (squared magnitude) of each frequency is **averaged** over the windows of the column. Averaging, instead of taking a single window per column, is what keeps short events (a click, a cymbal hit, a gap) visible even in long files.
4. The power is converted to decibels: `10·log10(power)`. The resolution is about 10.8 Hz per row at 44.1 kHz (sample rate ÷ 4,096).
5. Colours: the 99.9th percentile of the image is the top of the scale (0 dB, yellow-white) and the scale covers **120 dB** below it (black). The legend shows this range in 20 dB steps.
6. The picture is scaled to the size of the panel with smoothing, so thin lines are not dropped when the window is small.

The spectrogram is a visual aid: the ⚠ decision (section 7) is based on its own measurement, not on the picture.

## 7. Quality score and the “truly lossless” metric

### Quality score (0–100)

The score summarises how good a copy is. It is the main criterion for choosing which copy of a duplicate to keep, and it is shown in the *Quality* column. Calculation:

| Part | Points |
|---|---|
| **Lossless** (FLAC, WAV, ALAC, APE, WavPack… and not suspected ⚠) | **60** |
| + bit depth | 16 bits = 5 · 24 bits or more = 10 (formula: bits − 16 + 5, at most 10; unknown = 5) |
| + sample rate | rate ÷ 44,100 × 2.5, at most 5 (44.1 kHz = 2.5 · 48 kHz ≈ 2.7 · 88.2 kHz or more = 5) |
| **Lossy** (MP3, AAC, Ogg, Opus, WMA…, or a lossless file with ⚠) | bitrate (kbps) × codec efficiency ÷ 320 × 55, at most **55** |
| codec efficiency | Opus 1.6 · AAC and Vorbis 1.3 · MP3 and WMA 1.0 |
| + tags | 15 × share of filled fields among title, artist, album, album artist, genre, year and track |
| + cover | 5 if an image is embedded |
| − errors | −30 if the file could not be read correctly |

The result is limited to 0–100. Examples:

| File | Score |
|---|---|
| FLAC 24-bit/96 kHz, all tags, cover | 60 + 10 + 5 + 15 + 5 = **95** |
| FLAC 16-bit/44.1 kHz, all tags, no cover | 60 + 5 + 2.5 + 15 = **82.5** |
| MP3 320 kbps, all tags, cover | 55 + 15 + 5 = **75** |
| AAC 256 kbps, all tags | 55 (capped) + 15 = **70** |
| MP3 128 kbps, only title and artist | 22 + 4.29 = **26.29** |
| “FLAC” made from an MP3 at 128 kbps (⚠) | scored by its real bitrate as lossy |

A lossless file always beats a lossy one with the same tags; among lossless copies, resolution decides; among lossy copies, bitrate and codec. When you edit tags, the score is recalculated.

### Truly lossless source?
Converting an MP3 to FLAC or WAV does not bring back what the MP3 discarded. Curator detects it like this:

1. It decodes **30 s from the middle** of the track (the whole track if it is shorter than 40 s), at the file's own sample rate (only for 32 kHz or more).
2. It splits the excerpt into windows of 4,096 samples with 50 % overlap, applies a Hann window and averages the power spectrum of all windows.
3. Taking the median level between **1 and 4 kHz** as reference, it finds **the highest frequency that still has content** (within **60 dB** of the reference). This is the **spectral cut-off**.
4. It measures the **cut-off steepness**: the median level from 1.5 to 0.5 kHz below the cut-off minus the median level from 0.2 to 1.2 kHz above it.
5. A lossless file gets a **⚠** when the cut-off is below ~20.5 kHz (or 93 % of half the sample rate) **and** the drop is **25 dB or more** — the “brick wall” that lossy encoders apply.

A **gradual** roll-off (old recordings, soft masters) is **not** flagged. In files that are already lossy the cut-off is normal and only shown as information.

![The metric explained](../images/en/lossy_check.png)

Typical cut-offs (they vary a little between encoders):

| Cut-off | Probable source |
|---|---|
| below 11.5 kHz | MP3/AAC at 64 kbps or less |
| 11.5–15.5 kHz | MP3 at 96–112 kbps |
| 15.5–17.2 kHz | MP3 at 128 kbps |
| 17.2–18.2 kHz | MP3 at 160 kbps |
| 18.2–19.2 kHz | MP3 at 192 kbps / AAC at 128 kbps |
| 19.2–20.2 kHz | MP3 at 224–256 kbps / AAC at 192–256 kbps |
| 20.2–20.8 kHz | MP3 at 320 kbps (or V0) |

No measure is infallible: use the spectrogram to check visually and, when in doubt, the file's origin.

## 8. Properties and metadata editing

### Properties
**Properties…** button (or right-click › Properties). Tabs: File, Audio, Analysis, Tags (all of them, custom ones included), Online data and **Lossless?** (the section 7 explanation). **Copy all** copies everything as text.

![Properties](../images/en/properties.png)

### Edit metadata
Select one or more tracks and click **Edit metadata…**.

![Metadata editor](../images/en/metadata.png)

- **One track**: every field is filled in; whatever you change is written. Emptying a field removes that tag.
- **Several tracks**: fields with the same value in all tracks are filled in; fields that differ show *“different values — leave blank to keep”*. What you type applies to all; blank fields keep each track's own value.
- **Additional fields**: *Add field* creates any metadata (e.g. `MOOD`, `LYRICIST`, `CATALOGNUMBER`). An empty value removes the field.
- **Choose cover image…** embeds a JPG/PNG cover.
- **Fill from the internet** queries the enabled sources (section 12) and fills the fields in yellow, with each value's source in the tooltip. With several tracks only album fields are filled. Nothing is written before **Save…**.

On saving, the list of changes is shown for confirmation; everything can be undone in History. Writable formats: MP3, FLAC, Ogg Vorbis, Opus, M4A/AAC/ALAC, WMA, WAV, AIFF, APE, WavPack, Musepack, DSF.

## 9. Duplicates

![Duplicates](../images/en/duplicates.png)

- **Find in the whole library**: batch analysis.
- **Find for selected tracks**: only groups that include the tracks selected in the Library.

| Level | Meaning |
|---|---|
| Identical file | Byte-for-byte equal. |
| Identical audio | The decoded audio is the same; only tags or container differ. |
| Same recording | Acoustic fingerprints match: another encoding, bitrate or a small trim. |
| Similar metadata | Similar artist, title and duration, not confirmed by the audio — review carefully. |

**Listen before deciding:** double-click a copy (or right-click › **Play**) — the player works on this tab too, so you can listen to each copy in turn.

### Which copy is kept
The first of each group (**Keep**) is the best by these rules, in order (configurable under *Settings › Duplicates*):
true lossless › **higher spectral cut-off** › bitrate › sample rate › more complete tags › has cover › shorter path.

The **spectral cut-off** counts: between a real FLAC and a FLAC made from an MP3, the real one stays; between two MP3s at the same bitrate, the one that keeps more bandwidth stays.

### Discography: keeping different releases
If the same recording is on **another album** in your library (for example the studio album and a compilation), deleting one copy would leave an album incomplete. Such copies show **Keep (other album)** and come unticked. When the online check confirmed through MusicBrainz that the track was officially released on both albums, it shows **Keep (official release)**. Options under *Settings › Duplicates*: *Keep copies that complete another album* and *Minimum tracks to count as an album* (default 3).

### Deciding: one by one or in batches
The tick in the first column means **remove this copy**; the **Decision** column always shows what will happen (green *Keep*, red *Remove*; ✎ marks a decision you changed from the suggestion). Each group starts with a heading row (number, level, number of copies).

- **One by one:** tick or untick a copy; right-click › **Keep this copy** makes it the kept one and marks the others.
- **In batches:** select several rows with **Ctrl+click** or **Shift+click**, or with the **Select:** buttons — *All*, *Only kept*, *Only to remove*, *None*. Then use **With the selected: Remove / Keep** (also in the right-click menu). The counter on the right shows how many copies are marked and how many rows are selected.
- **Restore suggestions** puts every decision back to the automatic one.

Curator never removes every copy of a group: if all copies of a group end up marked, the suggested one is unticked again and a message says so.

### Actions
**Move marked to duplicates folder** (recommended: it reproduces the original structure inside it), **Send marked to Recycle Bin** or **Delete marked** (permanent) — always after the confirmation with the full list.

**Save plan for later…** does **not** change anything: it writes the marked copies and what to do with them (duplicates folder or Recycle Bin, as set in *Settings › Organisation*) to a JSON file. Use it to review the decision calmly, keep a record or run it on another day: open it in **Organise › Open plan…** (or run `curator-cli apply plan.json`), and it still asks for confirmation before acting.

## 10. Organise

The tab has four modes. Each builds a **plan** in the table below: every row shows action, source, destination and **reason**. Untick what you do not want and click **Run ticked operations…**. Plans can be saved and opened later. Double-click a row to listen to the file.

### 10.1 Automatic
![Automatic organisation](../images/en/organize_auto.png)

1. **Scope**: whole library, one folder (with or without sub-folders) or the selected tracks.
2. **Where to organise**: *inside the library folder itself* (each track is reorganised within the library folder it is already in) or *to another folder*.
3. **Move** or **Copy**. To try a pattern, copy to a new folder.
4. **Analyse first** refreshes the scope's data and then builds the plan.
5. **Cataloguing standard**: pick a preset or write your own. **Example** shows where the selected track would go.

| Preset | Result |
|---|---|
| Artist › Album (Year) | `Artist/Album (1999)/01 - Title` |
| Artist › Year - Album | `Artist/1999 - Album/01 - Title` |
| Genre › Artist › Album | `Rock/Artist/Album (1999)/01 - Title` |
| Genre › Subgenre › Artist › Album | `Rock/Indie Rock/Artist/Album (1999)/01 - Title` |
| Initial › Artist › Album | `A/Artist/Album (1999)/01 - Title` |
| Album | `Album (1999)/01 - Artist - Title` |
| Year | `1999/Artist - Album/01 - Title` |

Custom pattern fields: `{artist}` `{albumartist}` `{album}` `{title}` `{genre}` `{subgenre}` `{year}` `{track:02}` `{disc}` `{disc_prefix}` (e.g. `2-` on multi-disc albums) `{initial}` `{codec}` `{ext}`. Use `/` for sub-folders. Empty fields become “Unknown” (configurable); characters Windows forbids are replaced and reserved names are protected. Compilations use the **pattern for compilations**. Covers, cue sheets and lyrics follow the album, and folders left empty are removed (configurable).

### 10.2 Misplaced
![Misplaced tracks](../images/en/organize_misplaced.png)

Finds tracks that do not match the folder they are in. For each ticked field (**Artist, Album, Year, Genre, Subgenre**), a folder “belongs” to a value when most of its tracks (60 % by default, adjustable in *Minimum majority*) share it; tracks that differ are listed with the reason — e.g. *Album: “Live Session” in a “Northern Lights” folder* — and go where the cataloguing standard puts them. Compilation folders are not judged by artist.

### 10.3 Diagnosis
![Diagnosis](../images/en/organize_diagnosis.png)

Checks whether the library or a folder follows the **cataloguing standard** chosen in Automatic mode (a preset or your own) and gives a **score from 0 to 100** (share of tracks without any issue). Categories:

| Finding | Automatic fix |
|---|---|
| Path does not follow the standard | move to the standard path |
| Album split across folders | gather in the folder holding most of it |
| Folder mixing albums / artists | reorganise those tracks by the standard |
| Artist spelled in different ways | use the most frequent spelling |
| Different years / genres within an album | use the majority value |
| Unmarked compilation | mark as compilation (Various Artists) |
| Loose files at the root | move to the standard path |
| Essential tags / track numbers missing | listed only — use the online check or the editor |

Tick the categories and click **Build fix plan**: tag fixes come first and moves after them, already using the corrected tags. Right-click a finding to play the file, open the folder or show the file.

### 10.4 Manual
![Manual move](../images/en/organize_manual.png)

Moves or copies the contents of **one folder to another**: choose source and destination, whether to keep sub-folders, whether to include sub-folders and whether to take audio files only. The destination cannot be inside the source. The catalogue is updated with the new paths.

## 11. Online check

![Online check](../images/en/online.png)

If the lookups are off, the top of the tab says so and offers **Open the online settings** (section 12). The tab works in two steps.

**1. What to check**
- **Scope**: *Whole library*; *Folder* (pick from the list of library folders or with **…**, with or without *Include sub-folders*); or *Selected tracks* — those selected in the Library tab (shortcut: right-click a track › **Check online**).
- **Fields**: tick the fields to compare (title, artist, album artist, album, year, genre, track). Unticking a field after the check simply hides its rows.
- **Only tracks with incomplete tags**: checks only tracks where one of the ticked fields is empty.
- Click **Check**. The services limit queries per second, so many tracks take time; **Stop** interrupts and shows what was checked so far.

**2. Review and apply**
The summary line counts the tracks checked, empty fields (with and without a suggestion), differences and matches. **Show** chooses what is listed: *What needs attention* (default), *Only empty fields*, *Only differences* or *Everything*.

Each row is one field of one track: current value, **suggested** value, **agreement** (share of the sources that answered which agree with the suggestion), which source said what, and the status:

| Status | Meaning |
|---|---|
| **missing** | empty in your file, and a source suggests a value |
| **not found** | empty in your file and **no source knows it** — type the value yourself |
| **differs** | the sources disagree with your tag |
| matches | the sources agree with your tag |
| no data | the field is filled in your file, but no source answered for it |
| **applied** | already written to the file |

- **The suggested value can be edited**: double-click the cell and type (for example a genre that no source found). A row you type in is ticked automatically.
- **Tick recommended** ticks the empty fields for which most sources agree (they come ticked); differences always come unticked — you decide.
- **Write N ticked value(s)…** writes them, after the usual confirmation. Afterwards the table shows the values now in the file and the rows become **applied**; the Library list is updated too.
- Double-click the file name to listen; right-click offers Play, Show in File Explorer and Show in Library.

**Genre:** MusicBrainz searches rarely return a genre. When no source brings one, Curator asks MusicBrainz for the genres of the matched **recording**, then of its **release group** (the album), then of the **artist**, and uses the most voted one. Discogs (if enabled) also provides genre and style. When nothing is found, the field is listed as **not found**, so an empty genre is never missed.

The artist summary from Wikipedia, and any error from a source, appear below the table.

## 12. Linking the online services — step by step

Nothing leaves your computer until you enable it. Open **Settings › Online**:

![Online settings](../images/en/settings_online.png)

1. Tick **Allow online lookups**.
2. Tick the sources you want, fill in the keys for those that need one and click **Save**.

| Source | Provides | Needs |
|---|---|---|
| MusicBrainz | title, artists, album, year, track, ISRC, genres, releases | nothing |
| Cover Art Archive | covers | nothing |
| Wikipedia | artist summary | nothing (choose the language) |
| AcoustID | identifies the track **by its sound**, even without tags | free application key |
| Discogs | year, genre, styles (subgenre), label, country, format | free personal token |

### MusicBrainz, Cover Art Archive and Wikipedia
Just tick them. Curator respects the MusicBrainz limit (1 query per second) and identifies itself with name and version, as the service asks. Under **Wikipedia language**, “system language” uses the Windows language.

### AcoustID (application key)
1. Go to **https://acoustid.org** and click **Sign in** (a MusicBrainz or Google account works).
2. Once signed in, open **Applications** in your account menu and click **Register a new application**.
3. Fill in: **Name** = `Curator`, **Version** = the program version (e.g. `1.0.0`), **Website** = optional (you can use `https://github.com/giutr909/Curator`). Confirm.
4. Copy the new application's **API key** (a string of letters and numbers).
5. In Curator: **Settings › Online**, tick **AcoustID**, paste the key into **AcoustID API key** and click **Save**.

`fpcalc`, which computes the fingerprint sent to AcoustID, is bundled with Curator. Use the **application** key, not the “user API key” (that one is for submitting data to AcoustID).

### Discogs (personal token)
1. Create an account (or sign in) at **https://www.discogs.com**.
2. Click your avatar › **Settings** › **Developers** — direct address: `https://www.discogs.com/settings/developers`.
3. Click **Generate new token** and copy it.
4. In Curator: **Settings › Online**, tick **Discogs**, paste into **Discogs token** and **Save**.

The token gives read-only access to the public catalogue. If it leaks, generate a new one on the same page (the old one stops working). **Export settings** never includes keys or tokens. On disk, keys and tokens are stored encrypted with your Windows account (DPAPI): a copy of the settings file on another computer or account does not reveal them, and they never appear in the error log.

All lookups use **HTTPS only**, with certificate checks, and only to the servers of these sources (redirects included); any other address is refused.

### What is sent
Title, artist, album and duration of the tracks being checked and, for AcoustID, the acoustic fingerprint. **Never** the files, their paths or personal data. Answers are cached for 30 days (configurable) to avoid repeated queries.

## 13. Issues: damaged files

![Issues](../images/en/issues.png)

The analysis records **damaged** files (decoding errors, files truncated by an interrupted copy or download) and **unreadable** ones; in the Library they appear in red. The Issues tab keeps the history with the first and last time each was seen. When a new analysis no longer finds the problem (the file was replaced or repaired), it becomes **Resolved**.

Buttons: Show in File Explorer · Analyse again · Clear resolved · Move to duplicates folder · Send to Recycle Bin. Double-click a row to listen to the file.

## 14. History and undo

Every run creates a **batch**. Select a batch to see each operation (source, destination, status, detail); double-click an operation to listen to the file where it is now. **Undo batch…** reverts moves, copies and tag writes, with the usual confirmation. Files sent to the Recycle Bin are restored from the Windows Recycle Bin; permanent deletions cannot be undone.

## 15. Safety: confirmations, PIN and crash protection

![Confirmation](../images/en/confirm.png)

Before any change Curator shows **every** operation and the space involved:

- Move, copy and tag writes: a simple confirmation.
- **Recycle Bin**: you must tick *“I understand that these files will be sent to the Recycle Bin”*.
- **Permanent deletion**: a red warning, and the PIN below (with the PIN turned off, you type the word **delete**).

### Deletion PIN (4 digits)

Sending to the Recycle Bin and deleting also ask for a **4-digit PIN**. At the first deletion Curator asks you to create it. It exists only to prevent deletions by mistake, so it **can be redefined at any time without the current one**: click **Forgot? Redefine** in the confirmation, or *Settings › Main settings › Security › Redefine PIN*. In the same place choose when it is asked: *Recycle Bin and permanent deletion* (default), *Permanent deletion only* or *Off*. The PIN is stored only as a salted hash and is never exported with the settings.

There is no option to skip these confirmations, not even on the command line. Every operation is listed without truncation — including companion files (covers, `.lrc`, `.cue`, `.txt`) moved along and empty folders to be removed.

### If Curator closes unexpectedly

- Analysis results are saved to the catalogue continuously (every half second), so finished files are never lost.
- At the next start Curator offers to **continue the interrupted analysis**; already analysed files are skipped.
- A file that was being read during two crashes in a row is skipped and listed in **Issues** as *Stopped Curator*; *Analyse again* there retries it on purpose.
- The catalogue is checked after an unexpected exit. A **daily backup** (last 3 kept) can be restored if it is damaged; your audio files are never touched.
- Unexpected errors are shown in a message and written to the log folder; the program keeps running.
- The list, details, plans and searches work in the background, so the window does not freeze with large libraries.

## 16. Settings, import and export

**Main settings** holds the most used options:

- **General**: language, **theme** (follow Windows / light / dark), files analysed in parallel (Automatic = by cores and performance mode), keep running in the notification area when closing, **while playing, clicking another track plays it**, **detect and analyse files added to the library folders automatically** and **how often** the folders are checked.
- **Analysis**: audio hash, fingerprint, waveform, “fake lossless” detection, **Analysis performance** (Balanced / High performance), waveform resolution.
- **Duplicates**: comparison levels, similarity thresholds, **rule order** for the kept copy (`lossless, spectral, bitrate, sample_rate, bit_depth, tags, cover, path_length, quality, newest, oldest`), keep copies that complete another album.
- **Organisation**: default destination, pattern, duplicates folder, what to do when removing duplicates (folder / Recycle Bin / delete), move covers and cue sheets along, remove empty folders.
- **Online**: section 12.
- **Security**: when the PIN is asked, **Redefine PIN**, and buttons to open the **backups** and **logs** folders.
- **External tools**: alternative paths for `ffmpeg`, `ffprobe` and `fpcalc` (normally not needed).

Every option is in the form itself, including extensions, exclusions, maximum name length and the character replacement table. Buttons: export/import settings (without keys, PIN/PIN scope or local tool paths), **Export library** (full JSON or CSV) and **Import library** (valid local paths only). The format is described in [DATA_FORMAT.md](DATA_FORMAT.md).

The interface also remembers the list's sort order, the expanded views and the volume.

## 17. Command line

`curator-cli.exe` is in the program folder. On Linux, the `.deb` package installs the `curator-cli` command; in the portable `.tar.gz` it is `Curator/curator-cli`.

```
curator-cli scan [FOLDERS/FILES…] [--force]
curator-cli dupes [--of FILES…] [--plan plan.json] [--action quarantine|trash|delete]
curator-cli organize --plan plan.json [--dest FOLDER | --in-place] [--folder FOLDER [--no-recursive]]
                     [--group-by artist|artist_year|genre|genre_subgenre|initial|albumartist|album|year|pattern]
                     [--pattern P] [--copy]
curator-cli misplaced [--fields artist,album,year,genre,subgenre] [--folder FOLDER] [--dest FOLDER] [--plan plan.json]
curator-cli diagnose [--folder FOLDER] [--fix all|categories] [--plan plan.json]
curator-cli move SOURCE DEST --plan plan.json [--flat] [--no-recursive] [--only-audio] [--copy]
curator-cli apply plan.json
curator-cli history
curator-cli undo BATCH
curator-cli lookup FILES…
curator-cli export out.json [--csv] [--waveform]
curator-cli import library.json
curator-cli config [key] [value]
curator-cli pin [--clear]
```

Commands that change files only **write plans**; `apply` lists the operations and asks you to type `yes` (or `delete` for permanent deletion) and then the PIN when deleting. `pin` defines or redefines the PIN (the old one is not asked); `pin --clear` removes it. Without an interactive terminal nothing runs.

## 18. Where data lives and privacy

- Installed (Windows): `%LOCALAPPDATA%\curator\` (SQLite catalogue, history, cache and settings).
- Linux: `~/.local/share/curator/` (catalogue, history and settings) and `~/.cache/curator/` (cache).
- Portable: the `data` sub-folder next to `Curator.exe` (or `Curator` on Linux).
- Elsewhere: set the `CURATOR_HOME` environment variable.
- In the same folder: `backups\` (daily catalogue copies) and `logs\` (error reports, useful when reporting a problem).

Curator has no telemetry. The internet is used only by the online check, once you enable it. Watching the library folders happens entirely on your computer.

## 19. FAQ and troubleshooting

**I clicked analyse and nothing happened.** Check that there are folders under *Library folders*. The progress panel appears right below; if the window was closed, the analysis continues in the notification area.

**The analysis slows the computer down.** Untick **High performance** or use **Pause**.

**I copied an album into the library folder and it did not appear.** Wait up to the check interval (30 s by default) plus a few seconds for the copy to settle; check that *Settings › General › Detect and analyse files… automatically* is on. **Analyse library** always works too.

**A track does not play.** Rare formats are converted temporarily — wait for “Preparing…”. If the file is damaged, it shows up in red and in the Issues tab.

**Clicking another track interrupts the one I was listening to.** That is the *While playing, clicking another track plays it* option (Settings › General); untick it to keep listening while browsing.

**A track has no genre and the online check did not fix it.** Set *Show* to *Only empty fields*: the field is listed as *missing* (with a suggestion) or *not found*. For *not found*, double-click the *Suggested* cell, type the genre and write it.

**I wrote tags and the list still shows the old value.** The list refreshes right after the operation; if the file was in use by another program, the operation reports the failure in the result message — close the other program and try again.

**Why was a duplicate copy not marked for removal?** It belongs to another album (“Keep (other album)”); untick *Keep copies that complete another album* to remove it.

**A FLAC got a ⚠ but I know it is original.** Look at the spectrogram: if the drop is gradual, ignore it. Masters with a strong low-pass filter can mislead the metric.

**I organised something wrongly.** Open **History**, select the batch and click **Undo batch…**.

**Tips**
- Back up before your first large reorganisation.
- Start by copying to a new folder to try a pattern.
- Use **Diagnosis** to see the state of the library before organising.
- Live versions and remasters can fall under “similar metadata” — listen to both before removing.
