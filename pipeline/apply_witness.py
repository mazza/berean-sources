#!/usr/bin/env python3
"""Move edition marks into the notes, and record what Nestle 1904 does.

``build_canon.py`` calls this after ``apply_less_exotic.py``. The marks
``‹ ›``, ``« »``, ``〈 〉`` and ``⧼ ⧽`` leave the reading. The word stays.
A note keeps the mark. Where the reading and Nestle 1904 differ, and no
note already says what Nestle does, the note gains that clause.

The Nestle words are ``pipeline/nestle1904.tsv``, taken from the public-domain
1904 text. A final nu that is the only difference is spelling, not a note.

A few Berean sentences name Westcott-Hort, Scrivener, Stephanus, or
Robinson-Pierpont 2018 for a phrase that public text does not have.
``correct_checked_notes`` rewrites those sentences from that text.
"""

from __future__ import annotations

import difflib
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from books import note_letter  # noqa: E402
from build_canon import assign_chapter_letters  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CANON = ROOT / "canon"
NESTLE = Path(__file__).resolve().parent / "nestle1904.tsv"
XML_DIR = ROOT / "tmp" / "sources" / "Nestle1904" / "xml"
NT_BOOK = re.compile(r"4[1-9]|[5-6][0-9]")
GREEK = re.compile(r"[\u0370-\u03FF\u1F00-\u1FFF]+")
APOSTROPHE = str.maketrans({
    "'": "",
    "’": "",
    "ʼ": "",
    "᾿": "",
    "᾽": "",
    "̓": "",
    "̔": "",
    "ʹ": "",
})
SIGIL = re.compile(
    r"‹([^‹›\n\[\]]+)›|«([^«»\n\[\]]+)»|〈([^〈〉\n\[\]]+)〉|⧼([^⧼⧽\n\[\]]+)⧽"
)
SPAN = re.compile(r"‹([\s\S]*?)›|«([\s\S]*?)»|〈([\s\S]*?)〉|⧼([\s\S]*?)⧽")
ORPHAN = re.compile(r"[‹›«»〈〉⧼⧽]")
NOTE_DEF = re.compile(r"^\[\^([^\]]+)\]:\s*(.*)$")
CALL = re.compile(r"\[\^([0-9A-Z]+_\d+_\d+_[a-z]+)\](?!:)")
KINDS = ("sbl", "order", "ne", "byz")
MARK = {"sbl": "‹SBL›", "order": "«", "ne": "〈NE〉", "byz": "⧼BYZ⧽"}
# Checked against the public text of the named edition. The reading line
# stays as the less-exotic step left it. Only the sentence that names the
# wrong edition changes. Each old string occurs once.
CORRECTIONS = (
    (
        "BYZ and TR εὐλογεῖτε τοὺς καταρωμένους ὑμᾶς, καλῶς ποιεῖτε τοῖς μισοῦσιν ὑμᾶς, καὶ προσεύχεσθε ὑπὲρ τῶν ἐπηρεαζόντων ὑμᾶς, καὶ διωκόντων ὑμᾶς·",
        "BYZ εὐλογεῖτε τοὺς καταρωμένους ὑμᾶς, καλῶς ποιεῖτε τοῖς μισοῦσιν ὑμᾶς, καὶ προσεύχεσθε ὑπὲρ τῶν ἐπηρεαζόντων ὑμᾶς, καὶ διωκόντων ὑμᾶς. TR reads the same, with τοὺς μισοῦντας in place of τοῖς μισοῦσιν.",
    ),
    (
        "SBL and TR ἄγγελοι θεοῦ; BYZ ἄγγελοι τοῦ θεοῦ",
        "SBL ἄγγελοι θεοῦ; BYZ and TR ἄγγελοι τοῦ θεοῦ",
    ),
    (
        "NE and WH Ἡλεὶ Ἡλεὶ",
        "NE Ἡλεὶ Ἡλεὶ; WH ἐλωὶ ἐλωί",
    ),
    (
        "SBL, BYZ and Tischendorf Ἰδοὺ ἄνδρες ζητοῦντές σε",
        "SBL and Tischendorf Ἰδοὺ ἄνδρες ζητοῦντές σε; BYZ Ἰδοὺ ἄνδρες ζητοῦσιν σε",
    ),
    (
        "BYZ and TR έγει κύριος ὁ ποιῶν ταῦτα πάντα 18 Γνωστὰ ἀπ’ αἰῶνός ἐστιν τῷ θεῷ πάντα τὰ ἔργα αὐτοῦ.",
        "BYZ and TR end verse 17 with λέγει κύριος ὁ ποιῶν ταῦτα πάντα, and read verse 18 as Γνωστὰ ἀπ’ αἰῶνός ἐστιν τῷ θεῷ πάντα τὰ ἔργα αὐτοῦ.",
    ),
    (
        "NE, BYZ, and TR Κλαῦδα",
        "NE Κλαῦδα; BYZ and TR Κλαύδην",
    ),
    (
        "SBL, NE, BYZ, and TR καυθήσομαι",
        "SBL and NE καυθήσομαι; BYZ and TR καυθήσωμαι",
    ),
    (
        "BYZ and TR τὸ ὑπὲρ ὑμῶν κλώμενον. NE reads ὑμῶν.",
        "BYZ and TR τὸ ὑπὲρ ὑμῶν κλώμενον.",
    ),
    (
        "WH and BYZ τοῦ Κυρίου Ἰησοῦ Χριστοῦ; TR τοῦ Κυρίου ημῶν Ἰησοῦ Χριστοῦ",
        "BYZ τοῦ Κυρίου Ἰησοῦ Χριστοῦ. TR τοῦ Κυρίου ἡμῶν Ἰησοῦ Χριστοῦ. WH does not include Χριστοῦ",
    ),
    (
        "SBL, WH, NE, and TR do not include ἁγίων",
        "SBL, NE, and TR do not include ἁγίων. WH reads μετὰ τῶν ἁγίων. BYZ reads πάντων τῶν ἁγίων.",
    ),
)

