# Manual do usuário — Curator

🇧🇷 Português · 🇺🇸 [English](../en/MANUAL.md) · 🇪🇸 [Español](../es/MANUAL.md)

O Curator analisa bibliotecas de áudio, encontra duplicados, confere os dados na internet e organiza as pastas. Ele **nunca apaga, move ou altera um arquivo sem mostrar antes a lista exata do que vai fazer e pedir a sua autorização naquele momento**.

## Sumário

1. [Instalação e primeiro uso](#1-instalação-e-primeiro-uso)
2. [A janela principal](#2-a-janela-principal)
3. [Biblioteca: analisar as faixas](#3-biblioteca-analisar-as-faixas)
4. [Encontrar faixas: busca, filtros e ordenação](#4-encontrar-faixas-busca-filtros-e-ordenação)
5. [Ouvir as faixas (player)](#5-ouvir-as-faixas-player)
6. [Detalhes, forma de onda e espectrograma](#6-detalhes-forma-de-onda-e-espectrograma)
7. [Nota de qualidade e a métrica “realmente sem perdas”](#7-nota-de-qualidade-e-a-métrica-realmente-sem-perdas)
8. [Propriedades e edição de metadados](#8-propriedades-e-edição-de-metadados)
9. [Duplicados](#9-duplicados)
10. [Organizar](#10-organizar)
11. [Conferência online](#11-conferência-online)
12. [Vincular os serviços online — passo a passo](#12-vincular-os-serviços-online--passo-a-passo)
13. [Problemas: arquivos danificados](#13-problemas-arquivos-danificados)
14. [Histórico e desfazer](#14-histórico-e-desfazer)
15. [Segurança: confirmações, PIN e proteção contra falhas](#15-segurança-confirmações-pin-e-proteção-contra-falhas)
16. [Configurações, importar e exportar](#16-configurações-importar-e-exportar)
17. [Linha de comando](#17-linha-de-comando)
18. [Onde ficam os dados e privacidade](#18-onde-ficam-os-dados-e-privacidade)
19. [Perguntas frequentes e solução de problemas](#19-perguntas-frequentes-e-solução-de-problemas)

---

## 1. Instalação e primeiro uso

**Instalador** (`Curator-<versão>-win64-setup.exe`): instala para o seu usuário, sem pedir direitos de administrador, e cria atalhos no menu Iniciar. Durante a instalação são mostrados a licença (GPL-3.0) e os termos de uso.

**Versão portátil** (`Curator-<versão>-win64-portable.zip`): extraia para qualquer pasta (ou pen drive) e execute `Curator.exe`. Com o arquivo `portable.txt` ao lado do programa, todos os dados ficam na subpasta `data`, sem tocar no computador.

O FFmpeg (todos os formatos de áudio) e o `fpcalc` (impressão digital acústica do AcoustID) já vêm incluídos — não é preciso instalar nada.

**Linux — pacote Debian** (`curator_<versão>_amd64.deb`, Ubuntu 22.04+ / Debian 12+ e derivados): instale com `sudo apt install ./curator_<versão>_amd64.deb`. O `apt` também instala o FFmpeg e o `fpcalc` (`libchromaprint-tools`) da distribuição. O Curator aparece no menu de aplicativos, e `curator` / `curator-cli` podem ser executados no terminal. Para remover: `sudo apt remove curator`.

**Linux — portátil** (`Curator-<versão>-linux-amd64.tar.gz`, qualquer distribuição x64 com glibc 2.35+): extraia e execute `Curator/Curator`. O FFmpeg e o `fpcalc` não vêm incluídos: instale-os pela sua distribuição (por exemplo, `sudo apt install ffmpeg libchromaprint-tools`). Como no Windows, um arquivo vazio `portable.txt` ao lado do programa mantém todos os dados na subpasta `data`.

No Linux, onde este manual fala em *Explorer* ou *Lixeira*, entenda o gerenciador de arquivos e a Lixeira do seu ambiente de trabalho.

Na primeira execução aparecem os termos de uso; ao aceitar, a janela principal abre.

## 2. A janela principal

| Aba | Para quê |
|---|---|
| **Biblioteca** | Pastas de música, análise, lista de faixas, filtros e detalhes. |
| **Duplicados** | Encontrar e resolver cópias repetidas. |
| **Organizar** | Organização automática, faixas fora do lugar, diagnóstico e movimentação manual. |
| **Conferência online** | Comparar as tags com MusicBrainz, AcoustID, Discogs e Wikipédia. |
| **Problemas** | Histórico de arquivos danificados ou ilegíveis. |
| **Histórico** | Tudo o que foi executado, com opção de desfazer. |
| **Configurações** | Todas as opções, importação e exportação. |

**Player:** a barra do player fica no rodapé da janela e está disponível em **todas as abas, menos Configurações** — dá para ouvir um duplicado, uma faixa de um plano de organização ou um resultado da conferência online sem voltar à Biblioteca (seção 5).

**Menu Exibir:**
- **Lista da biblioteca expandida** (**F11**): mostra só a lista — com busca, filtros e ordenação — e o player; as pastas e os detalhes ficam ocultos. F11 de novo (ou **Mostrar detalhes**) volta ao normal. A aba **Organizar** tem o mesmo tipo de botão (**Expandir lista**) acima da tabela do plano.
- **Ajustar as áreas:** a barra com um puxador entre duas áreas (por exemplo, a lista e a forma de onda, os dois passos da Conferência online ou as duas tabelas do Histórico) pode ser arrastada para dar mais espaço a um dos lados; ela se destaca sob o mouse.
- **Tema**: *Seguir o Windows* (padrão; muda quando o Windows alterna entre claro e escuro — no Linux, segue a preferência clara/escura do ambiente de trabalho), *Claro* ou *Escuro*. Também em *Configurações › Geral › Tema*.

![Tema escuro](../images/pt-BR/library_dark.png)

**Segundo plano:** ao fechar a janela, o Curator continua na área de notificação (perto do relógio) e termina a análise. Um clique no ícone reabre a janela; botão direito › **Sair** encerra. Isso pode ser desligado em *Configurações › Geral*.

## 3. Biblioteca: analisar as faixas

![Biblioteca](../images/pt-BR/library.png)

1. Clique em **Adicionar pasta…** e escolha uma pasta de música. A análise começa sozinha. Pode haver várias pastas, em discos diferentes.
2. **Analisar biblioteca** analisa só arquivos novos ou alterados (rápido). **Reanalisar tudo** refaz tudo, útil depois de mudar opções de análise.
3. **Analisar arquivos…** analisa arquivos avulsos sem adicioná-los às pastas.

Durante a análise aparece um painel com a barra de progresso, o arquivo atual, a velocidade (arquivos/s) e o tempo restante. **A lista de faixas se atualiza enquanto a análise acontece**: faixas novas aparecem, as alteradas são atualizadas e as que sumiram saem — **sem mexer no que você está vendo**: a faixa selecionada e a posição da rolagem ficam paradas.

- **Pausar / Continuar** congela a análise sem perder o que já foi feito (o computador fica livre); **Parar** encerra com segurança.
- **Alto desempenho**: usa todos os núcleos do processador e mais memória, com prioridade normal. Sem essa opção (modo *Equilibrado*) o Curator usa cerca de metade dos núcleos em prioridade baixa, para você continuar usando o computador normalmente.

**Arquivos novos são detectados automaticamente.** Enquanto o Curator está aberto, ele olha as pastas da biblioteca a cada 30 segundos (ajustável). Arquivos adicionados ou substituídos são analisados sozinhos, e arquivos apagados saem da lista. Um arquivo que ainda está sendo copiado só é analisado quando o tamanho dele para de mudar. Desligue ou mude o intervalo em *Configurações › Geral*. (Editar as tags de um arquivo em outro programa não altera a pasta; nesse caso use **Analisar biblioteca**.)

Para cada faixa são registrados: todas as tags, capa, codec, contêiner, sem perdas, taxa de bits, taxa de amostragem, profundidade, canais, duração, tamanho, hash do áudio, impressão digital acústica, forma de onda, corte espectral, sinais de dano e a nota de qualidade. A análise decodifica cada arquivo **uma única vez** para calcular tudo isso.

**Faixas corrompidas ou ilegíveis aparecem em vermelho** na lista; passe o mouse para ver o motivo. Elas também ficam na aba Problemas (seção 13).

Selecione várias faixas com **Ctrl+clique** ou **Shift+clique** — essa seleção é usada pelas outras abas (“Faixas selecionadas”). As linhas alternam de cor; arraste um cabeçalho para reordenar as colunas.

**Menu do botão direito:** Reproduzir · **Mostrar no Explorador de Arquivos** (abre a pasta com o arquivo selecionado) · Propriedades · Editar metadados · Procurar duplicados · Conferir online · Organizar · Analisar novamente · Mover para a pasta de duplicados · Lixeira · Excluir.

## 4. Encontrar faixas: busca, filtros e ordenação

![Lista expandida com filtros](../images/pt-BR/library_filters.png)

**Caixa de busca:** todas as palavras digitadas precisam aparecer no artista, título, álbum, artista do álbum, gênero, subgênero ou caminho. Ela também entende termos `campo:valor`, que podem ser combinados com palavras:

| Exemplo | Mostra |
|---|---|
| `genre:rock` | gênero contém “rock” |
| `genre:=Rock` | gênero é exatamente “Rock” |
| `year:>=2000` · `year:<1980` | ano a partir de 2000 · antes de 1980 (também `>`, `<=`, `!=`) |
| `format:flac` · `codec:mp3` | pela extensão · pelo codec |
| `sample_rate:96` · `bit_depth:24` | 96 kHz · 24 bits |
| `bitrate:<192` | abaixo de 192 kbps |
| `status:corrupt` · `status:!=analysed` | corrompidas · não analisadas |
| `artist:"pink floyd" live` | artista contém “pink floyd” e a palavra “live” em qualquer campo |

Nomes de campo (em inglês): `artist albumartist title album genre subgenre year track_no disc_no format codec container sample_rate bit_depth bitrate channels duration size quality_score spectral_cutoff_hz isrc folder filename status`. Situações para `status:`: `analysed pending corrupt unreadable suspect_lossy lossless lossy online_checked online_unchecked no_cover missing_tags`. Unidades: taxa de amostragem e corte em kHz, taxa de bits em kbps, tamanho em MB, duração em segundos ou `m:ss`.

**Filtros:** **+ Filtro** adiciona um filtro por qualquer campo — formato, taxa de amostragem, codec, profundidade de bits, gênero, artista, ano, tamanho, qualidade, corte, pasta… —, pela **situação** ou por **qualquer tag personalizada** (*Outra tag*: nome e valor da tag, ex.: `MOOD` = `calm`). Cada filtro tem um operador (*contém, é exatamente, não contém, está vazio, está preenchido* para texto; `= ≠ > ≥ < ≤` e *está vazio* para números) e um valor; a lista de valores oferece os que existem na sua biblioteca. Os filtros se somam (todos precisam valer); **×** remove um e **Limpar filtros** remove todos. O contador à direita mostra *exibidas de total*.

| Situação | Significado |
|---|---|
| Analisada | análise completa |
| Pendente (análise incompleta) | encontrada, mas ainda não totalmente analisada |
| Corrompida · Ilegível | erros de decodificação · não pôde ser lida |
| Suspeita de falso sem perdas (⚠) | veja a seção 7 |
| Sem perdas · Com perdas | formato sem perdas real · com perdas (ou falso sem perdas) |
| Conferida online · Não conferida online | tem (ou não) resultados da conferência online |
| Sem capa · Tags faltando | sem capa incorporada · algum de título, artista, álbum, artista do álbum, gênero, ano, faixa vazio |

**Ordenação:** escolha a coluna em **Ordenar:** e a ordem no botão ao lado (**▲ A→Z** crescente, **▼ Z→A** decrescente), ou clique no cabeçalho de uma coluna — os dois ficam sincronizados. Qualquer coluna serve: artista, título, álbum, artista do álbum, ano, faixa, gênero, duração, codec, taxa de bits, taxa de amostragem, profundidade, tamanho, qualidade, caminho. Texto é ordenado alfabeticamente sem diferenciar maiúsculas e acentos, números pelo valor, e **valores vazios ficam sempre no fim**. A escolha é lembrada.

## 5. Ouvir as faixas (player)

A barra do player no rodapé funciona em todas as abas, menos Configurações.

- **Espaço** reproduz/pausa a faixa selecionada na Biblioteca (exceto quando você está digitando num campo de texto).
- **Duplo clique** numa faixa toca — na Biblioteca, em Duplicados, Organizar, Conferência online (coluna do arquivo), Problemas e Histórico (o arquivo onde ele está agora). Botão direito › **Reproduzir** também funciona.
- **Com uma faixa tocando, clicar em outra faixa da lista passa a tocar a nova** na hora. Para continuar ouvindo a primeira enquanto navega, desmarque *Configurações › Geral › Durante a reprodução, clicar em outra faixa passa a tocá-la*.
- **Linha do tempo:** clique em qualquer ponto para pular para lá, ou arraste o marcador; a posição muda quando você solta o mouse. Uma faixa pausada continua pausada na nova posição.
- **Forma de onda** (Biblioteca): clique ou arraste para escolher o ponto; a reprodução começa ali quando você solta o mouse. A parte já tocada fica sombreada e uma linha laranja marca a posição.
- O volume fica ao lado da linha do tempo.

Formatos que o sistema não toca diretamente (APE, WavPack, Musepack, DSD, TTA…) são convertidos de forma temporária pelo FFmpeg incluído; o arquivo original nunca é alterado. Antes de uma operação alterar um arquivo que está tocando (tags, movimentação, exclusão), o player o solta automaticamente.

## 6. Detalhes, forma de onda e espectrograma

A forma de onda mostra **picos** (cor clara) e **média RMS** (cor escura) em alta resolução (1 500 pontos por padrão, configurável até 8 000 em *Configurações › Análise*). Marcas vermelhas no topo indicam *clipping* (saturação).

Abaixo, três abas:

- **Informações**: tags principais, dados técnicos, avisos de dano e a explicação da métrica de “sem perdas” (seção 7).
- **Espectrograma**: frequência no eixo vertical (kHz), tempo no horizontal (min:s), intensidade em cores (preto → roxo → vermelho → laranja → amarelo) com escala em dB à direita. Eixos e legenda ficam fora da imagem, sem cobrir nada. Passe o mouse para ler tempo e frequência; **clique duas vezes** para abrir ampliado. A linha tracejada azul marca o corte espectral medido.
- **Todos os metadados**: cada campo técnico, cada tag e os dados online, em tabela que pode ser copiada.

![Espectrograma de um arquivo WAV feito a partir de MP3](../images/pt-BR/library_spectrogram.png)

*Acima: um WAV cujo conteúdo termina abruptamente em 16 kHz — sinal típico de que veio de um MP3 de 128 kbps.*

### Como o espectrograma é calculado

Ele é calculado quando você abre a aba, em segundo plano, a partir do **arquivo inteiro**:

1. O áudio é decodificado em mono na taxa de amostragem do próprio arquivo (entre 8 e 96 kHz) e lido em blocos, então até mixagens de uma hora usam pouca memória.
2. A duração é dividida em **1 800 colunas**. Para cada coluna o Curator pega até **24 janelas de análise de 4 096 amostras** espalhadas pelo trecho de áudio dela, aplica uma janela de Hann e calcula a FFT (transformada rápida de Fourier) de cada uma.
3. A **potência** (magnitude ao quadrado) de cada frequência é **promediada** entre as janelas da coluna. Fazer a média, em vez de usar uma única janela por coluna, é o que mantém visíveis eventos curtos (um clique, uma batida de prato, um silêncio) mesmo em arquivos longos.
4. A potência é convertida em decibéis: `10·log10(potência)`. A resolução é de cerca de 10,8 Hz por linha em 44,1 kHz (taxa de amostragem ÷ 4 096).
5. Cores: o percentil 99,9 da imagem é o topo da escala (0 dB, amarelo-branco) e a escala cobre **120 dB** abaixo dele (preto). A legenda mostra essa faixa em passos de 20 dB.
6. A imagem é redimensionada para o tamanho do painel com suavização, para que linhas finas não sumam quando a janela é pequena.

O espectrograma é um apoio visual: a decisão do ⚠ (seção 7) usa uma medição própria, não a imagem.

## 7. Nota de qualidade e a métrica “realmente sem perdas”

### Nota de qualidade (0–100)

A nota resume o quanto uma cópia é boa. É o principal critério para escolher qual cópia de um duplicado manter e aparece na coluna *Qualidade*. Cálculo:

| Parte | Pontos |
|---|---|
| **Sem perdas** (FLAC, WAV, ALAC, APE, WavPack… e sem suspeita ⚠) | **60** |
| + profundidade de bits | 16 bits = 5 · 24 bits ou mais = 10 (fórmula: bits − 16 + 5, no máximo 10; desconhecida = 5) |
| + taxa de amostragem | taxa ÷ 44 100 × 2,5, no máximo 5 (44,1 kHz = 2,5 · 48 kHz ≈ 2,7 · 88,2 kHz ou mais = 5) |
| **Com perdas** (MP3, AAC, Ogg, Opus, WMA…, ou um sem perdas com ⚠) | taxa de bits (kbps) × eficiência do codec ÷ 320 × 55, no máximo **55** |
| eficiência do codec | Opus 1,6 · AAC e Vorbis 1,3 · MP3 e WMA 1,0 |
| + tags | 15 × fração preenchida de título, artista, álbum, artista do álbum, gênero, ano e faixa |
| + capa | 5 se houver imagem incorporada |
| − erros | −30 se o arquivo não pôde ser lido corretamente |

O resultado fica limitado a 0–100. Exemplos:

| Arquivo | Nota |
|---|---|
| FLAC 24 bits/96 kHz, todas as tags, capa | 60 + 10 + 5 + 15 + 5 = **95** |
| FLAC 16 bits/44,1 kHz, todas as tags, sem capa | 60 + 5 + 2,5 + 15 = **82,5** |
| MP3 320 kbps, todas as tags, capa | 55 + 15 + 5 = **75** |
| AAC 256 kbps, todas as tags | 55 (limite) + 15 = **70** |
| MP3 128 kbps, só título e artista | 22 + 4,29 = **26,29** |
| “FLAC” feito de um MP3 de 128 kbps (⚠) | pontuado pela taxa de bits real, como com perdas |

Um arquivo sem perdas sempre vence um com perdas com as mesmas tags; entre cópias sem perdas, decide a resolução; entre cópias com perdas, a taxa de bits e o codec. Quando você edita as tags, a nota é recalculada.

### Fonte realmente sem perdas?
Converter um MP3 em FLAC ou WAV não recupera o que o MP3 descartou. O Curator detecta isso assim:

1. Decodifica **30 s do meio** da faixa (a faixa inteira se ela tiver menos de 40 s), na taxa de amostragem do próprio arquivo (só para 32 kHz ou mais).
2. Divide o trecho em janelas de 4 096 amostras com 50 % de sobreposição, aplica uma janela de Hann e faz a média do espectro de potência de todas elas.
3. Toma como referência o nível mediano entre **1 e 4 kHz** e procura **a frequência mais alta que ainda tem conteúdo** (até **60 dB** abaixo da referência). Esse é o **corte espectral**.
4. Mede a **inclinação do corte**: o nível mediano de 1,5 a 0,5 kHz abaixo do corte menos o nível mediano de 0,2 a 1,2 kHz acima dele.
5. Um arquivo sem perdas é marcado com **⚠** quando o corte fica abaixo de ~20,5 kHz (ou 93 % da metade da taxa de amostragem) **e** a queda é de **25 dB ou mais** — o “corte de parede” que os codificadores com perdas aplicam.

Uma queda **gradual** (gravações antigas, masterizações suaves) **não** é marcada. Em arquivos que já são com perdas o corte é normal e só aparece como informação.

![Explicação da métrica](../images/pt-BR/lossy_check.png)

Cortes típicos (variam um pouco entre codificadores):

| Corte | Origem provável |
|---|---|
| abaixo de 11,5 kHz | MP3/AAC de 64 kbps ou menos |
| 11,5–15,5 kHz | MP3 de 96–112 kbps |
| 15,5–17,2 kHz | MP3 de 128 kbps |
| 17,2–18,2 kHz | MP3 de 160 kbps |
| 18,2–19,2 kHz | MP3 de 192 kbps / AAC de 128 kbps |
| 19,2–20,2 kHz | MP3 de 224–256 kbps / AAC de 192–256 kbps |
| 20,2–20,8 kHz | MP3 de 320 kbps (ou V0) |

Nenhuma medida é infalível: use o espectrograma para conferir visualmente e, na dúvida, a origem do arquivo.

## 8. Propriedades e edição de metadados

### Propriedades
Botão **Propriedades…** (ou botão direito › Propriedades). Abas: Arquivo, Áudio, Análise, Tags (todas, inclusive as personalizadas), Dados online e **Sem perdas?** (a explicação da seção 7). **Copiar tudo** copia o conteúdo como texto.

![Propriedades](../images/pt-BR/properties.png)

### Editar metadados
Selecione uma ou várias faixas e clique em **Editar metadados…**.

![Editor de metadados](../images/pt-BR/metadata.png)

- **Uma faixa**: todos os campos aparecem preenchidos; o que você mudar é gravado. Deixar um campo vazio remove aquela tag.
- **Várias faixas**: campos com o mesmo valor em todas aparecem preenchidos; campos com valores diferentes aparecem como *“valores diferentes — deixe em branco para manter”*. O que você digitar vale para todas; o que ficar em branco mantém o valor de cada faixa.
- **Campos adicionais**: *Adicionar campo* cria qualquer metadado (ex.: `MOOD`, `LYRICIST`, `CATALOGNUMBER`). Valor vazio remove o campo.
- **Escolher imagem de capa…** incorpora uma capa JPG/PNG.
- **Preencher pela internet** consulta as fontes ativadas (seção 12) e preenche os campos em amarelo, com a fonte de cada valor na dica. Com várias faixas, só os campos do álbum são preenchidos. Nada é gravado antes de **Salvar…**.

Ao salvar, a lista das alterações é mostrada para confirmação; tudo pode ser desfeito no Histórico. Formatos suportados para gravação: MP3, FLAC, Ogg Vorbis, Opus, M4A/AAC/ALAC, WMA, WAV, AIFF, APE, WavPack, Musepack, DSF.

## 9. Duplicados

![Duplicados](../images/pt-BR/duplicates.png)

- **Procurar na biblioteca inteira**: análise em lote.
- **Procurar para faixas selecionadas**: só grupos que incluem as faixas selecionadas na Biblioteca.

| Nível | Significado |
|---|---|
| Arquivo idêntico | Byte a byte iguais. |
| Áudio idêntico | O áudio decodificado é igual; mudam só tags ou contêiner. |
| Mesma gravação | Impressões digitais acústicas coincidem: outra codificação, outra taxa de bits, pequenos cortes. |
| Metadados semelhantes | Artista, título e duração parecidos, sem confirmação pelo áudio — revise com atenção. |

**Ouça antes de decidir:** clique duas vezes numa cópia (ou botão direito › **Reproduzir**) — o player funciona também nesta aba, para ouvir cada cópia em sequência.

### Qual cópia é mantida
A primeira de cada grupo (**Manter**) é a melhor segundo os critérios, em ordem (configurável em *Configurações › Duplicados*):
sem perdas real › **corte espectral mais alto** › taxa de bits › taxa de amostragem › tags mais completas › com capa › caminho mais curto.

O **corte espectral** entra na decisão: entre um FLAC verdadeiro e um FLAC feito de MP3, fica o verdadeiro; entre dois MP3 da mesma taxa, fica o que preserva mais banda.

### Discografia: manter lançamentos diferentes
Se a mesma gravação aparece em **outro álbum** da sua biblioteca (por exemplo, no álbum de estúdio e numa coletânea), apagar uma das cópias deixaria um álbum incompleto. Por isso essas cópias aparecem como **Manter (outro álbum)** e já vêm desmarcadas. Quando a Conferência online confirmou pelo MusicBrainz que a faixa foi lançada oficialmente nos dois álbuns, aparece **Manter (lançamento oficial)**. Opções em *Configurações › Duplicados*: *Manter cópias que completam outro álbum* e *Faixas mínimas para considerar um álbum* (padrão 3).

### Decidir: uma a uma ou em lote
A marca na primeira coluna significa **remover esta cópia**; a coluna **Decisão** mostra sempre o que vai acontecer (*Manter* em verde, *Remover* em vermelho; ✎ indica uma decisão que você mudou em relação à sugestão). Cada grupo começa com uma linha de título (número, nível, quantidade de cópias).

- **Uma a uma:** marque ou desmarque a cópia; botão direito › **Manter esta cópia** a torna a mantida e marca as outras.
- **Em lote:** selecione várias linhas com **Ctrl+clique** ou **Shift+clique**, ou pelos botões **Selecionar:** — *Todas*, *Só as mantidas*, *Só as a remover*, *Nenhuma*. Depois use **Com as selecionadas: Remover / Manter** (também no menu do botão direito). O contador à direita mostra quantas cópias estão marcadas e quantas linhas estão selecionadas.
- **Restaurar sugestões** volta todas as decisões para a sugestão automática.

O Curator nunca remove todas as cópias de um grupo: se todas acabarem marcadas, a sugerida é desmarcada de novo e uma mensagem avisa.

### Ações
**Mover marcados para a pasta de duplicados** (recomendado: reproduz a estrutura original dentro dela), **Enviar marcados para a Lixeira** ou **Excluir marcados** (permanente) — sempre depois da confirmação com a lista completa.

**Salvar plano para depois…** **não** altera nada: grava num arquivo JSON as cópias marcadas e o que fazer com elas (pasta de duplicados ou Lixeira, conforme *Configurações › Organização*). Serve para revisar a decisão com calma, guardar um registro ou executar em outro dia: abra em **Organizar › Abrir plano…** (ou rode `curator-cli apply plano.json`), e a confirmação continua sendo pedida antes de agir.

## 10. Organizar

A aba tem quatro modos. Todos geram um **plano** na tabela de baixo: cada linha mostra ação, origem, destino e **motivo**. Desmarque o que não quiser e clique em **Executar operações marcadas…**. Planos podem ser salvos e abertos depois. Clique duas vezes numa linha para ouvir o arquivo.

### 10.1 Automático
![Organização automática](../images/pt-BR/organize_auto.png)

1. **Escopo**: toda a biblioteca, uma pasta (com ou sem subpastas) ou as faixas selecionadas.
2. **Onde organizar**: *dentro da própria pasta da biblioteca* (cada faixa é reorganizada na pasta da biblioteca em que já está) ou *para outra pasta*.
3. **Mover** ou **Copiar**. Para testar um padrão, copie para uma pasta nova.
4. **Analisar antes** atualiza os dados do escopo e só então gera o plano.
5. **Padrão de catalogação**: escolha um modelo ou escreva o seu. O **Exemplo** mostra como a faixa selecionada ficaria.

| Modelo | Resultado |
|---|---|
| Artista › Álbum (Ano) | `Artista/Álbum (1999)/01 - Título` |
| Artista › Ano - Álbum | `Artista/1999 - Álbum/01 - Título` |
| Gênero › Artista › Álbum | `Rock/Artista/Álbum (1999)/01 - Título` |
| Gênero › Subgênero › Artista › Álbum | `Rock/Indie Rock/Artista/Álbum (1999)/01 - Título` |
| Inicial › Artista › Álbum | `A/Artista/Álbum (1999)/01 - Título` |
| Álbum | `Álbum (1999)/01 - Artista - Título` |
| Ano | `1999/Artista - Álbum/01 - Título` |

Campos do padrão personalizado: `{artist}` `{albumartist}` `{album}` `{title}` `{genre}` `{subgenre}` `{year}` `{track:02}` `{disc}` `{disc_prefix}` (ex.: `2-` em álbuns com vários discos) `{initial}` `{codec}` `{ext}`. Use `/` para subpastas. Campos vazios viram “Unknown” (configurável); caracteres proibidos no Windows são substituídos e nomes reservados são protegidos. Coletâneas usam o **padrão para coletâneas**. Capas, cue sheets e letras acompanham o álbum, e pastas que ficam vazias são removidas (configurável).

### 10.2 Fora do lugar
![Faixas fora do lugar](../images/pt-BR/organize_misplaced.png)

Encontra faixas que não combinam com a pasta onde estão. Para cada campo marcado (**Artista, Álbum, Ano, Gênero, Subgênero**), uma pasta “pertence” a um valor quando a maioria das faixas (padrão 60 %, ajustável em *Maioria mínima*) tem esse valor; as faixas diferentes são apontadas com o motivo — por exemplo, *Álbum: “Live Session” numa pasta de “Northern Lights”* — e vão para o lugar dado pelo padrão de catalogação. Pastas de coletâneas não são julgadas por artista.

### 10.3 Diagnóstico
![Diagnóstico](../images/pt-BR/organize_diagnosis.png)

Avalia se a biblioteca ou uma pasta segue o **padrão de catalogação** escolhido no modo Automático (um modelo pronto ou o seu) e dá uma **nota de 0 a 100** (percentual de faixas sem nenhum problema). Categorias:

| Achado | Correção automática |
|---|---|
| Caminho fora do padrão | move para o caminho do padrão |
| Álbum espalhado em várias pastas | junta na pasta que já tem a maioria |
| Pasta com vários álbuns / vários artistas | reorganiza essas faixas pelo padrão |
| Artista escrito de formas diferentes | usa a grafia mais frequente |
| Ano / gênero diferente dentro do álbum | usa o valor da maioria |
| Coletânea não marcada | marca como coletânea (Various Artists) |
| Arquivos soltos na raiz | move para o caminho do padrão |
| Tags essenciais faltando / número de faixa faltando | apenas indicado — use a Conferência online ou o editor |

Marque as categorias e clique em **Gerar plano de correção**: as correções de tags vêm primeiro e as movimentações depois, já com as tags corrigidas. Botão direito num achado toca o arquivo, abre a pasta ou mostra o arquivo.

### 10.4 Manual
![Movimentação manual](../images/pt-BR/organize_manual.png)

Move ou copia o conteúdo de **uma pasta para outra**: escolha origem e destino, se mantém as subpastas, se inclui subpastas e se leva só arquivos de áudio. O destino não pode ficar dentro da origem. O catálogo é atualizado com os novos caminhos.

## 11. Conferência online

![Conferência online](../images/pt-BR/online.png)

Se as consultas estiverem desligadas, o topo da aba avisa e oferece **Abrir configurações online** (seção 12). A aba funciona em dois passos.

**1. O que conferir**
- **Escopo**: *Toda a biblioteca*; *Pasta* (escolha na lista das pastas da biblioteca ou em **…**, com ou sem *Incluir subpastas*); ou *Faixas selecionadas* — as selecionadas na aba Biblioteca (atalho: botão direito numa faixa › **Conferir online**).
- **Campos**: marque os campos a comparar (título, artista, artista do álbum, álbum, ano, gênero, faixa). Desmarcar um campo depois da conferência apenas oculta as linhas dele.
- **Só faixas com tags incompletas**: confere só faixas em que algum dos campos marcados está vazio.
- Clique em **Conferir**. Os serviços limitam as consultas por segundo, então muitas faixas levam tempo; **Parar** interrompe e mostra o que já foi conferido.

**2. Revisar e aplicar**
A linha de resumo conta as faixas conferidas, os campos vazios (com e sem sugestão), as divergências e os que conferem. **Mostrar** escolhe o que aparece: *O que precisa de atenção* (padrão), *Só campos vazios*, *Só divergências* ou *Tudo*.

Cada linha é um campo de uma faixa: valor atual, valor **sugerido**, **concordância** (fração das fontes que responderam e concordam com a sugestão), qual fonte disse o quê e a situação:

| Situação | Significado |
|---|---|
| **ausente** | vazio no seu arquivo, e uma fonte sugere um valor |
| **não encontrado** | vazio no seu arquivo e **nenhuma fonte conhece** — digite o valor você mesmo |
| **diverge** | as fontes discordam da sua tag |
| confere | as fontes concordam com a sua tag |
| sem dados | o campo está preenchido no arquivo, mas nenhuma fonte respondeu sobre ele |
| **aplicado** | já gravado no arquivo |

- **O valor sugerido pode ser editado**: clique duas vezes na célula e digite (por exemplo, um gênero que nenhuma fonte encontrou). A linha em que você digita é marcada automaticamente.
- **Marcar recomendadas** marca os campos vazios em que a maioria das fontes concorda (eles já vêm marcados); divergências vêm sempre desmarcadas — você decide.
- **Gravar N valor(es) marcado(s)…** grava, após a confirmação de sempre. Depois a tabela mostra os valores que estão agora no arquivo e as linhas ficam **aplicado**; a lista da Biblioteca também é atualizada.
- Clique duas vezes no nome do arquivo para ouvir; o botão direito oferece Reproduzir, Mostrar no Explorador de Arquivos e Mostrar na Biblioteca.

**Gênero:** as buscas do MusicBrainz raramente trazem gênero. Quando nenhuma fonte traz, o Curator pede ao MusicBrainz os gêneros da **gravação** encontrada, depois do **grupo de lançamento** (o álbum) e depois do **artista**, e usa o mais votado. O Discogs (se ativado) também traz gênero e estilo. Quando nada é encontrado, o campo aparece como **não encontrado** — um gênero vazio nunca passa despercebido.

O resumo do artista da Wikipédia e eventuais erros das fontes aparecem abaixo da tabela.

## 12. Vincular os serviços online — passo a passo

Nada sai do seu computador até você ativar. Abra **Configurações › Online**:

![Configurações online](../images/pt-BR/settings_online.png)

1. Marque **Permitir consultas online**.
2. Marque as fontes desejadas, preencha as chaves das que pedem e clique em **Salvar**.

| Fonte | O que traz | Precisa de |
|---|---|---|
| MusicBrainz | título, artistas, álbum, ano, faixa, ISRC, gêneros, lançamentos | nada |
| Cover Art Archive | capas | nada |
| Wikipédia | resumo do artista | nada (escolha o idioma) |
| AcoustID | identifica a faixa **pelo som**, mesmo sem tags | chave de aplicativo gratuita |
| Discogs | ano, gênero, estilos (subgênero), gravadora, país, formato | token pessoal gratuito |

### MusicBrainz, Cover Art Archive e Wikipédia
Basta marcar. O Curator respeita o limite do MusicBrainz (1 consulta por segundo) e se identifica com nome e versão, como o serviço pede. Em **Idioma da Wikipédia**, “idioma do sistema” usa o idioma do Windows.

### AcoustID (chave de aplicativo)
1. Acesse **https://acoustid.org** e clique em **Sign in** (pode entrar com uma conta MusicBrainz ou Google).
2. Depois de entrar, abra **Applications** (Aplicativos) no menu da sua conta e clique em **Register a new application**.
3. Preencha: **Name** = `Curator`, **Version** = a versão do programa (ex.: `1.0.0`), **Website** = opcional (pode usar `https://github.com/giutr909/Curator`). Confirme.
4. Copie a **API key** do aplicativo criado (uma sequência de letras e números).
5. No Curator: **Configurações › Online**, marque **AcoustID**, cole a chave em **Chave de API do AcoustID** e clique em **Salvar**.

O `fpcalc`, que calcula a impressão digital enviada ao AcoustID, já vem com o Curator. Use a chave **do aplicativo**, não a “user API key” (essa serve para enviar dados ao AcoustID).

### Discogs (token pessoal)
1. Crie uma conta (ou entre) em **https://www.discogs.com**.
2. Clique no seu avatar › **Settings** (Configurações) › **Developers** (Desenvolvedores) — endereço direto: `https://www.discogs.com/settings/developers`.
3. Clique em **Generate new token** e copie o token.
4. No Curator: **Configurações › Online**, marque **Discogs**, cole em **Token do Discogs** e **Salvar**.

O token dá acesso só de leitura ao catálogo público. Se ele vazar, gere outro na mesma página (o anterior deixa de valer). **Exportar configurações** nunca inclui chaves nem tokens. No disco, chaves e tokens ficam criptografados com a sua conta do Windows (DPAPI): uma cópia do arquivo de configurações em outro computador ou conta não os revela, e eles nunca aparecem no registro de erros.

Todas as consultas usam **somente HTTPS**, com verificação de certificado, e só para os servidores dessas fontes (redirecionamentos incluídos); qualquer outro endereço é recusado.

### O que é enviado
Título, artista, álbum e duração das faixas consultadas e, no AcoustID, a impressão digital acústica. **Nunca** os arquivos, caminhos ou dados pessoais. As respostas ficam guardadas por 30 dias (configurável) para não repetir consultas.

## 13. Problemas: arquivos danificados

![Problemas](../images/pt-BR/issues.png)

A análise registra arquivos **danificados** (erros de decodificação, arquivos truncados por cópia ou download interrompido) e **ilegíveis**; na Biblioteca eles aparecem em vermelho. A aba Problemas guarda o histórico com primeira e última vez em que foram vistos. Quando uma nova análise não encontra mais o problema (o arquivo foi substituído ou consertado), ele fica **Resolvido**.

Botões: Mostrar no Explorador de Arquivos · Analisar novamente · Limpar resolvidos · Mover para a pasta de duplicados · Enviar para a Lixeira. Clique duas vezes numa linha para ouvir o arquivo.

## 14. Histórico e desfazer

Cada execução gera um **lote**. Selecione um lote para ver cada operação (origem, destino, situação, detalhes); clique duas vezes numa operação para ouvir o arquivo onde ele está agora. **Desfazer lote…** reverte movimentações, cópias e gravações de tags, com a mesma confirmação de sempre. Arquivos enviados à Lixeira são restaurados pela Lixeira do Windows; exclusões permanentes não têm volta.

## 15. Segurança: confirmações, PIN e proteção contra falhas

![Confirmação](../images/pt-BR/confirm.png)

Antes de qualquer alteração, o Curator mostra **todas** as operações e o espaço envolvido:

- Mover, copiar e gravar tags: confirmação simples.
- **Lixeira**: é preciso marcar *“Entendo que estes arquivos serão enviados para a Lixeira”*.
- **Exclusão permanente**: aviso em vermelho e o PIN abaixo (com o PIN desativado, é preciso digitar a palavra **excluir**).

### PIN de exclusão (4 dígitos)

Enviar para a Lixeira e excluir também pedem um **PIN de 4 dígitos**. Na primeira exclusão o Curator pede para criá-lo. Ele serve só para evitar exclusões por engano, por isso **pode ser redefinido a qualquer momento sem o atual**: clique em **Esqueceu? Redefinir** na confirmação, ou em *Configurações › Configurações principais › Segurança › Redefinir PIN*. No mesmo lugar escolha quando ele é pedido: *Lixeira e exclusão definitiva* (padrão), *Somente exclusão definitiva* ou *Desativado*. O PIN é guardado apenas como hash com sal e nunca é exportado com as configurações.

Não existe opção para pular essas confirmações, nem na linha de comando. A confirmação lista todas as operações sem truncar — inclusive arquivos acompanhantes (capas, `.lrc`, `.cue`, `.txt`) movidos junto e pastas vazias que serão removidas.

### Se o Curator fechar inesperadamente

- Os resultados da análise são gravados no catálogo continuamente (a cada meio segundo); arquivos concluídos nunca se perdem.
- Na próxima abertura o Curator oferece **continuar a análise interrompida**; os arquivos já analisados são pulados.
- Um arquivo que estava sendo lido em duas quedas seguidas é pulado e aparece em **Problemas** como *Derrubou o Curator*; *Analisar novamente* ali tenta de novo de propósito.
- O catálogo é verificado após um fechamento inesperado. Um **backup diário** (os 3 últimos são mantidos) pode ser restaurado se ele estiver danificado; seus arquivos de áudio nunca são alterados.
- Erros inesperados aparecem numa mensagem e são gravados na pasta de logs; o programa continua funcionando.
- Lista, detalhes, planos e buscas trabalham em segundo plano, então a janela não congela com bibliotecas grandes.

## 16. Configurações, importar e exportar

**Configurações principais** traz as opções mais usadas:

- **Geral**: idioma, **tema** (seguir o Windows / claro / escuro), arquivos analisados em paralelo (Automático = conforme os núcleos e o modo de desempenho), manter na área de notificação ao fechar, **durante a reprodução, clicar em outra faixa passa a tocá-la**, **detectar e analisar automaticamente arquivos adicionados às pastas da biblioteca** e **de quanto em quanto tempo** as pastas são verificadas.
- **Análise**: hash do áudio, impressão digital, forma de onda, detecção de “falso sem perdas”, **Desempenho da análise** (Equilibrado / Alto desempenho), resolução da forma de onda.
- **Duplicados**: níveis de comparação, limites de semelhança, **ordem dos critérios** para manter (`lossless, spectral, bitrate, sample_rate, bit_depth, tags, cover, path_length, quality, newest, oldest`), manter cópias que completam outro álbum.
- **Organização**: destino padrão, padrão, pasta de duplicados, o que fazer ao remover duplicados (pasta / Lixeira / exclusão), mover capas e cue sheets junto, remover pastas vazias.
- **Online**: seção 12.
- **Segurança**: quando o PIN é pedido, **Redefinir PIN** e botões para abrir as pastas de **backups** e **logs**.
- **Ferramentas externas**: caminhos alternativos para `ffmpeg`, `ffprobe` e `fpcalc` (normalmente desnecessário).

Todas as opções ficam no próprio formulário, incluindo extensões, exclusões, tamanho máximo de nomes e a tabela de substituição de caracteres. Botões: exportar/importar configurações (sem chaves, PIN/escopo do PIN nem caminhos locais de ferramentas), **Exportar biblioteca** (JSON completo ou CSV) e **Importar biblioteca** (somente caminhos locais válidos). O formato está descrito em [FORMATO_DE_DADOS.md](FORMATO_DE_DADOS.md).

A interface também lembra a ordenação da lista, as visualizações expandidas e o volume.

## 17. Linha de comando

`curator-cli.exe` fica na pasta do programa. No Linux, o pacote `.deb` instala o comando `curator-cli`; no `.tar.gz` portátil ele é `Curator/curator-cli`.

```
curator-cli scan [PASTAS/ARQUIVOS…] [--force]
curator-cli dupes [--of ARQUIVOS…] [--plan plano.json] [--action quarantine|trash|delete]
curator-cli organize --plan plano.json [--dest PASTA | --in-place] [--folder PASTA [--no-recursive]]
                     [--group-by artist|artist_year|genre|genre_subgenre|initial|albumartist|album|year|pattern]
                     [--pattern P] [--copy]
curator-cli misplaced [--fields artist,album,year,genre,subgenre] [--folder PASTA] [--dest PASTA] [--plan plano.json]
curator-cli diagnose [--folder PASTA] [--fix all|categorias] [--plan plano.json]
curator-cli move ORIGEM DESTINO --plan plano.json [--flat] [--no-recursive] [--only-audio] [--copy]
curator-cli apply plano.json
curator-cli history
curator-cli undo LOTE
curator-cli lookup ARQUIVOS…
curator-cli export saida.json [--csv] [--waveform]
curator-cli import biblioteca.json
curator-cli config [chave] [valor]
curator-cli pin [--clear]
```

Os comandos que alteram arquivos só **geram planos**; `apply` mostra as operações e pede que você digite `sim` (ou `excluir` para exclusão permanente) e, ao excluir, o PIN. `pin` define ou redefine o PIN (o antigo não é pedido); `pin --clear` o remove. Sem terminal interativo nada é executado.

## 18. Onde ficam os dados e privacidade

- Instalado (Windows): `%LOCALAPPDATA%\curator\` (catálogo SQLite, histórico, cache e configurações).
- Linux: `~/.local/share/curator/` (catálogo, histórico e configurações) e `~/.cache/curator/` (cache).
- Portátil: subpasta `data` ao lado do `Curator.exe` (ou do `Curator`, no Linux).
- Outra pasta: defina a variável de ambiente `CURATOR_HOME`.
- Na mesma pasta: `backups\` (cópias diárias do catálogo) e `logs\` (relatórios de erro, úteis ao relatar um problema).

O Curator não tem telemetria. A internet só é usada pela Conferência online, quando você a ativa. A observação das pastas da biblioteca acontece inteiramente no seu computador.

## 19. Perguntas frequentes e solução de problemas

**Cliquei em analisar e nada aconteceu.** Confira se há pastas em *Pastas da biblioteca*. O painel de progresso aparece logo abaixo; se a janela foi fechada, a análise continua na área de notificação.

**A análise está deixando o computador lento.** Desmarque **Alto desempenho** ou use **Pausar**.

**Copiei um álbum para a pasta da biblioteca e ele não apareceu.** Espere o intervalo de verificação (30 s por padrão) e mais alguns segundos para a cópia terminar; confira se *Configurações › Geral › Detectar e analisar automaticamente…* está ligado. **Analisar biblioteca** sempre funciona também.

**Uma faixa não toca.** Formatos raros são convertidos temporariamente — aguarde “Preparando…”. Se o arquivo estiver danificado, ele aparece em vermelho e na aba Problemas.

**Clicar em outra faixa interrompe a que eu estava ouvindo.** É a opção *Durante a reprodução, clicar em outra faixa passa a tocá-la* (Configurações › Geral); desmarque para continuar ouvindo enquanto navega.

**Uma faixa está sem gênero e a conferência online não corrigiu.** Em *Mostrar*, escolha *Só campos vazios*: o campo aparece como *ausente* (com sugestão) ou *não encontrado*. Em *não encontrado*, clique duas vezes na célula *Sugerido*, digite o gênero e grave.

**Gravei as tags e a lista ainda mostra o valor antigo.** A lista se atualiza logo após a operação; se o arquivo estava em uso por outro programa, a operação informa a falha na mensagem de resultado — feche o outro programa e tente de novo.

**Por que uma cópia duplicada não foi marcada para remoção?** Ela pertence a outro álbum (“Manter (outro álbum)”); desmarque *Manter cópias que completam outro álbum* se quiser removê-la.

**Um FLAC foi marcado com ⚠ mas sei que é original.** Veja o espectrograma: se a queda for gradual, ignore. Masterizações com filtro passa-baixa forte podem enganar a métrica.

**Organizei errado.** Abra o **Histórico**, selecione o lote e clique em **Desfazer lote…**.

**Dicas**
- Faça backup antes da primeira organização grande.
- Comece copiando para uma pasta nova para testar um padrão.
- Use o **Diagnóstico** para ver o estado da biblioteca antes de organizar.
- Versões ao vivo e remasterizações podem cair em “metadados semelhantes” — ouça as duas antes de remover.
