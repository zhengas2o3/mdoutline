"""Command-line interface for mdoutline.

Subcommands:
    toc    print a Markdown table of contents
    tree   print the heading outline as an indented tree
    lint   check heading structure (exit code 1 when issues are found)
    stats  word counts per section
"""

from __future__ import annotations

import argparse
import json
import sys

from .core import (
    build_tree,
    generate_toc,
    lint_headings,
    parse_headings,
    section_word_counts,
)


def _read_input(path):
    if path in (None, "-"):
        return sys.stdin.read()
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _render_tree(nodes, depth=0):
    lines = []
    for node in nodes:
        heading = node.heading
        indent = "  " * depth
        lines.append(f"{indent}- {heading.text} (line {heading.line})")
        lines.extend(_render_tree(node.children, depth + 1))
    return lines


def _cmd_toc(args):
    text = _read_input(args.path)
    headings = parse_headings(text)
    toc = generate_toc(
        headings,
        max_depth=args.max_depth,
        min_level=args.min_level,
        numbered=args.numbered,
    )
    if toc:
        print(toc)
    return 0


def _cmd_tree(args):
    text = _read_input(args.path)
    headings = parse_headings(text)
    lines = _render_tree(build_tree(headings))
    if lines:
        print("\n".join(lines))
    return 0


def _cmd_lint(args):
    text = _read_input(args.path)
    issues = lint_headings(parse_headings(text))
    if args.json:
        print(
            json.dumps(
                [
                    {"code": i.code, "message": i.message, "line": i.line}
                    for i in issues
                ],
                indent=2,
            )
        )
    else:
        if not issues:
            print("No issues found.")
        for issue in issues:
            print(f"line {issue.line}: {issue.code}: {issue.message}")
    return 1 if issues else 0


def _cmd_stats(args):
    text = _read_input(args.path)
    sections = section_word_counts(text)
    if args.json:
        print(json.dumps(sections, indent=2))
        return 0
    total = sum(section["words"] for section in sections)
    print(f"{'section':<48} {'words':>6}")
    print(f"{'-' * 48} {'-' * 6:>6}")
    for section in sections:
        indent = "  " * max(section["level"] - 1, 0)
        label = (indent + section["heading"])[:48]
        print(f"{label:<48} {section['words']:>6}")
    print(f"{'TOTAL':<48} {total:>6}")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="mdoutline",
        description="Markdown outline, table of contents and heading linting.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    toc = sub.add_parser("toc", help="print a table of contents")
    toc.add_argument("path", nargs="?", help="Markdown file (default: stdin)")
    toc.add_argument("--max-depth", type=int, default=6)
    toc.add_argument("--min-level", type=int, default=1)
    toc.add_argument("--numbered", action="store_true",
                     help="prefix entries with section numbers")
    toc.set_defaults(func=_cmd_toc)

    tree = sub.add_parser("tree", help="print the heading outline as a tree")
    tree.add_argument("path", nargs="?", help="Markdown file (default: stdin)")
    tree.set_defaults(func=_cmd_tree)

    lint = sub.add_parser("lint", help="check heading structure")
    lint.add_argument("path", nargs="?", help="Markdown file (default: stdin)")
    lint.add_argument("--json", action="store_true")
    lint.set_defaults(func=_cmd_lint)

    stats = sub.add_parser("stats", help="word counts per section")
    stats.add_argument("path", nargs="?", help="Markdown file (default: stdin)")
    stats.add_argument("--json", action="store_true")
    stats.set_defaults(func=_cmd_stats)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except FileNotFoundError as exc:
        print(f"mdoutline: {exc.filename}: no such file", file=sys.stderr)
        return 2
    except UnicodeDecodeError:
        print("mdoutline: input is not valid UTF-8 text", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
