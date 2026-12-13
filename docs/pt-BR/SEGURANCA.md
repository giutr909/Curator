# Segurança do Curator

🇧🇷 Português · 🇺🇸 [English](../en/SECURITY.md) · 🇪🇸 [Español](../es/SEGURIDAD.md)

Este documento explica como o Curator protege seus arquivos, seus dados e suas chaves de acesso, e o que fica de fora por não se aplicar a um programa de desktop.

## Resumo

| Área | Como o Curator protege |
|---|---|
| Seus arquivos de música | Nada muda no disco sem um plano revisado e a sua confirmação; exclusões pedem PIN; quase tudo pode ser desfeito |
| Chaves de API (AcoustID, Discogs) | Criptografadas no disco com a proteção da sua conta do Windows; nunca aparecem em logs nem em mensagens de erro; nunca são exportadas sem você pedir |
| Internet | Desligada até você ativar; só HTTPS, com certificado verificado, e só para uma lista fixa de servidores |
| Arquivos importados | Biblioteca, plano e configurações são validados antes de qualquer uso |
| Travamentos | Análises salvas a cada meio segundo, sessão retomável, backup diário do catálogo |
| Componentes externos | FFmpeg e fpcalc baixados de endereço fixo e conferidos por SHA-256 antes do empacotamento |

## 1. O Curator é um programa local

O Curator roda inteiramente no seu computador. Ele **não tem servidor, contas de usuário, login nem banco de dados remoto**. Por isso, várias medidas comuns em aplicações web **não se aplicam**: autenticação no servidor, cookies de sessão, limite de tentativas de login, proteção contra bots, segurança em nível de linha (RLS), chave pública de banco de dados e cabeçalhos HTTP de segurança. Não existe um servidor do Curator para atacar.

Todos os dados ficam na sua pasta de usuário:

| O quê | Onde (Windows, instalado) | Onde (Linux) | Onde (portátil) |
|---|---|---|---|
| Configurações (`settings.json`) | `%LOCALAPPDATA%\curator\` | `~/.local/share/curator/` | `data\` ao lado do `Curator.exe` / `Curator` |
| Catálogo (`library.sqlite`), com o cache das consultas online | `%LOCALAPPDATA%\curator\` | `~/.local/share/curator/` | `data\` |
| Backups do catálogo | `%LOCALAPPDATA%\curator\backups\` | `~/.local/share/curator/backups/` | `data\backups\` |
| Registro de erros | `%LOCALAPPDATA%\curator\logs\` | `~/.local/share/curator/logs/` | `data\logs\` |

No Windows, essas pastas são protegidas pelas permissões normais do sistema: outros usuários do computador não as leem. No Linux, elas seguem as permissões da sua pasta pessoal (privada ao seu usuário nas instalações atuais do Ubuntu e do Debian; confira com `ls -ld ~` se outras pessoas usam o computador).

## 2. Proteção dos seus arquivos de música

- **Plano antes de agir.** Organizar, mover, copiar, colocar em quarentena, enviar para a Lixeira, excluir ou regravar tags: tudo vira primeiro um *plano*, uma lista de operações que você revisa e pode desmarcar.
- **Confirmação obrigatória e completa.** A janela de confirmação e a linha de comando (`curator-cli apply`) mostram todas as operações que vão rodar naquele momento — inclusive arquivos acompanhantes (capas, letras `.lrc`, `.cue`, `.txt`) que serão movidos e pastas vazias que serão removidas — sem truncar a lista. Não existe opção para pular essa etapa.
- **Exclusão definitiva exige digitar uma palavra.** Isso evita confirmar no impulso.
- **PIN de 4 dígitos para excluir.** Por padrão, é pedido para enviar à Lixeira e para excluir de vez; você pode limitar à exclusão definitiva ou desligar. O PIN serve contra exclusões por engano, não é uma senha: pode ser redefinido sem o antigo. Ele é guardado só como hash (PBKDF2-SHA256, 120.000 iterações, com sal aleatório), comparado em tempo constante, e nunca sai do computador: não entra na exportação de configurações, e uma importação nunca o define nem o apaga.
- **Desfazer.** Cada operação é registrada no diário; movimentos e edições de tags podem ser desfeitos pelo histórico.
- **Nunca fora da biblioteca.** Ao organizar, o caminho de destino é montado a partir das tags. Caracteres proibidos em nomes de arquivo (`< > : " / \ | ? *`) e nomes reservados do Windows (`CON`, `NUL`, `COM1`…) são sempre removidos, e um destino que caia fora da pasta da biblioteca é recusado. Isso vale mesmo com tags forjadas (`..\..\`, `C:\Windows`) ou com um arquivo de configurações importado que tente desligar essa limpeza.
- **Padrões de nome limitados.** Um padrão como `{albumartist}/{album}` só aceita nomes simples de campo; expressões como `{title.__class__}` são recusadas.

## 3. Chaves de API e dados sensíveis

As únicas informações sensíveis que o Curator guarda são as chaves opcionais do **AcoustID** e do **Discogs**.

- **Criptografia no disco.** No Windows, as chaves são gravadas no `settings.json` criptografadas com a DPAPI, ligada à sua conta do Windows. Copiado para outro usuário ou outro computador, o arquivo não revela as chaves: lá elas simplesmente aparecem vazias. Na memória, enquanto o programa roda, elas ficam em texto normal; por isso os campos das Configurações conseguem exibi-las.
- **Fora dos logs.** Antes de gravar qualquer erro no `curator.log`, o texto passa por uma limpeza que substitui as chaves conhecidas e parâmetros como `token=`, `client=`, `key=` e `Authorization:` por `***`. As mensagens de erro das consultas online passam pela mesma limpeza.
- **Fora da URL quando possível.** O token do Discogs vai no cabeçalho `Authorization`, não no endereço. A chave do AcoustID precisa ir na URL, como o serviço exige; ela não entra na chave do cache e é removida de qualquer erro.
- **Exportação.** Exportar configurações deixa as chaves em branco, a menos que você peça para incluí-las. Importar configurações nunca apaga as chaves que você já tem.

