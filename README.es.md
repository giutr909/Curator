<p align="center">
  <img src="src/curator/assets/curator.png" width="88" alt="Curator">
</p>

<h1 align="center">Curator</h1>

<p align="center">
  <strong>Analizador de bibliotecas de audio offline-first, buscador de duplicados en 4 niveles, detector de falso lossless y organizador de carpetas.</strong><br>
  Software libre (GPL-3.0-or-later) para Windows x64 y Linux x64 (Ubuntu/Debian), diseñado para macOS.
</p>

<p align="center">
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.md">English</a> ·
  <strong>Español</strong>
</p>

<p align="center">
  <strong>Documentación:</strong>
  <a href="docs/es/MANUAL.md">Manual del usuario</a> ·
  <a href="docs/es/SEGURIDAD.md">Seguridad</a> ·
  <a href="docs/es/FORMATO_DE_DATOS.md">Formato de datos</a> ·
  <a href="docs/es/ARQUITECTURA.md">Arquitectura</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

![Curator — Biblioteca con forma de onda, panel de detalles y reproductor compartido](docs/images/es/library.png)

> **Nada cambia en el disco sin su autorización.** Toda acción — organizar, mover, copiar, poner en cuarentena, enviar a la Papelera, eliminar o reescribir etiquetas — genera primero un plan revisable y luego pide su confirmación con la lista completa de archivos afectados, incluidos los archivos acompañantes (portadas, `.lrc`, `.cue`, `.txt`) y las carpetas vacías que se eliminarán. No existe ninguna opción para saltarla, ni siquiera en la línea de comandos.

