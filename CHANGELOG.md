# Changelog

🇧🇷 Registro de alterações · 🇺🇸 Changelog · 🇪🇸 Registro de cambios

## 1.0.1 · Linux — 2026-12-13

**pt-BR**
- **Primeira versão para Linux (x64).** Pacote `curator_1.0.1_amd64.deb` para Ubuntu 22.04+, Debian 12+ e derivados, com atalho no menu de aplicativos, ícone e os comandos `curator` e `curator-cli`; o FFmpeg e o fpcalc vêm da distribuição (instalados automaticamente pelo `apt`). Também há o `Curator-1.0.1-linux-amd64.tar.gz` portátil, para qualquer distribuição com glibc 2.35+.
- *Abrir pasta*, *Mostrar no Explorador de Arquivos* e os botões que abrem as pastas de backups e de logs funcionam no Linux (usam o gerenciador de arquivos do sistema).
- Dados no Linux: `~/.local/share/curator/` (cache em `~/.cache/curator/`).

**en**
- **First Linux release (x64).** `curator_1.0.1_amd64.deb` package for Ubuntu 22.04+, Debian 12+ and derivatives, with an applications-menu entry, icon and the `curator` and `curator-cli` commands; FFmpeg and fpcalc come from the distribution (installed automatically by `apt`). A portable `Curator-1.0.1-linux-amd64.tar.gz` is also available for any distribution with glibc 2.35+.
- *Open folder*, *Show in File Explorer* and the buttons that open the backups and logs folders work on Linux (they use the system file manager).
- Data on Linux: `~/.local/share/curator/` (cache in `~/.cache/curator/`).

**es**
- **Primera versión para Linux (x64).** Paquete `curator_1.0.1_amd64.deb` para Ubuntu 22.04+, Debian 12+ y derivados, con acceso en el menú de aplicaciones, icono y los comandos `curator` y `curator-cli`; FFmpeg y fpcalc vienen de la distribución (los instala `apt` automáticamente). También está el `Curator-1.0.1-linux-amd64.tar.gz` portátil, para cualquier distribución con glibc 2.35+.
- *Abrir carpeta*, *Mostrar en el Explorador de archivos* y los botones que abren las carpetas de copias de seguridad y de registros funcionan en Linux (usan el gestor de archivos del sistema).
- Datos en Linux: `~/.local/share/curator/` (caché en `~/.cache/curator/`).

## 1.0.1 — 2026-12-13

**pt-BR**
- Redimensionar a janela não deixa mais a interface bagunçada: os painéis de cima de **Organizar** e **Conferência online** rolam quando ficam pequenos, em vez de espremer os controles, e a janela pode ficar mais baixa (o espectrograma pede menos altura mínima).
- O divisor entre as áreas não cria mais espaço vazio em cima: o painel de cima nunca fica maior que o seu conteúdo, então arrastar o divisor (ou aumentar a janela) dá o espaço à tabela de baixo. Em *Diagnóstico*, cuja árvore aproveita qualquer altura, o painel continua livre.
- Removida a aba **Todas as configurações (JSON)**. As opções que só existiam nela agora estão no formulário: extensões de áudio, padrões de exclusão, tamanho máximo de nomes, tabela de substituição de caracteres e tempo limite das consultas online.

**en**
- Resizing the window no longer garbles the interface: the top panels of **Organise** and **Online check** scroll when squeezed instead of crushing their controls, and the window can be made shorter (the spectrogram needs less minimum height).
- The splitter between areas no longer adds empty space at the top: the top panel never grows taller than its content, so dragging the splitter (or enlarging the window) gives the room to the table below. *Diagnosis*, whose tree uses any height, stays unrestricted.
- Removed the **All settings (JSON)** tab. The options that only existed there are now in the form: audio extensions, exclusion patterns, maximum name length, character replacement table and online request timeout.

