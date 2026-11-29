"""Core logic for mdoutline: Markdown heading parsing, outline trees,
table-of-contents generation, heading linting, and section statistics.

Pure Python standard library.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

__all__ = [
    "Heading",
    "Issue",
    "Node",
    "parse_headings",
    "build_tree",
    "slugify",
    "generate_toc",
    "lint_headings",
    "section_word_counts",
]

_ATX_RE = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")
_FENCE_RE = re.compile(r"^\s*(```|~~~)")
_WORD_RE = re.compile(r"\S+")


@dataclass
class Heading:
    """A single ATX heading found in a Markdown document."""

    level: int
    text: str
    line: int


@dataclass
class Issue:
    """One structural problem found by the linter."""

    code: str
    message: str
    line: int


@dataclass
class Node:
    """A heading in the outline tree, with its sub-headings."""

    heading: Heading
    children: list = field(default_factory=list)


def parse_headings(text):
    """Extract ATX headings (``#`` .. ``######``) from *text*.

    Headings inside fenced code blocks are ignored. Returns a list of
    :class:`Heading` in document order.
    """
    headings = []
    in_fence = False
    fence = None
    for lineno, line in enumerate(text.splitlines(), start=1):
        match = _FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            if not in_fence:
                in_fence = True
                fence = marker
            elif marker == fence:
                in_fence = False
                fence = None
            continue
        if in_fence:
            continue
        match = _ATX_RE.match(line)
        if match:
            level = len(match.group(1))
            title = match.group(2).strip()
            headings.append(Heading(level=level, text=title, line=lineno))
    return headings


def build_tree(headings):
    """Nest a flat heading list into a tree of :class:`Node` objects."""
    roots = []
    stack = []
    for heading in headings:
        node = Node(heading)
        while stack and stack[-1].heading.level >= heading.level:
            stack.pop()
        if stack:
            stack[-1].children.append(node)
        else:
            roots.append(node)
        stack.append(node)
    return roots


def slugify(text):
    """Turn heading text into a GitHub-style anchor slug."""
    slug = text.strip().lower()
    slug = re.sub(r"[^\w\s-]", "", slug, flags=re.UNICODE)
    slug = re.sub(r"[\s]+", "-", slug)
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug


def generate_toc(headings, max_depth=6, min_level=1, numbered=False):
    """Render a Markdown table of contents for *headings*.

    Duplicate anchors get GitHub-style ``-1``, ``-2`` suffixes. With
    *numbered*, each entry is prefixed with its dotted section number
    (``1.``, ``1.2.``, ...).
    """
    lines = []
    counts = {}
    counters = [0] * 7
    for heading in headings:
        if heading.level > max_depth or heading.level < min_level:
            continue
        slug = slugify(heading.text) or "section"
        seen = counts.get(slug, 0)
        counts[slug] = seen + 1
        if seen:
            slug = f"{slug}-{seen}"
        indent = "  " * (heading.level - min_level)
        label = heading.text
        if numbered:
            counters[heading.level] += 1
            for deeper in range(heading.level + 1, 7):
                counters[deeper] = 0
            number = ".".join(
                str(counters[level]) for level in range(min_level, heading.level + 1)
            )
            label = f"{number}. {heading.text}"
        lines.append(f"{indent}- [{label}](#{slug})")
    return "\n".join(lines)


def lint_headings(headings):
    """Check heading structure; return a list of :class:`Issue`.

    Checks: empty headings, more than one H1, skipped levels
    (e.g. H1 followed directly by H3), and duplicate heading text.
    """
    issues = []
    h1_count = 0
    seen = {}
    prev_level = 0
    for heading in headings:
        if not heading.text.strip():
            issues.append(
                Issue(
                    "empty-heading",
                    f"Empty heading at line {heading.line}",
                    heading.line,
                )
            )
        if heading.level == 1:
            h1_count += 1
            if h1_count > 1:
                issues.append(
                    Issue(
                        "multiple-h1",
                        f"Multiple H1 headings: '{heading.text}' at line {heading.line}",
                        heading.line,
                    )
                )
        if prev_level and heading.level > prev_level + 1:
            issues.append(
                Issue(
                    "skipped-level",
                    f"Heading level jumps from H{prev_level} to H{heading.level}: "
                    f"'{heading.text}' at line {heading.line}",
                    heading.line,
                )
            )
        key = heading.text.strip().lower()
        if key:
            if key in seen:
                issues.append(
                    Issue(
                        "duplicate-heading",
                        f"Duplicate heading '{heading.text}' "
                        f"(first at line {seen[key]})",
                        heading.line,
                    )
                )
            else:
                seen[key] = heading.line
        prev_level = heading.level
    return issues


def section_word_counts(text):
    """Count words per section.

    Returns a list of dicts ``{"level", "heading", "line", "words"}``.
    Text before the first heading is reported as a ``(preamble)``
    section when it contains words. Words inside fenced code blocks
    are not counted.
    """
    sections = []
    current = {"level": 0, "heading": "(preamble)", "line": 0, "words": 0}
    in_fence = False
    fence = None
    started = False
    for lineno, line in enumerate(text.splitlines(), start=1):
        match = _FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            if not in_fence:
                in_fence = True
                fence = marker
            elif marker == fence:
                in_fence = False
                fence = None
            continue
        if in_fence:
            continue
        match = _ATX_RE.match(line)
        if match:
            if started or current["words"] > 0:
                sections.append(current)
            current = {
                "level": len(match.group(1)),
                "heading": match.group(2).strip(),
                "line": lineno,
                "words": 0,
            }
            started = True
            continue
        current["words"] += len(_WORD_RE.findall(line))
    if started or current["words"] > 0:
        sections.append(current)
    return sections
