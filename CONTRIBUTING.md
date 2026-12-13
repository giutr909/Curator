# Contribuindo · Contributing · Contribuir

🇧🇷 [Português](#português) · 🇺🇸 [English](#english) · 🇪🇸 [Español](#español)

## Português

1. Abra uma *issue* descrevendo o problema ou a proposta antes de mudanças grandes.
2. Crie um ambiente: `python -m venv .venv` e `.venv\Scripts\pip install -e .[dev]` (no Linux: `.venv/bin/pip install -e .[dev]`).
3. Confira que o programa abre e que o build funciona: `python scripts\build.py --no-installer` (Windows) ou `python3 scripts/build_deb.py` (Linux; do Windows, `scripts\build_linux.ps1` via Docker). Mudanças que mexem com sistema de arquivos, processos ou interface devem ser testadas no Windows e no Linux.
4. Regras do projeto:
   - Nenhuma alteração em arquivos fora de `core/actions.py`; toda operação passa por um `Plan` e pela confirmação do usuário. Não adicione opções que pulem a confirmação.
   - `core/` não importa Qt nem faz requisições de rede.
   - Todo texto visível vai para `src/curator/i18n/*.json`, nos três idiomas (pt-BR, en, es).
   - Novas fontes online: só serviços com API pública e termos que permitam o uso; respeite os limites de requisição e nunca envie dados pessoais.
5. Envie um *pull request* com descrição clara.

## English

1. Open an issue describing the problem or proposal before large changes.
2. Set up: `python -m venv .venv` and `.venv\Scripts\pip install -e .[dev]` (on Linux: `.venv/bin/pip install -e .[dev]`).
3. Check that the program starts and the build works: `python scripts\build.py --no-installer` (Windows) or `python3 scripts/build_deb.py` (Linux; from Windows, `scripts\build_linux.ps1` through Docker). Changes touching the file system, processes or the interface should be tested on both Windows and Linux.
4. Project rules:
   - No file changes outside `core/actions.py`; every operation goes through a `Plan` and the user's confirmation. Do not add options that skip confirmation.
   - `core/` does not import Qt or make network requests.
   - Every visible string goes to `src/curator/i18n/*.json`, in all three languages (pt-BR, en, es).
   - New online sources: only services with a public API whose terms allow this use; respect rate limits and never send personal data.
5. Send a pull request with a clear description.

## Español

1. Abra una *issue* describiendo el problema o la propuesta antes de cambios grandes.
2. Prepare el entorno: `python -m venv .venv` y `.venv\Scripts\pip install -e .[dev]` (en Linux: `.venv/bin/pip install -e .[dev]`).
3. Compruebe que el programa abre y que el build funciona: `python scripts\build.py --no-installer` (Windows) o `python3 scripts/build_deb.py` (Linux; desde Windows, `scripts\build_linux.ps1` mediante Docker). Los cambios que afecten al sistema de archivos, a procesos o a la interfaz deben probarse en Windows y en Linux.
4. Reglas del proyecto:
   - Ningún cambio en archivos fuera de `core/actions.py`; toda operación pasa por un `Plan` y por la confirmación del usuario. No añada opciones que omitan la confirmación.
   - `core/` no importa Qt ni hace peticiones de red.
   - Todo texto visible va a `src/curator/i18n/*.json`, en los tres idiomas (pt-BR, en, es).
   - Nuevas fuentes en línea: solo servicios con API pública cuyos términos permitan este uso; respete los límites de peticiones y nunca envíe datos personales.
5. Envíe un *pull request* con una descripción clara.