**es**
- Redimensionar la ventana ya no desordena la interfaz: los paneles superiores de **Organizar** y **Consulta en línea** se desplazan cuando quedan pequeños en lugar de aplastar sus controles, y la ventana puede ser más baja (el espectrograma pide menos altura mínima).
- El divisor entre áreas ya no crea espacio vacío arriba: el panel superior nunca crece más que su contenido, así que arrastrar el divisor (o agrandar la ventana) da el espacio a la tabla de abajo. *Diagnóstico*, cuyo árbol aprovecha cualquier altura, sigue sin límite.
- Se eliminó la pestaña **Todos los ajustes (JSON)**. Las opciones que solo existían allí ahora están en el formulario: extensiones de audio, patrones de exclusión, longitud máxima de nombres, tabla de sustitución de caracteres y tiempo de espera de las consultas en línea.

## 1.0.0 — 2026-12-09

**pt-BR**
- Primeira versão estável (v1.0.0), com endurecimento de segurança após auditoria completa:
  - Configurações importadas nunca alteram caminhos de executáveis locais (`tools.ffmpeg`, `tools.ffprobe`, `tools.fpcalc`) nem o PIN ou o escopo do PIN (`security.delete_pin`, `security.pin_scope`); essas seções também não entram na exportação.
  - Painel de detalhes, conferência online e rótulos de faixa escapam HTML de todas as tags, nomes de arquivo e trechos externos; links aceitam apenas `http://`/`https://`; o visualizador bloqueia o carregamento de recursos externos ou de rede (evitando vazamento de credenciais SMB/NTLM no Windows).
  - Bibliotecas importadas recusam URLs e protocolos do FFmpeg (`http://`, `https://`, `concat:`, `pipe:`, etc.); FFmpeg e ffprobe só aceitam arquivos locais e rodam com `-protocol_whitelist file,pipe` / `file`, impedindo qualquer acesso à internet durante a decodificação.
  - A janela de confirmação e a linha de comando agora listam explicitamente arquivos acompanhantes (capas, `.lrc`, `.cue`, `.txt`, etc.) que serão movidos e pastas vazias que serão removidas — nada muda no disco sem aparecer na confirmação.
  - `curator-cli apply` exibe todas as operações da confirmação, sem limitar às 200 primeiras.
- Correção de empacotamento: reconstrução completa do instalador e portátil corrigindo o erro `NameError: name 'GripSplitter' is not defined` presente na build 0.2.0.

**en**
- First stable release (v1.0.0), with security hardening from a full audit:
  - Imported settings never overwrite local executable paths (`tools.ffmpeg`, `tools.ffprobe`, `tools.fpcalc`) or the PIN / PIN scope (`security.delete_pin`, `security.pin_scope`); those sections are also omitted from exports.
  - Detail panel, online check panel and track labels HTML-escape all tags, filenames and external snippets; links only allow `http://`/`https://`; the text browser blocks external and network resource loading (preventing Windows SMB/NTLM credential leaks).
  - Imported libraries reject URLs and FFmpeg protocols (`http://`, `https://`, `concat:`, `pipe:`, etc.); FFmpeg and ffprobe accept local files only and run with `-protocol_whitelist file,pipe` / `file`, preventing any internet access during decoding.
  - The confirmation dialog and CLI confirmation now explicitly list companion files (covers, `.lrc`, `.cue`, `.txt`, etc.) to be moved and empty folders to be removed — nothing changes on disk without appearing in the confirmation.
  - `curator-cli apply` prints every operation in the confirmation, without capping at the first 200.
- Packaging fix: clean rebuild of installer and portable packages resolving the `NameError: name 'GripSplitter' is not defined` crash in the 0.2.0 build.

**es**
- Primera versión estable (v1.0.0), con endurecimiento de seguridad tras una auditoría completa:
  - Los ajustes importados nunca sobrescriben las rutas de ejecutables locales (`tools.ffmpeg`, `tools.ffprobe`, `tools.fpcalc`) ni el PIN o su alcance (`security.delete_pin`, `security.pin_scope`); esas secciones tampoco se incluyen al exportar.
  - El panel de detalles, la consulta en línea y las etiquetas de pista escapan el HTML de todas las etiquetas, nombres de archivo y fragmentos externos; los enlaces solo admiten `http://`/`https://`; el visor bloquea la carga de recursos externos o de red (evitando fugas de credenciales SMB/NTLM en Windows).
  - Las bibliotecas importadas rechazan URLs y protocolos de FFmpeg (`http://`, `https://`, `concat:`, `pipe:`, etc.); FFmpeg y ffprobe solo aceptan archivos locales y se ejecutan con `-protocol_whitelist file,pipe` / `file`, impidiendo cualquier acceso a internet durante la decodificación.
  - La ventana de confirmación y la línea de comandos ahora muestran explícitamente los archivos acompañantes (portadas, `.lrc`, `.cue`, `.txt`, etc.) que se moverán y las carpetas vacías que se eliminarán: nada cambia en el disco sin aparecer en la confirmación.
  - `curator-cli apply` muestra todas las operaciones en la confirmación, sin limitarse a las primeras 200.
