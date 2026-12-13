# Arquitetura — Curator

🇧🇷 Português · 🇺🇸 [English](../en/ARCHITECTURE.md) · 🇪🇸 [Español](../es/ARQUITECTURA.md)

```
src/curator/
  core/            sem Qt e sem rede — usado pela interface, CLI e testes
    settings.py    todas as opções, arquivo JSON, padrões mesclados com os do usuário
    db.py          catálogo SQLite (tracks, online, http_cache, journal), modo WAL,
                   uma conexão por thread (workers chamam release_thread())
    paths.py       pastas de dados, cache e registros (instalado, portátil, CURATOR_HOME)
    probe.py       tags + propriedades técnicas (mutagen; ffprobe como alternativa)
    audio.py       decodificação (WAV nativo, demais via processo ffmpeg), hash do áudio,
                   impressão digital chroma32, semelhança, forma de onda, corte espectral
    quality.py     nota de qualidade 0-100
    scanner.py     varredura de pastas, análise incremental, pool de threads
    duplicates.py  agrupamento de duplicados em quatro níveis, escolha da cópia a manter
    organizer.py   padrões de caminho, planos de organização / fora do lugar / duplicados
    actions.py     único módulo que altera arquivos; consentimento + histórico + desfazer
    tagger.py      gravação de tags e capas (chamado só por actions.py)
    exchange.py    exportação e importação JSON / CSV
    safety.py      sessões de análise retomáveis, lista de arquivos que derrubaram o
                   programa, verificação do catálogo, backups diários, registro de erros
    keystore.py    chaves de API criptografadas no disco (DPAPI do Windows); segredos removidos dos registros
    pin.py         PIN de exclusão de 4 dígitos (hash com sal; redefinível sem o antigo)
    watcher.py     verifica as pastas da biblioteca em busca de arquivos novos / removidos
  online/
    http.py        só HTTPS para servidores confiáveis (redirecionamentos verificados), limites de tamanho,
                   limite por servidor, cache SQLite, User-Agent só do aplicativo
    sources.py     MusicBrainz, AcoustID, Discogs, Wikipédia
    lookup.py      orquestração e confronto das respostas com as tags locais
  ui/              widgets PySide6 (Qt 6)
    main_window.py abas, menus (Exibir: lista expandida, tema), o player compartilhado
    pages.py       Biblioteca, Duplicados, Conferência online, Problemas, Histórico
    organize_page.py, settings_page.py, dialogs.py
    models.py      modelo da tabela de faixas, proxy de ordenação/filtro
    filters.py     filtros e a sintaxe de busca campo:valor
    player.py      barra do player (QtMultimedia; conversão via ffmpeg para outros formatos)
    spectrogram.py cálculo e exibição do espectrograma
    common.py      widgets comuns (forma de onda, tarefas em segundo plano), tema claro/escuro
  i18n/            en.json, pt-BR.json, es.json
  cli.py           linha de comando
  app.py           entrada da interface, aceite dos termos
```

## Princípios

1. **Proposta, depois consentimento, depois ação.** Toda alteração é primeiro uma `Operation` dentro de um `Plan`. `actions.apply_plan` exige um callback `confirm`, chama-o com a lista exata de operações imediatamente antes de executar e não faz nada se ele retornar falso. A interface mostra o `ConfirmDialog`; a CLI exige uma palavra digitada e recusa sem terminal interativo. Não existe opção para pular.
2. **Reversível por padrão.** Movimentações e edições de tags são registradas com dados suficientes para revertê-las. A remoção padrão vai para a Lixeira ou para a pasta de duplicados.
3. **Núcleo independente da interface.** `core/` não importa Qt, podendo ser reaproveitado por outro front-end (a mesma interface Qt já roda no Windows e no Linux).
4. **Binários externos como processos.** FFmpeg e fpcalc rodam como executáveis separados, nunca ligados ao programa.
5. **Offline primeiro.** Consultas online dependem de ativação; as requisições identificam apenas o aplicativo.

## Detecção de duplicados

