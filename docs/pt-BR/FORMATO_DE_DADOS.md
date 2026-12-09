# Formato de dados — Curator

🇧🇷 Português · 🇺🇸 [English](../en/DATA_FORMAT.md) · 🇪🇸 [Español](../es/FORMATO_DE_DATOS.md)

Todos os dados do Curator podem ser exportados em documentos UTF-8 estruturados, legíveis por pessoas e por outros programas, e importados de volta.

## Onde ficam os dados

| Arquivo | Conteúdo |
|---|---|
| `%LOCALAPPDATA%\curator\library.sqlite` | Catálogo de trabalho (SQLite): faixas, respostas online, cache HTTP, histórico. |
| `%LOCALAPPDATA%\curator\settings.json` | Configurações. |

## Documento de biblioteca (`curator-library`)

Exportado em **Configurações › Exportar biblioteca…** ou `curator-cli export saida.json [--waveform]`. Esquema: [`schemas/curator-library.schema.json`](../../schemas/curator-library.schema.json).

```json
{
  "format": "curator-library",
  "version": 1,
  "generator": "Curator 1.0.0",
  "exported_at": "2026-12-08T21:00:00-0300",
  "track_count": 1,
  "tracks": [
    {
      "file":     { "path": "D:\\Música\\Banda\\01 - Faixa.flac", "size": 31457280, "mtime": 1733700000.0, "file_hash": "…" },
      "audio":    { "codec": "flac", "lossless": 1, "bitrate": 1011000, "sample_rate": 44100, "bit_depth": 16, "channels": 2, "duration": 245.3, "audio_hash": "flacmd5:…" },
      "metadata": { "title": "Faixa", "artist": "Banda", "albumartist": "Banda", "album": "Álbum", "genre": "Rock", "year": 1999, "track_no": 1, "has_cover": 1 },
      "analysis": { "fingerprint": "…", "fingerprint_kind": "chroma32", "spectral_cutoff_hz": 21900.0, "suspect_lossy": 0, "quality_score": 87.5 },
      "tags":     { "title": "Faixa", "artist": "Banda", "date": "1999", "…": "…" },
      "online":   { "musicbrainz": { "…": "…" }, "wikipedia": { "…": "…" } }
    }
  ]
}
```

- `file`: identificação física. `file_hash` = BLAKE2b de 160 bits do arquivo inteiro.
- `audio`: dados técnicos. `audio_hash` identifica o áudio independentemente das tags: `flacmd5:` (MD5 do próprio FLAC), `pcm:` (WAV) ou `dec:` (MD5 do áudio decodificado pelo FFmpeg).
- `metadata`: campos normalizados usados pelo Curator.
- `analysis`: `fingerprint` é Base64 de inteiros de 32 bits (little-endian). `chromaprint` vem do `fpcalc`; `chroma32` é a impressão digital própria do Curator (um valor a cada ~93 ms, a partir de um cromagrama suavizado). `waveform` (opcional) são picos normalizados de 0 a 1.
- `tags`: todas as tags encontradas, com chaves em minúsculas.
- `online`: última resposta de cada fonte.

A importação mescla pelo caminho do arquivo: faixas existentes são atualizadas e novas são acrescentadas.

## Documento de plano (`curator-plan`)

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

`kind`: `move`, `copy`, `quarantine` (para a pasta de duplicados), `trash` (Lixeira), `delete` (permanente) ou `retag` (gravar `tags`). Planos podem ser editados à mão (por exemplo, `"selected": false`) e executados com `curator-cli apply plano.json` ou abertos na aba Organizar — sempre com confirmação.

## Configurações (`curator-settings`)

`{"format": "curator-settings", "version": 1, "settings": {…}}` — o mesmo conteúdo de `settings.json`. Chaves de API, tokens e o hash do PIN de exclusão ficam de fora na exportação.

## CSV

Tabela plana (separador `;`, UTF-8 com BOM para abrir direto em planilhas) com as colunas técnicas e de metadados. Só exportação.

## Histórico (SQLite, tabela `journal`)

`batch`, `at` (tempo Unix), `action`, `src`, `dst`, `status` (`ok`/`error`), `detail` (JSON: motivo, erro, ou tags anteriores e novas em `retag`).
