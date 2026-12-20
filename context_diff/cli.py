"""CLI for context-diff."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import compare


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="context-diff",
        description="Compare two versions of an AI agent instruction file.",
    )
    p.add_argument("old", help="old version file")
    p.add_argument("new", help="new version file")
    p.add_argument("-f", "--format", choices=["table", "json"], default="table")
    p.add_argument("--similarity", type=float, default=0.72,
                   help="duplicate similarity threshold (default: 0.72)")
    p.add_argument("--strict", action="store_true",
                   help="exit 1 if new duplicates or over 20 percent token growth")
    p.add_argument("-v", "--version", action="version", version=f"context-diff {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    from pathlib import Path
    args = build_parser().parse_args(argv)
    rep = compare(Path(args.old), Path(args.new), similarity=args.similarity)

    if args.format == "json":
        sys.stdout.write(json.dumps(rep.as_dict(), ensure_ascii=False, indent=2))
    else:
        print("context-diff report")
        print("=" * 60)
        print(f"old: {rep.old_path}")
        print(f"new: {rep.new_path}")
        print(f"tokens: {rep.old_tokens} -> {rep.new_tokens} ({rep.token_delta:+d})")
        print(f"rules:  +{len(rep.added)} added / -{len(rep.removed)} removed / {rep.kept} kept")
        print("-" * 60)
        for f in rep.findings:
            print(f"  - {f}")
        if rep.added:
            print("\nADDED RULES:")
            for r in rep.added[:20]:
                print(f"  + {r[:100]}")
        if rep.removed:
            print("\nREMOVED RULES:")
            for r in rep.removed[:20]:
                print(f"  - {r[:100]}")
    sys.stdout.write("\n")

    if args.strict:
        grew = rep.old_tokens and rep.token_delta / rep.old_tokens > 0.2
        if rep.dup_introduced or grew:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