- Grupos por `file_hash` e `audio_hash` dão coincidências exatas em O(n).
- Impressões digitais (`chroma32` ou Chromaprint): pares candidatos vêm de um índice invertido das primeiras 300 subimpressões de cada faixa (pares com ≥ 3 valores exatos em comum e dentro da tolerância de duração); depois uma comparação completa em deslocamentos de ±80 quadros calcula a taxa de erro de bits. Semelhança = 1 − 2·BER.
- Metadados: faixas agrupadas pelas primeiras letras do título normalizado, comparadas dentro da tolerância de duração pela semelhança de artista/título normalizados.
- Union-find junta os vínculos em grupos; o nível do grupo é o do vínculo mais fraco.

### Impressão digital chroma32
Mono 11 025 Hz, FFT de 4096 pontos, passo 1024 (~93 ms). Energia de 80–4000 Hz dobrada em 12 classes de altura, normalizada por quadro e suavizada em 8 quadros. 16 bits comparam pares fixos de classes; 16 bits comparam suas variações no tempo. Resiste a codec, taxa de bits, volume, equalização e ruído moderado.

### Detecção de falso sem perdas
30 s do meio de um arquivo sem perdas na taxa nativa; espectro de potência médio; a maior frequência até 60 dB abaixo da mediana de 1–4 kHz. Abaixo de ~20,5 kHz (ou 93 % de Nyquist) **e** com queda de 25 dB ou mais no corte (mediana de 1,5–0,5 kHz abaixo menos mediana de 0,2–1,2 kHz acima) o arquivo é sinalizado; quedas graduais não.

## Threads e responsividade

Análise, carregamento da lista, detalhes, espectrograma, planos e consultas online rodam em `Task`s em segundo plano; só as atualizações de widgets acontecem na thread da interface. O SQLite usa modo WAL com uma conexão por thread, então leituras nunca esperam as gravações do scanner. Os resultados da análise são gravados a cada meio segundo.

## Player compartilhado

Um único `PlayerBar` pertence à janela principal e aparece abaixo de todas as abas menos Configurações; as páginas o acessam por `Context.player`. Cada salto é aplicado uma vez (ao soltar) e fica guardado até a mídia informar a duração, evitando saltos empilhados enquanto o arquivo carrega. Antes de qualquer plano rodar, `Context.release` faz o player soltar os arquivos que serão alterados.

## Observador da biblioteca

O `LibraryWatcher` faz verificações periódicas em vez de usar notificações do sistema, então funciona igual em discos locais, externos e de rede. Cada rodada só faz `stat` nas pastas conhecidas; uma pasta cuja data de modificação mudou é listada de novo. Arquivos novos ou alterados só são informados quando tamanho e data ficam estáveis em duas verificações (cópias em andamento são ignoradas); arquivos que sumiram de pastas alteradas ou removidas são informados como removidos. A página da biblioteca enfileira os arquivos para uma análise incremental.

## Porte

Caminhos vêm do `platformdirs`; a Lixeira do `send2trash`; o Qt é multiplataforma. Abrir pastas passa por `ui.common.open_folder` (Explorer no Windows, `QDesktopServices` nos demais); a criptografia das chaves de API (DPAPI) só existe no Windows.

- **Windows:** `packaging/curator.spec` + `scripts/build.py` → ZIP portátil e instalador Inno Setup, com FFmpeg/fpcalc embutidos em `_internal/bin`.
- **Linux:** o mesmo spec, executado por `scripts/build_deb.py` dentro de um contêiner Ubuntu 22.04 (`packaging/linux/Dockerfile`, iniciado a partir do Windows por `scripts/build_linux.ps1`) → `curator_<ver>_amd64.deb` (instalado em `/opt/curator`, lançadores em `/usr/bin`, `packaging/linux/curator.desktop` e ícone) e um `.tar.gz` portátil. FFmpeg e fpcalc não são embutidos: o pacote depende de `ffmpeg` e `libchromaprint-tools` da distribuição, e `paths.find_tool` os encontra no `PATH`. Compilar sobre a glibc 2.35 mantém os binários compatíveis com Ubuntu 22.04+ / Debian 12+.
- **macOS:** ainda sem pacote (precisa de um bundle `.app` e de um `.dmg`).
