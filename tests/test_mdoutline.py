"""Tests for mdoutline."""

import io
import json
import unittest
from contextlib import redirect_stdout

from mdoutline.core import (
    build_tree,
    generate_toc,
    lint_headings,
    parse_headings,
    section_word_counts,
    slugify,
)
from mdoutline.cli import main

SAMPLE = """# Title

Some intro text here.

## Background

Background words go here.

### Details

More detail.

## Methods

Method text.

```python
# not a heading
## also not a heading
```

## Background

A repeated heading.
"""


class TestParseHeadings(unittest.TestCase):
    def test_basic(self):
        headings = parse_headings(SAMPLE)
        self.assertEqual(
            [(h.level, h.text) for h in headings],
            [
                (1, "Title"),
                (2, "Background"),
                (3, "Details"),
                (2, "Methods"),
                (2, "Background"),
            ],
        )

    def test_line_numbers(self):
        headings = parse_headings(SAMPLE)
        self.assertEqual(headings[0].line, 1)
        self.assertEqual(headings[1].line, 5)

    def test_code_fence_ignored(self):
        text = "# Real\n\n```\n# Fake\n```\n\n## Also real\n"
        self.assertEqual(
            [h.text for h in parse_headings(text)], ["Real", "Also real"]
        )

    def test_tilde_fence_ignored(self):
        text = "# Real\n\n~~~\n# Fake\n~~~\n"
        self.assertEqual([h.text for h in parse_headings(text)], ["Real"])

    def test_closing_hashes_stripped(self):
        headings = parse_headings("## Section ##\n")
        self.assertEqual(headings[0].text, "Section")

    def test_no_headings(self):
        self.assertEqual(parse_headings("just plain text\n"), [])

    def test_hash_in_text_kept(self):
        headings = parse_headings("## C# Basics\n")
        self.assertEqual(headings[0].text, "C# Basics")


class TestSlugify(unittest.TestCase):
    def test_simple(self):
        self.assertEqual(slugify("Hello World"), "hello-world")

    def test_punctuation_removed(self):
        self.assertEqual(slugify("Methods & Results!"), "methods--results".replace("--", "-"))

    def test_empty(self):
        self.assertEqual(slugify("!!!"), "")


class TestGenerateToc(unittest.TestCase):
    def test_basic(self):
        headings = parse_headings("# A\n\n## B\n\n### C\n")
        toc = generate_toc(headings)
        self.assertEqual(
            toc,
            "- [A](#a)\n  - [B](#b)\n    - [C](#c)",
        )

    def test_duplicate_anchors(self):
        headings = parse_headings("## Same\n\n## Same\n")
        toc = generate_toc(headings)
        self.assertIn("(#same)", toc)
        self.assertIn("(#same-1)", toc)

    def test_max_depth(self):
        headings = parse_headings("# A\n\n## B\n\n### C\n")
        self.assertNotIn("C", generate_toc(headings, max_depth=2))

    def test_numbered(self):
        headings = parse_headings("# A\n\n## B\n\n## C\n")
        toc = generate_toc(headings, numbered=True)
        self.assertIn("[1. A](#a)", toc)
        self.assertIn("[1.1. B](#b)", toc)
        self.assertIn("[1.2. C](#c)", toc)

    def test_empty_document(self):
        self.assertEqual(generate_toc([]), "")


class TestBuildTree(unittest.TestCase):
    def test_nesting(self):
        headings = parse_headings("# A\n\n## B\n\n### C\n\n## D\n")
        roots = build_tree(headings)
        self.assertEqual(len(roots), 1)
        self.assertEqual(roots[0].heading.text, "A")
        self.assertEqual(
            [child.heading.text for child in roots[0].children], ["B", "D"]
        )
        self.assertEqual(
            roots[0].children[0].children[0].heading.text, "C"
        )


class TestLint(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(lint_headings(parse_headings(SAMPLE[: SAMPLE.index("## Background\n\nA repeated")])), [])

    def test_multiple_h1(self):
        issues = lint_headings(parse_headings("# One\n\n# Two\n"))
        self.assertEqual([i.code for i in issues], ["multiple-h1"])

    def test_skipped_level(self):
        issues = lint_headings(parse_headings("# A\n\n### C\n"))
        self.assertEqual([i.code for i in issues], ["skipped-level"])

    def test_duplicate_heading(self):
        issues = lint_headings(parse_headings("## Same\n\n## Same\n"))
        self.assertEqual([i.code for i in issues], ["duplicate-heading"])

    def test_duplicate_case_insensitive(self):
        issues = lint_headings(parse_headings("## Same\n\n## SAME\n"))
        self.assertEqual([i.code for i in issues], ["duplicate-heading"])

    def test_empty_heading(self):
        issues = lint_headings(parse_headings("# Title\n\n## \n"))
        self.assertEqual([i.code for i in issues], ["empty-heading"])

    def test_full_sample(self):
        issues = lint_headings(parse_headings(SAMPLE))
        self.assertEqual(
            [i.code for i in issues], ["duplicate-heading"]
        )


class TestSectionWordCounts(unittest.TestCase):
    def test_counts(self):
        sections = section_word_counts("# A\n\none two three\n\n## B\n\nfour\n")
        self.assertEqual(
            [(s["heading"], s["words"]) for s in sections],
            [("A", 3), ("B", 1)],
        )

    def test_code_excluded(self):
        sections = section_word_counts("# A\n\n```\none two three\n```\n\nfour\n")
        self.assertEqual(sections[0]["words"], 1)

    def test_preamble(self):
        sections = section_word_counts("hello world\n\n# A\n\none\n")
        self.assertEqual(sections[0]["heading"], "(preamble)")
        self.assertEqual(sections[0]["words"], 2)


class TestCli(unittest.TestCase):
    def _run(self, argv, stdin_text=None):
        import mdoutline.cli as cli_mod

        old_stdin = cli_mod.sys.stdin
        if stdin_text is not None:
            cli_mod.sys.stdin = io.StringIO(stdin_text)
        try:
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(argv)
            return code, buf.getvalue()
        finally:
            cli_mod.sys.stdin = old_stdin

    def test_toc_stdin(self):
        code, out = self._run(["toc"], "# A\n\n## B\n")
        self.assertEqual(code, 0)
        self.assertEqual(out, "- [A](#a)\n  - [B](#b)\n")

    def test_tree_stdin(self):
        code, out = self._run(["tree"], "# A\n\n## B\n")
        self.assertEqual(code, 0)
        self.assertIn("- A (line 1)", out)
        self.assertIn("  - B (line 3)", out)

    def test_lint_clean_exit_zero(self):
        code, out = self._run(["lint"], "# A\n\n## B\n")
        self.assertEqual(code, 0)
        self.assertIn("No issues found", out)

    def test_lint_issues_exit_one(self):
        code, out = self._run(["lint"], "# A\n\n# B\n")
        self.assertEqual(code, 1)
        self.assertIn("multiple-h1", out)

    def test_lint_json(self):
        code, out = self._run(["lint", "--json"], "# A\n\n# B\n")
        self.assertEqual(code, 1)
        data = json.loads(out)
        self.assertEqual(data[0]["code"], "multiple-h1")

    def test_stats_json(self):
        code, out = self._run(["stats", "--json"], "# A\n\none two\n")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data[0]["words"], 2)

    def test_missing_file_exit_two(self):
        code, _ = self._run(["toc", "/nonexistent/file.md"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
