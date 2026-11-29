# mdoutline

[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-33%20passing-brightgreen.svg)](#testing)

Markdown outline, table of contents and heading linting from the terminal — zero dependencies.

`mdoutline` reads a Markdown file (or stdin) and turns its heading
structure into something you can use: a GitHub-style table of contents, an
indented outline tree, a linter that catches skipped levels, duplicate
headings and multiple H1s, and per-section word counts for keeping long
documents — papers, theses, reports — under control.

## Features

- **Table of contents** — GitHub-compatible anchor slugs, with
  `--max-depth`, `--min-level` and `--numbered` (dotted section numbers).
- **Outline tree** — indented heading tree with line numbers.
- **Heading lint** — flags empty headings, multiple H1s, skipped levels
  (H2 straight to H4) and duplicate headings, case-insensitively.
  Exit code 1 when issues are found, so it fits in CI or a pre-commit hook.
- **Section word counts** — words per section (code blocks excluded),
  plus a preamble section for text before the first heading.
- **Machine-readable output** — `lint` and `stats` accept `--json`.
- **Code fences respected** — headings inside `` ``` `` or `~~~` blocks
  are ignored everywhere.
- **Zero dependencies** — pure Python standard library, Python 3.9+.

## Installation

Requires Python 3.9 or later. No third-party packages are needed.

```bash
git clone https://github.com/zhengas2o3/mdoutline.git
cd mdoutline
pip install -e .
```

Or run it without installing, from the project root:

```bash
python3 -m mdoutline --help
```

## Quickstart

Generate a table of contents for a document:

```bash
$ mdoutline toc examples/sample.md
- [A Short Guide to Outlining](#a-short-guide-to-outlining)
  - [Why Outline](#why-outline)
  - [Structure](#structure)
    - [Headings](#headings)
    - [Tables of Contents](#tables-of-contents)
  - [Linting](#linting)
    - [Skipped Levels](#skipped-levels)
  - [Conclusion](#conclusion)
```

See the outline as a tree, and check the structure:

```bash
$ mdoutline tree examples/sample.md
- A Short Guide to Outlining (line 1)
  - Why Outline (line 5)
  - Structure (line 9)
    - Headings (line 11)
    - Tables of Contents (line 15)
  - Linting (line 19)
    - Skipped Levels (line 21)
  - Conclusion (line 25)

$ mdoutline lint examples/broken.md
line 3: multiple-h1: Multiple H1 headings: 'First Title' at line 3
line 7: skipped-level: Heading level jumps from H2 to H4: 'Skipped Level' at line 7
line 9: multiple-h1: Multiple H1 headings: 'Second Title' at line 9
line 11: duplicate-heading: Duplicate heading 'Same Section' (first at line 5)
```

Word counts per section:

```bash
$ mdoutline stats examples/sample.md
section                                           words
------------------------------------------------ ------
A Short Guide to Outlining                            7
  Why Outline                                        11
  Structure                                           0
    Headings                                          5
    Tables of Contents                                9
  Linting                                             0
    Skipped Levels                                    9
  Conclusion                                          3
TOTAL                                                44
```

More examples:

```bash
# Numbered TOC (1., 1.1., ...)
mdoutline toc --numbered examples/sample.md

# Only top two levels
mdoutline toc --max-depth 2 examples/sample.md

# Lint from stdin, machine-readable
cat README.md | mdoutline lint --json

# Per-section word counts as JSON
mdoutline stats --json examples/sample.md
```

## Project Structure

```
mdoutline/
├── mdoutline/
│   ├── __init__.py      # package version
│   ├── __main__.py      # `python -m mdoutline` entry point
│   ├── core.py          # heading parsing, TOC, lint, word counts
│   └── cli.py           # argparse CLI (toc / tree / lint / stats)
├── tests/
│   └── test_mdoutline.py
├── examples/
│   ├── sample.md        # example document
│   ├── broken.md        # document with lint issues, on purpose
│   └── commands.txt     # example commands
├── pyproject.toml
├── README.md
└── LICENSE
```

## Testing

```bash
python3 -m unittest discover -s tests
```

33 tests cover ATX parsing (including code fences, closing hashes and
`#` inside heading text), GitHub-style slugs and duplicate anchors,
numbered TOCs, tree nesting, every lint rule, section word counts, and
CLI end-to-end behaviour including exit codes.

## Roadmap

- Setext headings (`===` / `---` underlines) and YAML front matter
- Markdown link checking for TOC anchors
- Word-count budgets per section (`--budget`) for writing goals
- HTML outline export

## License

MIT — see [LICENSE](LICENSE).
