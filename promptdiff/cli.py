"""Command line entry point for promptdiff."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .diff import load_and_compare, render_text

EXIT_CLEAN = 0
EXIT_REMOVED_CONSTRAINT = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser used by main()."""
    parser = argparse.ArgumentParser(
        prog='promptdiff',
        description='Diff two prompt revisions and flag removed constraints.',
    )
    parser.add_argument('old', type=Path, help='earlier prompt revision')
    parser.add_argument('new', type=Path, help='later prompt revision')
    parser.add_argument('--json', action='store_true', help='emit the report as JSON')
    parser.add_argument(
        '--show-kept',
        action='store_true',
        help='include unchanged lines in the text report',
    )
    parser.add_argument(
        '--fail-on-removed',
        action='store_true',
        help='exit 1 when a removed line looks like a constraint',
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the diff and return the process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    for path in (args.old, args.new):
        if not path.is_file():
            parser.error(f'no such file: {path}')
    report = load_and_compare(args.old, args.new)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(render_text(report, show_kept=args.show_kept))
    if args.fail_on_removed and report.removed_constraints():
        return EXIT_REMOVED_CONSTRAINT
    return EXIT_CLEAN


if __name__ == '__main__':
    sys.exit(main())