XML_BOOKS = [
    ("MAT", "01-matthew.xml"),
    ("MRK", "02-mark.xml"),
    ("LUK", "03-luke.xml"),
    ("JHN", "04-john.xml"),
    ("ACT", "05-acts.xml"),
    ("ROM", "06-romans.xml"),
    ("1CO", "07-1corinthians.xml"),
    ("2CO", "08-2corinthians.xml"),
    ("GAL", "09-galatians.xml"),
    ("EPH", "10-ephesians.xml"),
    ("PHP", "11-philippians.xml"),
    ("COL", "12-colossians.xml"),
    ("1TH", "13-1thessalonians.xml"),
    ("2TH", "14-2thessalonians.xml"),
    ("1TI", "15-1timothy.xml"),
    ("2TI", "16-2timothy.xml"),
    ("TIT", "17-titus.xml"),
    ("PHM", "18-philemon.xml"),
    ("HEB", "19-hebrews.xml"),
    ("JAS", "20-james.xml"),
    ("1PE", "21-1peter.xml"),
    ("2PE", "22-2peter.xml"),
    ("1JN", "23-1john.xml"),
    ("2JN", "24-2john.xml"),
    ("3JN", "25-3john.xml"),
    ("JUD", "26-jude.xml"),
    ("REV", "27-revelation.xml"),
]


def fold(word: str) -> str:
    word = unicodedata.normalize("NFD", word).translate(APOSTROPHE)
    word = "".join(ch for ch in word if unicodedata.category(ch) != "Mn")
    return word.replace("ς", "σ").lower()


def surface_words(text: str) -> list[str]:
    text = SIGIL.sub(lambda m: next(g for g in m.groups() if g), text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\[\^[^\]]+\]", " ", text)
    text = re.sub(r"\*\*\d+\*\*", " ", text)
    return GREEK.findall(text)


def folded(text: str) -> list[str]:
    return [fold(word) for word in surface_words(text) if fold(word)]


def movable_nu(a: str, b: str) -> bool:
    return a.rstrip("ν") == b.rstrip("ν") and abs(len(a) - len(b)) <= 1


