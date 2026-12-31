"""Dvir Token Manager - CLI entrypoint."""
from __future__ import annotations

import argparse
import os
import sys
import webbrowser
from datetime import datetime, timedelta, timezone
from pathlib import Path

from token_dashboard import i18n
from token_dashboard.db import init_db, default_db_path, overview_totals
from token_dashboard.scanner import scan_dir
from token_dashboard.tips import all_tips


# Ensure UTF-8 output on Windows consoles for Hebrew text
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def _db_path(args) -> str:
    return args.db or os.environ.get("TOKEN_DASHBOARD_DB") or str(default_db_path())


def _projects(args) -> str:
    return (
        args.projects_dir
        or os.environ.get("CLAUDE_PROJECTS_DIR")
        or str(Path.home() / ".claude" / "projects")
    )


def _today_range():
    now = datetime.now(timezone.utc)
    start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc).isoformat()
    end = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    return start, end


def _say(args, key, **values) -> str:
    return i18n.t(args.language, key, **values)


def _summary(args, t: dict) -> None:
    print(f"  {_say(args, 'term.sessions')}: {t['sessions']}    {_say(args, 'term.turns')}: {t['turns'] or 0}")
    print(f"  {_say(args, 'term.input')}: {t['input_tokens']:>12,}    {_say(args, 'term.output')}: {t['output_tokens']:>12,}")


def cmd_scan(args):
    db = _db_path(args)
    init_db(db)
    n = scan_dir(_projects(args), db)
    print(f"{_say(args, 'app.title')}: {_say(args, 'cli.scanned', **n)}")


def cmd_today(args):
    db = _db_path(args)
    init_db(db)
    s, e = _today_range()
    t = overview_totals(db, since=s, until=e)
    print(f"{_say(args, 'app.title')} - {_say(args, 'cli.today')}")
    _summary(args, t)
    writes = t["cache_create_5m_tokens"] + t["cache_create_1h_tokens"]
    print(f"  {_say(args, 'cli.cache_read')}: {t['cache_read_tokens']:>12,}    {_say(args, 'cli.cache_write')}: {writes:>12,}")


def cmd_stats(args):
    db = _db_path(args)
    init_db(db)
    print(f"{_say(args, 'app.title')} - {_say(args, 'cli.all_time')}")
    _summary(args, overview_totals(db))


def cmd_tips(args):
    db = _db_path(args)
    init_db(db)
    tips = all_tips(db, lang=args.language)
    if not tips:
        print(f"{_say(args, 'app.title')}: {_say(args, 'cli.no_tips')}")
        return
    for tip in tips:
        print(f"[{tip['category']}] {tip['title']}")
        print(f"  {tip['body']}\n")


def cmd_dashboard(args):
    db = _db_path(args)
    init_db(db)
    if not args.no_scan:
        print(f"{_say(args, 'app.title')}: {_say(args, 'cli.scanning')}", flush=True)
        scan_dir(_projects(args), db)
    from token_dashboard.server import run

    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8080"))
    url = f"http://{host}:{port}/"
    if not args.no_open:
        # The dashboard remembers its own language. Only an explicit --lang overrides it.
        webbrowser.open(f"{url}?lang={args.lang}" if args.lang else url)
    print(f"{_say(args, 'app.title')}: {_say(args, 'cli.listening', url=url)}", flush=True)
    run(host, port, db, _projects(args))


def _explicit_lang(argv):
    """Read --lang ahead of the real parser, whose help text already needs it."""
    pre = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    pre.add_argument("--lang", nargs="?")
    return i18n.pick(pre.parse_known_args(argv)[0].lang)


def main():
    explicit = _explicit_lang(sys.argv[1:])
    lang = i18n.resolve(explicit)

    def say(key):
        return i18n.t(lang, key)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--db", help=say("cli.help_db"))
    common.add_argument("--projects-dir", help=say("cli.help_projects"))
    common.add_argument("--lang", choices=i18n.LANGS, help=say("cli.help_lang"))

    p = argparse.ArgumentParser(
        prog="dvir-token-manager",
        description=f"{say('app.title')} - {say('cli.description')}",
        parents=[common],
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scan",  parents=[common], help=say("cli.help_scan")).set_defaults(func=cmd_scan)
    sub.add_parser("today", parents=[common], help=say("cli.help_today")).set_defaults(func=cmd_today)
    sub.add_parser("stats", parents=[common], help=say("cli.help_stats")).set_defaults(func=cmd_stats)
    sub.add_parser("tips",  parents=[common], help=say("cli.help_tips")).set_defaults(func=cmd_tips)
    d = sub.add_parser("dashboard", parents=[common], help=say("cli.help_dashboard"))
    d.add_argument("--no-scan", action="store_true", help=say("cli.help_no_scan"))
    d.add_argument("--no-open", action="store_true", help=say("cli.help_no_open"))
    d.set_defaults(func=cmd_dashboard)
    args = p.parse_args()
    # A subcommand resets options given before it, so carry both values over.
    args.lang, args.language = explicit, lang
    args.func(args)


if __name__ == "__main__":
    main()
