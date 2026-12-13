# Seguridad de Curator

🇧🇷 [Português](../pt-BR/SEGURANCA.md) · 🇺🇸 [English](../en/SECURITY.md) · 🇪🇸 Español

Este documento explica cómo Curator protege sus archivos, sus datos y sus claves de acceso, y qué queda fuera porque no se aplica a un programa de escritorio.

## Resumen

| Área | Cómo la protege Curator |
|---|---|
| Sus archivos de música | Nada cambia en el disco sin un plan revisado y su confirmación; las eliminaciones piden PIN; casi todo se puede deshacer |
| Claves de API (AcoustID, Discogs) | Cifradas en disco con la protección de su cuenta de Windows; nunca aparecen en registros ni en mensajes de error; nunca se exportan sin que usted lo pida |
| Internet | Desactivada hasta que usted la active; solo HTTPS, con certificado verificado, y solo hacia una lista fija de servidores |
| Archivos importados | Biblioteca, plan y ajustes se validan antes de cualquier uso |
| Bloqueos | Análisis guardado cada medio segundo, sesión reanudable, copia de seguridad diaria del catálogo |
| Componentes externos | FFmpeg y fpcalc descargados de una dirección fija y comprobados por SHA-256 antes del empaquetado |

## 1. Curator es un programa local

Curator se ejecuta íntegramente en su computadora. **No tiene servidor, cuentas de usuario, inicio de sesión ni base de datos remota**. Por eso varias medidas habituales en aplicaciones web **no se aplican**: autenticación en el servidor, cookies de sesión, límite de intentos de inicio de sesión, protección contra bots, seguridad a nivel de fila (RLS), clave pública de base de datos y cabeceras HTTP de seguridad. No existe un servidor de Curator que atacar.

Todos los datos quedan en su carpeta de usuario:

| Qué | Dónde (Windows, instalado) | Dónde (Linux) | Dónde (portátil) |
|---|---|---|---|
| Ajustes (`settings.json`) | `%LOCALAPPDATA%\curator\` | `~/.local/share/curator/` | `data\` junto a `Curator.exe` / `Curator` |
| Catálogo (`library.sqlite`), con la caché de las consultas en línea | `%LOCALAPPDATA%\curator\` | `~/.local/share/curator/` | `data\` |
| Copias de seguridad del catálogo | `%LOCALAPPDATA%\curator\backups\` | `~/.local/share/curator/backups/` | `data\backups\` |
| Registro de errores | `%LOCALAPPDATA%\curator\logs\` | `~/.local/share/curator/logs/` | `data\logs\` |

En Windows, estas carpetas están protegidas por los permisos normales del sistema: otros usuarios de la computadora no pueden leerlas. En Linux siguen los permisos de su carpeta personal (privada para su usuario en las instalaciones actuales de Ubuntu y Debian; compruébelo con `ls -ld ~` si otras personas usan la computadora).

## 2. Protección de sus archivos de música

- **Un plan antes de actuar.** Organizar, mover, copiar, poner en cuarentena, enviar a la Papelera, eliminar o reescribir etiquetas: todo se convierte primero en un *plan*, una lista de operaciones que usted revisa y puede desmarcar.
- **Confirmación obligatoria y completa.** Tanto la ventana de confirmación como la línea de comandos (`curator-cli apply`) muestran todas las operaciones que se ejecutarán en ese momento — incluidos los archivos acompañantes (portadas, letras `.lrc`, `.cue`, `.txt`) que se moverán y las carpetas vacías que se eliminarán — sin truncar la lista. No hay opción para saltarla.
- **La eliminación definitiva exige escribir una palabra,** para que no se confirme por impulso.
- **PIN de 4 dígitos para eliminar.** Por defecto se pide para la Papelera y para la eliminación definitiva; puede limitarlo a la eliminación definitiva o desactivarlo. El PIN evita eliminaciones por error; no es una contraseña y puede redefinirse sin el anterior. Se guarda solo como hash (PBKDF2-SHA256, 120.000 iteraciones, sal aleatoria), se compara en tiempo constante y nunca sale de la computadora: no se incluye al exportar los ajustes, y una importación nunca lo define ni lo borra.
- **Deshacer.** Cada operación se registra en el diario; los movimientos y las ediciones de etiquetas se pueden deshacer desde el historial.
- **Nunca fuera de la biblioteca.** Al organizar, la ruta de destino se construye a partir de las etiquetas. Los caracteres prohibidos en nombres de archivo (`< > : " / \ | ? *`) y los nombres reservados de Windows (`CON`, `NUL`, `COM1`…) se eliminan siempre, y un destino que quede fuera de la carpeta de la biblioteca se rechaza. Esto vale incluso con etiquetas falsificadas (`..\..\`, `C:\Windows`) o con un archivo de ajustes importado que intente desactivar esta limpieza.
- **Patrones de nombre limitados.** Un patrón como `{albumartist}/{album}` solo acepta nombres simples de campo; expresiones como `{title.__class__}` se rechazan.

## 3. Claves de API y datos sensibles

La única información sensible que guarda Curator son las claves opcionales de **AcoustID** y **Discogs**.

- **Cifradas en disco.** En Windows, las claves se escriben en `settings.json` cifradas con DPAPI, ligada a su cuenta de Windows. Copiado a otro usuario u otra computadora, el archivo no revela las claves: allí simplemente aparecen vacías. En memoria, mientras el programa se ejecuta, están en texto normal; por eso los campos de Ajustes pueden mostrarlas.
- **Fuera de los registros.** Antes de escribir cualquier error en `curator.log`, el texto pasa por una limpieza que sustituye las claves conocidas y parámetros como `token=`, `client=`, `key=` y `Authorization:` por `***`. Los mensajes de error de las consultas en línea pasan por la misma limpieza.
- **Fuera de la URL cuando es posible.** El token de Discogs va en la cabecera `Authorization`, no en la dirección. La clave de AcoustID debe ir en la URL, como exige el servicio; no entra en la clave de la caché y se elimina de cualquier error.
- **Exportación.** Exportar los ajustes deja las claves en blanco, salvo que usted pida incluirlas. Importar ajustes nunca borra las claves que ya tiene.