def write_nestle_tsv(xml_dir: Path = XML_DIR, dest: Path = NESTLE) -> None:
    lines = [
        "# Nestle 1904, public domain. One verse, words only.",
        "# Source: biblicalhumanities/Nestle1904 xml.",
    ]
    for usfm, name in XML_BOOKS:
        root = ET.parse(xml_dir / name).getroot()
        verse = None
        bucket: list[str] = []

        def store() -> None:
            if verse is not None and bucket:
                lines.append(f"{usfm}\t{verse[0]}\t{verse[1]}\t{' '.join(bucket)}")

        for el in root.iter():
            tag = el.tag.split("}")[-1]
            if tag == "milestone" and el.attrib.get("unit") == "verse":
                store()
                parts = el.attrib.get("id", "").split(".")
                verse = (int(parts[-2]), int(parts[-1]))
                bucket = []
            elif tag == "w" and el.text and verse is not None and fold(el.text):
                bucket.append(el.text)
        store()
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_nestle(path: Path = NESTLE) -> dict[tuple[str, int, int], list[str]]:
    if not path.is_file():
        if not XML_DIR.is_dir():
            raise SystemExit(f"missing {path}")
        write_nestle_tsv()
    out: dict[tuple[str, int, int], list[str]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        usfm, chapter, verse, text = line.split("\t", 3)
        out[(usfm, int(chapter), int(verse))] = [word for word in text.split() if fold(word)]
    return out


def _has_phrase(note: str, phrase: list[str]) -> bool:
    if not phrase:
        return True
    blob = " ".join(phrase)
    return f" {blob} " in f" {' '.join(folded(note))} "


# A single καί or αὐτοῖς at the edge of the next verse is usually a
# different occurrence, not a verse number that moved.
_BOUNDARY_SHORT = {
    "και", "δε", "τε", "γαρ", "ουν", "αλλα", "μη", "ου", "ουκ", "ουχ",
    "ο", "η", "το", "τον", "την", "του", "της", "των", "τω",
    "αυτος", "αυτον", "αυτου", "αυτη", "αυτην", "αυτοις", "αυταις",
    "θεος", "θεου", "θεον", "θεω",
}


def _same_spelling(left: list[str], right: list[str]) -> bool:
    """Folded words match. One extra nu, as in Ἰωάννης and Ἰωάνης, still matches."""
    if len(left) != len(right):
        return False
    for a, b in zip(left, right):
        if a == b or a.replace("νν", "ν") == b.replace("νν", "ν"):
            continue
        return False
    return True


def _edge_word(word: str) -> bool:
    """A conjunction the diff can slide to either side of an omission."""
    return fold(word) == "και" or word in {"ἢ", "ἤ"}


def _trim_edge(words: list[str]) -> list[str]:
    out = list(words)
    if len(out) >= 2 and _edge_word(out[0]):
        out = out[1:]
    if len(out) >= 2 and _edge_word(out[-1]):
        out = out[:-1]
    return out


def _omission_already_noted(texts, quoted: list[str]) -> bool:
    """The same words are already named, apart from a καί or ἢ the diff slid."""
    trimmed = _trim_edge(quoted)
    if len(trimmed) == len(quoted) or not trimmed:
        return False
    wanted = [fold(word) for word in trimmed]
    return any(_ne_lacks(text, wanted) for text in texts)


def _moved_verse(
    nestle: dict, usfm: str, chapter: int, verse: int, words: list[str]
) -> int | None:
    """The verse where Nestle prints this phrase, when only the number moved."""
    folded = [fold(word) for word in words if fold(word)]
    if not folded:
        return None
    if len(folded) == 1 and (
        len(folded[0]) < 8 or folded[0] in _BOUNDARY_SHORT
    ):
        return None
    width = len(folded)
    for delta in (-1, 1):
        other = nestle.get((usfm, chapter, verse + delta))
        if not other:
            continue
        edge = [fold(word) for word in other]
        piece = edge[-width:] if delta < 0 else edge[:width]
        if _same_spelling(piece, folded):
            return verse + delta
    return None


def _paragraph_between(chunk: str, words: list[str]) -> bool:
    """True when a blank line falls inside this sequence of words.

    Consecutive surface words can still be two readings. Revelation 22:21
    keeps ἁγίων and Ἀμήν on opposite sides of a paragraph, and each already
    has its own note.
    """
    pos = 0
    start = None
    end = None
    for word in words:
        pattern = re.compile(
            rf"(?<![\u0370-\u03FF\u1F00-\u1FFF]){re.escape(word)}"
            rf"(?![\u0370-\u03FF\u1F00-\u1FFF])"
        )
        match = pattern.search(chunk, pos)
        if match is None:
            return False
        if start is None:
            start = match.start()
        end = match.end()
        pos = match.end()
    return start is not None and end is not None and "\n\n" in chunk[start:end]


def _ne_clause(kind: str, surface: list[str]) -> str:
    text = " ".join(surface)
    if kind == "insert":
        return f"NE does not include {text}."
    if kind == "delete":
        return f"NE includes {text}."
    return f"NE reads {text}."


# The star says NA and SBL agree. The public SBL text has another word here.
SBL_LACKS = {
    ("JHN", 7, 53, "ἐπορεύθησαν"),
    ("JHN", 8, 3, "ἐπὶ"),
    ("JHN", 8, 4, "κατείληπται"),
    ("JHN", 8, 4, "αὐτοφώρῳ"),
    ("JHN", 8, 5, "Μωϋσῆς"),
    ("JHN", 8, 5, "λιθάζειν"),
    ("JHN", 8, 6, "κατέγραφεν"),
    ("JHN", 8, 10, "Γύναι"),
}
SPELLING_LEAD = re.compile(
    r"^BGB marks a spelling updated from Nestle where NA and SBL agree: (.+?)\*\.\s*(.*)$",
    re.S,
)


def _nestle_token(nestle_words: list[str], body_words: list[str], index: int) -> str | None:
    """The Nestle word aligned with this body word, when the slot is one word."""
    left = [fold(word) for word in nestle_words]
    right = [fold(word) for word in body_words]
    matcher = difflib.SequenceMatcher(a=left, b=right, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if not j1 <= index < j2:
            continue
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            return nestle_words[i1 + (index - j1)]
        return None
    return None


def reconcile_spelling(body: str, notes: dict[str, str], usfm: str, chapter: int, nestle: dict) -> str:
    """Drop a star note that does not mark a real difference from Nestle 1904.

    A word spelled as Nestle spells it is not an update. A word the public
    SBL text does not have is not described as an SBL spelling. A breathing
    or accent that Nestle prints differently is named in the note.
    """
    drop: list[str] = []
    for ident, text in list(notes.items()):
        match = SPELLING_LEAD.match(text.strip())
        if not match:
            continue
        quoted, rest = match.group(1), match.group(2).strip()
        parts = ident.split("_")
        if len(parts) < 4 or parts[0] != usfm or int(parts[1]) != chapter:
            continue
        verse = int(parts[2])
        call = f"[^{ident}]"
        at = body.find(call)
        if at < 0:
            continue
        head = body[:at]
        markers = list(re.finditer(r"\*\*(\d+)\*\*", head))
        if not markers:
            continue
        start = markers[-1].start()
        tail = body[at + len(call):]
        nxt = re.search(r"\*\*\d+\*\*", tail)
        end = at + len(call) + (nxt.start() if nxt else len(tail))
        before = surface_words(body[start:at])
        chunk_words = surface_words(body[start:end])
        if not before or len(before) > len(chunk_words):
            continue
        index = len(before) - 1
        word = before[-1]
        twin = _nestle_token(nestle.get((usfm, chapter, verse), []), chunk_words, index)
        if twin is not None and unicodedata.normalize("NFC", twin) == unicodedata.normalize("NFC", word):
            drop.append(ident)
            continue
        if twin is not None and (
            fold(twin) == fold(word) or movable_nu(fold(twin), fold(word))
        ):
            # The aligned Nestle word differs by accent or by a nu.
            # ἀγαπῶν / ἀγαπῶ is the second case and is not the same form.
            clause = f"NE reads {twin}."
            if clause not in text:
                rest = f"{rest} {clause}".strip() if rest else clause
        key = (usfm, chapter, verse, unicodedata.normalize("NFC", quoted))
        if key in SBL_LACKS:
            lead = f"BGB marks a starred spelling: {quoted}*."
            notes[ident] = f"{lead} {rest}".strip() if rest else lead
            continue
        if twin is None:
            # The same spelling stands somewhere else in the verse. The star
            # is not an omission, and "NE does not include" would be false.
            if any(fold(token) == fold(word) for token in nestle.get((usfm, chapter, verse), [])):
                if rest:
                    notes[ident] = rest
                else:
                    drop.append(ident)
                continue
            if rest:
                notes[ident] = rest
            else:
                notes[ident] = f"NE does not include {quoted}."
            continue
        lead = f"BGB marks a spelling updated from Nestle where NA and SBL agree: {quoted}*."
        notes[ident] = f"{lead} {rest}".strip() if rest else lead
    for ident in drop:
        body = body.replace(f"[^{ident}]", "")
        notes.pop(ident, None)
    return body


def verse_notes(notes: dict[str, str], usfm: str, chapter: int, verse: int) -> dict[str, str]:
    prefix = re.compile(rf"^{usfm}_{chapter}_{verse}_[a-z]+$")
    return {ident: text for ident, text in notes.items() if prefix.match(ident)}


def _clauses(text: str) -> list[str]:
    parts = re.split(r"\s*;\s*|(?<=\.)\s+", text)
    return [part.strip(" .") for part in parts if part.strip(" .")]


def _ne_lacks(clause: str, phrase: list[str]) -> bool:
    """The clause says Nestle does not have this phrase."""
    if not _has_phrase(clause, phrase):
        return False
    split = re.split(r"\b(?:do(?:es)? not include|omit(?:s)?)\b", clause, maxsplit=1)
    if len(split) == 1:
        return False
    head = split[0]
    return "Nestle 1904" in head or re.search(r"\bNE\b", head) is not None


def _ne_has(clause: str, phrase: list[str]) -> bool:
    """The clause says Nestle has this phrase."""
    if not _has_phrase(clause, phrase):
        return False
    if re.search(r"\b(?:do(?:es)? not include|omit(?:s)?)\b", clause):
        return False
    if (
        "NE reads" in clause
        or "NE includes" in clause
        or "Nestle 1904 reads" in clause
        or "Nestle 1904 includes" in clause
        or "〈NE〉" in clause
    ):
        return True
    head = GREEK.split(clause, maxsplit=1)[0]
    return "Nestle 1904" in head or re.search(r"\bNE\b", head) is not None


def _recorded(text: str, kind: str, phrase: list[str]) -> bool:
    """An NE clause covers only the Greek in that same clause."""
    for clause in _clauses(text):
        if kind == "insert" and _ne_lacks(clause, phrase):
            return True
        if kind in {"delete", "replace"} and _ne_has(clause, phrase):
            return True
    return False


def correct_checked_notes(notes: dict[str, str]) -> None:
    for ident, text in list(notes.items()):
        updated = text
        for old, new in CORRECTIONS:
            if old in updated:
                updated = updated.replace(old, new, 1)
        if updated != text:
            notes[ident] = updated


def _opcodes(nestle_words: list[str], body_words: list[str]):
    left = [fold(word) for word in nestle_words]
    right = [fold(word) for word in body_words]
    sm = difflib.SequenceMatcher(a=left, b=right, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        if (
            tag == "replace"
            and i2 - i1 == 1
            and j2 - j1 == 1
            and movable_nu(left[i1], right[j1])
        ):
            continue
        yield tag, nestle_words[i1:i2], body_words[j1:j2], i1, i2


def unwrap_spans(chunk: str) -> str:
    """Drop a mark that already contains a footnote. The note stays."""

    def repl(match: re.Match[str]) -> str:
        inner = next(group for group in match.groups() if group is not None)
        if "[^" not in inner and "\n" not in inner:
            return match.group(0)
        return re.sub(r"\[\^[^\]]+\]", lambda call: "\x00" + call.group(0), inner)

    chunk = SPAN.sub(repl, chunk)
    return chunk.replace("\x00", "")


def strip_sigla(chunk: str, usfm: str, chapter: int, verse: int, notes: dict[str, str], serial: list[int]) -> str:
    def repl(match: re.Match[str]) -> str:
        kind = KINDS[next(i for i, group in enumerate(match.groups()) if group is not None)]
        inner = match.group(KINDS.index(kind) + 1)
        words = surface_words(inner)
        if kind == "order":
            # The word-order note already quotes the guillemets.
            return inner
        if not words:
            return inner
        # Guillemets around every word of the verse do not name a reading.
        if kind == "sbl" and folded(inner) == folded(re.sub(r"[‹›]", "", chunk)):
            return inner
        for text in verse_notes(notes, usfm, chapter, verse).values():
            if _has_phrase(text, folded(inner)):
                return inner
        serial[0] += 1
        ident = f"{usfm}_{chapter}_{verse}_{note_letter(400 + serial[0])}"
        label = MARK[kind]
        notes[ident] = f"{label} {inner.strip()}."
        return f"{inner}[^{ident}]"

    previous = None
    while previous != chunk:
        previous = chunk
        chunk = SIGIL.sub(repl, chunk)
    return chunk


def add_nestle(chunk: str, usfm: str, chapter: int, verse: int, nestle: dict, notes: dict[str, str], serial: list[int]) -> str:
    body_words = surface_words(chunk)
    nestle_words = nestle.get((usfm, chapter, verse))
    here = verse_notes(notes, usfm, chapter, verse)
    clauses: list[str] = []
    if nestle_words is None:
        if body_words and not any(
            (
                "NE does not include" in text or "Nestle 1904 does not include" in text
            )
            and _has_phrase(text, folded(chunk))
            for text in here.values()
        ):
            moved = _moved_verse(nestle, usfm, chapter, verse, body_words)
            if moved:
                clauses.append(f"NE has these words in verse {moved}.")
            else:
                clauses.append(_ne_clause("insert", body_words))
    else:
        ne_count: dict[str, int] = {}
        for word in nestle_words:
            key = fold(word)
            ne_count[key] = ne_count.get(key, 0) + 1
        for tag, old, new, i1, i2 in _opcodes(nestle_words, body_words):
            if tag == "insert":
                kind, quoted = "insert", new
            elif tag == "delete":
                kind, quoted = "delete", old
            else:
                kind, quoted = "replace", old
            quoted = [word for word in quoted if fold(word)]
            if not quoted:
                continue
            folded_quoted = [fold(word) for word in quoted]
            if kind == "insert" and len(folded_quoted) == 1 and len(folded_quoted[0]) == 1:
                # An elided δέ shows up as δ. "NE does not include δ" is not a reading.
                continue
            # A phrase Nestle lacks is named whole. A later καί does not
            # shorten it. A single repeated word still uses Nestle's window.
            if (
                tag == "insert"
                and len(quoted) < 2
                and any(ne_count.get(fold(word), 0) for word in quoted)
            ):
                # A word of the addition also stands elsewhere. Name the words
                # that do not, when that run is the addition. Otherwise name
                # Nestle's sequence, so the note does not say Nestle lacks a
                # word it has.
                absent_run: list[str] = []
                run: list[str] = []
                for word in quoted:
                    if ne_count.get(fold(word), 0):
                        if len(run) > len(absent_run):
                            absent_run = run
                        run = []
                    else:
                        run.append(word)
                if len(run) > len(absent_run):
                    absent_run = run
                if absent_run and (len(absent_run) == len(quoted) or len(absent_run) >= 2):
                    kind, quoted = "insert", absent_run
                    folded_quoted = [fold(word) for word in quoted]
                else:
                    window = nestle_words[max(0, i1 - 1) : i1 + 1] or nestle_words[i1 : i1 + 2]
                    if not window:
                        continue
                    kind, quoted = "replace", window
                    folded_quoted = [fold(word) for word in quoted]
            if kind == "insert" and len(quoted) >= 2 and _paragraph_between(chunk, quoted):
                continue
            if kind == "insert" and _omission_already_noted(here.values(), quoted):
                continue
            if any(_recorded(text, kind, folded_quoted) for text in here.values()):
                continue
            # A note that already quotes the words can take the Nestle clause.
            host = next(
                (ident for ident, text in here.items() if _has_phrase(text, folded_quoted)),
                None,
            )
            moved = (
                _moved_verse(nestle, usfm, chapter, verse, quoted)
                if kind == "insert"
                else None
            )
            if moved and host and f"verse {moved}" in notes[host]:
                if "NE does too." not in notes[host]:
                    base = notes[host].rstrip()
                    if base and not base.endswith("."):
                        base += "."
                    notes[host] = f"{base} NE does too."
                continue
            if moved:
                if len(quoted) == 1:
                    clause = f"NE has this word in verse {moved}."
                else:
                    clause = f"NE has these words in verse {moved}."
            else:
                clause = _ne_clause(kind, quoted)
            if host and clause not in notes[host]:
                base = notes[host].rstrip()
                if base and not base.endswith("."):
                    base += "."
                notes[host] = f"{base} {clause}"
                continue
            clauses.append(clause)
    if not clauses:
        return chunk
    serial[0] += 1
    ident = f"{usfm}_{chapter}_{verse}_{note_letter(700 + serial[0])}"
    # One note per verse for whatever Nestle does that no note yet records.
    unique: list[str] = []
    for clause in clauses:
        if clause not in unique:
            unique.append(clause)
    notes[ident] = " ".join(unique)
    line, _, rest = chunk.partition("\n")
    return f"{line.rstrip()}[^{ident}]" + (("\n" + rest) if rest else "")


def rewrite(text: str, usfm: str, chapter: int, nestle: dict) -> str:
    split = re.search(r"(?m)^\[\^", text)
    body = text[: split.start()] if split else text
    defs = text[split.start():] if split else ""
    notes: dict[str, str] = {}
    for line in defs.splitlines():
        match = NOTE_DEF.match(line)
        if match:
            notes[match.group(1)] = match.group(2)
    correct_checked_notes(notes)
    serial = [0]
    bracket_verses: list[int] = []
    parts = re.split(r"(\*\*\d+\*\*)", body)
    out: list[str] = [parts[0]]
    index = 1
    while index < len(parts):
        marker = parts[index]
        chunk = parts[index + 1] if index + 1 < len(parts) else ""
        verse = int(marker.strip("*"))
        chunk = unwrap_spans(chunk)
        chunk = strip_sigla(chunk, usfm, chapter, verse, notes, serial)
        chunk = add_nestle(chunk, usfm, chapter, verse, nestle, notes, serial)
        if "«" in chunk or "»" in chunk:
            bracket_verses.append(verse)
        chunk = ORPHAN.sub("", chunk)
        out.append(marker)
        out.append(chunk)
        index += 2
    body = "".join(out)
    if bracket_verses:
        serial[0] += 1
        start, end = bracket_verses[0], bracket_verses[-1]
        ident = f"{usfm}_{chapter}_{start}_{note_letter(800 + serial[0])}"
        if usfm == "MRK" and chapter == 16 and start == 9 and end == 20:
            # The only «» that is not a word-order mark. It encloses the
            # longer ending. The words stay in the line.
            notes[ident] = "BGB encloses the longer ending, verses 9 through 20, in «»."
        else:
            span = f"verse {start}" if start == end else f"verse {start} through {end}"
            notes[ident] = f"BGB marks «» in {span}."
        body = body.replace(f"**{start}**", f"**{start}**[^{ident}]", 1)
    body = reconcile_spelling(body, notes, usfm, chapter, nestle)
    seen: list[str] = []
    for match in CALL.finditer(body):
        ident = match.group(1)
        if ident not in seen:
            seen.append(ident)
    missing = [ident for ident in seen if ident not in notes]
    if missing:
        raise SystemExit(f"{usfm} {chapter}: note without a definition: {missing[0]}")
    block = "\n".join(f"[^{ident}]: {notes[ident]}" for ident in seen)
    joined = body.rstrip() + ("\n\n" + block + "\n" if block else "\n")
    return assign_chapter_letters(joined)


def apply_tree(canon: Path = CANON) -> int:
    nestle = load_nestle()
    changed = 0
    for path in sorted(canon.rglob("*.md")):
        if not NT_BOOK.match(path.parent.name[:2]):
            continue
        usfm = path.parent.name.split("-", 1)[1]
        chapter = int(path.stem)
        text = path.read_text(encoding="utf-8")
        updated = rewrite(text, usfm, chapter, nestle)
        if updated != text:
            path.write_text(updated, encoding="utf-8")
            changed += 1
    return changed


def main() -> int:
    if "--write-nestle" in sys.argv:
        write_nestle_tsv()
        print(f"wrote {NESTLE}", file=sys.stderr)
        return 0
    changed = apply_tree()
    print(f"witness chapters {changed}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
