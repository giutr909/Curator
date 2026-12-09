"""Command-line interface. Every change to files is shown first and needs the
user to type the confirmation word at that moment; there is no flag to skip it."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from curator import __version__
from curator.core import actions, duplicates, exchange, organizer
from curator.core.db import Database
from curator.core.paths import default_db_file
from curator.core.scanner import scan
from curator.core.settings import Settings
from curator.i18n import set_language, tr


def _fmt_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.0f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def _ask_new_pin(settings) -> bool:
    import getpass
    from curator.core import pin
    for _ in range(3):
        a = getpass.getpass(tr("pin.new") + ": ")
        b = getpass.getpass(tr("pin.repeat") + ": ")
        if pin.valid(a) and a == b:
            pin.set_pin(settings, a)
            print(tr("pin.reset_done"))
            return True
        print(tr("pin.mismatch") if a != b else tr("pin.four_digits"))
    return False


def _ask_pin(settings, summary) -> bool:
    import getpass
    from curator.core import pin
    if not pin.required(settings, summary):
        return True
    if not pin.is_set(settings):
        print(tr("pin.create_note"))
        return _ask_new_pin(settings)
    for _ in range(3):
        if pin.check(settings, getpass.getpass(tr("pin.enter") + " ")):
            return True
        print(tr("pin.wrong") + "  " + tr("pin.cli_reset"))
    return False


def make_confirm(settings):
    return lambda summary: cli_confirm(summary, settings)


def cli_confirm(summary: actions.Summary, settings=None) -> bool:
    print()
    print(tr("confirm.title"))
    for op in summary.operations:
        dst = f"  ->  {op.dst}" if op.dst else ""
        if not op.dst and op.tags:
            dst = "  [" + "; ".join(f"{k}={v}" for k, v in op.tags.items()) + "]"
        print(f"  [{tr('op.' + op.kind)}] {op.src}{dst}")
    counts = ", ".join(f"{tr('op.' + k)}: {v}" for k, v in summary.counts.items())
    print(tr("confirm.totals", counts=counts, size=_fmt_size(summary.bytes_affected)))
    if summary.permanent:
        print(tr("confirm.permanent_warning"))
    word = tr("confirm.word_delete") if summary.permanent else tr("confirm.word_yes")
    if not sys.stdin.isatty():
        print(tr("confirm.need_terminal"))
        return False
    answer = input(tr("confirm.type_word", word=word) + " ").strip()
    if not actions.same_word(answer, word):
        return False
    return settings is None or _ask_pin(settings, summary)


def _progress(done: int, total: int, path: str) -> None:
    print(f"\r[{done}/{total}] {Path(path).name[:60]:<60}", end="", flush=True)


def _print_groups(groups: list[duplicates.Group]) -> None:
    for i, g in enumerate(groups, 1):
        print(f"\n#{i} {tr('level.' + g.level)} ({len(g.members)})")
        for j, t in enumerate(g.members):
            reason = g.keep.get(t.get("id"))
            mark = tr("dupes.keep") if j == 0 else (tr("dupes.keep_" + reason) if reason else tr("dupes.remove"))
            cut = t.get("spectral_cutoff_hz")
            print(f"  [{mark}] {t.get('quality_score') or 0:5.1f}  {t.get('codec') or '?':>6} "
                  f"{(t.get('bitrate') or 0) // 1000:>5}k {f'{cut / 1000:4.1f}kHz' if cut else '       '}  {t['path']}")


def _scope(a) -> organizer.Scope:
    folder = getattr(a, "folder", None)
    if folder:
        return organizer.Scope("folder", str(Path(folder).resolve()), not getattr(a, "no_recursive", False))
    return organizer.Scope()


def _add_scope(p) -> None:
    p.add_argument("--folder", help=tr("cli.scope_folder"))
    p.add_argument("--no-recursive", action="store_true", help=tr("cli.no_recursive"))


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and not stream.isatty() and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    settings = Settings.load()
    set_language(settings.get("language"))
    ap = argparse.ArgumentParser(prog="curator-cli", description=tr("cli.description"))
    ap.add_argument("--version", action="version", version=f"Curator {__version__}")
    ap.add_argument("--db", default=str(default_db_file()), help=tr("cli.db"))
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("scan", help=tr("cli.scan"))
    p.add_argument("paths", nargs="*")
    p.add_argument("--force", action="store_true")

    p = sub.add_parser("dupes", help=tr("cli.dupes"))
    p.add_argument("--of", nargs="*", help=tr("cli.dupes_of"))
    p.add_argument("--plan", help=tr("cli.plan_out"))
    p.add_argument("--action", choices=["quarantine", "trash", "delete"])

    p = sub.add_parser("organize", help=tr("cli.organize"))
    p.add_argument("--dest")
    p.add_argument("--in-place", action="store_true", help=tr("cli.in_place"))
    _add_scope(p)
    p.add_argument("--group-by", choices=[*organizer.PRESETS, "pattern"])
    p.add_argument("--pattern")
    p.add_argument("--copy", action="store_true")
    p.add_argument("--plan", required=True, help=tr("cli.plan_out"))

    p = sub.add_parser("misplaced", help=tr("cli.misplaced"))
    p.add_argument("--dest")
    p.add_argument("--fields", default="artist", help=tr("cli.fields", fields=",".join(organizer.MISPLACED_FIELDS)))
    _add_scope(p)
    p.add_argument("--plan", help=tr("cli.plan_out"))

    p = sub.add_parser("diagnose", help=tr("cli.diagnose"))
    _add_scope(p)
    p.add_argument("--fix", help=tr("cli.fix_kinds", kinds=",".join(sorted(organizer.FIXABLE))))
    p.add_argument("--plan", help=tr("cli.plan_out"))

    p = sub.add_parser("move", help=tr("cli.manual"))
    p.add_argument("src")
    p.add_argument("dst")
    p.add_argument("--flat", action="store_true", help=tr("cli.flat"))
    p.add_argument("--no-recursive", action="store_true", help=tr("cli.no_recursive"))
    p.add_argument("--only-audio", action="store_true")
    p.add_argument("--copy", action="store_true")
    p.add_argument("--plan", required=True, help=tr("cli.plan_out"))

    p = sub.add_parser("apply", help=tr("cli.apply"))
    p.add_argument("plan")

    sub.add_parser("history", help=tr("cli.history"))
    p = sub.add_parser("undo", help=tr("cli.undo"))
    p.add_argument("batch")

    p = sub.add_parser("lookup", help=tr("cli.lookup"))
    p.add_argument("paths", nargs="+")

    p = sub.add_parser("export", help=tr("cli.export"))
    p.add_argument("out")
    p.add_argument("--csv", action="store_true")
    p.add_argument("--waveform", action="store_true")

    p = sub.add_parser("import", help=tr("cli.import"))
    p.add_argument("src")

    p = sub.add_parser("pin", help=tr("cli.pin"))
    p.add_argument("--clear", action="store_true", help=tr("cli.pin_clear"))

    p = sub.add_parser("config", help=tr("cli.config"))
    p.add_argument("key", nargs="?")
    p.add_argument("value", nargs="?")

    a = ap.parse_args(argv)
    db = Database(a.db)

    if a.cmd == "scan":
        targets = a.paths or settings.get("library.folders", [])
        if not targets:
            print(tr("cli.no_targets"))
            return 2
        r = scan(db, settings, targets, force=a.force, progress=_progress, session=True)
        print()
        print(tr("scan.done", found=r.found, analysed=r.analysed, skipped=r.skipped, removed=r.removed,
                 errors=len(r.errors)))
        for path, err in r.errors[:50]:
            print(f"  ! {path}: {err}")
        return 0

    if a.cmd == "dupes":
        ids = None
        if a.of:
            scan(db, settings, a.of, prune_missing=False)
            ids = [t["id"] for p in a.of for t in [db.track_by_path(str(Path(p).resolve()))] if t]
        groups = duplicates.find_duplicates(db, settings, only_ids=ids)
        _print_groups(groups)
        print("\n" + tr("dupes.summary", groups=len(groups), extras=sum(len(g.extras) for g in groups)))
        if a.plan:
            plan = organizer.duplicates_plan(groups, settings, a.action)
            exchange.export_plan(plan, Path(a.plan))
            print(tr("plan.saved", path=a.plan, n=len(plan.operations)))
        return 0

    if a.cmd == "organize":
        if a.group_by:
            settings.set("organize.group_by", a.group_by)
        if a.pattern:
            settings.set("organize.pattern", a.pattern)
            settings.set("organize.group_by", "pattern")
        if a.copy:
            settings.set("organize.mode", "copy")
        plan = organizer.organize_plan(db, settings, destination=a.dest, scope=_scope(a), in_place=a.in_place)
        exchange.export_plan(plan, Path(a.plan))
        print(tr("plan.saved", path=a.plan, n=len(plan.operations)))
        return 0

    if a.cmd == "misplaced":
        fields = [f.strip() for f in a.fields.split(",") if f.strip()]
        found = organizer.misplaced(db, settings, fields=fields, scope=_scope(a))
        for t in found:
            print(f"  {t['path']}")
            for r in t["reasons"]:
                print("    " + tr("organize.reason_line", field=tr("field." + r["field"]), track=r["track_value"],
                                  folder=r["folder_value"]))
        print(tr("misplaced.summary", n=len(found)))
        if a.plan:
            plan = organizer.misplaced_plan(db, settings, a.dest, fields=fields, scope=_scope(a))
            exchange.export_plan(plan, Path(a.plan))
            print(tr("plan.saved", path=a.plan, n=len(plan.operations)))
        return 0

    if a.cmd == "diagnose":
        d = organizer.diagnose(db, settings, _scope(a))
        print(tr("cli.diag_score", score=f"{d.score:.0f}", clean=d.clean, total=d.total))
        for kind in organizer.DIAGNOSIS_KINDS:
            items = d.issues.get(kind) or []
            if items:
                fix = " *" if kind in organizer.FIXABLE else ""
                print(f"  {len(items):>5}  {tr('diag.' + kind)}{fix}")
        if a.fix and a.plan:
            kinds = list(organizer.FIXABLE) if a.fix == "all" else [k.strip() for k in a.fix.split(",")]
            plan = organizer.fix_plan(db, settings, d, kinds)
            exchange.export_plan(plan, Path(a.plan))
            print(tr("plan.saved", path=a.plan, n=len(plan.operations)))
        return 0

    if a.cmd == "move":
        plan = organizer.manual_plan(a.src, a.dst, settings, keep_structure=not a.flat, recursive=not a.no_recursive,
                                     only_audio=a.only_audio, mode="copy" if a.copy else "move", db=db)
        exchange.export_plan(plan, Path(a.plan))
        print(tr("plan.saved", path=a.plan, n=len(plan.operations)))
        return 0

    if a.cmd == "pin":
        from curator.core import pin
        if a.clear:
            pin.clear(settings)
            print(tr("pin.cleared"))
            return 0
        if not sys.stdin.isatty():
            print(tr("confirm.need_terminal"))
            return 1
        print(tr("pin.reset_note"))
        return 0 if _ask_new_pin(settings) else 1

    if a.cmd == "apply":
        plan = exchange.import_plan(Path(a.plan))
        r = actions.apply_plan(db, settings, plan, make_confirm(settings), progress=_progress)
        print()
        if not r.confirmed:
            print(tr("apply.cancelled"))
            return 1
        print(tr("apply.done", done=r.done, failed=len(r.failed), batch=r.batch))
        for op, err in r.failed:
            print(f"  ! {op.src}: {err}")
        return 0 if not r.failed else 1

    if a.cmd == "history":
        for b in db.batches():
            import time as _t
            print(f"{b['batch']}  {_t.strftime('%Y-%m-%d %H:%M', _t.localtime(b['at']))}  "
                  f"{b['n']:>5}  {b['actions']}")
        return 0

    if a.cmd == "undo":
        r = actions.undo_batch(db, settings, a.batch, make_confirm(settings))
        print(tr("apply.done", done=r.done, failed=len(r.failed), batch=r.batch) if r.confirmed
              else tr("apply.cancelled"))
        return 0

    if a.cmd == "lookup":
        from curator.online.lookup import Lookup
        lk = Lookup(db, settings)
        scan(db, settings, a.paths, prune_missing=False)
        for p in a.paths:
            t = db.track_by_path(str(Path(p).resolve()))
            if not t:
                continue
            rep = lk.track(t)
            print(f"\n{t['path']}")
            for f in rep.fields:
                cands = "; ".join(f"{v} [{', '.join(s)}]" for v, s in f.candidates.items())
                print(f"  {tr('field.' + f.field):<14} {tr('status.' + f.status):<12} "
                      f"{f.local if f.local not in (None, '') else '—'}  |  {cands}")
            if rep.artist_info:
                print(f"  {rep.artist_info.get('title')}: {rep.artist_info.get('description') or ''}")
                print(f"  {rep.artist_info.get('url')}")
            for e in rep.errors:
                print(f"  ! {e}")
        return 0

    if a.cmd == "export":
        out = Path(a.out)
        n = exchange.export_csv(db, out) if a.csv else exchange.export_library(db, out, a.waveform)
        print(tr("export.done", n=n, path=out))
        return 0

    if a.cmd == "import":
        n = exchange.import_library(db, Path(a.src))
        print(tr("import.done", n=n))
        return 0

    if a.cmd == "config":
        import json
        if not a.key:
            print(json.dumps(settings.data, indent=2, ensure_ascii=False))
        elif a.value is None:
            print(json.dumps(settings.get(a.key), indent=2, ensure_ascii=False))
        else:
            try:
                val = json.loads(a.value)
            except ValueError:
                val = a.value
            settings.set(a.key, val)
            settings.save()
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
