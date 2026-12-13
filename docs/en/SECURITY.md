# Curator security

🇧🇷 [Português](../pt-BR/SEGURANCA.md) · 🇺🇸 English · 🇪🇸 [Español](../es/SEGURIDAD.md)

This document explains how Curator protects your files, your data and your access keys, and what is left out because it does not apply to a desktop program.

## Summary

| Area | How Curator protects it |
|---|---|
| Your music files | Nothing changes on disk without a reviewed plan and your confirmation; deletions ask for a PIN; almost everything can be undone |
| API keys (AcoustID, Discogs) | Encrypted on disk with your Windows account's protection; never shown in logs or error messages; never exported unless you ask |
| Internet | Off until you turn it on; HTTPS only, certificates checked, and only to a fixed list of servers |
| Imported files | Library, plan and settings files are validated before any use |
| Crashes | Analysis saved every half second, resumable session, daily catalogue backup |
| External components | FFmpeg and fpcalc downloaded from a fixed address and checked by SHA-256 before packaging |

## 1. Curator is a local program

Curator runs entirely on your computer. It has **no server, no user accounts, no login and no remote database**. So several measures common in web applications **do not apply**: server-side authentication, session cookies, login attempt limits, bot protection, row-level security (RLS), database public keys and HTTP security headers. There is no Curator server to attack.

All data stays in your user folder:

| What | Where (Windows, installed) | Where (Linux) | Where (portable) |
|---|---|---|---|
| Settings (`settings.json`) | `%LOCALAPPDATA%\curator\` | `~/.local/share/curator/` | `data\` next to `Curator.exe` / `Curator` |
| Catalogue (`library.sqlite`), including the online lookup cache | `%LOCALAPPDATA%\curator\` | `~/.local/share/curator/` | `data\` |
| Catalogue backups | `%LOCALAPPDATA%\curator\backups\` | `~/.local/share/curator/backups/` | `data\backups\` |
| Error log | `%LOCALAPPDATA%\curator\logs\` | `~/.local/share/curator/logs/` | `data\logs\` |

On Windows these folders are protected by normal Windows permissions: other users of the computer cannot read them. On Linux they follow your home folder's permissions (private to your user on current Ubuntu and Debian installs; check with `ls -ld ~` if others share the computer).

## 2. Protecting your music files

- **A plan before any action.** Organising, moving, copying, quarantining, sending to the Recycle Bin, deleting or rewriting tags: everything first becomes a *plan*, a list of operations you review and can untick.
- **Confirmation is mandatory and complete.** Both the confirmation dialog and the command line (`curator-cli apply`) show every operation about to run at that moment — including companion files (covers, `.lrc`, `.cue`, `.txt`) to be moved and empty folders to be removed — without truncating the list. There is no option to skip it.
- **Permanent deletion requires typing a word,** so it cannot be confirmed on impulse.
- **4-digit PIN for deleting.** By default it is asked for the Recycle Bin and for permanent deletion; you can limit it to permanent deletion or turn it off. The PIN guards against deleting by mistake; it is not a password and can be reset without the old one. It is stored only as a hash (PBKDF2-SHA256, 120,000 iterations, random salt), compared in constant time, and never leaves the computer: it is not included in settings exports, and an import never sets or clears it.
- **Undo.** Every operation is written to the journal; moves and tag edits can be undone from the history.
- **Never outside the library.** When organising, the destination path is built from the tags. Characters forbidden in file names (`< > : " / \ | ? *`) and Windows reserved names (`CON`, `NUL`, `COM1`…) are always removed, and a destination that falls outside the library folder is refused. This holds even with forged tags (`..\..\`, `C:\Windows`) or an imported settings file that tries to turn this cleaning off.
- **Limited naming patterns.** A pattern such as `{albumartist}/{album}` accepts only plain field names; expressions such as `{title.__class__}` are refused.

## 3. API keys and sensitive data

The only sensitive information Curator keeps is the optional **AcoustID** and **Discogs** keys.

- **Encrypted on disk.** On Windows the keys are written to `settings.json` encrypted with DPAPI, tied to your Windows account. Copied to another user or computer, the file does not reveal them: there they simply read as empty. In memory, while the program runs, they are plain text; that is why the Settings fields can show them.
- **Kept out of logs.** Before any error is written to `curator.log`, the text is cleaned: known keys and parameters such as `token=`, `client=`, `key=` and `Authorization:` are replaced by `***`. Error messages from online lookups go through the same cleaning.
- **Kept out of URLs where possible.** The Discogs token goes in the `Authorization` header, not the address. The AcoustID key must go in the URL, as the service requires; it is left out of the cache key and removed from any error.
- **Export.** Exporting settings blanks the keys unless you ask to include them. Importing settings never erases the keys you already have.