## 4. Consultas en línea

- **Desactivadas por defecto.** Nada sale de la computadora hasta que usted active la consulta en línea en Ajustes.
- **Solo HTTPS, con certificado verificado.** Las direcciones `http://` se rechazan.
- **Solo servidores de confianza.** Curator solo se conecta a `musicbrainz.org`, `acoustid.org`, `discogs.com`, `coverartarchive.org`, `archive.org`, `wikipedia.org` y `wikimedia.org` (y sus subdominios). Cualquier otra dirección se rechaza antes de conectar. Las redirecciones se comprueban una a una y se rechazan si llevan fuera de esta lista; se siguen como máximo 5.
- **Respuestas limitadas.** Como máximo 8 MB por respuesta JSON y 20 MB por portada; las portadas solo se aceptan con tipo de contenido de imagen.
- **Entradas validadas.** Los IDs de MusicBrainz leídos de las etiquetas solo se usan si son UUID válidos; el idioma de Wikipedia solo acepta códigos de idioma; los títulos se escapan antes de entrar en la URL.
- **Qué se envía.** Título, artista y álbum para las búsquedas; la huella acústica (Chromaprint) y la duración para AcoustID. Ningún dato personal, ninguna ruta de archivo. El programa se identifica como `Curator/<versión>`, nunca lo identifica a usted.
- **Límites de peticiones** de cada servicio respetados, con caché local para no repetir consultas.

## 5. Archivos importados y entradas

- **SQL siempre parametrizado.** Los valores nunca se pegan en el texto de las consultas; los nombres de columna solo provienen de una lista fija del propio programa.
- **Biblioteca importada** (`curator-library`): se comprueban formato y versión; solo se aceptan columnas conocidas y rutas locales válidas (se rechazan URLs y protocolos de FFmpeg como `http://`, `concat:` o `pipe:`).
- **Plan importado** (`curator-plan`): se comprueba cada operación (tipo conocido, rutas de origen y destino válidas, etiquetas con formato correcto). Un plan no válido se rechaza por completo, y un plan válido sigue pasando por la revisión y la confirmación normales.
- **Ajustes importados:** nunca cambian las rutas de ejecutables locales (`tools.ffmpeg`, `tools.ffprobe`, `tools.fpcalc`), nunca cambian ni desactivan el PIN (`security.delete_pin`, `security.pin_scope`) ni borran sus claves. Esas secciones tampoco se incluyen en los ajustes exportados.
- **Visualización segura de etiquetas.** Todas las etiquetas, nombres de archivo, mensajes de error y fragmentos en línea se escapan en HTML; los enlaces solo admiten `http://` o `https://`; el panel de detalles bloquea la carga de recursos externos o de red (como imágenes que apunten a recursos compartidos SMB/UNC).
- **Programas externos.** FFmpeg, ffprobe y fpcalc se llaman con una lista de argumentos, sin pasar por el shell del sistema, solo sobre archivos locales reales y con tiempo límite. FFmpeg y ffprobe se restringen a protocolos locales (`-protocol_whitelist file,pipe` / `file`), impidiendo cualquier acceso a internet durante la decodificación. El nombre de un archivo, por extraño que sea, nunca se convierte en un comando.

## 6. Protección contra bloqueos

- Los resultados del análisis se guardan en el catálogo cada medio segundo; un bloqueo pierde como máximo los archivos que se estaban analizando en ese instante.
- Un análisis interrumpido puede reanudarse en el siguiente inicio, saltando lo que ya terminó.
- Un archivo que se estaba analizando durante dos bloqueos seguidos se salta y aparece en la pestaña Problemas, en lugar de volver a bloquear el programa.
- El catálogo recibe una copia de seguridad diaria (se conservan las 3 últimas) sin detener el programa, y puede restaurarse si el archivo se daña.
- Los archivos de control se escriben de forma atómica: un bloqueo nunca deja medio archivo.

## 7. Componentes externos y build

- **FFmpeg y fpcalc** se descargan de una dirección fija, en una versión fija, y solo se usan si su SHA-256 coincide con el valor registrado en el script de build.
- **Las dependencias de Python** (mutagen, NumPy, requests, Send2Trash, platformdirs, PySide6) se comprueban con `pip-audit` contra la base pública de vulnerabilidades de PyPI. Última comprobación: 2026-12-09, ninguna vulnerabilidad conocida.
- **El repositorio no publica** ajustes, claves, certificados, catálogos, registros, salidas de build, carpetas de pruebas ni carpetas o archivos de asistentes de IA; el `.gitignore` los cubre a todos.

## 8. Límites conocidos

- DPAPI protege las claves de quien copia el archivo, no de programas maliciosos que se ejecuten en su propia cuenta de Windows. Ningún programa de escritorio puede proteger contra eso.
- Fuera de Windows, las claves quedan en texto en `settings.json`, protegidas solo por los permisos de la carpeta del usuario.
- El PIN evita eliminaciones por error; no impide que alguien con acceso a su cuenta elimine archivos desde el propio Windows.

## 9. Cómo informar de una vulnerabilidad

No abra una *issue* pública. Use **Security → Report a vulnerability** en la página del proyecto en GitHub, que crea un informe privado. Describa el problema, la versión de Curator y los pasos para reproducirlo. Vea también [SECURITY.md](../../SECURITY.md).
