# Curator

🇧🇷 [Português](README.pt-BR.md) · 🇺🇸 [English](README.md) · 🇪🇸 Español

**Analizador, buscador de duplicados y organizador de bibliotecas de audio.** Software libre (GPL-3.0-or-later), hecho primero para Windows x64 y pensado para portarse a Linux y macOS.

Curator lee cada pista de su biblioteca — metadatos, duración, calidad técnica, forma de onda, tamaño, portada y una huella acústica — y con ello encuentra copias duplicadas, triplicadas, etc., incluso en formatos, tasas de bits o etiquetas distintas. También contrasta los datos con fuentes públicas en internet y reorganiza las carpetas como usted defina. **Nada se mueve, elimina ni reescribe sin su autorización en ese momento.**

![Curator](docs/images/es/library.png)

## Funciones

**Análisis**
- Todos los formatos comunes: MP3, FLAC, ALAC/AAC/M4A, Ogg Vorbis, Opus, WMA, WAV, AIFF, APE, WavPack, Musepack, DSF/DFF, TTA y otros (mediante FFmpeg cuando hace falta).
- Metadatos (todas las etiquetas, incluida la portada), códec, contenedor, tasa de bits, frecuencia de muestreo, profundidad de bits, canales, duración y tamaño.
- Forma de onda, hash del archivo, hash del audio decodificado (ignora etiquetas) y huella acústica.
- Detección de archivos "sin pérdida" falsos (FLAC/WAV hechos a partir de MP3/AAC) por análisis espectral, con una explicación clara del resultado y **espectrograma**.
- Forma de onda detallada (pico + RMS) y **reproductor** integrado en todas las pestañas salvo Ajustes: Espacio para reproducir/pausar, línea de tiempo y onda para ir a un punto, la reproducción sigue a la pista seleccionada, para comparar versiones de oído desde cualquier lista.
- **Búsqueda, filtros y orden**: sintaxis `campo:valor` (`genre:rock year:>=2000 format:flac`), filtros por cualquier campo (formato, frecuencia de muestreo, códec, profundidad de bits, género, artista, año, estado, etiquetas personalizadas…), orden ascendente/descendente en cualquier columna.
- **Lista expandida** (F11) que muestra solo la lista y el reproductor; **tema claro y oscuro** (o seguir a Windows).
- **Detección automática** de archivos añadidos o eliminados en las carpetas de la biblioteca.
- Historial de archivos **dañados** o truncados (en **rojo** en la lista); **pausar** el análisis; modo **alto rendimiento**; la lista se actualiza durante el análisis sin mover la vista; sigue en el área de notificación al cerrar.
- **Propiedades** completas y **editor de metadatos** (una o varias pistas, campos personalizados, portada, relleno desde internet).
- Nota de calidad de 0 a 100 para cada pista — la fórmula está en el manual.
- Análisis incremental: solo se reprocesa lo que cambió. Carpetas enteras, varias carpetas o archivos sueltos.
- Protección ante fallos: resultados guardados continuamente, análisis reanudable, copia diaria del catálogo.

**Duplicados** — por lotes (toda la biblioteca) o individualmente (pistas seleccionadas), en cuatro niveles:
1. archivo idéntico; 2. audio idéntico con etiquetas distintas; 3. misma grabación en otra codificación (huella); 4. metadatos similares (sin confirmación acústica).

Escuche cualquier copia directamente desde la lista y decida una a una o por lotes (seleccionar todas, solo las conservadas, solo las que se quitan). Se sugiere conservar la mejor copia de cada grupo (orden de preferencia configurable, incluido el **corte espectral**). Se conservan las copias que completan **otro álbum** u otro **lanzamiento oficial** del artista. Las demás pueden ir a una **carpeta de duplicados**, a la **Papelera** o, si lo desea, eliminarse permanentemente.

**Organización**
- **Automático**: elija el ámbito (biblioteca, carpeta, pistas) y un estándar de catalogación — artista/álbum, artista/año, género/subgénero, inicial, álbum, año o patrón propio (`{albumartist}/{album} ({year})/{track:02} - {title}`).
- **Diagnóstico**: nota de 0 a 100 y lista de lo que no sigue el estándar (rutas, álbumes repartidos, grafías de artista, años/géneros inconsistentes, recopilatorios sin marcar…), con plan de corrección.
- **Manual**: mover o copiar una carpeta a otra.
- Patrón separado para recopilatorios.
- **Fuera de lugar**: detecta pistas cuyo artista, álbum, año, género o subgénero no coincide con su carpeta y propone el lugar correcto.
- Mover o copiar; portadas, cue sheets y letras acompañan al álbum.
- Vista previa completa, selección elemento a elemento, historial y **deshacer**.

