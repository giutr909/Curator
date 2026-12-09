# Formato de datos — Curator

🇧🇷 [Português](../pt-BR/FORMATO_DE_DADOS.md) · 🇺🇸 [English](../en/DATA_FORMAT.md) · 🇪🇸 Español

Todos los datos de Curator se pueden exportar en documentos UTF-8 estructurados, legibles por personas y por otros programas, e importarse de nuevo.

## Dónde están los datos

| Archivo | Contenido |
|---|---|
| `%LOCALAPPDATA%\curator\library.sqlite` | Catálogo de trabajo (SQLite): pistas, respuestas en línea, caché HTTP, historial. |
| `%LOCALAPPDATA%\curator\settings.json` | Ajustes. |

## Documento de biblioteca (`curator-library`)

Se exporta en **Ajustes › Exportar biblioteca…** o con `curator-cli export salida.json [--waveform]`. Esquema: [`schemas/curator-library.schema.json`](../../schemas/curator-library.schema.json).

```json
{
  "format": "curator-library",
  "version": 1,
  "generator": "Curator 1.0.0",
  "exported_at": "2026-12-08T21:00:00-0300",
  "track_count": 1,
  "tracks": [
    {
      "file":     { "path": "D:\\Música\\Banda\\01 - Pista.flac", "size": 31457280, "mtime": 1733700000.0, "file_hash": "…" },
      "audio":    { "codec": "flac", "lossless": 1, "bitrate": 1011000, "sample_rate": 44100, "bit_depth": 16, "channels": 2, "duration": 245.3, "audio_hash": "flacmd5:…" },
      "metadata": { "title": "Pista", "artist": "Banda", "albumartist": "Banda", "album": "Álbum", "genre": "Rock", "year": 1999, "track_no": 1, "has_cover": 1 },
      "analysis": { "fingerprint": "…", "fingerprint_kind": "chroma32", "spectral_cutoff_hz": 21900.0, "suspect_lossy": 0, "quality_score": 87.5 },
      "tags":     { "title": "Pista", "artist": "Banda", "date": "1999", "…": "…" },
      "online":   { "musicbrainz": { "…": "…" }, "wikipedia": { "…": "…" } }
    }
  ]
}
```

- `file`: identidad física. `file_hash` = BLAKE2b de 160 bits del archivo completo.
- `audio`: datos técnicos. `audio_hash` identifica el audio con independencia de las etiquetas: `flacmd5:` (MD5 propio del FLAC), `pcm:` (WAV) o `dec:` (MD5 del audio decodificado por FFmpeg).
- `metadata`: campos normalizados con los que trabaja Curator.
- `analysis`: `fingerprint` es Base64 de enteros de 32 bits little-endian. `chromaprint` proviene de `fpcalc`; `chroma32` es la huella propia de Curator (un valor cada ~93 ms, a partir de un cromagrama suavizado). `waveform` (opcional) contiene picos normalizados de 0 a 1.
- `tags`: todas las etiquetas encontradas, con claves en minúsculas.
- `online`: última respuesta de cada fuente.

La importación combina por ruta de archivo: las pistas existentes se actualizan y las nuevas se añaden.

## Documento de plan (`curator-plan`)

```json
{
  "format": "curator-plan", "version": 1, "generator": "Curator 1.0.0", "created_at": "…",
  "plan": {
    "id": "a1b2c3d4e5f6", "title": "organize",
    "operations": [
      { "kind": "move", "src": "D:\\in\\x.mp3", "dst": "D:\\out\\Banda\\Álbum (1999)\\01 - X.mp3",
        "reason": "organize", "track_id": 12, "tags": {}, "selected": true }
    ]
  }
}
```

`kind`: `move`, `copy`, `quarantine` (a la carpeta de duplicados), `trash` (Papelera), `delete` (permanente) o `retag` (escribir `tags`). Los planes se pueden editar a mano (p. ej. `"selected": false`) y ejecutar con `curator-cli apply plan.json` o abrir en la pestaña Organizar — siempre con confirmación.

## Ajustes (`curator-settings`)

`{"format": "curator-settings", "version": 1, "settings": {…}}` — el mismo contenido que `settings.json`. Las claves de API, los tokens y el hash del PIN de borrado se omiten al exportar.

## CSV

Tabla plana (separador `;`, UTF-8 con BOM para abrirla directamente en hojas de cálculo) con las columnas técnicas y de metadatos. Solo exportación.

## Historial (SQLite, tabla `journal`)

`batch`, `at` (tiempo Unix), `action`, `src`, `dst`, `status` (`ok`/`error`), `detail` (JSON: motivo, error, o etiquetas anteriores y nuevas en `retag`).