- Corrección de empaquetado: reconstrucción limpia del instalador y de la versión portátil resolviendo el error `NameError: name 'GripSplitter' is not defined` de la compilación 0.2.0.

## 0.2.0 — 2026-12-09

**pt-BR**
- Player presente em todas as abas menos Configurações, para comparar versões; durante a reprodução, clicar em outra faixa passa a tocá-la (configurável).
- Duplicados: decisões em lote (selecionar todas, só as mantidas, só as a remover; remover/manter as selecionadas; restaurar sugestões), coluna Decisão que acompanha a marca, lista alinhada e "Salvar plano para depois" explicado.
- Organizar: botão Expandir lista; divisórias entre áreas (lista/onda, Conferência online, Histórico) com puxador visível; botão + Filtro mais visível.
- Correção: avançar/voltar pela linha do tempo ou pela forma de onda às vezes travava a reprodução.
- Busca com sintaxe `campo:valor`, filtros por qualquer campo, situação ou tag personalizada, e ordem crescente/decrescente em qualquer coluna (vazios sempre no fim).
- Lista da biblioteca expandida (F11), tema claro/escuro/seguir o Windows, faixas danificadas em vermelho, visualização imóvel enquanto faixas são adicionadas ou atualizadas.
- Detecção automática de arquivos adicionados ou removidos nas pastas da biblioteca.
- Conferência online reformulada em dois passos: campos vazios sempre listados (*ausente* / *não encontrado*), sugestão editável, valores atualizados após gravar; gênero buscado na gravação, no álbum e no artista do MusicBrainz.
- Manual: como o espectrograma é calculado e como a nota de qualidade funciona.
- Segurança: chaves de API criptografadas no disco (DPAPI) e removidas dos registros de erro; consultas só por HTTPS a servidores confiáveis, com limite de tamanho; token do Discogs no cabeçalho, não na URL; IDs e endereços validados; o organizador nunca grava fora da biblioteca, mesmo com tags ou configurações importadas maliciosas; planos importados são validados antes de serem exibidos.
- Correção: respostas do AcoustID em cache podiam ser reaproveitadas para outra faixa de mesma duração.

**en**
- Player available on every tab except Settings, to compare versions; while playing, clicking another track plays it (configurable).
- Duplicates: batch decisions (select all, only kept, only to remove; remove/keep the selected; restore suggestions), a Decision column that follows the tick, aligned list and an explained "Save plan for later".
- Organise: Expand list button; dividers between areas (list/waveform, Online check, History) with a visible grip; more visible + Filter button.
- Fix: seeking with the timeline or the waveform sometimes broke playback.
- `field:value` search syntax, filters for any field, status or custom tag, and ascending/descending sorting on any column (blanks always last).
- Expanded library list (F11), light/dark/follow-Windows theme, damaged tracks in red, view stays still while tracks are added or updated.
- Automatic detection of files added to or removed from the library folders.
- Reworked two-step online check: empty fields always listed (*missing* / *not found*), editable suggestion, values refreshed after writing; genre looked up on the MusicBrainz recording, album and artist.
- Manual: how the spectrogram is calculated and how the quality score works.
- Security: API keys encrypted on disk (DPAPI) and removed from error logs; lookups only over HTTPS to trusted servers, with size limits; Discogs token sent in a header, not the URL; ids and addresses validated; the organiser never writes outside the library, even with malicious tags or imported settings; imported plans are validated before they are shown.
- Fix: cached AcoustID answers could be reused for another track of the same duration.

