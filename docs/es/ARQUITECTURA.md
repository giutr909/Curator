# Arquitectura — Curator

🇧🇷 [Português](../pt-BR/ARQUITETURA.md) · 🇺🇸 [English](../en/ARCHITECTURE.md) · 🇪🇸 Español

```
src/curator/
  core/            sin Qt ni red — usado por la interfaz, la CLI y las pruebas
    settings.py    todas las opciones, archivo JSON, valores predeterminados combinados con los del usuario
    db.py          catálogo SQLite (tracks, online, http_cache, journal), modo WAL,
                   una conexión por hilo (los workers llaman a release_thread())
    paths.py       carpetas de datos, caché y registros (instalado, portátil, CURATOR_HOME)
    probe.py       etiquetas + propiedades técnicas (mutagen; ffprobe como alternativa)
    audio.py       decodificación (WAV nativo, el resto mediante proceso ffmpeg), hash del audio,
                   huella chroma32, similitud, forma de onda, corte espectral
    quality.py     nota de calidad 0-100
    scanner.py     recorrido de carpetas, análisis incremental, pool de hilos
    duplicates.py  agrupación de duplicados en cuatro niveles, elección de la copia a conservar
    organizer.py   patrones de ruta, planes de organización / fuera de lugar / duplicados
    actions.py     único módulo que modifica archivos; consentimiento + historial + deshacer
    tagger.py      escritura de etiquetas y portadas (solo la llama actions.py)
    exchange.py    exportación e importación JSON / CSV
    safety.py      sesiones de análisis reanudables, lista de archivos que hicieron fallar
                   el programa, verificación del catálogo, copias diarias, registro de errores
    keystore.py    claves de API cifradas en disco (DPAPI de Windows); secretos eliminados de los registros
    pin.py         PIN de borrado de 4 dígitos (hash con sal; redefinible sin el anterior)
    watcher.py     revisa las carpetas de la biblioteca en busca de archivos nuevos / eliminados
  online/
    http.py        solo HTTPS hacia servidores de confianza (redirecciones verificadas), límites de tamaño,
                   límite por servidor, caché SQLite, User-Agent solo de la aplicación
    sources.py     MusicBrainz, AcoustID, Discogs, Wikipedia
    lookup.py      orquestación y contraste de respuestas con las etiquetas locales
  ui/              widgets PySide6 (Qt 6)
    main_window.py pestañas, menús (Ver: lista expandida, tema), el reproductor compartido
    pages.py       Biblioteca, Duplicados, Consulta en línea, Problemas, Historial
    organize_page.py, settings_page.py, dialogs.py
    models.py      modelo de la tabla de pistas, proxy de orden/filtro
    filters.py     filtros y la sintaxis de búsqueda campo:valor
    player.py      barra del reproductor (QtMultimedia; conversión con ffmpeg para otros formatos)
    spectrogram.py cálculo y vista del espectrograma
    common.py      widgets comunes (forma de onda, tareas en segundo plano), tema claro/oscuro
  i18n/            en.json, pt-BR.json, es.json
  cli.py           línea de comandos
  app.py           entrada de la interfaz, aceptación de los términos
```

## Principios

1. **Propuesta, luego consentimiento, luego acción.** Todo cambio es primero una `Operation` dentro de un `Plan`. `actions.apply_plan` exige un callback `confirm`, lo llama con la lista exacta de operaciones justo antes de ejecutar y no hace nada si devuelve falso. La interfaz muestra `ConfirmDialog`; la CLI exige una palabra escrita y se niega sin terminal interactivo. No existe opción para omitirlo.
2. **Reversible por defecto.** Los movimientos y ediciones de etiquetas se registran con datos suficientes para revertirlos. La eliminación predeterminada va a la Papelera o a la carpeta de duplicados.
3. **Núcleo independiente de la interfaz.** `core/` no importa Qt, por lo que puede reutilizarse en otro front-end (la misma interfaz Qt ya funciona en Windows y Linux).
4. **Binarios externos como procesos.** FFmpeg y fpcalc se ejecutan como programas separados, nunca enlazados.
5. **Primero sin conexión.** Las consultas en línea requieren activación; las peticiones solo identifican la aplicación.

## Detección de duplicados

