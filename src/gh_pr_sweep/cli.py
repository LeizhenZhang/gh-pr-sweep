import argparse
import datetime
import json
import subprocess
import sys
from pathlib import Path

from . import __version__
from .classify import summarize
from .client import Client
from .report import markdown


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only GitHub pull request triage")
    parser.add_argument("--version", action="version", version=f"gh-pr-sweep {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("scan")
    scan.add_argument("--author", required=True)
    scan.add_argument("--state", choices=["open", "closed", "merged", "all"], default="open")
    scan.add_argument("--json", type=Path, help="Write one summary per JSON line")
    scan.add_argument("--markdown", type=Path)
    scan.add_argument("--lang", choices=["en", "zh"], default="en")
    args = parser.parse_args(argv)
    if args.json and args.markdown and args.json.resolve() == args.markdown.resolve():
        parser.error("JSON and Markdown must have different output paths")
    try:
        rows = [summarize(pr) for pr in Client().scan(args.author, args.state)]
        checked = datetime.datetime.now(datetime.timezone.utc).isoformat()
        output = "".join(json.dumps(dict(row, checked_at=checked), ensure_ascii=False) + "\n" for row in rows)
        if args.json:
            args.json.write_text(output, encoding="utf-8")
        else:
            sys.stdout.write(output)
        if args.markdown:
            args.markdown.write_text(markdown(rows, args.author, checked, args.lang), encoding="utf-8")
        message = f"已检查 {len(rows)} 个 PR" if args.lang == "zh" else f"Checked {len(rows)} pull requests"
        print(message, file=sys.stderr)
        return 0
    except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