> **Novedad: versión para Linux.** Curator 1.0.1 ya está disponible para Linux como paquete `.deb` (Ubuntu 22.04+ / Debian 12+) y `.tar.gz` portátil — vea [Plataformas e instalación](#plataformas-e-instalación).
>
> **Versión 1.0.0 — primera versión estable.** Endurecimiento completo de seguridad: los ajustes importados nunca sobrescriben las rutas de ejecutables locales (`ffmpeg`, `ffprobe`, `fpcalc`) ni el PIN de borrado; las etiquetas y fragmentos en línea se escapan en HTML y se bloquea la carga de recursos externos/UNC; las bibliotecas importadas rechazan URLs/protocolos y FFmpeg/ffprobe se restringen a protocolos locales; confirmación completa en interfaz y CLI. Vea el [CHANGELOG](CHANGELOG.md).

Curator tiene dos partes:

- una **aplicación de escritorio** (`Curator.exe` en Windows, `curator` en Linux) con reproductor compartido en todas las pestañas, forma de onda, espectrograma del archivo completo, buscador de duplicados en 4 niveles, organizador de carpetas, diagnóstico de la biblioteca y consulta en línea opcional;
- una **herramienta de línea de comandos** (`curator-cli.exe` / `curator-cli`) para análisis por lotes, informes de duplicados, diagnóstico, generación de planes, ejecución confirmada y deshacer.

## Resumen

| | |
|---|---|
| **Análisis** | Etiquetas (todos los campos + portada incrustada), códec, contenedor, tasa de bits, muestreo, profundidad de bits, canales, duración, tamaño, forma de onda pico+RMS, hash del archivo, hash del audio decodificado, huella acústica (`chroma32` / Chromaprint), nota de calidad 0–100 |
| **Formatos de audio** | MP3, FLAC, ALAC/AAC/M4A, Ogg Vorbis, Opus, WMA/WMA Lossless, WAV, AIFF, APE, WavPack, Musepack, DSD (`DSF`/`DFF`), TTA, TAK, AC-3, DTS, PCM y más (**FFmpeg 9.1** integrado) |
| **Falso sin pérdida** | El análisis de corte espectral y pendiente señala archivos FLAC/WAV procedentes de MP3/AAC con explicación clara y espectrograma del archivo completo en memoria constante |
| **Duplicados** | 4 niveles: 1. archivo idéntico · 2. audio decodificado idéntico · 3. huella acústica · 4. metadatos similares. Orden de preferencia configurable, protección de álbumes completos, decisiones por lotes, carpeta de duplicados / Papelera / borrado definitivo |
| **Organización** | Automática (estándares o patrón propio, patrón separado para recopilatorios), pistas fuera de lugar, diagnóstico 0–100 con plan de corrección, movimiento manual, archivos acompañantes, limpieza de carpetas vacías, historial completo y deshacer |
| **Consulta en línea** | Desactivada por defecto. MusicBrainz, AcoustID (`fpcalc 1.6.2`), Cover Art Archive, Discogs y Wikipedia — revisión en dos pasos, sugerencias editables, caché local SQLite, solo HTTPS hacia servidores de confianza |
| **Seguridad** | Confirmación obligatoria (GUI y CLI), PIN de 4 dígitos para eliminaciones (PBKDF2-SHA256), claves de API cifradas con DPAPI, guardado cada 0,5 s, reanudación de análisis y copias diarias del catálogo |
| **Datos abiertos** | Catálogo local en SQLite (WAL), JSON documentado (`curator-library` con JSON Schema en [`schemas/`](schemas/)), planes (`curator-plan`), ajustes en JSON y CSV para hojas de cálculo |
| **Plataformas** | **Windows 10/11 x64** (instalador y portátil con FFmpeg/fpcalc integrados) · **Linux x64** (`.deb` para Ubuntu 22.04+ / Debian 12+ y `.tar.gz` portátil, con FFmpeg/fpcalc del sistema) · **macOS** desde el código fuente; `.dmg` previsto |
| **Idiomas** | Português (Brasil) · English · Español |
| **Licencia** | [GPL-3.0-or-later](LICENSE) · [Términos de uso](TERMS_OF_USE.md) |

## Capturas de pantalla

Versión 1.0.0, interfaz en español (portugués e inglés también disponibles en *Ajustes → Idioma*).

| Tema claro | Tema oscuro |
|---|---|
| ![Biblioteca, tema claro](docs/images/es/library.png) | ![Biblioteca, tema oscuro](docs/images/es/library_dark.png) |

| Sintaxis de búsqueda y filtros | Espectrograma del archivo completo |
|---|---|
| ![Búsqueda y filtros](docs/images/es/library_filters.png) | ![Espectrograma](docs/images/es/library_spectrogram.png) |

| Detección de falso sin pérdida | Buscador de duplicados (4 niveles) |
|---|---|
| ![Falso sin pérdida](docs/images/es/lossy_check.png) | ![Duplicados](docs/images/es/duplicates.png) |

| Diagnóstico de la biblioteca (nota 0–100) | Organización automática |
|---|---|
| ![Diagnóstico](docs/images/es/organize_diagnosis.png) | ![Organización automática](docs/images/es/organize_auto.png) |

| Confirmación obligatoria y PIN | Consulta en línea en dos pasos (opcional) |
|---|---|
| ![Confirmación con PIN](docs/images/es/confirm.png) | ![Consulta en línea](docs/images/es/online.png) |

<details>
<summary>Más capturas (editor de metadatos, fuera de lugar, movimiento manual, propiedades, problemas, ajustes)</summary>

| Editor de metadatos y portada | Propiedades completas de la pista |
|---|---|
| ![Editor de metadatos](docs/images/es/metadata.png) | ![Propiedades](docs/images/es/properties.png) |

| Pistas fuera de lugar | Movimiento manual de carpetas |
|---|---|
| ![Fuera de lugar](docs/images/es/organize_misplaced.png) | ![Movimiento manual](docs/images/es/organize_manual.png) |

| Archivos dañados e ilegibles | Ajustes y privacidad |
|---|---|
| ![Pestaña Problemas](docs/images/es/issues.png) | ![Ajustes](docs/images/es/settings.png) |

</details>

## Funciones en detalle

**Análisis y reproducción**
- **Reproductor compartido** en todas las pestañas salvo Ajustes: Espacio para reproducir/pausar, línea de tiempo y búsqueda en la forma de onda, la reproducción sigue a la pista seleccionada para comparar copias de oído en cualquier lista.
- **Búsqueda, filtros y orden:** sintaxis `campo:valor` (`genre:rock year:>=2000 format:flac`), filtros por cualquier campo, estado o etiqueta personalizada, orden ascendente/descendente en cada columna (vacíos siempre al final), vista expandida (`F11`).
- **Vigilancia automática:** detecta archivos añadidos o eliminados en carpetas locales, externas o de red y analiza de forma incremental solo lo que cambió.
- **Seguimiento de archivos dañados:** las pistas truncadas o corruptas se muestran en rojo y se registran en **Problemas**; los archivos que bloquean el decodificador dos veces se omiten automáticamente.

**Duplicados y organización**
- **Reglas de conservación:** orden configurable (sin pérdida, corte espectral, tasa de bits, muestreo, profundidad de bits, etiquetas, portada, longitud de ruta, calidad, más reciente/antiguo). Las copias que completan otro álbum o lanzamiento oficial se conservan automáticamente.
- **Modos de organización:** *Automático* (ámbito + estándar o patrón propio), *Fuera de lugar* (artista, álbum, año, género, subgénero), *Diagnóstico* (nota 0–100 con planes de corrección) y *Manual* (mover/copiar carpetas).
- **Historial reversible:** cada plan ejecutado genera un lote en **Historial**; los movimientos, copias y cambios de etiquetas pueden deshacerse con el mismo flujo de confirmación.

**Consulta en línea (opcional)**
- Desactivada hasta activarse en *Ajustes → En línea*. Consulta MusicBrainz, AcoustID, Cover Art Archive, Discogs y Wikipedia, mostrando los valores locales junto a las sugerencias y su grado de coincidencia.
- *Nota sobre Shazam:* los servicios comerciales de ese tipo no ofrecen API pública abierta; Curator utiliza **AcoustID (Chromaprint)**, que es abierto y cumple la misma función.

## Privacidad y seguridad

Curator funciona localmente en su computadora, **sin servidor, sin cuentas y sin telemetría**.

- **Offline por defecto:** nada sale de su equipo hasta que active la consulta en línea. Al activarla, solo se permiten conexiones HTTPS hacia una lista fija de servidores de confianza (`musicbrainz.org`, `acoustid.org`, `discogs.com`, `coverartarchive.org`, `archive.org`, `wikipedia.org`, `wikimedia.org`), con límite de tamaño y sin envío de datos personales.
- **Decodificación estrictamente local:** FFmpeg y ffprobe aceptan solo archivos locales reales y se ejecutan con `-protocol_whitelist file,pipe` / `file`, impidiendo cualquier acceso a internet incluso desde bibliotecas importadas o archivos manipulados.
- **Claves y PIN protegidos:** las claves opcionales (AcoustID/Discogs) se cifran en disco con Windows DPAPI (en Linux, protegidas por los permisos de su carpeta de usuario) y se eliminan de los registros; el PIN de 4 dígitos se guarda solo como hash PBKDF2-SHA256 con sal; ni claves, ni PIN/alcance, ni rutas locales de herramientas se exportan ni se modifican al importar ajustes.
- **Visualización HTML segura:** todas las etiquetas, nombres de archivo y fragmentos en línea se escapan en HTML, los enlaces solo admiten `http://`/`https://` y el panel de detalles bloquea la carga de recursos externos o SMB/UNC.

Modelo de seguridad completo: [docs/es/SEGURIDAD.md](docs/es/SEGURIDAD.md) · Informar vulnerabilidades: [SECURITY.md](SECURITY.md)

## Plataformas e instalación

### Windows 10 / 11 (x64)
Descargue desde [Releases](https://github.com/giutr909/Curator/releases):

- **Instalador:** `Curator-1.0.1-win64-setup.exe` — instala Curator en portugués, inglés o español.
- **Portátil:** `Curator-1.0.1-win64-portable.zip` — sin instalación; extraiga y ejecute `Curator.exe` (ajustes, catálogo y registros quedan en `./data` junto al ejecutable).

Ambos paquetes incluyen **FFmpeg 9.1** y **fpcalc 1.6.2** (verificados por SHA-256 durante la compilación). No hace falta instalar nada más.

### Linux (x64)
Descargue desde [Releases](https://github.com/giutr909/Curator/releases):

- **Paquete Debian:** `curator_1.0.1_amd64.deb` — para Ubuntu 22.04+, Debian 12+ y derivados (Linux Mint, Pop!_OS, elementary OS…). Instálelo con
  ```bash
  sudo apt install ./curator_1.0.1_amd64.deb
  ```
  `apt` instala también las dependencias, incluidos **FFmpeg** y **fpcalc** (`libchromaprint-tools`) de la distribución. Curator aparece en el menú de aplicaciones; `curator` y `curator-cli` quedan disponibles en la terminal. Para desinstalar: `sudo apt remove curator`.
- **Portátil:** `Curator-1.0.1-linux-amd64.tar.gz` — cualquier distribución x64 con glibc 2.35+. Extraiga y ejecute `Curator/Curator`. FFmpeg y fpcalc no vienen incluidos: instálelos desde su distribución (p. ej. `sudo apt install ffmpeg libchromaprint-tools`). Para guardar ajustes, catálogo y registros junto al programa, cree un archivo vacío `portable.txt` al lado de `Curator`.

Los ajustes, el catálogo y los registros quedan en `~/.local/share/curator/` (caché en `~/.cache/curator/`).

### macOS
El núcleo (`src/curator/core/`) y la interfaz Qt 6 (`PySide6`) son multiplataforma y se ejecutan desde el código fuente en macOS con Python 3.11+ y `ffmpeg` / `chromaprint` (`fpcalc`) de Homebrew. Un paquete `.dmg` está previsto.

## Uso rápido y línea de comandos

1. **Biblioteca** › *Añadir carpeta…* › *Analizar biblioteca*.
2. **Duplicados** › *Buscar en toda la biblioteca* › revise › *Mover marcados a la carpeta de duplicados…*.
3. **Organizar** › *Automático* o *Diagnóstico* › *Generar plan* › desmarque lo que no quiera › *Ejecutar operaciones marcadas…*.
4. **Historial** › seleccione un lote › *Deshacer lote…* si hace falta.

```powershell
curator-cli scan "D:\Música"
curator-cli dupes --plan duplicados.json
curator-cli diagnose --fix all --plan correccion.json
curator-cli organize --in-place --group-by artist --plan organizar.json
curator-cli apply organizar.json  # muestra todas las operaciones y exige confirmación escrita
curator-cli history
curator-cli undo <id-del-lote>
curator-cli pin
```

## Compilar desde el código

Requisitos: Python 3.11+ (64 bits).

```powershell
python -m venv .venv
.venv\Scripts\pip install -e .[dev]
.venv\Scripts\python -m curator          # aplicación de escritorio
.venv\Scripts\python -m pytest           # pruebas
.venv\Scripts\python scripts\build.py    # PyInstaller + ZIP portátil + instalador Inno Setup
```

Los paquetes Linux (`.deb` + `.tar.gz`) se generan dentro de un contenedor Ubuntu 22.04, para funcionar en Ubuntu 22.04+ / Debian 12+:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_linux.ps1   # desde Windows, mediante Docker
```
```bash
python3 scripts/build_deb.py                                       # directamente en Ubuntu/Debian
```

## Documentación

- Manual del usuario (con capturas): [Español](docs/es/MANUAL.md) · [Português](docs/pt-BR/MANUAL.md) · [English](docs/en/MANUAL.md)
- Seguridad: [Español](docs/es/SEGURIDAD.md) · [Português](docs/pt-BR/SEGURANCA.md) · [English](docs/en/SECURITY.md)
- Formato de datos y JSON Schema: [Español](docs/es/FORMATO_DE_DATOS.md) · [Português](docs/pt-BR/FORMATO_DE_DADOS.md) · [English](docs/en/DATA_FORMAT.md) · [`schemas/`](schemas/)
- Arquitectura: [Español](docs/es/ARQUITECTURA.md) · [Português](docs/pt-BR/ARQUITETURA.md) · [English](docs/en/ARCHITECTURE.md)
- [Changelog](CHANGELOG.md) · [Contribuir](CONTRIBUTING.md) · [Términos de uso](TERMS_OF_USE.md) · [Avisos de terceros](THIRD_PARTY_NOTICES.txt)

## Licencia

Copyright © los colaboradores de Curator.

Este programa es software libre: puede redistribuirlo y/o modificarlo bajo los términos de la Licencia Pública General GNU (GPL) publicada por la Free Software Foundation, versión 3 o (a su elección) cualquier versión posterior. Se distribuye SIN NINGUNA GARANTÍA. Vea [LICENSE](LICENSE).