## 4. Consultas online

- **Desligadas por padrão.** Nada sai do computador até você ativar a conferência online nas Configurações.
- **Só HTTPS, com certificado verificado.** Endereços `http://` são recusados.
- **Só servidores confiáveis.** O Curator só se conecta a `musicbrainz.org`, `acoustid.org`, `discogs.com`, `coverartarchive.org`, `archive.org`, `wikipedia.org` e `wikimedia.org` (e seus subdomínios). Qualquer outro endereço é recusado antes da conexão. Redirecionamentos são conferidos um a um e recusados se levarem para fora dessa lista; no máximo 5 são seguidos.
- **Respostas limitadas.** No máximo 8 MB por resposta JSON e 20 MB por capa; capas só são aceitas com tipo de conteúdo de imagem.
- **Entradas validadas.** IDs do MusicBrainz lidos das tags dos arquivos só são usados se forem UUIDs válidos; o idioma da Wikipédia só aceita códigos de idioma; títulos são escapados antes de entrar na URL.
- **O que é enviado.** Título, artista e álbum para a busca; a impressão digital acústica (Chromaprint) e a duração para o AcoustID. Nenhum dado pessoal, nenhum caminho de arquivo. O programa se identifica como `Curator/<versão>`, nunca identifica você.
- **Limites de requisição** de cada serviço respeitados, com cache local para não repetir consultas.

## 5. Arquivos importados e entradas

- **SQL sempre parametrizado.** Valores nunca são colados no texto das consultas; nomes de coluna só vêm de uma lista fixa do próprio programa.
- **Biblioteca importada** (`curator-library`): formato e versão conferidos; só colunas conhecidas e caminhos locais válidos são aceitos (URLs e protocolos como `http://`, `concat:` ou `pipe:` são recusados).
- **Plano importado** (`curator-plan`): cada operação é conferida (tipo conhecido, caminhos de origem e destino válidos, tags em formato correto). Um plano inválido é recusado por inteiro, e um plano válido ainda passa pela revisão e pela confirmação normais.
- **Configurações importadas:** nunca alteram os caminhos de executáveis locais (`tools.ffmpeg`, `tools.ffprobe`, `tools.fpcalc`), nunca alteram nem desligam o PIN (`security.delete_pin`, `security.pin_scope`) e nunca apagam suas chaves. Essas seções também não entram nas configurações exportadas.
- **Exibição segura de tags.** Todas as tags, nomes de arquivo, mensagens de erro e trechos online são escapados antes de entrar em HTML; links aceitam apenas `http://` ou `https://`; o painel de detalhes bloqueia o carregamento de recursos externos ou de rede (como imagens apontando para compartilhamentos SMB/UNC).
- **Programas externos.** FFmpeg, ffprobe e fpcalc são chamados com lista de argumentos, sem passar pelo shell do sistema, apenas sobre arquivos locais reais e com tempo limite. FFmpeg e ffprobe rodam restritos a protocolos locais (`-protocol_whitelist file,pipe` / `file`), impedindo qualquer acesso à internet durante a decodificação. O nome de um arquivo, por mais estranho que seja, não vira comando.

## 6. Proteção contra travamentos

- Os resultados da análise são gravados no catálogo a cada meio segundo; um travamento perde no máximo os arquivos que estavam sendo analisados naquele instante.
- Uma análise interrompida pode ser retomada na próxima abertura, pulando o que já terminou.
- Um arquivo que estava em análise em dois travamentos seguidos é pulado e listado na aba Problemas, em vez de derrubar o programa de novo.
- O catálogo ganha um backup por dia (os 3 últimos são mantidos), feito sem parar o programa, e pode ser restaurado se o arquivo se danificar.
- Os arquivos de controle são gravados de forma atômica: um travamento nunca deixa meio arquivo.

## 7. Componentes externos e build

- **FFmpeg e fpcalc** são baixados de um endereço fixo, numa versão fixa, e só são usados se o SHA-256 conferir com o valor registrado no script de build.
- **Dependências Python** (mutagen, NumPy, requests, Send2Trash, platformdirs, PySide6) são conferidas com o `pip-audit` contra o banco público de vulnerabilidades do PyPI. Última verificação: 2026-12-09, nenhuma vulnerabilidade conhecida.
- **O repositório não publica** configurações, chaves, certificados, catálogos, logs, saídas de build, pastas de testes nem pastas ou arquivos de assistentes de IA; o `.gitignore` cobre todos eles.

## 8. Limites conhecidos

- A DPAPI protege as chaves contra quem copia o arquivo, não contra programas maliciosos rodando na sua própria conta do Windows. Nenhum programa de desktop consegue proteger contra isso.
- Fora do Windows, as chaves ficam em texto no `settings.json`, protegidas apenas pelas permissões da pasta do usuário.
- O PIN evita exclusões por engano; ele não impede alguém com acesso à sua conta de apagar arquivos pelo próprio Windows.

## 9. Como relatar uma vulnerabilidade

Não abra uma *issue* pública. Use **Security → Report a vulnerability** na página do projeto no GitHub, que cria um relato privado. Descreva o problema, a versão do Curator e os passos para reproduzir. Veja também o [SECURITY.md](../../SECURITY.md).