- Los grupos por `file_hash` y `audio_hash` dan coincidencias exactas en O(n).
- Huellas (`chroma32` o Chromaprint): los pares candidatos salen de un índice invertido de las primeras 300 subhuellas de cada pista (pares con ≥ 3 valores exactos en común y dentro de la tolerancia de duración); después una comparación completa en desplazamientos de ±80 tramas calcula la tasa de error de bits. Similitud = 1 − 2·BER.
- Metadatos: pistas agrupadas por las primeras letras del título normalizado, comparadas dentro de la tolerancia de duración por la similitud de artista/título normalizados.
- Union-find une los vínculos en grupos; el nivel del grupo es el de su vínculo más débil.

### Huella chroma32
Mono 11 025 Hz, FFT de 4096 puntos, salto 1024 (~93 ms). Energía de 80–4000 Hz plegada en 12 clases de altura, normalizada por trama y suavizada en 8 tramas. 16 bits comparan pares fijos de clases; 16 bits comparan sus cambios en el tiempo. Resiste códec, tasa de bits, volumen, ecualización y ruido moderado.

### Detección de falso sin pérdida
30 s del centro de un archivo sin pérdida a su frecuencia nativa; espectro de potencia medio; la frecuencia más alta dentro de 60 dB de la mediana de 1–4 kHz. Por debajo de ~20,5 kHz (o el 93 % de Nyquist) **y** con una caída de 25 dB o más en el corte (mediana de 1,5–0,5 kHz por debajo menos mediana de 0,2–1,2 kHz por encima) el archivo se marca; las caídas graduales no.

## Hilos y capacidad de respuesta

El análisis, la carga de la lista, los detalles, el espectrograma, los planes y las consultas en línea se ejecutan en `Task`s en segundo plano; solo las actualizaciones de widgets ocurren en el hilo de la interfaz. SQLite usa el modo WAL con una conexión por hilo, así que las lecturas nunca esperan a las escrituras del escáner. Los resultados del análisis se guardan cada medio segundo.

## Reproductor compartido

Un único `PlayerBar` pertenece a la ventana principal y aparece bajo todas las pestañas salvo Ajustes; las páginas acceden a él mediante `Context.player`. Cada salto se aplica una vez (al soltar) y se guarda hasta que el medio informa su duración, lo que evita saltos acumulados mientras se carga el archivo. Antes de ejecutar cualquier plan, `Context.release` hace que el reproductor suelte los archivos que se van a modificar.

## Observador de la biblioteca

`LibraryWatcher` revisa periódicamente en lugar de usar notificaciones del sistema, así que funciona igual en discos locales, externos y de red. Cada ronda solo hace `stat` de las carpetas conocidas; una carpeta cuya fecha de modificación cambió se vuelve a listar. Los archivos nuevos o modificados solo se informan cuando su tamaño y fecha son estables en dos revisiones (las copias en curso se omiten); los archivos que desaparecen de carpetas modificadas o eliminadas se informan como eliminados. La página de la biblioteca los pone en cola para un análisis incremental.

## Porte

Las rutas vienen de `platformdirs`; la Papelera de `send2trash`; Qt es multiplataforma. Abrir carpetas pasa por `ui.common.open_folder` (Explorador en Windows, `QDesktopServices` en los demás); el cifrado de las claves de API (DPAPI) solo existe en Windows.

- **Windows:** `packaging/curator.spec` + `scripts/build.py` → ZIP portátil e instalador Inno Setup, con FFmpeg/fpcalc incluidos en `_internal/bin`.
- **Linux:** el mismo spec, ejecutado por `scripts/build_deb.py` dentro de un contenedor Ubuntu 22.04 (`packaging/linux/Dockerfile`, lanzado desde Windows por `scripts/build_linux.ps1`) → `curator_<ver>_amd64.deb` (instalado en `/opt/curator`, lanzadores en `/usr/bin`, `packaging/linux/curator.desktop` e icono) y un `.tar.gz` portátil. FFmpeg y fpcalc no se incluyen: el paquete depende de `ffmpeg` y `libchromaprint-tools` de la distribución, y `paths.find_tool` los encuentra en el `PATH`. Compilar sobre glibc 2.35 mantiene los binarios compatibles con Ubuntu 22.04+ / Debian 12+.
- **macOS:** todavía sin paquete (necesita un bundle `.app` y un `.dmg`).
