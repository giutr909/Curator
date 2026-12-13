<p align="center">
  <img src="src/curator/assets/curator.png" width="88" alt="Curator">
</p>

<h1 align="center">Curator</h1>

<p align="center">
  <strong>Analisador de bibliotecas de áudio offline-first, localizador de duplicados em 4 níveis, detector de falso lossless e organizador de pastas.</strong><br>
  Software livre (GPL-3.0-or-later) para Windows x64 e Linux x64 (Ubuntu/Debian), projetado para macOS.
</p>

<p align="center">
  <strong>Português (Brasil)</strong> ·
  <a href="README.md">English</a> ·
  <a href="README.es.md">Español</a>
</p>

<p align="center">
  <strong>Documentação:</strong>
  <a href="docs/pt-BR/MANUAL.md">Manual do usuário</a> ·
  <a href="docs/pt-BR/SEGURANCA.md">Segurança</a> ·
  <a href="docs/pt-BR/FORMATO_DE_DADOS.md">Formato de dados</a> ·
  <a href="docs/pt-BR/ARQUITETURA.md">Arquitetura</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

![Curator — Biblioteca com forma de onda, painel de detalhes e player compartilhado](docs/images/pt-BR/library.png)

> **Nada muda no disco sem a sua autorização.** Toda ação — organizar, mover, copiar, colocar em quarentena, enviar à Lixeira, excluir ou regravar tags — gera primeiro um plano revisável e depois pede sua confirmação com a lista completa de arquivos afetados, inclusive arquivos acompanhantes (capas, `.lrc`, `.cue`, `.txt`) e pastas vazias que serão removidas. Não existe opção para pular essa etapa, nem na linha de comando.