**es**
- Reproductor presente en todas las pestañas salvo Ajustes, para comparar versiones; durante la reproducción, hacer clic en otra pista la reproduce (configurable).
- Duplicados: decisiones por lotes (seleccionar todas, solo las conservadas, solo las que se quitan; quitar/conservar las seleccionadas; restaurar sugerencias), columna Decisión que sigue a la marca, lista alineada y "Guardar plan para después" explicado.
- Organizar: botón Expandir lista; divisores entre áreas (lista/onda, Consulta en línea, Historial) con asa visible; botón + Filtro más visible.
- Corrección: avanzar/retroceder con la línea de tiempo o la forma de onda a veces bloqueaba la reproducción.
- Búsqueda con sintaxis `campo:valor`, filtros por cualquier campo, estado o etiqueta personalizada, y orden ascendente/descendente en cualquier columna (vacíos siempre al final).
- Lista de biblioteca expandida (F11), tema claro/oscuro/seguir a Windows, pistas dañadas en rojo, vista inmóvil mientras se añaden o actualizan pistas.
- Detección automática de archivos añadidos o eliminados en las carpetas de la biblioteca.
- Consulta en línea rediseñada en dos pasos: campos vacíos siempre listados (*ausente* / *no encontrado*), sugerencia editable, valores actualizados tras escribir; género buscado en la grabación, el álbum y el artista de MusicBrainz.
- Manual: cómo se calcula el espectrograma y cómo funciona la puntuación de calidad.
- Seguridad: claves de API cifradas en disco (DPAPI) y eliminadas de los registros de errores; consultas solo por HTTPS a servidores de confianza, con límite de tamaño; token de Discogs en la cabecera, no en la URL; IDs y direcciones validados; el organizador nunca escribe fuera de la biblioteca, ni siquiera con etiquetas o ajustes importados maliciosos; los planes importados se validan antes de mostrarse.
- Corrección: las respuestas de AcoustID en caché podían reutilizarse para otra pista de la misma duración.

## 0.1.1 — 2026-12-09

**pt-BR**
- Desempenho: catálogo com uma conexão por thread (leituras não esperam gravações); lista, detalhes, busca e planos de organização em segundo plano — sem congelamentos em bibliotecas grandes.
- Proteção contra falhas: análises salvas continuamente, retomada da análise interrompida, arquivo que derrubou o programa duas vezes é pulado, verificação do catálogo após fechamento inesperado, backup diário (3 últimos) com restauração, registro de erros.
- PIN de 4 dígitos para Lixeira e exclusão (configurável; pode ser redefinido sem o atual; nunca exportado). Comando `curator-cli pin`.
- Espectrograma do arquivo inteiro, com média por coluna, eixos e legenda em dB fora da imagem, leitura de tempo/frequência e janela ampliada (clique duplo).

**en**
- Performance: one catalogue connection per thread (reads never wait for writes); list, details, search and organise plans run in the background — no freezes with large libraries.
- Crash protection: analyses saved continuously, interrupted analysis can be resumed, a file that crashed the program twice is skipped, catalogue check after an unexpected exit, daily backup (last 3) with restore, error log.
- 4-digit PIN for Recycle Bin and deletion (configurable; can be redefined without the current one; never exported). `curator-cli pin` command.
- Spectrogram of the whole file, averaged per column, with axes and dB legend outside the picture, time/frequency readout and an enlarged window (double-click).

**es**
- Rendimiento: una conexión al catálogo por hilo (las lecturas no esperan a las escrituras); lista, detalles, búsqueda y planes de organización en segundo plano — sin congelamientos con bibliotecas grandes.
- Protección ante fallos: análisis guardados continuamente, reanudación del análisis interrumpido, se omite un archivo que hizo fallar el programa dos veces, verificación del catálogo tras un cierre inesperado, copia diaria (3 últimas) con restauración, registro de errores.
- PIN de 4 dígitos para Papelera y borrado (configurable; puede redefinirse sin el actual; nunca se exporta). Comando `curator-cli pin`.
- Espectrograma del archivo completo, promediado por columna, con ejes y leyenda en dB fuera de la imagen, lectura de tiempo/frecuencia y ventana ampliada (doble clic).

