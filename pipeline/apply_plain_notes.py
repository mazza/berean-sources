#!/usr/bin/env python3
"""Rewrite edition marks in the notes as compact English.

``build_canon.py`` calls this after ``apply_witness.py``. The marks
``‹ ›``, ``« »``, ``〈 〉``, ``⇔``, ``‿``, ``¦`` and the spelling star
leave the notes. ``docs/notation.md`` records what those marks meant.
The Greek words stay. Nestle 1904 comes from ``pipeline/nestle1904.tsv``.
SBL comes from ``tmp/sources/SBLGNT`` and is used to check a claim, not
copied in as a new reading.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_witness import fold, load_nestle, surface_words  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CANON = ROOT / "canon"
SBL_DIR = ROOT / "tmp" / "sources" / "SBLGNT" / "data" / "sblgnt" / "text"
NT_BOOK = re.compile(r"4[1-9]|[5-6][0-9]")
NOTE_DEF = re.compile(r"^\[\^([^\]]+)\]:\s*(.*)$")
GREEK = re.compile(r"[\u0370-\u03FF\u1F00-\u1FFF]+")
MARKS = re.compile(r"[‹›«»〈〉〈〉⧼⧽⇔‿¦]")
SBL_FILES = {
    "MAT": "Matt.txt", "MRK": "Mark.txt", "LUK": "Luke.txt", "JHN": "John.txt",
    "ACT": "Acts.txt", "ROM": "Rom.txt", "1CO": "1Cor.txt", "2CO": "2Cor.txt",
    "GAL": "Gal.txt", "EPH": "Eph.txt", "PHP": "Phil.txt", "COL": "Col.txt",
    "1TH": "1Thess.txt", "2TH": "2Thess.txt", "1TI": "1Tim.txt", "2TI": "2Tim.txt",
    "TIT": "Titus.txt", "PHM": "Phlm.txt", "HEB": "Heb.txt", "JAS": "Jas.txt",
    "1PE": "1Pet.txt", "2PE": "2Pet.txt", "1JN": "1John.txt", "2JN": "2John.txt",
    "3JN": "3John.txt", "JUD": "Jude.txt", "REV": "Rev.txt",
}
# The line keeps these readings. The mark itself uses the other shape.
def line_instead(joined: str, tie: bool) -> str | None:
    """Readings whose printed form is not the mechanical join or split."""
    if tie and fold(joined) == "καθεισ":
        return "καθ’ εἷς"
    if tie:
        return None
    table = {
        "αγαθονποιησαι": "ἀγαθὸν ποιῆσαι",
        "κατωκυψασ": "κάτω κύψας",
        "αραγε": "Ἄραγε",
        "μηποτε": "Μήποτε",
    }
    return table.get(fold(joined))
SPELLING = re.compile(
    r"^BGB marks a spelling updated from Nestle where NA and SBL agree: (.+?)\*\.\s*(.*)$",
    re.S,
)
STARRED = re.compile(r"^BGB marks a starred spelling: (.+?)\*\.\s*(.*)$", re.S)
ORDER = re.compile(r"^BGB marks a word-order variant here: (.+)$", re.S)
COMPOUND = re.compile(r"^BGB marks a compound-word variant here: (.+)$", re.S)
ENDING = re.compile(r"^BGB encloses the longer ending, verses 9 through 20, in «»\.$")
SBL_MARK = re.compile(r"^‹SBL›\s*(.+?)\.\s*(.*)$", re.S)
NE_MARK = re.compile(r"^〈NE〉\s*(.+)$", re.S)


def load_sbl() -> dict[tuple[str, int, int], list[str]]:
    if not SBL_DIR.is_dir():
        raise SystemExit(f"missing SBL text at {SBL_DIR}")
    out: dict[tuple[str, int, int], list[str]] = {}
    for usfm, name in SBL_FILES.items():
        for line in (SBL_DIR / name).read_text(encoding="utf-8").splitlines():
            match = re.match(r"\S+\s+(\d+):(\d+)\t(.*)", line)
            if match:
                out[(usfm, int(match.group(1)), int(match.group(2)))] = surface_words(
                    match.group(3)
                )
    return out


def greek_words(text: str) -> list[str]:
    return GREEK.findall(MARKS.sub(" ", text))


def phrase_at(words: list[str], phrase: list[str]) -> int | None:
    if not phrase or len(phrase) > len(words):
        return None
    folded = [fold(word) for word in words]
    target = [fold(word) for word in phrase]
    width = len(target)
    for i in range(len(folded) - width + 1):
        if folded[i : i + width] == target:
            return i
    return None


def contains(words: list[str], phrase: list[str]) -> bool:
    if not phrase or len(phrase) > len(words):
        return False
    folded = [fold(word) for word in words]
    target = [fold(word) for word in phrase]
    width = len(target)
    return any(folded[i : i + width] == target for i in range(len(folded) - width + 1))


def same_surface(words: list[str], phrase: list[str]) -> str | None:
    """The SBL or Nestle surface that matches phrase, when the folds agree."""
    if not phrase or not contains(words, phrase):
        return None
    folded = [fold(word) for word in words]
    target = [fold(word) for word in phrase]
    width = len(target)
    for i in range(len(folded) - width + 1):
        if folded[i : i + width] == target:
            return " ".join(words[i : i + width])
    return None


def nestle_english(rest: str) -> str:
    rest = rest.strip()
    rest = rest.replace("Nestle 1904 does not include", "NE does not include")
    rest = rest.replace("Nestle 1904 reads", "NE reads")
    rest = rest.replace("Nestle 1904 includes", "NE includes")
    if rest and not rest.endswith("."):
        rest += "."
    return rest


def sentence(*parts: str) -> str:
    out = " ".join(part.strip() for part in parts if part and part.strip())
    out = re.sub(r"\s+", " ", out).strip()
    if out and not out.endswith("."):
        out += "."
    return out


def spelling_note(word: str, rest: str, ne_words: list[str], sbl_words: list[str]) -> str:
    phrase = greek_words(word) or [word]
    nestle = nestle_english(rest)
    twin = same_surface(ne_words, phrase)
    sbl = same_surface(sbl_words, phrase)
    bits = [f"The line spells {word}."]
    if nestle:
        bits.append(nestle)
    elif twin and fold(twin) != fold(word):
        bits.append(f"NE spells {twin}.")
    if sbl:
        if sbl == word or fold(sbl) == fold(" ".join(phrase)):
            bits.append("SBL spells the line's form.")
        else:
            bits.append(f"SBL spells {sbl}.")
    else:
        bits.append("SBL does not spell this form in the verse.")
    return sentence(*bits)


def order_sides(quote: str) -> tuple[str, str]:
    parts = re.split(r"\s*⇔\s*", quote, maxsplit=1)
    if len(parts) != 2:
        return quote.strip(" ."), ""
    left = " ".join(greek_words(parts[0]))
    right = " ".join(greek_words(parts[1]))
    return left, right


def order_note(quote: str, line_words: list[str], sbl_words: list[str]) -> str:
    pieces = re.split(r"\.\s+(?=NE\b)", quote, maxsplit=1)
    quote = pieces[0]
    rest = pieces[1] if len(pieces) > 1 else ""
    left, right = order_sides(quote)
    if not left or not right:
        return sentence(f"Berean records a word-order variant: {quote}")
    line_left = contains(line_words, greek_words(left))
    line_right = contains(line_words, greek_words(right))
    sbl_left = contains(sbl_words, greek_words(left))
    sbl_right = contains(sbl_words, greek_words(right))
    if line_left and not line_right:
        line = f"The line orders the words {left}."
    elif line_right and not line_left:
        line = f"The line orders the words {right}."
    else:
        line = f"Berean records the orders {left} and {right}."
    if sbl_right and not sbl_left:
        other = f"SBL has {right}. SBL does not contain the phrase {left}."
    elif sbl_left and not sbl_right:
        other = f"SBL has {left}. SBL does not contain the phrase {right}."
    elif sbl_left and sbl_right:
        left_at = phrase_at(sbl_words, greek_words(left))
        right_at = phrase_at(sbl_words, greek_words(right))
        if left_at is not None and right_at is not None and left_at != right_at:
            first, second = (left, right) if left_at < right_at else (right, left)
            other = f"In SBL, {first} comes before {second}."
        else:
            other = f"SBL contains both {left} and {right}."
    else:
        other = "SBL does not contain either phrase in this verse."
    return sentence(line, other, nestle_english(rest))


def compound_line(mark: str) -> str:
    if "¦" in mark:
        joined = re.sub(r"\s+", "", mark.replace("¦", ""))
        return line_instead(joined, tie=False) or joined
    if "‿" in mark:
        spaced = re.sub(r"\s*‿\s*", " ", mark)
        compact = re.sub(r"\s+", "", spaced)
        return line_instead(compact, tie=True) or spaced
    return mark


def compound_note(quote: str, ne_words: list[str], sbl_words: list[str]) -> str:
    mark = re.split(r"\.\s*NE\b", quote, maxsplit=1)[0].strip(" .")
    rest = quote[len(mark) :].strip()
    if rest.startswith("."):
        rest = rest[1:].strip()
    printed = compound_line(mark)
    parts = greek_words(mark)
    joined = "".join(parts)
    nestle_joined = same_surface(ne_words, [joined]) if joined else None
    nestle_split = same_surface(ne_words, parts) if len(parts) > 1 else None
    sbl_joined = same_surface(sbl_words, [joined]) if joined else None
    sbl_split = same_surface(sbl_words, parts) if len(parts) > 1 else None
    extra = nestle_english(rest)
    if nestle_joined and not nestle_split:
        ne_surface, ne_bit = nestle_joined, f"NE prints {nestle_joined} as one word."
    elif nestle_split and not nestle_joined:
        ne_surface, ne_bit = nestle_split, f"NE prints {nestle_split} as separate words."
    else:
        ne_surface, ne_bit = None, ""
    if sbl_joined and not sbl_split:
        sbl_surface, sbl_bit = sbl_joined, f"SBL prints {sbl_joined} as one word."
    elif sbl_split and not sbl_joined:
        sbl_surface, sbl_bit = sbl_split, f"SBL prints {sbl_split} as separate words."
    elif sbl_joined and sbl_split:
        sbl_surface, sbl_bit = None, "SBL has both the joined and the separated forms in the verse."
    else:
        sbl_surface, sbl_bit = None, ""
    # The mechanical join is not SBL's word. Mark 3:4 drops the nu;
    # 2 Thessalonians 2:13 is ἀπαρχήν, a different word.
    if sbl_surface is None and not sbl_bit and joined:
        # fold() maps final sigma, so the key is not a hand-typed string.
        wanted = {
            fold("ἀγαθὸνποιῆσαι"): fold("ἀγαθοποιῆσαι"),
            fold("ἀπαρχῆς"): fold("ἀπαρχήν"),
        }.get(fold(joined))
        if wanted:
            for word in sbl_words:
                if fold(word) == wanted:
                    sbl_surface = word
                    if wanted == fold("ἀπαρχήν"):
                        sbl_bit = f"SBL reads {word}."
                    else:
                        sbl_bit = f"SBL prints {word} as one word."
                    break
    # The line, Nestle, and SBL print the same division. The note adds nothing.
    if (
        not extra
        and ne_surface is not None
        and sbl_surface is not None
        and ne_surface == printed
        and sbl_surface == printed
    ):
        return ""
    bits = [f"The line prints {printed}."]
    if extra:
        bits.append(extra)
    elif ne_bit:
        bits.append(ne_bit)
    if sbl_bit:
        bits.append(sbl_bit)
    return sentence(*bits)


def sbl_note(phrase: str, rest: str, sbl_words: list[str]) -> str:
    words = greek_words(phrase)
    shown = " ".join(words) if words else phrase.strip()
    found = same_surface(sbl_words, words) if words else None
    if found:
        lead = f"SBL reads {shown}."
    else:
        lead = f"Berean marks {shown} as an SBL reading. SBL does not contain that phrase in this verse."
    return sentence(lead, nestle_english(rest))


def ne_note(phrase: str, rest: str, ne_words: list[str], sbl_words: list[str]) -> str:
    words = greek_words(phrase)
    shown = " ".join(words) if words else phrase.strip()
    in_ne = bool(words) and contains(ne_words, words)
    in_sbl = bool(words) and contains(sbl_words, words)
    if in_ne:
        lead = f"NE reads {shown}."
    else:
        lead = f"Berean marks {shown} as an NE reading. NE does not contain that phrase in this verse."
    if in_sbl:
        other = "SBL also reads it in this verse."
    else:
        other = "SBL does not read it in this verse."
    return sentence(lead, other, nestle_english(rest))


def rewrite_note(
    text: str,
    line_words: list[str],
    ne_words: list[str],
    sbl_words: list[str],
) -> str:
    match = SPELLING.match(text.strip())
    if match:
        return spelling_note(match.group(1), match.group(2), ne_words, sbl_words)
    match = STARRED.match(text.strip())
    if match:
        return spelling_note(match.group(1), match.group(2), ne_words, sbl_words)
    match = ORDER.match(text.strip())
    if match:
        return order_note(match.group(1), line_words, sbl_words)
    match = COMPOUND.match(text.strip())
    if match:
        return compound_note(match.group(1), ne_words, sbl_words)
    if ENDING.match(text.strip()):
        return "Berean marks the longer ending, verses 9 through 20, as one block."
    match = SBL_MARK.match(text.strip())
    if match:
        return sbl_note(match.group(1), match.group(2), sbl_words)
    match = NE_MARK.match(text.strip())
    if match:
        body = match.group(1).strip()
        pieces = re.split(r"\.\s+(?=[A-Z])", body, maxsplit=1)
        phrase = pieces[0].rstrip(".")
        rest = pieces[1] if len(pieces) > 1 else ""
        return ne_note(phrase, rest, ne_words, sbl_words)
    return text


def verse_words(body: str) -> dict[int, list[str]]:
    parts = re.split(r"\*\*(\d+)\*\*", body)
    out: dict[int, list[str]] = {}
    for i in range(1, len(parts), 2):
        out[int(parts[i])] = surface_words(parts[i + 1] if i + 1 < len(parts) else "")
    return out


def rewrite_chapter(text: str, usfm: str, chapter: int, nestle: dict, sbl: dict) -> str:
    split = re.search(r"(?m)^\[\^", text)
    if not split:
        return text
    body = text[: split.start()]
    notes: dict[str, str] = {}
    order: list[str] = []
    for line in text[split.start() :].splitlines():
        match = NOTE_DEF.match(line)
        if not match:
            continue
        order.append(match.group(1))
        notes[match.group(1)] = match.group(2)
    verses = verse_words(body)
    drop: set[str] = set()
    seen: dict[tuple[str, str], str] = {}
    for ident in order:
        note = notes[ident]
        parts = ident.split("_")
        if len(parts) < 4 or parts[0] != usfm or int(parts[1]) != chapter:
            continue
        verse = int(parts[2])
        key = (usfm, chapter, verse)
        updated = rewrite_note(note, verses.get(verse, []), nestle.get(key, []), sbl.get(key, []))
        if updated and (MARKS.search(updated) or re.search(r"(?<!\*)\*(?!\*)", updated)):
            raise SystemExit(f"{usfm} {chapter}:{verse} still has a mark: {updated}")
        if not updated:
            drop.add(ident)
            continue
        verse_key = "_".join(parts[:3])
        if (verse_key, updated) in seen:
            drop.add(ident)
            continue
        seen[(verse_key, updated)] = ident
        notes[ident] = updated
    for ident in drop:
        body = body.replace(f"[^{ident}]", "")
        notes.pop(ident, None)
    body = re.sub(r" {2,}", " ", body)
    kept = [ident for ident in order if ident in notes]
    block = "\n".join(f"[^{ident}]: {notes[ident]}" for ident in kept)
    from build_canon import assign_chapter_letters
    text = body.rstrip() + ("\n\n" + block + "\n" if block else "\n")
    return assign_chapter_letters(text)


def apply_tree(canon: Path = CANON) -> int:
    nestle = load_nestle()
    sbl = load_sbl()
    changed = 0
    for path in sorted(canon.rglob("*.md")):
        if not NT_BOOK.match(path.parent.name[:2]):
            continue
        usfm = path.parent.name.split("-", 1)[1]
        chapter = int(path.stem)
        text = path.read_text(encoding="utf-8")
        updated = rewrite_chapter(text, usfm, chapter, nestle, sbl)
        if updated != text:
            path.write_text(updated, encoding="utf-8")
            changed += 1
    return changed


def main() -> int:
    changed = apply_tree()
    print(f"plain notes {changed}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
