# Manual del usuario — Curator

🇧🇷 [Português](../pt-BR/MANUAL.md) · 🇺🇸 [English](../en/MANUAL.md) · 🇪🇸 Español

Curator analiza bibliotecas de audio, encuentra duplicados, consulta los datos en internet y organiza las carpetas. **Nunca borra, mueve ni modifica un archivo sin mostrar antes la lista exacta de lo que va a hacer y pedir su autorización en ese momento**.

## Contenido

1. [Instalación y primer uso](#1-instalación-y-primer-uso)
2. [La ventana principal](#2-la-ventana-principal)
3. [Biblioteca: analizar las pistas](#3-biblioteca-analizar-las-pistas)
4. [Encontrar pistas: búsqueda, filtros y orden](#4-encontrar-pistas-búsqueda-filtros-y-orden)
5. [Escuchar las pistas (reproductor)](#5-escuchar-las-pistas-reproductor)
6. [Detalles, forma de onda y espectrograma](#6-detalles-forma-de-onda-y-espectrograma)
7. [Puntuación de calidad y la métrica «realmente sin pérdidas»](#7-puntuación-de-calidad-y-la-métrica-realmente-sin-pérdidas)
8. [Propiedades y edición de metadatos](#8-propiedades-y-edición-de-metadatos)
9. [Duplicados](#9-duplicados)
10. [Organizar](#10-organizar)
11. [Consulta en línea](#11-consulta-en-línea)
12. [Vincular los servicios en línea — paso a paso](#12-vincular-los-servicios-en-línea--paso-a-paso)
13. [Problemas: archivos dañados](#13-problemas-archivos-dañados)
14. [Historial y deshacer](#14-historial-y-deshacer)
15. [Seguridad: confirmaciones, PIN y protección ante fallos](#15-seguridad-confirmaciones-pin-y-protección-ante-fallos)
16. [Ajustes, importar y exportar](#16-ajustes-importar-y-exportar)
17. [Línea de comandos](#17-línea-de-comandos)
18. [Dónde se guardan los datos y privacidad](#18-dónde-se-guardan-los-datos-y-privacidad)
19. [Preguntas frecuentes y solución de problemas](#19-preguntas-frecuentes-y-solución-de-problemas)

---

## 1. Instalación y primer uso

**Instalador** (`Curator-<versión>-win64-setup.exe`): instala para su usuario, sin derechos de administrador, y crea accesos directos en el menú Inicio. Durante la instalación se muestran la licencia (GPL-3.0) y los términos de uso.

**Versión portátil** (`Curator-<versión>-win64-portable.zip`): extráigala en cualquier carpeta (o memoria USB) y ejecute `Curator.exe`. Con el archivo `portable.txt` junto al programa, todos los datos quedan en la subcarpeta `data`, sin tocar el equipo.

FFmpeg (todos los formatos de audio) y `fpcalc` (huella acústica de AcoustID) vienen incluidos — no hay que instalar nada más.

**Linux — paquete Debian** (`curator_<versión>_amd64.deb`, Ubuntu 22.04+ / Debian 12+ y derivados): instálelo con `sudo apt install ./curator_<versión>_amd64.deb`. `apt` instala también FFmpeg y `fpcalc` (`libchromaprint-tools`) de la distribución. Curator aparece en el menú de aplicaciones, y `curator` / `curator-cli` pueden ejecutarse en la terminal. Para desinstalar: `sudo apt remove curator`.

**Linux — portátil** (`Curator-<versión>-linux-amd64.tar.gz`, cualquier distribución x64 con glibc 2.35+): extraiga y ejecute `Curator/Curator`. FFmpeg y `fpcalc` no vienen incluidos: instálelos desde su distribución (por ejemplo, `sudo apt install ffmpeg libchromaprint-tools`). Como en Windows, un archivo vacío `portable.txt` junto al programa guarda todos los datos en la subcarpeta `data`.

En Linux, donde este manual habla del *Explorador* o de la *Papelera*, entienda el gestor de archivos y la Papelera de su escritorio.

En el primer uso aparecen los términos de uso; al aceptarlos se abre la ventana principal.

## 2. La ventana principal

| Pestaña | Para qué |
|---|---|
| **Biblioteca** | Carpetas de música, análisis, lista de pistas, filtros y detalles. |
| **Duplicados** | Encontrar y resolver copias repetidas. |
| **Organizar** | Organización automática, pistas fuera de lugar, diagnóstico y movimiento manual. |
| **Consulta en línea** | Comparar las etiquetas con MusicBrainz, AcoustID, Discogs y Wikipedia. |
| **Problemas** | Historial de archivos dañados o ilegibles. |
| **Historial** | Todo lo ejecutado, con opción de deshacer. |
| **Ajustes** | Todas las opciones, importación y exportación. |

**Reproductor:** la barra del reproductor está al pie de la ventana y se puede usar en **todas las pestañas salvo Ajustes** — puede escuchar un duplicado, una pista de un plan de organización o un resultado de la consulta en línea sin volver a la Biblioteca (sección 5).

**Menú Ver:**
- **Lista de biblioteca expandida** (**F11**): muestra solo la lista — con búsqueda, filtros y orden — y el reproductor; las carpetas y los detalles se ocultan. F11 de nuevo (o **Mostrar detalles**) vuelve a la vista normal. La pestaña **Organizar** tiene el mismo tipo de botón (**Expandir lista**) sobre la tabla del plan.
- **Ajustar las áreas:** la barra con un asa entre dos áreas (por ejemplo, la lista y la forma de onda, los dos pasos de la Consulta en línea o las dos tablas del Historial) puede arrastrarse para dar más espacio a un lado; se resalta bajo el ratón.
- **Tema**: *Seguir a Windows* (predeterminado; cambia cuando Windows alterna entre claro y oscuro — en Linux, sigue la preferencia clara/oscura del escritorio), *Claro* u *Oscuro*. También en *Ajustes › General › Tema*.

![Tema oscuro](../images/es/library_dark.png)

**Segundo plano:** al cerrar la ventana, Curator sigue en el área de notificación (junto al reloj) y termina el análisis. Un clic en el icono reabre la ventana; clic derecho › **Salir** lo cierra. Puede desactivarse en *Ajustes › General*.

## 3. Biblioteca: analizar las pistas

![Biblioteca](../images/es/library.png)

1. Pulse **Añadir carpeta…** y elija una carpeta de música. El análisis empieza solo. Puede haber varias carpetas, en discos distintos.
2. **Analizar biblioteca** analiza solo archivos nuevos o modificados (rápido). **Volver a analizar todo** lo rehace todo, útil tras cambiar opciones de análisis.
3. **Analizar archivos…** analiza archivos sueltos sin añadirlos a las carpetas.

Durante el análisis aparece un panel con la barra de progreso, el archivo actual, la velocidad (archivos/s) y el tiempo restante. **La lista de pistas se actualiza mientras se analiza**: aparecen las nuevas, se actualizan las modificadas y desaparecen las que ya no existen — **sin mover lo que está mirando**: la pista seleccionada y la posición del desplazamiento se quedan quietas.

- **Pausar / Continuar** congela el análisis sin perder lo hecho (el equipo queda libre); **Detener** lo termina de forma segura.
- **Alto rendimiento**: usa todos los núcleos y más memoria, con prioridad normal. Sin esta opción (modo *Equilibrado*) Curator usa aproximadamente la mitad de los núcleos con prioridad baja, para que pueda seguir usando el equipo con normalidad.

**Los archivos nuevos se detectan automáticamente.** Mientras Curator está abierto, revisa las carpetas de la biblioteca cada 30 segundos (ajustable). Los archivos añadidos o sustituidos se analizan solos, y los borrados salen de la lista. Un archivo que todavía se está copiando solo se analiza cuando su tamaño deja de cambiar. Desactívelo o cambie el intervalo en *Ajustes › General*. (Editar las etiquetas de un archivo en otro programa no cambia la carpeta; para ese caso use **Analizar biblioteca**.)

Para cada pista se registran: todas las etiquetas, portada, códec, contenedor, sin pérdidas, tasa de bits, frecuencia de muestreo, profundidad, canales, duración, tamaño, hash del audio, huella acústica, forma de onda, corte espectral, señales de daño y la puntuación de calidad. Cada archivo se decodifica **una sola vez** para calcular todo esto.

**Las pistas dañadas o ilegibles aparecen en rojo** en la lista; pase el ratón para ver el motivo. También figuran en la pestaña Problemas (sección 13).

Seleccione varias pistas con **Ctrl+clic** o **Mayús+clic** — las otras pestañas usan esta selección («Pistas seleccionadas»). Las filas alternan de color; arrastre un encabezado para reordenar las columnas.

**Menú del clic derecho:** Reproducir · **Mostrar en el Explorador de archivos** (abre la carpeta con el archivo seleccionado) · Propiedades · Editar metadatos · Buscar duplicados · Consultar en línea · Organizar · Analizar de nuevo · Mover a la carpeta de duplicados · Papelera · Eliminar.

## 4. Encontrar pistas: búsqueda, filtros y orden

![Lista expandida con filtros](../images/es/library_filters.png)

**Cuadro de búsqueda:** todas las palabras escritas deben aparecer en el artista, título, álbum, artista del álbum, género, subgénero o ruta. También entiende términos `campo:valor`, que pueden combinarse con palabras:

| Ejemplo | Muestra |
|---|---|
| `genre:rock` | el género contiene «rock» |
| `genre:=Rock` | el género es exactamente «Rock» |
| `year:>=2000` · `year:<1980` | año desde 2000 · antes de 1980 (también `>`, `<=`, `!=`) |
| `format:flac` · `codec:mp3` | por extensión · por códec |
| `sample_rate:96` · `bit_depth:24` | 96 kHz · 24 bits |
| `bitrate:<192` | menos de 192 kbps |
| `status:corrupt` · `status:!=analysed` | dañadas · no analizadas |
| `artist:"pink floyd" live` | el artista contiene «pink floyd» y la palabra «live» en cualquier campo |

Nombres de campo (en inglés): `artist albumartist title album genre subgenre year track_no disc_no format codec container sample_rate bit_depth bitrate channels duration size quality_score spectral_cutoff_hz isrc folder filename status`. Estados para `status:`: `analysed pending corrupt unreadable suspect_lossy lossless lossy online_checked online_unchecked no_cover missing_tags`. Unidades: frecuencia de muestreo y corte en kHz, tasa de bits en kbps, tamaño en MB, duración en segundos o `m:ss`.

**Filtros:** **+ Filtro** añade un filtro por cualquier campo — formato, frecuencia de muestreo, códec, profundidad de bits, género, artista, año, tamaño, calidad, corte, carpeta… —, por el **estado** o por **cualquier etiqueta personalizada** (*Otra etiqueta*: nombre y valor, p. ej. `MOOD` = `calm`). Cada filtro tiene un operador (*contiene, es exactamente, no contiene, está vacío, está relleno* para texto; `= ≠ > ≥ < ≤` y *está vacío* para números) y un valor; la lista de valores ofrece los que existen en su biblioteca. Los filtros se suman (todos deben cumplirse); **×** quita uno y **Quitar filtros** los quita todos. El contador de la derecha muestra *mostradas de total*.

| Estado | Significado |
|---|---|
| Analizada | análisis completo |
| Pendiente (análisis incompleto) | encontrada, pero aún no analizada del todo |
| Dañada · Ilegible | errores de decodificación · no se pudo leer |
| Sospecha de falso sin pérdida (⚠) | vea la sección 7 |
| Sin pérdida · Con pérdida | formato sin pérdida real · con pérdida (o falso sin pérdida) |
| Consultada en línea · No consultada en línea | tiene (o no) resultados de la consulta en línea |
| Sin portada · Faltan etiquetas | sin portada incorporada · falta alguno de título, artista, álbum, artista del álbum, género, año, pista |

**Orden:** elija la columna en **Ordenar:** y el sentido con el botón de al lado (**▲ A→Z** ascendente, **▼ Z→A** descendente), o haga clic en el encabezado de una columna — ambos se mantienen sincronizados. Sirve cualquier columna: artista, título, álbum, artista del álbum, año, pista, género, duración, códec, tasa de bits, frecuencia de muestreo, profundidad, tamaño, calidad, ruta. El texto se ordena alfabéticamente sin distinguir mayúsculas ni acentos, los números por su valor, y **los valores vacíos siempre van al final**. La elección se recuerda.

## 5. Escuchar las pistas (reproductor)

La barra del reproductor al pie funciona en todas las pestañas salvo Ajustes.

- **Espacio** reproduce/pausa la pista seleccionada en la Biblioteca (salvo cuando escribe en un campo de texto).
- **Doble clic** en una pista la reproduce — en la Biblioteca, Duplicados, Organizar, Consulta en línea (columna del archivo), Problemas e Historial (el archivo donde está ahora). Clic derecho › **Reproducir** también funciona.
- **Mientras suena una pista, hacer clic en otra pista de la lista reproduce la nueva** al instante. Para seguir escuchando la primera mientras navega, desmarque *Ajustes › General › Durante la reproducción, hacer clic en otra pista la reproduce*.
- **Línea de tiempo:** haga clic en cualquier punto para saltar allí, o arrastre el marcador; la posición cambia al soltar el ratón. Una pista en pausa sigue en pausa en la nueva posición.
- **Forma de onda** (Biblioteca): haga clic o arrastre para elegir el punto; la reproducción empieza allí al soltar el ratón. La parte ya reproducida queda sombreada y una línea naranja marca la posición.
- El volumen está junto a la línea de tiempo.

Los formatos que el sistema no reproduce directamente (APE, WavPack, Musepack, DSD, TTA…) se convierten temporalmente con el FFmpeg incluido; el archivo original nunca se modifica. Antes de que una operación modifique un archivo que se está reproduciendo (etiquetas, movimiento, borrado), el reproductor lo libera automáticamente.

## 6. Detalles, forma de onda y espectrograma

La forma de onda muestra **picos** (color claro) y **media RMS** (color oscuro) en alta resolución (1500 puntos por defecto, configurable hasta 8000 en *Ajustes › Análisis*). Las marcas rojas arriba indican saturación (*clipping*).

Debajo hay tres pestañas:

- **Información**: etiquetas principales, datos técnicos, avisos de daño y la explicación de la métrica «sin pérdidas» (sección 7).
- **Espectrograma**: frecuencia en el eje vertical (kHz), tiempo en el horizontal (min:s), intensidad en colores (negro → morado → rojo → naranja → amarillo) con escala en dB a la derecha. Ejes y leyenda quedan fuera de la imagen, sin tapar nada. Pase el ratón para leer tiempo y frecuencia; **doble clic** para abrirlo ampliado. La línea discontinua azul marca el corte espectral medido.
- **Todos los metadatos**: cada campo técnico, cada etiqueta y los datos en línea, en una tabla que se puede copiar.

![Espectrograma de un WAV hecho a partir de un MP3](../images/es/library_spectrogram.png)

*Arriba: un WAV cuyo contenido termina abruptamente en 16 kHz — señal típica de que vino de un MP3 de 128 kbps.*

### Cómo se calcula el espectrograma

Se calcula al abrir la pestaña, en segundo plano, a partir del **archivo completo**:

1. El audio se decodifica en mono a la frecuencia de muestreo del propio archivo (entre 8 y 96 kHz) y se lee por bloques, así que incluso mezclas de una hora usan poca memoria.
2. La duración se divide en **1800 columnas**. Para cada columna Curator toma hasta **24 ventanas de análisis de 4096 muestras** repartidas por su tramo de audio, aplica una ventana de Hann y calcula la FFT (transformada rápida de Fourier) de cada una.
3. La **potencia** (magnitud al cuadrado) de cada frecuencia se **promedia** entre las ventanas de la columna. Promediar, en lugar de usar una sola ventana por columna, es lo que mantiene visibles los eventos cortos (un clic, un golpe de platillo, un silencio) incluso en archivos largos.
4. La potencia se convierte a decibelios: `10·log10(potencia)`. La resolución es de unos 10,8 Hz por fila a 44,1 kHz (frecuencia de muestreo ÷ 4096).
5. Colores: el percentil 99,9 de la imagen es el tope de la escala (0 dB, amarillo-blanco) y la escala cubre **120 dB** por debajo (negro). La leyenda muestra ese rango en pasos de 20 dB.
6. La imagen se escala al tamaño del panel con suavizado, para que las líneas finas no desaparezcan cuando la ventana es pequeña.

El espectrograma es una ayuda visual: la decisión del ⚠ (sección 7) usa su propia medición, no la imagen.

## 7. Puntuación de calidad y la métrica «realmente sin pérdidas»

### Puntuación de calidad (0–100)

La puntuación resume lo buena que es una copia. Es el criterio principal para elegir qué copia de un duplicado conservar y aparece en la columna *Calidad*. Cálculo:

| Parte | Puntos |
|---|---|
| **Sin pérdidas** (FLAC, WAV, ALAC, APE, WavPack… y sin sospecha ⚠) | **60** |
| + profundidad de bits | 16 bits = 5 · 24 bits o más = 10 (fórmula: bits − 16 + 5, como máximo 10; desconocida = 5) |
| + frecuencia de muestreo | frecuencia ÷ 44 100 × 2,5, como máximo 5 (44,1 kHz = 2,5 · 48 kHz ≈ 2,7 · 88,2 kHz o más = 5) |
| **Con pérdidas** (MP3, AAC, Ogg, Opus, WMA…, o un sin pérdidas con ⚠) | tasa de bits (kbps) × eficiencia del códec ÷ 320 × 55, como máximo **55** |
| eficiencia del códec | Opus 1,6 · AAC y Vorbis 1,3 · MP3 y WMA 1,0 |
| + etiquetas | 15 × fracción rellena de título, artista, álbum, artista del álbum, género, año y pista |
| + portada | 5 si hay imagen incorporada |
| − errores | −30 si el archivo no se pudo leer correctamente |

El resultado se limita a 0–100. Ejemplos:

| Archivo | Puntuación |
|---|---|
| FLAC 24 bits/96 kHz, todas las etiquetas, portada | 60 + 10 + 5 + 15 + 5 = **95** |
| FLAC 16 bits/44,1 kHz, todas las etiquetas, sin portada | 60 + 5 + 2,5 + 15 = **82,5** |
| MP3 320 kbps, todas las etiquetas, portada | 55 + 15 + 5 = **75** |
| AAC 256 kbps, todas las etiquetas | 55 (tope) + 15 = **70** |
| MP3 128 kbps, solo título y artista | 22 + 4,29 = **26,29** |
| «FLAC» hecho de un MP3 de 128 kbps (⚠) | se puntúa por su tasa de bits real, como con pérdidas |

Un archivo sin pérdidas siempre gana a uno con pérdidas con las mismas etiquetas; entre copias sin pérdidas decide la resolución; entre copias con pérdidas, la tasa de bits y el códec. Al editar las etiquetas, la puntuación se recalcula.

### ¿Fuente realmente sin pérdidas?
Convertir un MP3 a FLAC o WAV no recupera lo que el MP3 descartó. Curator lo detecta así:

1. Decodifica **30 s de la mitad** de la pista (la pista entera si dura menos de 40 s), a la frecuencia de muestreo del propio archivo (solo para 32 kHz o más).
2. Divide el fragmento en ventanas de 4096 muestras con un 50 % de solapamiento, aplica una ventana de Hann y promedia el espectro de potencia de todas ellas.
3. Toma como referencia el nivel mediano entre **1 y 4 kHz** y busca **la frecuencia más alta que todavía tiene contenido** (hasta **60 dB** por debajo de la referencia). Ese es el **corte espectral**.
4. Mide la **pendiente del corte**: el nivel mediano de 1,5 a 0,5 kHz por debajo del corte menos el nivel mediano de 0,2 a 1,2 kHz por encima.
5. Un archivo sin pérdidas se marca con **⚠** cuando el corte está por debajo de ~20,5 kHz (o del 93 % de la mitad de la frecuencia de muestreo) **y** la caída es de **25 dB o más** — el «corte en pared» que aplican los codificadores con pérdidas.

Una caída **gradual** (grabaciones antiguas, masterizaciones suaves) **no** se marca. En archivos que ya son con pérdidas el corte es normal y solo se muestra como información.

![Explicación de la métrica](../images/es/lossy_check.png)

Cortes típicos (varían un poco entre codificadores):

| Corte | Origen probable |
|---|---|
| por debajo de 11,5 kHz | MP3/AAC de 64 kbps o menos |
| 11,5–15,5 kHz | MP3 de 96–112 kbps |
| 15,5–17,2 kHz | MP3 de 128 kbps |
| 17,2–18,2 kHz | MP3 de 160 kbps |
| 18,2–19,2 kHz | MP3 de 192 kbps / AAC de 128 kbps |
| 19,2–20,2 kHz | MP3 de 224–256 kbps / AAC de 192–256 kbps |
| 20,2–20,8 kHz | MP3 de 320 kbps (o V0) |

Ninguna medida es infalible: use el espectrograma para comprobarlo visualmente y, en caso de duda, el origen del archivo.

## 8. Propiedades y edición de metadatos

### Propiedades
Botón **Propiedades…** (o clic derecho › Propiedades). Pestañas: Archivo, Audio, Análisis, Etiquetas (todas, incluidas las personalizadas), Datos en línea y **¿Sin pérdidas?** (la explicación de la sección 7). **Copiar todo** copia el contenido como texto.

![Propiedades](../images/es/properties.png)

### Editar metadatos
Seleccione una o varias pistas y pulse **Editar metadatos…**.

![Editor de metadatos](../images/es/metadata.png)

- **Una pista**: todos los campos aparecen rellenados; lo que cambie se escribe. Vaciar un campo elimina esa etiqueta.
- **Varias pistas**: los campos con el mismo valor en todas aparecen rellenados; los que difieren muestran *«valores distintos — deje en blanco para mantener»*. Lo que escriba se aplica a todas; lo que quede en blanco mantiene el valor de cada pista.
- **Campos adicionales**: *Añadir campo* crea cualquier metadato (p. ej. `MOOD`, `LYRICIST`, `CATALOGNUMBER`). Un valor vacío elimina el campo.
- **Elegir imagen de portada…** incorpora una portada JPG/PNG.
- **Rellenar desde internet** consulta las fuentes activadas (sección 12) y rellena los campos en amarillo, con la fuente de cada valor en la ayuda emergente. Con varias pistas solo se rellenan los campos del álbum. Nada se escribe antes de **Guardar…**.

Al guardar se muestra la lista de cambios para confirmar; todo puede deshacerse en el Historial. Formatos con escritura: MP3, FLAC, Ogg Vorbis, Opus, M4A/AAC/ALAC, WMA, WAV, AIFF, APE, WavPack, Musepack, DSF.

## 9. Duplicados

![Duplicados](../images/es/duplicates.png)

- **Buscar en toda la biblioteca**: análisis por lotes.
- **Buscar para pistas seleccionadas**: solo grupos que incluyen las pistas seleccionadas en la Biblioteca.

| Nivel | Significado |
|---|---|
| Archivo idéntico | Iguales byte a byte. |
| Audio idéntico | El audio decodificado es igual; solo cambian etiquetas o contenedor. |
| Misma grabación | Las huellas acústicas coinciden: otra codificación, otra tasa de bits, pequeños recortes. |
| Metadatos similares | Artista, título y duración parecidos, sin confirmación por el audio — revise con atención. |

**Escuche antes de decidir:** doble clic en una copia (o clic derecho › **Reproducir**) — el reproductor también funciona en esta pestaña, para escuchar cada copia por turno.

### Qué copia se conserva
La primera de cada grupo (**Conservar**) es la mejor según los criterios, en orden (configurable en *Ajustes › Duplicados*):
sin pérdidas real › **corte espectral más alto** › tasa de bits › frecuencia de muestreo › etiquetas más completas › con portada › ruta más corta.

El **corte espectral** cuenta: entre un FLAC real y un FLAC hecho de MP3, se queda el real; entre dos MP3 de la misma tasa, se queda el que conserva más ancho de banda.

### Discografía: conservar lanzamientos distintos
Si la misma grabación está en **otro álbum** de su biblioteca (por ejemplo, el álbum de estudio y un recopilatorio), borrar una copia dejaría un álbum incompleto. Esas copias aparecen como **Conservar (otro álbum)** y vienen desmarcadas. Cuando la Consulta en línea confirmó en MusicBrainz que la pista salió oficialmente en ambos álbumes, aparece **Conservar (lanzamiento oficial)**. Opciones en *Ajustes › Duplicados*: *Conservar copias que completan otro álbum* y *Pistas mínimas para considerar un álbum* (por defecto 3).

### Decidir: una a una o por lotes
La marca en la primera columna significa **quitar esta copia**; la columna **Decisión** muestra siempre lo que va a pasar (*Conservar* en verde, *Quitar* en rojo; ✎ indica una decisión que usted cambió respecto a la sugerencia). Cada grupo empieza con una fila de título (número, nivel, cantidad de copias).

- **Una a una:** marque o desmarque la copia; clic derecho › **Conservar esta copia** la convierte en la conservada y marca las demás.
- **Por lotes:** seleccione varias filas con **Ctrl+clic** o **Mayús+clic**, o con los botones **Seleccionar:** — *Todas*, *Solo las conservadas*, *Solo las que se quitan*, *Ninguna*. Después use **Con las seleccionadas: Quitar / Conservar** (también en el menú del clic derecho). El contador de la derecha muestra cuántas copias están marcadas y cuántas filas están seleccionadas.
- **Restaurar sugerencias** devuelve todas las decisiones a la sugerencia automática.

Curator nunca quita todas las copias de un grupo: si todas quedan marcadas, la sugerida se desmarca de nuevo y un mensaje lo indica.

### Acciones
**Mover marcados a la carpeta de duplicados** (recomendado: reproduce la estructura original dentro de ella), **Enviar marcados a la Papelera** o **Eliminar marcados** (permanente) — siempre después de la confirmación con la lista completa.

**Guardar plan para después…** **no** cambia nada: escribe en un archivo JSON las copias marcadas y qué hacer con ellas (carpeta de duplicados o Papelera, según *Ajustes › Organización*). Sirve para revisar la decisión con calma, guardar un registro o ejecutarla otro día: ábralo en **Organizar › Abrir plan…** (o ejecute `curator-cli apply plan.json`), y la confirmación se sigue pidiendo antes de actuar.

## 10. Organizar

La pestaña tiene cuatro modos. Todos generan un **plan** en la tabla de abajo: cada fila muestra acción, origen, destino y **motivo**. Desmarque lo que no quiera y pulse **Ejecutar operaciones marcadas…**. Los planes pueden guardarse y abrirse después. Doble clic en una fila para escuchar el archivo.

### 10.1 Automático
![Organización automática](../images/es/organize_auto.png)

1. **Ámbito**: toda la biblioteca, una carpeta (con o sin subcarpetas) o las pistas seleccionadas.
2. **Dónde organizar**: *dentro de la propia carpeta de la biblioteca* (cada pista se reorganiza en la carpeta de la biblioteca en la que ya está) o *a otra carpeta*.
3. **Mover** o **Copiar**. Para probar un patrón, copie a una carpeta nueva.
4. **Analizar antes** actualiza los datos del ámbito y luego genera el plan.
5. **Estándar de catalogación**: elija una plantilla o escriba la suya. **Ejemplo** muestra dónde quedaría la pista seleccionada.

| Plantilla | Resultado |
|---|---|
| Artista › Álbum (Año) | `Artista/Álbum (1999)/01 - Título` |
| Artista › Año - Álbum | `Artista/1999 - Álbum/01 - Título` |
| Género › Artista › Álbum | `Rock/Artista/Álbum (1999)/01 - Título` |
| Género › Subgénero › Artista › Álbum | `Rock/Indie Rock/Artista/Álbum (1999)/01 - Título` |
| Inicial › Artista › Álbum | `A/Artista/Álbum (1999)/01 - Título` |
| Álbum | `Álbum (1999)/01 - Artista - Título` |
| Año | `1999/Artista - Álbum/01 - Título` |

Campos del patrón personalizado: `{artist}` `{albumartist}` `{album}` `{title}` `{genre}` `{subgenre}` `{year}` `{track:02}` `{disc}` `{disc_prefix}` (p. ej. `2-` en álbumes de varios discos) `{initial}` `{codec}` `{ext}`. Use `/` para subcarpetas. Los campos vacíos pasan a «Unknown» (configurable); los caracteres prohibidos en Windows se sustituyen y los nombres reservados se protegen. Los recopilatorios usan el **patrón para recopilatorios**. Portadas, cue sheets y letras acompañan al álbum, y las carpetas que quedan vacías se eliminan (configurable).

### 10.2 Fuera de lugar
![Pistas fuera de lugar](../images/es/organize_misplaced.png)

Encuentra pistas que no coinciden con la carpeta donde están. Para cada campo marcado (**Artista, Álbum, Año, Género, Subgénero**), una carpeta «pertenece» a un valor cuando la mayoría de sus pistas (60 % por defecto, ajustable en *Mayoría mínima*) lo comparten; las pistas distintas se señalan con el motivo — por ejemplo, *Álbum: «Live Session» en una carpeta de «Northern Lights»* — y van al lugar que indica el estándar de catalogación. Las carpetas de recopilatorios no se juzgan por artista.

### 10.3 Diagnóstico
![Diagnóstico](../images/es/organize_diagnosis.png)

Evalúa si la biblioteca o una carpeta sigue el **estándar de catalogación** elegido en el modo Automático (una plantilla o el suyo) y da una **nota de 0 a 100** (porcentaje de pistas sin ningún problema). Categorías:

| Hallazgo | Corrección automática |
|---|---|
| Ruta fuera del estándar | mueve a la ruta del estándar |
| Álbum repartido en varias carpetas | lo reúne en la carpeta que tiene la mayoría |
| Carpeta con varios álbumes / artistas | reorganiza esas pistas según el estándar |
| Artista escrito de formas distintas | usa la grafía más frecuente |
| Año / género distinto dentro del álbum | usa el valor de la mayoría |
| Recopilatorio sin marcar | lo marca como recopilatorio (Various Artists) |
| Archivos sueltos en la raíz | mueve a la ruta del estándar |
| Faltan etiquetas esenciales / número de pista | solo se indica — use la Consulta en línea o el editor |

Marque las categorías y pulse **Generar plan de corrección**: primero van las correcciones de etiquetas y después los movimientos, ya con las etiquetas corregidas. Con clic derecho en un hallazgo se reproduce el archivo, se abre la carpeta o se muestra el archivo.

### 10.4 Manual
![Movimiento manual](../images/es/organize_manual.png)

Mueve o copia el contenido de **una carpeta a otra**: elija origen y destino, si mantiene las subcarpetas, si incluye subcarpetas y si lleva solo archivos de audio. El destino no puede estar dentro del origen. El catálogo se actualiza con las nuevas rutas.

## 11. Consulta en línea

![Consulta en línea](../images/es/online.png)

Si las consultas están desactivadas, la parte superior de la pestaña lo indica y ofrece **Abrir ajustes en línea** (sección 12). La pestaña funciona en dos pasos.

**1. Qué consultar**
- **Ámbito**: *Toda la biblioteca*; *Carpeta* (elíjala de la lista de carpetas de la biblioteca o con **…**, con o sin *Incluir subcarpetas*); o *Pistas seleccionadas* — las seleccionadas en la pestaña Biblioteca (atajo: clic derecho en una pista › **Consultar en línea**).
- **Campos**: marque los campos que se compararán (título, artista, artista del álbum, álbum, año, género, pista). Desmarcar un campo después de la consulta solo oculta sus filas.
- **Solo pistas con etiquetas incompletas**: consulta solo las pistas en las que falta alguno de los campos marcados.
- Pulse **Consultar**. Los servicios limitan las consultas por segundo, así que muchas pistas llevan tiempo; **Detener** interrumpe y muestra lo ya consultado.

**2. Revisar y aplicar**
La línea de resumen cuenta las pistas consultadas, los campos vacíos (con y sin sugerencia), las diferencias y las coincidencias. **Mostrar** elige qué se lista: *Lo que requiere atención* (predeterminado), *Solo campos vacíos*, *Solo diferencias* o *Todo*.

Cada fila es un campo de una pista: valor actual, valor **sugerido**, **coincidencia** (fracción de las fuentes que respondieron y coinciden con la sugerencia), qué fuente dijo qué y el estado:

| Estado | Significado |
|---|---|
| **ausente** | vacío en su archivo, y una fuente sugiere un valor |
| **no encontrado** | vacío en su archivo y **ninguna fuente lo conoce** — escriba el valor usted mismo |
| **difiere** | las fuentes no coinciden con su etiqueta |
| coincide | las fuentes coinciden con su etiqueta |
| sin datos | el campo está relleno en su archivo, pero ninguna fuente respondió sobre él |
| **aplicado** | ya escrito en el archivo |

- **El valor sugerido se puede editar**: doble clic en la celda y escriba (por ejemplo, un género que ninguna fuente encontró). La fila en la que escribe se marca automáticamente.
- **Marcar recomendadas** marca los campos vacíos en los que la mayoría de las fuentes coincide (ya vienen marcados); las diferencias siempre vienen desmarcadas — usted decide.
- **Escribir N valor(es) marcado(s)…** los escribe tras la confirmación de siempre. Después la tabla muestra los valores que ahora tiene el archivo y las filas pasan a **aplicado**; la lista de la Biblioteca también se actualiza.
- Doble clic en el nombre del archivo para escucharlo; el clic derecho ofrece Reproducir, Mostrar en el Explorador de archivos y Mostrar en la Biblioteca.

**Género:** las búsquedas de MusicBrainz rara vez devuelven género. Cuando ninguna fuente lo trae, Curator pide a MusicBrainz los géneros de la **grabación** encontrada, después del **grupo de lanzamiento** (el álbum) y después del **artista**, y usa el más votado. Discogs (si está activado) también aporta género y estilo. Cuando no se encuentra nada, el campo aparece como **no encontrado**, así que un género vacío nunca pasa desapercibido.

El resumen del artista de Wikipedia y los posibles errores de las fuentes aparecen debajo de la tabla.

## 12. Vincular los servicios en línea — paso a paso

Nada sale de su equipo hasta que lo active. Abra **Ajustes › En línea**:

![Ajustes en línea](../images/es/settings_online.png)

1. Marque **Permitir consultas en línea**.
2. Marque las fuentes deseadas, rellene las claves de las que lo piden y pulse **Guardar**.

| Fuente | Qué aporta | Necesita |
|---|---|---|
| MusicBrainz | título, artistas, álbum, año, pista, ISRC, géneros, lanzamientos | nada |
| Cover Art Archive | portadas | nada |
| Wikipedia | resumen del artista | nada (elija el idioma) |
| AcoustID | identifica la pista **por el sonido**, incluso sin etiquetas | clave de aplicación gratuita |
| Discogs | año, género, estilos (subgénero), sello, país, formato | token personal gratuito |

### MusicBrainz, Cover Art Archive y Wikipedia
Basta con marcarlas. Curator respeta el límite de MusicBrainz (1 consulta por segundo) y se identifica con nombre y versión, como pide el servicio. En **Idioma de Wikipedia**, «idioma del sistema» usa el idioma de Windows.

### AcoustID (clave de aplicación)
1. Entre en **https://acoustid.org** y pulse **Sign in** (puede usar una cuenta de MusicBrainz o de Google).
2. Una vez dentro, abra **Applications** (Aplicaciones) en el menú de su cuenta y pulse **Register a new application**.
3. Rellene: **Name** = `Curator`, **Version** = la versión del programa (p. ej. `1.0.0`), **Website** = opcional (puede usar `https://github.com/giutr909/Curator`). Confirme.
4. Copie la **API key** de la aplicación creada (una secuencia de letras y números).
5. En Curator: **Ajustes › En línea**, marque **AcoustID**, pegue la clave en **Clave de API de AcoustID** y pulse **Guardar**.

`fpcalc`, que calcula la huella enviada a AcoustID, viene incluido con Curator. Use la clave **de la aplicación**, no la «user API key» (esa sirve para enviar datos a AcoustID).

### Discogs (token personal)
1. Cree una cuenta (o entre) en **https://www.discogs.com**.
2. Pulse en su avatar › **Settings** (Ajustes) › **Developers** (Desarrolladores) — dirección directa: `https://www.discogs.com/settings/developers`.
3. Pulse **Generate new token** y copie el token.
4. En Curator: **Ajustes › En línea**, marque **Discogs**, péguelo en **Token de Discogs** y **Guardar**.

El token da acceso de solo lectura al catálogo público. Si se filtra, genere otro en la misma página (el anterior deja de valer). **Exportar ajustes** nunca incluye claves ni tokens. En el disco, claves y tokens se guardan cifrados con su cuenta de Windows (DPAPI): una copia del archivo de ajustes en otro equipo o cuenta no los revela, y nunca aparecen en el registro de errores.

Todas las consultas usan **solo HTTPS**, con verificación de certificado, y solo hacia los servidores de estas fuentes (redirecciones incluidas); cualquier otra dirección se rechaza.

### Qué se envía
Título, artista, álbum y duración de las pistas consultadas y, en AcoustID, la huella acústica. **Nunca** los archivos, sus rutas ni datos personales. Las respuestas se guardan 30 días (configurable) para no repetir consultas.

## 13. Problemas: archivos dañados

![Problemas](../images/es/issues.png)

El análisis registra archivos **dañados** (errores de decodificación, archivos truncados por una copia o descarga interrumpida) e **ilegibles**; en la Biblioteca aparecen en rojo. La pestaña Problemas guarda el historial con la primera y la última vez que se vieron. Cuando un nuevo análisis ya no encuentra el problema (el archivo se sustituyó o reparó), queda **Resuelto**.

Botones: Mostrar en el Explorador de archivos · Analizar de nuevo · Borrar resueltos · Mover a la carpeta de duplicados · Enviar a la Papelera. Doble clic en una fila para escuchar el archivo.

## 14. Historial y deshacer

Cada ejecución genera un **lote**. Seleccione un lote para ver cada operación (origen, destino, estado, detalle); doble clic en una operación para escuchar el archivo donde está ahora. **Deshacer lote…** revierte movimientos, copias y escrituras de etiquetas, con la confirmación de siempre. Los archivos enviados a la Papelera se restauran desde la Papelera de Windows; las eliminaciones permanentes no tienen vuelta atrás.

## 15. Seguridad: confirmaciones, PIN y protección ante fallos

![Confirmación](../images/es/confirm.png)

Antes de cualquier cambio, Curator muestra **todas** las operaciones y el espacio implicado:

- Mover, copiar y escribir etiquetas: confirmación simple.
- **Papelera**: hay que marcar *«Entiendo que estos archivos se enviarán a la Papelera»*.
- **Eliminación permanente**: aviso en rojo y el PIN de abajo (con el PIN desactivado, hay que escribir la palabra **eliminar**).

### PIN de borrado (4 dígitos)

Enviar a la Papelera y eliminar también piden un **PIN de 4 dígitos**. En el primer borrado Curator pide crearlo. Solo sirve para evitar borrados por error, por eso **puede redefinirse en cualquier momento sin el actual**: haga clic en **¿Lo olvidó? Redefinir** en la confirmación, o en *Ajustes › Ajustes principales › Seguridad › Redefinir PIN*. En el mismo lugar elija cuándo se pide: *Papelera y borrado definitivo* (predeterminado), *Solo borrado definitivo* o *Desactivado*. El PIN se guarda solo como hash con sal y nunca se exporta con los ajustes.

No existe ninguna opción para omitir estas confirmaciones, ni siquiera en la línea de comandos. Se muestran todas las operaciones sin truncar — incluidos los archivos acompañantes (portadas, `.lrc`, `.cue`, `.txt`) que se moverán y las carpetas vacías que se eliminarán.

### Si Curator se cierra inesperadamente

- Los resultados del análisis se guardan en el catálogo continuamente (cada medio segundo); los archivos terminados nunca se pierden.
- Al volver a abrirlo, Curator ofrece **continuar el análisis interrumpido**; los archivos ya analizados se omiten.
- Un archivo que se estaba leyendo durante dos fallos seguidos se omite y aparece en **Problemas** como *Detuvo Curator*; *Analizar de nuevo* allí lo reintenta a propósito.
- El catálogo se verifica tras un cierre inesperado. Una **copia diaria** (se conservan las 3 últimas) puede restaurarse si está dañado; sus archivos de audio nunca se tocan.
- Los errores inesperados se muestran en un mensaje y se escriben en la carpeta de registros; el programa sigue funcionando.
- Lista, detalles, planes y búsquedas trabajan en segundo plano, así que la ventana no se congela con bibliotecas grandes.

## 16. Ajustes, importar y exportar

**Ajustes principales** reúne las opciones más usadas:

- **General**: idioma, **tema** (seguir a Windows / claro / oscuro), archivos analizados en paralelo (Automático = según los núcleos y el modo de rendimiento), mantener en el área de notificación al cerrar, **durante la reproducción, hacer clic en otra pista la reproduce**, **detectar y analizar automáticamente archivos añadidos a las carpetas de la biblioteca** y **cada cuánto** se revisan las carpetas.
- **Análisis**: hash del audio, huella, forma de onda, detección de «falso sin pérdidas», **Rendimiento del análisis** (Equilibrado / Alto rendimiento), resolución de la forma de onda.
- **Duplicados**: niveles de comparación, umbrales de similitud, **orden de criterios** para conservar (`lossless, spectral, bitrate, sample_rate, bit_depth, tags, cover, path_length, quality, newest, oldest`), conservar copias que completan otro álbum.
- **Organización**: destino por defecto, patrón, carpeta de duplicados, qué hacer al quitar duplicados (carpeta / Papelera / eliminar), mover portadas y cue sheets junto al álbum, eliminar carpetas vacías.
- **En línea**: sección 12.
- **Seguridad**: cuándo se pide el PIN, **Redefinir PIN** y botones para abrir las carpetas de **copias** y **registros**.
- **Herramientas externas**: rutas alternativas para `ffmpeg`, `ffprobe` y `fpcalc` (normalmente no hace falta).

Todas las opciones están en el propio formulario, incluidas extensiones, exclusiones, longitud máxima de nombres y la tabla de sustitución de caracteres. Botones: exportar/importar ajustes (sin claves, PIN/alcance del PIN ni rutas locales de herramientas), **Exportar biblioteca** (JSON completo o CSV) e **Importar biblioteca** (solo rutas locales válidas). El formato se describe en [FORMATO_DE_DATOS.md](FORMATO_DE_DATOS.md).

La interfaz también recuerda el orden de la lista, las vistas expandidas y el volumen.

## 17. Línea de comandos

`curator-cli.exe` está en la carpeta del programa. En Linux, el paquete `.deb` instala el comando `curator-cli`; en el `.tar.gz` portátil es `Curator/curator-cli`.

```
curator-cli scan [CARPETAS/ARCHIVOS…] [--force]
curator-cli dupes [--of ARCHIVOS…] [--plan plan.json] [--action quarantine|trash|delete]
curator-cli organize --plan plan.json [--dest CARPETA | --in-place] [--folder CARPETA [--no-recursive]]
                     [--group-by artist|artist_year|genre|genre_subgenre|initial|albumartist|album|year|pattern]
                     [--pattern P] [--copy]
curator-cli misplaced [--fields artist,album,year,genre,subgenre] [--folder CARPETA] [--dest CARPETA] [--plan plan.json]
curator-cli diagnose [--folder CARPETA] [--fix all|categorías] [--plan plan.json]
curator-cli move ORIGEN DESTINO --plan plan.json [--flat] [--no-recursive] [--only-audio] [--copy]
curator-cli apply plan.json
curator-cli history
curator-cli undo LOTE
curator-cli lookup ARCHIVOS…
curator-cli export salida.json [--csv] [--waveform]
curator-cli import biblioteca.json
curator-cli config [clave] [valor]
curator-cli pin [--clear]
```

Los comandos que modifican archivos solo **generan planes**; `apply` muestra las operaciones y pide que escriba `sí` (o `eliminar` para la eliminación permanente) y, al borrar, el PIN. `pin` define o redefine el PIN (no se pide el anterior); `pin --clear` lo quita. Sin una terminal interactiva no se ejecuta nada.

## 18. Dónde se guardan los datos y privacidad

- Instalado (Windows): `%LOCALAPPDATA%\curator\` (catálogo SQLite, historial, caché y ajustes).
- Linux: `~/.local/share/curator/` (catálogo, historial y ajustes) y `~/.cache/curator/` (caché).
- Portátil: subcarpeta `data` junto a `Curator.exe` (o a `Curator`, en Linux).
- Otra carpeta: defina la variable de entorno `CURATOR_HOME`.
- En la misma carpeta: `backups\` (copias diarias del catálogo) y `logs\` (informes de error, útiles al reportar un problema).

Curator no tiene telemetría. Internet solo se usa en la Consulta en línea, cuando usted la activa. La revisión de las carpetas de la biblioteca ocurre por completo en su equipo.

## 19. Preguntas frecuentes y solución de problemas

**Pulsé analizar y no pasó nada.** Compruebe que haya carpetas en *Carpetas de la biblioteca*. El panel de progreso aparece justo debajo; si se cerró la ventana, el análisis continúa en el área de notificación.

**El análisis ralentiza el equipo.** Desmarque **Alto rendimiento** o use **Pausar**.

**Copié un álbum en la carpeta de la biblioteca y no apareció.** Espere el intervalo de revisión (30 s por defecto) y unos segundos más para que termine la copia; compruebe que *Ajustes › General › Detectar y analizar automáticamente…* esté activado. **Analizar biblioteca** siempre funciona también.

**Una pista no se reproduce.** Los formatos poco comunes se convierten temporalmente — espere a «Preparando…». Si el archivo está dañado, aparece en rojo y en la pestaña Problemas.

**Al hacer clic en otra pista se interrumpe la que estaba escuchando.** Es la opción *Durante la reproducción, hacer clic en otra pista la reproduce* (Ajustes › General); desmárquela para seguir escuchando mientras navega.

**Una pista no tiene género y la consulta en línea no lo corrigió.** En *Mostrar*, elija *Solo campos vacíos*: el campo aparece como *ausente* (con sugerencia) o *no encontrado*. En *no encontrado*, haga doble clic en la celda *Sugerido*, escriba el género y escríbalo en el archivo.

**Escribí las etiquetas y la lista sigue mostrando el valor antiguo.** La lista se actualiza justo después de la operación; si otro programa estaba usando el archivo, la operación informa del fallo en el mensaje de resultado — cierre el otro programa e inténtelo de nuevo.

**¿Por qué una copia duplicada no se marcó para quitar?** Pertenece a otro álbum («Conservar (otro álbum)»); desmarque *Conservar copias que completan otro álbum* para quitarla.

**Un FLAC tiene ⚠ pero sé que es original.** Mire el espectrograma: si la caída es gradual, ignórelo. Las masterizaciones con un filtro paso bajo fuerte pueden engañar a la métrica.

**Organicé algo mal.** Abra el **Historial**, seleccione el lote y pulse **Deshacer lote…**.

**Consejos**
- Haga una copia de seguridad antes de la primera reorganización grande.
- Empiece copiando a una carpeta nueva para probar un patrón.
- Use el **Diagnóstico** para ver el estado de la biblioteca antes de organizar.
- Las versiones en vivo y las remasterizaciones pueden caer en «metadatos similares» — escuche ambas antes de quitar.