## 0.1.0 — 2026-12-08

**pt-BR** — Primeira versão.
- Análise de bibliotecas inteiras, pastas ou arquivos avulsos: tags, dados técnicos, forma de onda, hashes, impressão digital acústica, detecção de falso sem perdas e nota de qualidade.
- Duplicados em quatro níveis, em lote ou individualmente, com sugestão da melhor cópia.
- Organização por artista, álbum, gênero, ano ou padrão próprio; detecção de faixas fora do lugar.
- Conferência online com MusicBrainz, AcoustID, Cover Art Archive, Discogs e Wikipédia.
- Confirmação obrigatória de toda operação, pasta de duplicados, Lixeira, histórico e desfazer.
- Exportação/importação em JSON documentado e CSV; interface e documentação em português, inglês e espanhol.
- Player integrado (Espaço, linha do tempo, clique na forma de onda), forma de onda detalhada e espectrograma.
- Propriedades completas e editor de metadados (várias faixas, campos personalizados, capa, preenchimento online).
- Histórico de arquivos danificados/truncados, pausa da análise, modo alto desempenho, lista dinâmica e área de notificação.
- Organizar: automático com escopo, fora do lugar por artista/álbum/ano/gênero/subgênero, diagnóstico com nota e correções, movimentação manual.
- Duplicados: corte espectral como critério e manutenção de cópias de outros álbuns/lançamentos oficiais.
- Conferência online da biblioteca, de pastas ou das faixas selecionadas.
- Manual do usuário com capturas de tela nos três idiomas.

**en** — First release.
- Analysis of whole libraries, folders or single files: tags, technical data, waveform, hashes, acoustic fingerprint, fake-lossless detection and quality score.
- Four-level duplicates, in batch or individually, with best-copy suggestion.
- Organisation by artist, album, genre, year or custom pattern; misplaced-track detection.
- Online check with MusicBrainz, AcoustID, Cover Art Archive, Discogs and Wikipedia.
- Mandatory confirmation of every operation, duplicates folder, Recycle Bin, history and undo.
- Documented JSON and CSV export/import; interface and documentation in Portuguese, English and Spanish.
- Built-in player (Space, timeline, click on the waveform), detailed waveform and spectrogram.
- Full properties and metadata editor (several tracks, custom fields, cover, online fill).
- History of damaged/truncated files, pausing the analysis, high-performance mode, live list and notification area.
- Organise: automatic with scope, misplaced by artist/album/year/genre/subgenre, diagnosis with score and fixes, manual moves.
- Duplicates: spectral cut-off as a rule and keeping copies from other albums/official releases.
- Online check of the library, folders or selected tracks.
- User manual with screenshots in all three languages.

**es** — Primera versión.
- Análisis de bibliotecas enteras, carpetas o archivos sueltos: etiquetas, datos técnicos, forma de onda, hashes, huella acústica, detección de falso sin pérdida y nota de calidad.
- Duplicados en cuatro niveles, por lotes o individualmente, con sugerencia de la mejor copia.
- Organización por artista, álbum, género, año o patrón propio; detección de pistas fuera de lugar.
- Consulta en línea con MusicBrainz, AcoustID, Cover Art Archive, Discogs y Wikipedia.
- Confirmación obligatoria de toda operación, carpeta de duplicados, Papelera, historial y deshacer.
- Exportación/importación en JSON documentado y CSV; interfaz y documentación en portugués, inglés y español.
- Reproductor integrado (Espacio, línea de tiempo, clic en la forma de onda), forma de onda detallada y espectrograma.
- Propiedades completas y editor de metadatos (varias pistas, campos personalizados, portada, relleno en línea).
- Historial de archivos dañados/truncados, pausa del análisis, modo alto rendimiento, lista dinámica y área de notificación.
- Organizar: automático con ámbito, fuera de lugar por artista/álbum/año/género/subgénero, diagnóstico con nota y correcciones, movimiento manual.
- Duplicados: corte espectral como criterio y conservación de copias de otros álbumes/lanzamientos oficiales.
- Consulta en línea de la biblioteca, de carpetas o de las pistas seleccionadas.
- Manual del usuario con capturas en los tres idiomas.
