#!/usr/bin/env python3
"""Set a psalm superscription apart from verse 1.

English numbering puts the dedication inside verse 1. The layout then
prints that dedication on the ``**1**`` line and continues the verse in
the poetry without another number, so the dedication looks like the
verse. This step lifts the dedication into one italic heading and puts
``**1**`` on the first line of the psalm. A heading is not verse text.
A loose italic paragraph is, and readers were taking that paragraph as
the opening of verse 1. The step does not add, drop, or reorder a
Hebrew word.

``build_canon.py`` calls this after the chapters are written. A second
run finds the dedication already marked and leaves the file as it is.
The cut for each psalm is the number of words in the dedication, counted
across the prose line and any poetry lines that still belong to it.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PSALMS = ROOT / "canon" / "19-PSA"

# Words of the dedication, before the psalm itself begins.
CUT = {
    3: 6, 4: 4, 5: 4, 6: 5, 7: 6, 8: 4, 9: 5, 11: 2, 12: 4, 13: 3,
    14: 2, 15: 2, 16: 2, 17: 2, 18: 18, 19: 3, 20: 3, 21: 3, 22: 5,
    23: 2, 24: 2, 25: 1, 26: 1, 27: 1, 28: 1, 29: 2, 30: 4, 31: 3,
    32: 2, 34: 7, 35: 1, 36: 3, 37: 1, 38: 3, 39: 4, 40: 3, 41: 3,
    42: 3, 44: 3, 45: 6, 46: 4, 47: 3, 48: 3, 49: 3, 50: 2, 51: 8,
    52: 14, 53: 4, 54: 12, 55: 4, 56: 10, 57: 7, 58: 4, 59: 9, 60: 20,
    61: 3, 62: 4, 63: 5, 64: 3, 65: 4, 66: 3, 67: 4, 68: 4, 69: 3,
    70: 3, 72: 1, 73: 2, 74: 2, 75: 5, 76: 5, 77: 4, 78: 2, 79: 2,
    80: 5, 81: 3, 82: 2, 83: 3, 84: 4, 85: 3, 86: 2, 87: 3, 88: 10,
    89: 3, 90: 3, 92: 4, 98: 1, 100: 2, 101: 2, 102: 7, 103: 1,
    108: 3, 109: 3, 110: 2, 120: 2, 121: 2, 122: 3, 123: 2, 124: 3,
    125: 2, 126: 2, 127: 3, 128: 2, 129: 2, 130: 2, 131: 3, 132: 2,
    133: 3, 134: 2, 138: 1, 139: 3, 140: 3, 141: 2, 142: 5, 143: 2,
    144: 1, 145: 2,
}

NEXT_VERSE = re.compile(r"\*\*(?:[2-9]|\d{2,})\*\*")
INDENT = re.compile(r"^(>\s*(?:&nbsp;)*)(.*)$")
# A loose *...* paragraph is read as the opening of verse 1. A heading is not.
ITALIC_LINE = re.compile(r"^\*([^*]+)\*$")


def _tokens(line: str) -> list[str]:
    text = re.sub(r"^>\s*", "", line)
    text = text.replace("&nbsp;", " ").replace("<br>", " ")
    text = re.sub(r"\*\*\d+\*\*", "", text)
    return text.split()


def _words(text: str) -> list[str]:
    return re.sub(r"\[\^[^\]]+\]", "", text).split()


def _before_verse_one(lines: list[str], index: int) -> bool:
    """True when the next text is the poetry line that opens verse 1."""
    nxt = index + 1
    while nxt < len(lines) and not lines[nxt].strip():
        nxt += 1
    if nxt >= len(lines) or not lines[nxt].startswith(">"):
        return False
    return "**1**" in lines[nxt]


def mark_superscription(text: str) -> str:
    """Keep a dedication in italics, and out of the verse paragraph."""
    lines = text.splitlines()
    changed = False
    for index, line in enumerate(lines):
        match = ITALIC_LINE.match(line.strip())
        if match is None or not _before_verse_one(lines, index):
            continue
        lines[index] = f"#### <i>{match.group(1).strip()}</i>"
        changed = True
    if not changed:
        return text
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")


def apply_text(text: str, chapter: int) -> str:
    cut = CUT.get(chapter)
    if cut is None:
        return text
    lines = text.splitlines()
    start = next(
        (i for i, line in enumerate(lines) if re.match(r"^\*\*1\*\* ", line)),
        None,
    )
    if start is None:
        return text
    end = start + 1
    while end < len(lines) and not lines[end].strip():
        end += 1
    if end >= len(lines) or not lines[end].startswith(">"):
        return text
    if re.search(r"\*\*\d+\*\*", lines[end]):
        return text
    last = end
    while last < len(lines) and lines[last].startswith(">"):
        if NEXT_VERSE.search(lines[last]):
            break
        last += 1
    block = lines[start:last]
    owned: list[tuple[int, str]] = []
    for offset, line in enumerate(block):
        if not line.strip():
            continue
        for token in _tokens(line):
            owned.append((offset, token))
    if len(_words(" ".join(token for _, token in owned))) < cut:
        raise RuntimeError(f"Psalm {chapter}: dedication is longer than verse 1")
    # Count dedication by words, keeping a footnote glued to its word.
    words_seen = 0
    title: list[str] = []
    rest: list[tuple[int, str]] = []
    for offset, token in owned:
        bare = re.sub(r"\[\^[^\]]+\]", "", token)
        if words_seen < cut and bare:
            title.append(token)
            words_seen += len(bare.split())
        else:
            rest.append((offset, token))
    if words_seen != cut:
        raise RuntimeError(f"Psalm {chapter}: cut {cut}, found {words_seen}")
    by_line: dict[int, list[str]] = {}
    for offset, token in rest:
        by_line.setdefault(offset, []).append(token)
    # Words of the verse that sat on the dedication line join the first poem line.
    if 0 in by_line:
        carried = by_line.pop(0)
        poem_at = sorted(offset for offset in by_line if offset > 0)
        if poem_at:
            by_line[poem_at[0]] = carried + by_line[poem_at[0]]
        else:
            block.append("> &nbsp;&nbsp;&nbsp;&nbsp;<br>")
            by_line[len(block) - 1] = carried
    first_body = min(by_line)
    new_block = [f"#### <i>{' '.join(title)}</i>"]
    for offset in range(1, len(block)):
        line = block[offset]
        if not line.startswith(">"):
            new_block.append(line)
            continue
        if offset not in by_line:
            continue
        indent, _old = INDENT.match(line).groups()
        body = " ".join(by_line[offset])
        if offset == first_body:
            body = f"**1** {body}"
        br = "<br>" if "<br>" in line else ""
        new_block.append(f"{indent}{body}{br}")
    lines[start:last] = new_block
    lifted = "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    return mark_superscription(lifted)


def apply_tree(psalms: Path = PSALMS) -> int:
    changed = 0
    for path in sorted(psalms.glob("*.md")):
        chapter = int(path.stem)
        original = path.read_text(encoding="utf-8")
        revised = mark_superscription(apply_text(original, chapter))
        if revised != original:
            plain = r"<[^>]+>|&nbsp;|\*\*\d+\*\*|[>*#]"
            before = _words(re.sub(plain, "", original))
            after = _words(re.sub(plain, "", revised))
            if before != after:
                raise RuntimeError(f"Psalm {chapter}: the words changed")
            path.write_text(revised, encoding="utf-8")
            changed += 1
    return changed


def main() -> int:
    print(f"psalm-superscription {apply_tree()}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