## 4. Online lookups

- **Off by default.** Nothing leaves the computer until you turn on online checking in Settings.
- **HTTPS only, certificates checked.** `http://` addresses are refused.
- **Trusted servers only.** Curator connects only to `musicbrainz.org`, `acoustid.org`, `discogs.com`, `coverartarchive.org`, `archive.org`, `wikipedia.org` and `wikimedia.org` (and their subdomains). Any other address is refused before connecting. Redirects are checked one by one and refused if they lead outside this list; at most 5 are followed.
- **Limited answers.** At most 8 MB per JSON answer and 20 MB per cover; covers are accepted only with an image content type.
- **Validated inputs.** MusicBrainz ids read from file tags are used only if they are valid UUIDs; the Wikipedia language accepts only language codes; titles are escaped before going into a URL.
- **What is sent.** Title, artist and album for searches; the acoustic fingerprint (Chromaprint) and duration for AcoustID. No personal data, no file paths. The program identifies itself as `Curator/<version>`, never you.
- **Rate limits** of each service are respected, with a local cache so lookups are not repeated.

## 5. Imported files and inputs

- **SQL is always parameterised.** Values are never pasted into query text; column names come only from the program's own fixed list.
- **Imported library** (`curator-library`): format and version checked; only known columns and valid local filesystem paths are accepted (URLs and FFmpeg protocols such as `http://`, `concat:` or `pipe:` are rejected).
- **Imported plan** (`curator-plan`): every operation is checked (known kind, valid source and destination paths, well-formed tags). An invalid plan is refused as a whole, and a valid plan still goes through the normal review and confirmation.
- **Imported settings:** never change local executable paths (`tools.ffmpeg`, `tools.ffprobe`, `tools.fpcalc`), never change or disable the PIN (`security.delete_pin`, `security.pin_scope`) and never erase your keys. Those sections are also omitted from exported settings.
- **Safe tag rendering.** All tags, file names, error messages and online snippets are HTML-escaped; links accept only `http://` or `https://`; the detail browser blocks loading external or network resources (such as images pointing to SMB/UNC shares).
- **External programs.** FFmpeg, ffprobe and fpcalc are called with an argument list, without the system shell, on real local files only, and with a time limit. FFmpeg and ffprobe are locked to local protocols (`-protocol_whitelist file,pipe` / `file`), preventing any internet access during decoding. A file name, however odd, never becomes a command.

## 6. Crash protection

- Analysis results are saved to the catalogue every half second; a crash loses at most the files being analysed at that moment.
- An interrupted analysis can be resumed at the next start, skipping what already finished.
- A file that was being analysed during two crashes in a row is skipped and listed in the Issues tab instead of crashing the program again.
- The catalogue is backed up once a day (last 3 kept) without stopping the program, and can be restored if the file is damaged.
- Control files are written atomically: a crash never leaves half a file.

## 7. External components and build

- **FFmpeg and fpcalc** are downloaded from a fixed address, at a fixed version, and used only if their SHA-256 matches the value recorded in the build script.
- **Python dependencies** (mutagen, NumPy, requests, Send2Trash, platformdirs, PySide6) are checked with `pip-audit` against PyPI's public vulnerability database. Last check: 2026-12-09, no known vulnerabilities.
- **The repository does not publish** settings, keys, certificates, catalogues, logs, build output, test folders, or AI assistant folders and files; `.gitignore` covers them all.

## 8. Known limits

- DPAPI protects the keys from someone who copies the file, not from malicious programs running in your own Windows account. No desktop program can protect against that.
- Outside Windows the keys are plain text in `settings.json`, protected only by the user folder's permissions.
- The PIN prevents deleting by mistake; it does not stop someone with access to your account from deleting files through Windows itself.

## 9. Reporting a vulnerability

Do not open a public issue. Use **Security → Report a vulnerability** on the project's GitHub page, which creates a private report. Describe the problem, the Curator version and the steps to reproduce it. See also [SECURITY.md](../../SECURITY.md).