> **Novidade: versão para Linux.** O Curator 1.0.1 agora está disponível para Linux como pacote `.deb` (Ubuntu 22.04+ / Debian 12+) e `.tar.gz` portátil — veja [Plataformas e instalação](#plataformas-e-instalação).
>
> **Versão 1.0.0 — primeira versão estável.** Endurecimento completo de segurança: configurações importadas nunca sobrescrevem caminhos de executáveis locais (`ffmpeg`, `ffprobe`, `fpcalc`) nem o PIN de exclusão; tags e trechos online são escapados em HTML e o carregamento de recursos externos/UNC é bloqueado; bibliotecas importadas recusam URLs/protocolos e FFmpeg/ffprobe rodam restritos a protocolos locais; confirmação completa na interface e na CLI. Veja o [CHANGELOG](CHANGELOG.md).

O Curator tem duas partes:

- um **aplicativo desktop** (`Curator.exe` no Windows, `curator` no Linux) com player compartilhado em todas as abas, forma de onda, espectrograma do arquivo inteiro, localizador de duplicados em 4 níveis, organizador de pastas, diagnóstico da biblioteca e conferência online opcional;
- uma **ferramenta de linha de comando** (`curator-cli.exe` / `curator-cli`) para análise em lote, relatórios de duplicados, diagnóstico, geração de planos, execução confirmada e desfazer.

## Visão geral

| | |
|---|---|
| **Análise** | Tags (todos os campos + capa embutida), codec, contêiner, taxa de bits, amostragem, profundidade de bits, canais, duração, tamanho, forma de onda pico+RMS, hash do arquivo, hash do áudio decodificado, impressão digital acústica (`chroma32` / Chromaprint), nota de qualidade 0–100 |
| **Formatos de áudio** | MP3, FLAC, ALAC/AAC/M4A, Ogg Vorbis, Opus, WMA/WMA Lossless, WAV, AIFF, APE, WavPack, Musepack, DSD (`DSF`/`DFF`), TTA, TAK, AC-3, DTS, PCM e outros (**FFmpeg 9.1** embutido) |
| **Falso sem perdas** | Análise de corte espectral e inclinação identifica FLAC/WAV vindos de MP3/AAC com explicação em linguagem clara e espectrograma do arquivo inteiro em memória constante |
| **Duplicados** | 4 níveis: 1. arquivo idêntico · 2. áudio decodificado idêntico · 3. impressão digital acústica · 4. metadados semelhantes. Ordem de preferência configurável, proteção de álbuns completos, decisões em lote, pasta de duplicados / Lixeira / exclusão definitiva |
| **Organização** | Automática (padrões prontos ou personalizado, padrão próprio para coletâneas), faixas fora do lugar, diagnóstico 0–100 com plano de correção, movimentação manual, arquivos acompanhantes, limpeza de pastas vazias, histórico completo e desfazer |
| **Conferência online** | Desligada por padrão. MusicBrainz, AcoustID (`fpcalc 1.6.2`), Cover Art Archive, Discogs e Wikipédia — revisão em dois passos, sugestões editáveis, cache local em SQLite, só HTTPS para servidores confiáveis |
| **Segurança** | Confirmação obrigatória (GUI e CLI), PIN de 4 dígitos para exclusões (PBKDF2-SHA256), chaves de API criptografadas com DPAPI, salvamento a cada 0,5 s, retomada de análise e backup diário do catálogo |
| **Dados abertos** | Catálogo local em SQLite (WAL), JSON documentado (`curator-library` com JSON Schema em [`schemas/`](schemas/)), planos (`curator-plan`), configurações em JSON e CSV para planilhas |
| **Plataformas** | **Windows 10/11 x64** (instalador e portátil com FFmpeg/fpcalc embutidos) · **Linux x64** (`.deb` para Ubuntu 22.04+ / Debian 12+ e `.tar.gz` portátil, com FFmpeg/fpcalc do sistema) · **macOS** roda a partir do código; `.dmg` planejado |
| **Idiomas da interface** | Português (Brasil) · English · Español |
| **Licença** | [GPL-3.0-or-later](LICENSE) · [Termos de uso](TERMS_OF_USE.md) |

## Capturas de tela

Versão 1.0.0, interface em português (inglês e espanhol também disponíveis em *Configurações → Idioma*).

| Tema claro | Tema escuro |
|---|---|
| ![Biblioteca, tema claro](docs/images/pt-BR/library.png) | ![Biblioteca, tema escuro](docs/images/pt-BR/library_dark.png) |

| Sintaxe de busca e filtros | Espectrograma do arquivo inteiro |
|---|---|
| ![Busca e filtros](docs/images/pt-BR/library_filters.png) | ![Espectrograma](docs/images/pt-BR/library_spectrogram.png) |

| Detecção de falso sem perdas | Localizador de duplicados (4 níveis) |
|---|---|
| ![Falso sem perdas](docs/images/pt-BR/lossy_check.png) | ![Duplicados](docs/images/pt-BR/duplicates.png) |

| Diagnóstico da biblioteca (nota 0–100) | Organização automática |
|---|---|
| ![Diagnóstico](docs/images/pt-BR/organize_diagnosis.png) | ![Organização automática](docs/images/pt-BR/organize_auto.png) |

| Confirmação obrigatória e PIN | Conferência online em dois passos (opcional) |
|---|---|
| ![Confirmação com PIN](docs/images/pt-BR/confirm.png) | ![Conferência online](docs/images/pt-BR/online.png) |

<details>
<summary>Mais capturas (editor de metadados, fora do lugar, movimentação manual, propriedades, problemas, configurações)</summary>

| Editor de metadados e capa | Propriedades completas da faixa |
|---|---|
| ![Editor de metadados](docs/images/pt-BR/metadata.png) | ![Propriedades](docs/images/pt-BR/properties.png) |

| Faixas fora do lugar | Movimentação manual de pastas |
|---|---|
| ![Fora do lugar](docs/images/pt-BR/organize_misplaced.png) | ![Movimentação manual](docs/images/pt-BR/organize_manual.png) |

| Arquivos danificados e ilegíveis | Configurações e privacidade |
|---|---|
| ![Aba Problemas](docs/images/pt-BR/issues.png) | ![Configurações](docs/images/pt-BR/settings.png) |

</details>

## Recursos em detalhe

**Análise e reprodução**
- **Player compartilhado** em todas as abas menos Configurações: Espaço para tocar/pausar, linha do tempo e clique na forma de onda, reprodução acompanha a faixa selecionada para comparar versões de ouvido em qualquer lista.
- **Busca, filtros e ordenação:** sintaxe `campo:valor` (`genre:rock year:>=2000 format:flac`), filtros por qualquer campo, situação ou tag personalizada, ordem crescente/decrescente em todas as colunas (vazios sempre no fim), lista expandida (`F11`).
- **Monitoramento automático:** detecta arquivos adicionados ou removidos nas pastas da biblioteca (discos locais, externos ou de rede) e analisa incrementalmente só o que mudou.
- **Rastreamento de arquivos danificados:** faixas truncadas ou corrompidas aparecem em vermelho e ficam registradas em **Problemas**; arquivos que derrubam o decodificador duas vezes são pulados automaticamente sem travar a análise.

**Duplicados e organização**
- **Critérios de manutenção:** ordem configurável (sem perdas, corte espectral, taxa de bits, amostragem, profundidade de bits, tags, capa, tamanho do caminho, qualidade, mais recente/antigo). Cópias que completam outro álbum ou lançamento oficial são preservadas automaticamente.
- **Modos de organização:** *Automático* (escopo + padrão pronto ou personalizado), *Fora do lugar* (artista, álbum, ano, gênero, subgênero), *Diagnóstico* (nota 0–100 com planos de correção prontos) e *Manual* (mover/copiar entre pastas).
- **Histórico reversível:** cada plano executado vira um lote em **Histórico**; movimentações, cópias e gravações de tags podem ser desfeitas com o mesmo fluxo de confirmação.

**Conferência online (opcional)**
- Desligada até ser ativada em *Configurações → Conferência online*. Consulta MusicBrainz, AcoustID, Cover Art Archive, Discogs e Wikipédia, exibindo os valores locais ao lado das sugestões e do grau de concordância.
- *Sobre o Shazam:* serviços comerciais desse tipo não têm API pública e aberta; o Curator usa o **AcoustID (Chromaprint)**, que é aberto e cumpre a mesma função.

## Privacidade e segurança

O Curator roda localmente no seu computador, **sem servidor, sem contas e sem telemetria**.

- **Offline por padrão:** nada sai do computador até você ativar a conferência online. Quando ativada, apenas conexões HTTPS para uma lista fixa de servidores confiáveis (`musicbrainz.org`, `acoustid.org`, `discogs.com`, `coverartarchive.org`, `archive.org`, `wikipedia.org`, `wikimedia.org`) são permitidas, com limite de tamanho de resposta e sem envio de dados pessoais.
- **Decodificação estritamente local:** FFmpeg e ffprobe aceitam apenas arquivos locais reais e rodam com `-protocol_whitelist file,pipe` / `file`, impedindo acesso à internet mesmo a partir de bibliotecas importadas ou arquivos forjados.
- **Segredos e PIN protegidos:** chaves opcionais (AcoustID/Discogs) ficam criptografadas no disco via DPAPI do Windows (no Linux, protegidas pelas permissões da sua pasta de usuário) e são removidas dos logs; o PIN de 4 dígitos fica guardado apenas como hash PBKDF2-SHA256 com sal; nem chaves, nem PIN/escopo, nem caminhos locais de ferramentas são exportados ou alterados por configurações importadas.
- **Exibição segura em HTML:** todas as tags, nomes de arquivo e trechos online são escapados, links aceitam apenas `http://`/`https://` e o painel de detalhes bloqueia o carregamento de recursos externos ou compartilhamentos SMB/UNC.

Modelo de segurança completo: [docs/pt-BR/SEGURANCA.md](docs/pt-BR/SEGURANCA.md) · Relatar vulnerabilidades: [SECURITY.md](SECURITY.md)

## Plataformas e instalação

### Windows 10 / 11 (x64)
Baixe em [Releases](https://github.com/giutr909/Curator/releases):

- **Instalador:** `Curator-1.0.1-win64-setup.exe` — instala o Curator em português, inglês ou espanhol.
- **Portátil:** `Curator-1.0.1-win64-portable.zip` — sem instalação; extraia e abra `Curator.exe` (configurações, catálogo e logs ficam em `./data` ao lado do executável).

Ambos os pacotes incluem **FFmpeg 9.1** e **fpcalc 1.6.2** (verificados por SHA-256 no build). Nada mais precisa ser instalado.

### Linux (x64)
Baixe em [Releases](https://github.com/giutr909/Curator/releases):

- **Pacote Debian:** `curator_1.0.1_amd64.deb` — para Ubuntu 22.04+, Debian 12+ e derivados (Linux Mint, Pop!_OS, elementary OS…). Instale com
  ```bash
  sudo apt install ./curator_1.0.1_amd64.deb
  ```
  O `apt` também instala as dependências, inclusive o **FFmpeg** e o **fpcalc** (`libchromaprint-tools`) da distribuição. O Curator aparece no menu de aplicativos; `curator` e `curator-cli` ficam disponíveis no terminal. Para remover: `sudo apt remove curator`.
- **Portátil:** `Curator-1.0.1-linux-amd64.tar.gz` — qualquer distribuição x64 com glibc 2.35+. Extraia e execute `Curator/Curator`. O FFmpeg e o fpcalc não vêm incluídos: instale-os pela sua distribuição (ex.: `sudo apt install ffmpeg libchromaprint-tools`). Para manter configurações, catálogo e logs junto do programa, crie um arquivo vazio `portable.txt` ao lado de `Curator`.

Configurações, catálogo e logs ficam em `~/.local/share/curator/` (cache em `~/.cache/curator/`).

### macOS
O núcleo (`src/curator/core/`) e a interface Qt 6 (`PySide6`) são multiplataforma e rodam a partir do código-fonte no macOS com Python 3.11+ e `ffmpeg` / `chromaprint` (`fpcalc`) do Homebrew. Um pacote `.dmg` está planejado.

## Uso rápido e linha de comando

1. **Biblioteca** › *Adicionar pasta…* › *Analisar biblioteca*.
2. **Duplicados** › *Procurar na biblioteca inteira* › revise › *Mover marcados para a pasta de duplicados…*.
3. **Organizar** › *Automático* ou *Diagnóstico* › *Gerar plano* › desmarque o que não quiser › *Executar operações marcadas…*.
4. **Histórico** › selecione um lote › *Desfazer lote…* se precisar.

```powershell
curator-cli scan "D:\Música"
curator-cli dupes --plan duplicados.json
curator-cli diagnose --fix all --plan correcao.json
curator-cli organize --in-place --group-by artist --plan organizar.json
curator-cli apply organizar.json  # lista todas as operações e exige confirmação digitada
curator-cli history
curator-cli undo <id-do-lote>
curator-cli pin
```

## Compilar a partir do código

Requisitos: Python 3.11+ (64 bits).

```powershell
python -m venv .venv
.venv\Scripts\pip install -e .[dev]
.venv\Scripts\python -m curator          # aplicativo desktop
.venv\Scripts\python -m pytest           # suíte de testes
.venv\Scripts\python scripts\build.py    # PyInstaller + ZIP portátil + instalador Inno Setup
```

Os pacotes Linux (`.deb` + `.tar.gz`) são gerados dentro de um contêiner Ubuntu 22.04, para rodar no Ubuntu 22.04+ / Debian 12+:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_linux.ps1   # a partir do Windows, via Docker
```
```bash
python3 scripts/build_deb.py                                       # direto no Ubuntu/Debian
```

## Documentação

- Manual do usuário (com capturas): [Português](docs/pt-BR/MANUAL.md) · [English](docs/en/MANUAL.md) · [Español](docs/es/MANUAL.md)
- Segurança: [Português](docs/pt-BR/SEGURANCA.md) · [English](docs/en/SECURITY.md) · [Español](docs/es/SEGURIDAD.md)
- Formato de dados e JSON Schema: [Português](docs/pt-BR/FORMATO_DE_DADOS.md) · [English](docs/en/DATA_FORMAT.md) · [Español](docs/es/FORMATO_DE_DATOS.md) · [`schemas/`](schemas/)
- Arquitetura: [Português](docs/pt-BR/ARQUITETURA.md) · [English](docs/en/ARCHITECTURE.md) · [Español](docs/es/ARQUITECTURA.md)
- [Changelog](CHANGELOG.md) · [Contribuindo](CONTRIBUTING.md) · [Termos de uso](TERMS_OF_USE.md) · [Avisos de terceiros](THIRD_PARTY_NOTICES.txt)

## Licença

Copyright © os contribuidores do Curator.

Este programa é software livre: você pode redistribuí-lo e/ou modificá-lo sob os termos da Licença Pública Geral GNU (GPL), conforme publicada pela Free Software Foundation, na versão 3 da Licença ou (a seu critério) qualquer versão posterior. Ele é distribuído SEM QUALQUER GARANTIA. Veja [LICENSE](LICENSE).
