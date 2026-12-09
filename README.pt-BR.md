# Curator

🇧🇷 Português · 🇺🇸 [English](README.md) · 🇪🇸 [Español](README.es.md)

**Analisador, localizador de duplicados e organizador de bibliotecas de áudio.** Software livre (GPL-3.0-or-later), feito primeiro para Windows x64 e pensado para ser portado para Linux e macOS.

O Curator lê cada faixa da sua biblioteca — metadados, duração, qualidade técnica, forma de onda, tamanho, capa e uma impressão digital acústica — e com isso encontra cópias duplicadas, triplicadas etc., mesmo quando estão em formatos, taxas de bits ou tags diferentes. Ele também confere os dados com fontes públicas na internet e reorganiza as pastas do jeito que você definir. **Nada é movido, apagado ou regravado sem a sua autorização no momento.**

![Curator](docs/images/pt-BR/library.png)

## Recursos

**Análise**
- Todos os formatos comuns: MP3, FLAC, ALAC/AAC/M4A, Ogg Vorbis, Opus, WMA, WAV, AIFF, APE, WavPack, Musepack, DSF/DFF, TTA e outros (via FFmpeg quando necessário).
- Metadados (todas as tags, inclusive capa), codec, contêiner, taxa de bits, taxa de amostragem, profundidade de bits, canais, duração e tamanho.
- Forma de onda, hash do arquivo, hash do áudio decodificado (ignora tags) e impressão digital acústica.
- Detecção de arquivos "sem perdas" falsos (FLAC/WAV feitos a partir de MP3/AAC) por análise espectral, com explicação clara do resultado e **espectrograma**.
- Forma de onda detalhada (pico + RMS) e **player** integrado em todas as abas menos Configurações: Espaço para tocar/pausar, linha do tempo e onda para ir ao ponto, a reprodução acompanha a faixa selecionada, para comparar versões de ouvido a partir de qualquer lista.
- **Busca, filtros e ordenação**: sintaxe `campo:valor` (`genre:rock year:>=2000 format:flac`), filtros por qualquer campo (formato, taxa de amostragem, codec, profundidade de bits, gênero, artista, ano, situação, tags personalizadas…), ordem crescente/decrescente em qualquer coluna.
- **Lista expandida** (F11) mostrando só a lista e o player; **tema claro e escuro** (ou seguir o Windows).
- **Detecção automática** de arquivos adicionados ou removidos nas pastas da biblioteca.
- Histórico de **arquivos danificados** ou truncados (em **vermelho** na lista); **pausar** a análise; modo **alto desempenho**; a lista se atualiza durante a análise sem mexer na visualização; continua na área de notificação ao fechar.
- **Propriedades** completas e **editor de metadados** (uma ou várias faixas, campos personalizados, capa, preenchimento pela internet).
- Nota de qualidade de 0 a 100 para cada faixa — a fórmula está no manual.
- Análise incremental: só reprocessa o que mudou. Pastas inteiras, várias pastas ou arquivos avulsos.
- Proteção contra falhas: resultados salvos continuamente, análise retomável, backup diário do catálogo.

**Duplicados** — em lote (biblioteca inteira) ou individualmente (faixas selecionadas), em quatro níveis:
1. arquivo idêntico; 2. áudio idêntico com tags diferentes; 3. mesma gravação em outra codificação (impressão digital); 4. metadados semelhantes (sem confirmação acústica).

Ouça qualquer cópia direto da lista e decida uma a uma ou em lote (selecionar todas, só as mantidas, só as a remover). A melhor cópia de cada grupo é sugerida para manter (ordem de preferência configurável, incluindo o **corte espectral**). Cópias que completam **outro álbum** ou outro **lançamento oficial** do artista são mantidas. As demais podem ir para uma **pasta de duplicados**, para a **Lixeira** ou, se você quiser, ser excluídas permanentemente.

**Organização**
- **Automático**: escolha o escopo (biblioteca, pasta, faixas) e um padrão de catalogação — artista/álbum, artista/ano, gênero/subgênero, inicial, álbum, ano ou padrão próprio (`{albumartist}/{album} ({year})/{track:02} - {title}`).
- **Diagnóstico**: nota de 0 a 100 e lista do que está fora do padrão (caminhos, álbuns espalhados, grafias de artista, anos/gêneros inconsistentes, coletâneas não marcadas…), com plano de correção.
- **Manual**: mover ou copiar uma pasta para outra.
- Coletâneas com padrão separado.
- **Fora do lugar**: detecta faixas cujo artista, álbum, ano, gênero ou subgênero não combina com a pasta e propõe o lugar certo.
- Mover ou copiar; capas, cue sheets e letras acompanham o álbum.
- Prévia completa, seleção item a item, histórico e **desfazer**.

