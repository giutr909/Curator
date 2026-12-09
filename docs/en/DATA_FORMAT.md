# Data format — Curator

🇧🇷 [Português](../pt-BR/FORMATO_DE_DADOS.md) · 🇺🇸 English · 🇪🇸 [Español](../es/FORMATO_DE_DATOS.md)

All of Curator's data can be exported as structured UTF-8 documents, readable by people and by other programs, and imported back.

## Where data lives

| File | Contents |
|---|---|
| `%LOCALAPPDATA%\curator\library.sqlite` | Working catalogue (SQLite): tracks, online answers, HTTP cache, history. |
| `%LOCALAPPDATA%\curator\settings.json` | Settings. |

## Library document (`curator-library`)

Exported from **Settings › Export library…** or `curator-cli export out.json [--waveform]`. Schema: [`schemas/curator-library.schema.json`](../../schemas/curator-library.schema.json).

```json
{
  "format": "curator-library",
  "version": 1,
  "generator": "Curator 1.0.0",
  "exported_at": "2026-12-08T21:00:00-0300",
  "track_count": 1,
  "tracks": [
    {
      "file":     { "path": "D:\\Music\\Band\\01 - Track.flac", "size": 31457280, "mtime": 1733700000.0, "file_hash": "…" },
      "audio":    { "codec": "flac", "lossless": 1, "bitrate": 1011000, "sample_rate": 44100, "bit_depth": 16, "channels": 2, "duration": 245.3, "audio_hash": "flacmd5:…" },
      "metadata": { "title": "Track", "artist": "Band", "albumartist": "Band", "album": "Album", "genre": "Rock", "year": 1999, "track_no": 1, "has_cover": 1 },
      "analysis": { "fingerprint": "…", "fingerprint_kind": "chroma32", "spectral_cutoff_hz": 21900.0, "suspect_lossy": 0, "quality_score": 87.5 },
      "tags":     { "title": "Track", "artist": "Band", "date": "1999", "…": "…" },
      "online":   { "musicbrainz": { "…": "…" }, "wikipedia": { "…": "…" } }
    }
  ]
}
```

- `file`: physical identity. `file_hash` = 160-bit BLAKE2b of the whole file.
- `audio`: technical data. `audio_hash` identifies the audio regardless of tags: `flacmd5:` (the FLAC's own MD5), `pcm:` (WAV) or `dec:` (MD5 of audio decoded by FFmpeg).
- `metadata`: normalised fields Curator works with.
- `analysis`: `fingerprint` is Base64 of 32-bit little-endian integers. `chromaprint` comes from `fpcalc`; `chroma32` is Curator's own fingerprint (one value every ~93 ms, from a smoothed chromagram). `waveform` (optional) holds peaks normalised 0–1.
- `tags`: every tag found, lower-case keys.
- `online`: the last answer of each source.

Import merges by file path: existing tracks are updated and new ones added.

## Plan document (`curator-plan`)

```json
{
  "format": "curator-plan", "version": 1, "generator": "Curator 1.0.0", "created_at": "…",
  "plan": {
    "id": "a1b2c3d4e5f6", "title": "organize",
    "operations": [
      { "kind": "move", "src": "D:\\in\\x.mp3", "dst": "D:\\out\\Band\\Album (1999)\\01 - X.mp3",
        "reason": "organize", "track_id": 12, "tags": {}, "selected": true }
    ]
  }
}
```

`kind`: `move`, `copy`, `quarantine` (to the duplicates folder), `trash` (Recycle Bin), `delete` (permanent) or `retag` (write `tags`). Plans can be edited by hand (e.g. `"selected": false`) and run with `curator-cli apply plan.json` or opened in the Organise tab — always with confirmation.

## Settings (`curator-settings`)

`{"format": "curator-settings", "version": 1, "settings": {…}}` — same content as `settings.json`. API keys, tokens and the deletion PIN hash are left out on export.

## CSV

Flat table (`;` separator, UTF-8 with BOM so spreadsheets open it directly) with the technical and metadata columns. Export only.

## History (SQLite, `journal` table)

`batch`, `at` (Unix time), `action`, `src`, `dst`, `status` (`ok`/`error`), `detail` (JSON: reason, error, or previous and new tags for `retag`).
