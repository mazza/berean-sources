#!/usr/bin/env python3
"""Move Berean's square brackets out of the reading and into notes.

A ``[phrase]`` or a ``(phrase)`` of Greek keeps words Nestle 1904 does
not have at that place. The marks come off. A parenthesis that names a
parallel passage is English and stays. When no note on the verse already
quotes the phrase, the note says that Nestle 1904 does not include it,
or quotes the Nestle words that stand where the phrase stood.

``]]`` survives only at Luke 24:12 and 24:40. Westcott and Hort enclose
each of those whole verses in double brackets. The closer becomes a note
that says so, and says what the double brackets mean.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_witness import fold, surface_words  # noqa: E402
from books import note_letter  # noqa: E402
from build_canon import CANON, assign_chapter_letters  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NESTLE = ROOT / "pipeline" / "nestle1904.tsv"
NT = re.compile(r"4[1-9]|[5-6][0-9]")
DEF = re.compile(r"^\[\^([^\]]+)\]:\s*(.*)$")
CALL = re.compile(r"\[\^([0-9A-Z]+_\d+_\d+_[a-z]+)\](?!:)")
# A Greek phrase in square brackets. Footnote calls start with ^.
PHRASE = re.compile(
    r"\[(?!\^)([^\[\]\n]*[\u0370-\u03FF\u1F00-\u1FFF][^\[\]\n]*)\]"
)
# The same kind of mark in parentheses. A heading such as (Mark 1:1-8)
# has Latin letters and is left alone.
PAREN = re.compile(r"\(([^()\n]*)\)")
LATIN = re.compile(r"[A-Za-z]")
WH_NOTE = (
    "WH encloses this whole verse in double brackets, "
    "keeping the verse in print but marking it as an interpolation."
)


def load_nestle() -> dict[tuple[str, int, int], list[str]]:
    out: dict[tuple[str, int, int], list[str]] = {}
    for line in NESTLE.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        usfm, chapter, verse, text = line.split("\t", 3)
        out[(usfm, int(chapter), int(verse))] = surface_words(text)
    return out


def _seq(words: list[str], phrase: list[str]) -> int:
    size = len(phrase)
    folded = [fold(word) for word in words]
    target = [fold(word) for word in phrase]
    for index in range(len(folded) - size + 1):
        if folded[index : index + size] == target:
            return index
    return -1


def _verse_notes(notes: dict[str, str], usfm: str, chapter: int, verse: int) -> list[str]:
    prefix = re.compile(rf"^{usfm}_{chapter}_{verse}_[a-z]+$")
    return [note for ident, note in notes.items() if prefix.match(ident)]


def _verse_at(body: str, pos: int) -> int | None:
    marks = list(re.finditer(r"\*\*(\d+)\*\*", body[:pos]))
    if not marks:
        return None
    return int(marks[-1].group(1))


def _noted(phrase: list[str], notes: list[str]) -> bool:
    return any(_seq(surface_words(note), phrase) >= 0 for note in notes)


def _clause(phrase: list[str], before: list[str], after: list[str], nestle: list[str]) -> str | None:
    """What the brackets were marking, or nothing when Nestle has the same words there."""
    # Name the missing words when they occur nowhere in the verse.
    # A word that does occur elsewhere needs the neighbors, or the note
    # would say Nestle lacks a word it actually has.
    if _seq(nestle, phrase) < 0:
        return f"NE does not include {' '.join(phrase)}."
    for left, right in ((before[-1:], after[:1]), (before[-2:], after[:2])):
        if not left and not right:
            continue
        window = left + phrase + right
        bare = left + right
        if _seq(nestle, window) >= 0 or _seq(nestle, bare) < 0:
            continue
        at = _seq(nestle, bare)
        quoted = " ".join(nestle[at : at + len(bare)])
        return f"NE reads {quoted}."
    return None


def _split(text: str) -> tuple[str, dict[str, str]]:
    match = re.search(r"(?m)^\[\^", text)
    if not match:
        return text, {}
    notes: dict[str, str] = {}
    for line in text[match.start() :].splitlines():
        defined = DEF.match(line)
        if defined:
            notes[defined.group(1)] = defined.group(2)
    return text[: match.start()], notes


def _join(body: str, notes: dict[str, str]) -> str:
    seen: list[str] = []
    for match in CALL.finditer(body):
        ident = match.group(1)
        if ident not in seen:
            seen.append(ident)
    missing = [ident for ident in seen if ident not in notes]
    if missing:
        raise SystemExit(f"bracket note missing: {missing[0]}")
    block = "\n".join(f"[^{ident}]: {notes[ident]}" for ident in seen)
    text = body.rstrip() + ("\n\n" + block + "\n" if block else "\n")
    return assign_chapter_letters(text)


def lift(text: str, usfm: str, chapter: int, nestle: dict) -> tuple[str, int]:
    """Return the chapter and how many brackets became notes."""
    body, notes = _split(text)
    added = 0
    serial = 0

    def add(verse: int, sentence: str, pos_token: str) -> str:
        nonlocal added, serial
        serial += 1
        added += 1
        ident = f"{usfm}_{chapter}_{verse}_tmp{note_letter(serial)}"
        notes[ident] = sentence
        return pos_token + f"[^{ident}]"

    def wh(match: re.Match[str]) -> str:
        verse = _verse_at(body, match.start())
        if verse is None:
            raise SystemExit(f"{usfm} {chapter}: ]] outside a verse")
        if any(WH_NOTE in note for note in notes.values()):
            # One closer per verse. A second verse still needs its own note.
            pass
        if any(note == WH_NOTE for note in _verse_notes(notes, usfm, chapter, verse)):
            return ""
        return add(verse, WH_NOTE, "")

    body = re.sub(r"\]\]", wh, body)

    def lift_marks(pattern: re.Pattern[str], editorial) -> None:
        nonlocal body
        matches = [item for item in pattern.finditer(body) if editorial(item)]
        for match in reversed(matches):
            phrase = surface_words(match.group(1))
            if not phrase:
                continue
            verse = _verse_at(body, match.start())
            if verse is None:
                raise SystemExit(f"{usfm} {chapter}: mark outside a verse")
            inner = match.group(1)
            before = surface_words(body[: match.start()])
            after = surface_words(body[match.end() :])
            clause = _clause(phrase, before, after, nestle.get((usfm, chapter, verse), []))
            false_omit = f"NE does not include {' '.join(phrase)}."
            if clause and clause != false_omit:
                for ident, note in list(notes.items()):
                    if not re.fullmatch(rf"{usfm}_{chapter}_{verse}_[a-z]+", ident):
                        continue
                    if false_omit in note:
                        notes[ident] = note.replace(false_omit, clause).replace("..", ".")
            current = _verse_notes(notes, usfm, chapter, verse)
            if clause is None or any(clause in note for note in current):
                body = body[: match.start()] + inner + body[match.end() :]
                continue
            if _noted(phrase, current) and clause == false_omit:
                body = body[: match.start()] + inner + body[match.end() :]
                continue
            body = body[: match.start()] + add(verse, clause, inner) + body[match.end() :]

    lift_marks(PHRASE, lambda match: True)
    lift_marks(
        PAREN,
        lambda match: not LATIN.search(match.group(1)) and bool(surface_words(match.group(1))),
    )
    if body == _split(text)[0] and added == 0:
        return text, 0
    return _join(body, notes), added


def apply_tree(canon: Path = CANON) -> int:
    nestle = load_nestle()
    changed = 0
    for path in sorted(canon.rglob("*.md")):
        if not NT.match(path.parent.name[:2]):
            continue
        usfm = path.parent.name.split("-", 1)[1]
        original = path.read_text(encoding="utf-8")
        revised, added = lift(original, usfm, int(path.stem), nestle)
        if revised != original:
            path.write_text(revised, encoding="utf-8")
            changed += added
    return changed


if __name__ == "__main__":
    print(apply_tree())