**Conferência online** (desligada até você ativar) — da biblioteca inteira, de uma pasta (com ou sem subpastas) ou das faixas selecionadas
- MusicBrainz, AcoustID (reconhecimento por impressão digital), Cover Art Archive, Discogs e Wikipédia.
- Dois passos simples: escolher o que conferir, depois revisar e gravar. Campos vazios sempre aparecem (como *ausente* ou *não encontrado*), as sugestões podem ser editadas antes de gravar e a tabela mostra os novos valores depois de gravar.
- Mostra lado a lado o valor local e o que cada fonte diz, com o grau de concordância; só grava o que você marcar. O gênero também é buscado nos gêneros da gravação, do álbum e do artista no MusicBrainz.
- Cache local e respeito aos limites de cada serviço.

> **Shazam:** não há API pública e aberta para reconhecimento de músicas desse tipo de serviço comercial, por isso o Curator usa o AcoustID (Chromaprint), que é aberto e cumpre a mesma função.

**Dados abertos e estruturados**
- Catálogo em SQLite; exportação/importação em **JSON documentado** (`curator-library`, com JSON Schema em [`schemas/`](schemas/)), CSV para planilhas, planos de operação em JSON e configurações em JSON.
- Tudo configurável na interface ou no editor JSON de configurações.

## Instalação

Baixe o instalador `Curator-<versão>-win64-setup.exe` em [Releases](https://github.com/giutr909/Curator/releases). Há também a versão portátil `Curator-<versão>-win64-portable.zip` (sem instalar; os dados ficam na pasta do programa). O instalador mostra a licença e os termos de uso e instala em português, inglês ou espanhol.

O instalador já traz o **FFmpeg 9.1** (todos os decodificadores de áudio: MP3, AAC, ALAC, FLAC, Vorbis, Opus, WMA/WMA Lossless, APE, WavPack, Musepack, DSD, TTA, TAK, AC-3/E-AC-3, DTS, TrueHD/MLP, Speex, AMR, PCM…) e o **fpcalc 1.6.2** (Chromaprint, usado pelo AcoustID). Nada mais precisa ser instalado.

## Uso rápido

1. **Biblioteca** › *Adicionar pasta…* › *Analisar biblioteca*.
2. **Duplicados** › *Procurar na biblioteca inteira* › revise › *Mover marcados para a pasta de duplicados…*.
3. **Organizar** › *Automático* (escopo e padrão de catalogação) ou *Diagnóstico* › *Gerar plano* › desmarque o que não quiser › *Executar operações marcadas…*.
4. **Histórico** › selecione um lote › *Desfazer lote…* se precisar.

Linha de comando: `curator-cli scan D:\Música`, `curator-cli dupes --plan plano.json`, `curator-cli apply plano.json` (sempre pede confirmação digitada).

**Manual do usuário (com capturas de tela): [docs/pt-BR/MANUAL.md](docs/pt-BR/MANUAL.md)** · Formato dos dados: [docs/pt-BR/FORMATO_DE_DADOS.md](docs/pt-BR/FORMATO_DE_DADOS.md) · Arquitetura: [docs/pt-BR/ARQUITETURA.md](docs/pt-BR/ARQUITETURA.md) · Segurança: [docs/pt-BR/SEGURANCA.md](docs/pt-BR/SEGURANCA.md)

## Compilar a partir do código

Requer Python 3.11+ (64 bits).

```powershell
python -m venv .venv
.venv\Scripts\pip install -e .[dev]
.venv\Scripts\python -m curator          # interface gráfica
python scripts\build.py                  # executável (PyInstaller) + instalador (Inno Setup 6)
```

## Por que Python

O trabalho do Curator é ler muitos formatos de tag, guardar e consultar dados estruturados e fazer análise de sinal. Python tem a biblioteca de tags mais completa (mutagen), NumPy para análise de áudio, SQLite embutido e Qt (PySide6) para uma interface nativa multiplataforma — o que facilita o porte para Linux e macOS.

## Licença

[GPL-3.0-or-later](LICENSE). Termos de uso e privacidade: [TERMS_OF_USE.md](TERMS_OF_USE.md). Componentes de terceiros: [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt). Contribuições: [CONTRIBUTING.md](CONTRIBUTING.md).
