#!/usr/bin/env python3
"""Keep the red words of Jesus inside one verse.

``build_canon.py`` calls this after ``apply_less_exotic.py``. The Greek
words do not change. The span markup does.

A span opens and closes inside one verse. A verse number is not inside
a span. When a saying continues into the next verse, the span closes at
the end of the verse and opens again after that verse number. A span
does not run on into the next chapter: each chapter file ends closed.

Three narrator asides that the download colored red are put back
outside the span. Luke 15:11 ``Εἶπεν δὲ`` introduces the parable. John
7:22's parenthesis is the evangelist's. ``ὁ ἀναγινώσκων νοείτω`` in
Matthew 24:15 and Mark 13:14 is the same kind of aside. A ``Εἶπεν δὲ``
inside a parable stays red, because that is still Jesus speaking.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANON = ROOT / "canon"
RED = '<span style="color:#FF0000">'
CLOSE = "</span>"
NT_BOOK = re.compile(r"4[1-9]|[5-6][0-9]")
EMPTY_RED_RE = re.compile(RED + r"[ \t]*" + CLOSE)
INDENT_RE = re.compile(r"(?:[ \t]|&nbsp;|>)*")

# The download's wording, then the same words with the narrator outside.
# Each pair occurs once. A second run finds the corrected wording.
NARRATOR: tuple[tuple[str, str, str], ...] = (
    (
        "Luke 15:11",
        RED + "Εἶπεν δὲ “Ἄνθρωπός τις εἶχεν δύο υἱούς.</span>",
        "Εἶπεν δὲ " + RED + "“Ἄνθρωπός τις εἶχεν δύο υἱούς.</span>",
    ),
    (
        "John 7:22",
        "περιτομήν,—οὐχ ὅτι ἐκ τοῦ Μωϋσέως ἐστὶν ἀλλ’ ἐκ τῶν πατέρων,—καὶ",
        "περιτομήν,</span>—οὐχ ὅτι ἐκ τοῦ Μωϋσέως ἐστὶν ἀλλ’ ἐκ τῶν πατέρων—"
        + RED
        + "καὶ",
    ),
    (
        "Matthew 24:15",
        "ἁγίῳ, ὁ ἀναγινώσκων νοείτω,</span>",
        "ἁγίῳ,</span> ὁ ἀναγινώσκων νοείτω,",
    ),
    (
        "Mark 13:14",
        RED + " ὁ ἀναγινώσκων νοείτω, τότε οἱ ἐν τῇ Ἰουδαίᾳ φευγέτωσαν εἰς τὰ ὄρη,</span>",
        " ὁ ἀναγινώσκων νοείτω, "
        + RED
        + "τότε οἱ ἐν τῇ Ἰουδαίᾳ φευγέτωσαν εἰς τὰ ὄρη,</span>",
    ),
)


def _swap(text: str, label: str, old: str, new: str) -> str:
    if old in text:
        if text.count(old) != 1:
            raise RuntimeError(f"{label}: expected the aside once")
        return text.replace(old, new, 1)
    if new not in text or text.count(new) != 1:
        raise RuntimeError(f"{label}: the aside is not in either wording")
    return text


def lift_narrator(text: str) -> tuple[str, list[str]]:
    """Apply the asides that occur in this chapter."""
    seen: list[str] = []
    for label, old, new in NARRATOR:
        if old not in text and new not in text:
            continue
        text = _swap(text, label, old, new)
        seen.append(label)
    return text, seen


def _close_before_verse(text: str, count: int) -> str:
    """Put ``count`` closes at the end of the verse, before this line's indent."""
    newline = text.rfind("\n")
    tail = text[newline + 1 :] if newline != -1 else text
    if newline != -1 and INDENT_RE.fullmatch(tail):
        return text[:newline] + (CLOSE * count) + text[newline:]
    return text + (CLOSE * count)


def balance_verses(body: str) -> str:
    """Close a red span at a verse number and open it again after the number.

    Nested red spans collapse to one. A span still open at the end of the
    chapter is closed. Whitespace, a blockquote marker, and ``&nbsp;``
    between the verse number and the continued saying stay outside.
    """
    out: list[str] = []
    stack: list[str] = []
    resume = 0
    i = 0
    n = len(body)

    def emit_resume_if_due(coming_red: bool) -> None:
        nonlocal resume
        if resume and not coming_red:
            for _ in range(resume):
                stack.append("red")
                out.append(RED)
        if resume and coming_red:
            # The line already opens the continued saying. One open is that
            # span. Further levels still have to be reopened.
            for _ in range(resume - 1):
                stack.append("red")
                out.append(RED)
        resume = 0

    while i < n:
        if body.startswith(RED, i):
            emit_resume_if_due(True)
            if not stack or stack[-1] != "red":
                stack.append("red")
                out.append(RED)
            i += len(RED)
            continue
        if body.startswith(CLOSE, i):
            if resume:
                resume = 0
            if stack and stack[-1] == "red":
                stack.pop()
                out.append(CLOSE)
            elif stack and stack[-1] == "other":
                stack.pop()
                out.append(CLOSE)
            i += len(CLOSE)
            continue
        match = re.match(r"<span\b[^>]*>", body[i:])
        if match:
            emit_resume_if_due(False)
            stack.append("other")
            out.append(match.group(0))
            i += match.end()
            continue
        match = re.match(r"\*\*\d+\*\*", body[i:])
        if match and "red" in stack:
            closed = 0
            while stack and stack[-1] == "red":
                stack.pop()
                closed += 1
            text = _close_before_verse("".join(out), closed)
            out = [text, match.group(0)]
            i += match.end()
            while i < n and body[i] in " \t":
                out.append(body[i])
                i += 1
            resume = closed
            continue
        if resume and body.startswith("&nbsp;", i):
            out.append("&nbsp;")
            i += len("&nbsp;")
            continue
        if resume and body[i] in " \t\n>":
            out.append(body[i])
            i += 1
            continue
        if resume:
            emit_resume_if_due(False)
        out.append(body[i])
        i += 1

    if any(kind == "red" for kind in stack):
        text = "".join(out)
        match = re.search(r"(\s*)$", text)
        tail = match.group(1) if match else ""
        head = text[: match.start()] if match else text
        while stack and stack[-1] == "red":
            head += CLOSE
            stack.pop()
        out = [head + tail]
    return EMPTY_RED_RE.sub("", "".join(out))


def apply_text(text: str) -> tuple[str, list[str]]:
    split = re.search(r"(?m)^\[\^", text)
    if split:
        body, notes = text[: split.start()], text[split.start() :]
    else:
        body, notes = text, ""
    body, seen = lift_narrator(body)
    return balance_verses(body) + notes, seen


def apply_tree(canon: Path = CANON) -> int:
    changed = 0
    seen: list[str] = []
    for path in sorted(canon.rglob("*.md")):
        if not NT_BOOK.match(path.parent.name[:2]):
            continue
        text = path.read_text(encoding="utf-8")
        updated, hits = apply_text(text)
        seen.extend(hits)
        if updated != text:
            path.write_text(updated, encoding="utf-8")
            changed += 1
    expected = [label for label, _old, _new in NARRATOR]
    if seen != expected and sorted(seen) != sorted(expected):
        raise RuntimeError(f"narrator asides {seen}, expected {expected}")
    if len(seen) != len(expected):
        raise RuntimeError(f"narrator asides {seen}")
    return changed


def main() -> int:
    changed = apply_tree()
    print(f"red-speech chapters {changed}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
