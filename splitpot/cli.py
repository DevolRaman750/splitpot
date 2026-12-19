"""Command-line interface: ``python -m splitpot <command>``."""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from typing import List, Optional, TextIO

from . import __version__
from .api import ApiApp
from .config import load_settings
from .errors import SplitpotError
from .money import format_amount
from .seed import seed
from .server import serve
from .services import Splitpot
from .timeutil import parse_month


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="splitpot",
        description="Track shared expenses and see who owes whom.",
    )
    parser.add_argument("--version", action="version", version=f"splitpot {__version__}")
    parser.add_argument("--db", help="path to the SQLite database (default: $SPLITPOT_DB "
                                     "or ./splitpot.db)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="create the database or upgrade its schema")

    p_seed = sub.add_parser("seed", help="load demo groups and expenses")
    p_seed.add_argument("--reset", action="store_true",
                        help="delete existing groups first")

    p_serve = sub.add_parser("serve", help="run the web app and JSON API")
    p_serve.add_argument("--host", help="interface to listen on (default 127.0.0.1)")
    p_serve.add_argument("--port", type=int, help="port to listen on (default 8000)")

    sub.add_parser("groups", help="list groups")

    p_bal = sub.add_parser("balances", help="show who owes whom in a group")
    p_bal.add_argument("group_id", type=int)

    p_rep = sub.add_parser("report", help="monthly spending summary for a group")
    p_rep.add_argument("group_id", type=int)
    p_rep.add_argument("--month", required=True, help="month in YYYY-MM form")
    return parser


def main(argv: Optional[List[str]] = None, out: TextIO = sys.stdout,
         err: TextIO = sys.stderr) -> int:
    args = build_parser().parse_args(argv)
    settings = load_settings()
    if args.db:
        settings = replace(settings, db_path=args.db)

    sp = Splitpot.open(settings)
    try:
        return _run(args, sp, out)
    except SplitpotError as error:
        print(f"error: {error.message}", file=err)
        return 1
    except RuntimeError as error:
        print(f"error: {error}", file=err)
        return 1
    finally:
        sp.close()


def _run(args: argparse.Namespace, sp: Splitpot, out: TextIO) -> int:
    if args.command == "init":
        print(f"Database ready at {sp.settings.db_path} "
              f"(schema version {sp.db.current_version()})", file=out)
        return 0

    if args.command == "seed":
        created = seed(sp, reset=args.reset)
        for name, group_id in created.items():
            print(f"  [{group_id}] {name}", file=out)
        print(f"Loaded {len(created)} demo groups.", file=out)
        return 0

    if args.command == "serve":
        host = args.host or sp.settings.host
        port = args.port or sp.settings.port
        serve(ApiApp(sp), host, port)
        return 0

    if args.command == "groups":
        groups = sp.group_repo.list()
        if not groups:
            print("No groups yet. Try: python -m splitpot seed", file=out)
        for group in groups:
            count = sp.expense_repo.count(group.id)
            print(f"[{group.id}] {group.name} ({group.currency}, {count} expenses)", file=out)
        return 0

    if args.command == "balances":
        group = sp.group_repo.require(args.group_id)
        rows = sp.groups.balances(group.id)
        width = max((len(r.name) for r in rows), default=4)
        for row in rows:
            if row.net > 0:
                status = f"gets back {format_amount(row.net, group.currency)}"
            elif row.net < 0:
                status = f"owes {format_amount(-row.net, group.currency)}"
            else:
                status = "settled up"
            print(f"{row.name:<{width}}  {status}", file=out)
        return 0

    if args.command == "report":
        year, month = parse_month(args.month, "--month")
        report = sp.reports.monthly(args.group_id, year, month)
        print(f"{report['month']}: {report['expense_count']} expenses, "
              f"total {report['total_display']}", file=out)
        for row in report["by_category"]:
            print(f"  {row['category']:<14} {row['total']:>12}", file=out)
        return 0

    raise AssertionError(f"unknown command {args.command}")  # pragma: no cover
