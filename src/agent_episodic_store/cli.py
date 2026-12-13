"""CLI for agent-episodic-store."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import EpisodicStore


def build_parser():
    p = argparse.ArgumentParser(
        prog="agent-episodic-store", description="SQLite FTS5 episodic memory."
    )
    sub = p.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add", help="add an episode")
    add.add_argument("text")
    add.add_argument("--tag", action="append", default=[])
    add.add_argument("--importance", type=float, default=1.0)
    add.add_argument("--db", type=Path, default=Path("episodes.db"))
    search = sub.add_parser("search", help="search episodes")
    search.add_argument("query")
    search.add_argument("--db", type=Path, default=Path("episodes.db"))
    search.add_argument("--top-k", type=int, default=10)
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        store = EpisodicStore(args.db)
        if args.command == "add":
            print(store.add(args.text, args.tag, args.importance))
            return 0
        print(json.dumps(store.search(args.query, top_k=args.top_k), indent=2))
        return 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