**Consulta en línea** (desactivada hasta que usted la active) — de toda la biblioteca, de una carpeta (con o sin subcarpetas) o de las pistas seleccionadas
- MusicBrainz, AcoustID (reconocimiento por huella), Cover Art Archive, Discogs y Wikipedia.
- Dos pasos sencillos: elegir qué consultar y después revisar y escribir. Los campos vacíos siempre aparecen (como *ausente* o *no encontrado*), las sugerencias pueden editarse antes de escribir y la tabla muestra los nuevos valores después de escribir.
- Muestra junto al valor local lo que dice cada fuente, con el grado de coincidencia; solo escribe lo que usted marque. El género también se busca en los géneros de la grabación, el álbum y el artista en MusicBrainz.
- Caché local y respeto a los límites de cada servicio.

> **Shazam:** los servicios comerciales de reconocimiento de ese tipo no ofrecen una API pública y abierta, por eso Curator usa AcoustID (Chromaprint), que es abierto y cumple la misma función.

**Datos abiertos y estructurados**
- Catálogo en SQLite; exportación/importación en **JSON documentado** (`curator-library`, con JSON Schema en [`schemas/`](schemas/)), CSV para hojas de cálculo, planes de operación en JSON y ajustes en JSON.
- Todo configurable en la interfaz o en el editor JSON de ajustes.

## Instalación

Descargue `Curator-<versión>-win64-setup.exe` en [Releases](https://github.com/giutr909/Curator/releases). También hay una versión portátil `Curator-<versión>-win64-portable.zip` (sin instalar; los datos quedan en la carpeta del programa). El instalador muestra la licencia y los términos de uso y funciona en portugués, inglés o español.

El instalador ya incluye **FFmpeg 9.1** (todos los decodificadores de audio: MP3, AAC, ALAC, FLAC, Vorbis, Opus, WMA/WMA Lossless, APE, WavPack, Musepack, DSD, TTA, TAK, AC-3/E-AC-3, DTS, TrueHD/MLP, Speex, AMR, PCM…) y **fpcalc 1.6.2** (Chromaprint, usado por AcoustID). No hace falta instalar nada más.

## Uso rápido

1. **Biblioteca** › *Añadir carpeta…* › *Analizar biblioteca*.
2. **Duplicados** › *Buscar en toda la biblioteca* › revise › *Mover marcados a la carpeta de duplicados…*.
3. **Organizar** › *Automático* (ámbito y estándar de catalogación) o *Diagnóstico* › *Generar plan* › desmarque lo que no quiera › *Ejecutar operaciones marcadas…*.
4. **Historial** › seleccione un lote › *Deshacer lote…* si hace falta.

Línea de comandos: `curator-cli scan D:\Música`, `curator-cli dupes --plan plan.json`, `curator-cli apply plan.json` (siempre pide una confirmación escrita).

**Manual del usuario (con capturas): [docs/es/MANUAL.md](docs/es/MANUAL.md)** · Formato de datos: [docs/es/FORMATO_DE_DATOS.md](docs/es/FORMATO_DE_DATOS.md) · Arquitectura: [docs/es/ARQUITECTURA.md](docs/es/ARQUITECTURA.md) · Seguridad: [docs/es/SEGURIDAD.md](docs/es/SEGURIDAD.md)

## Compilar desde el código

Requiere Python 3.11+ (64 bits).

```powershell
python -m venv .venv
.venv\Scripts\pip install -e .[dev]
.venv\Scripts\python -m curator          # interfaz gráfica
python scripts\build.py                  # ejecutable (PyInstaller) + instalador (Inno Setup 6)
```

## Por qué Python

El trabajo de Curator es leer muchos formatos de etiquetas, guardar y consultar datos estructurados y analizar señales. Python tiene la biblioteca de etiquetas más completa (mutagen), NumPy para análisis de audio, SQLite integrado y Qt (PySide6) para una interfaz nativa multiplataforma, lo que facilita el porte a Linux y macOS.

## Licencia

[GPL-3.0-or-later](LICENSE). Términos de uso y privacidad: [TERMS_OF_USE.md](TERMS_OF_USE.md). Componentes de terceros: [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt). Contribuciones: [CONTRIBUTING.md](CONTRIBUTING.md).
