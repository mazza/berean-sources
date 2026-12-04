#!/usr/bin/env python3
"""Split the prepared Berean continuous Markdown into one file per chapter.

Reads prepared/hebrew-ot.md and prepared/greek-nt.md. Those files are
written by the extraction scripts from archive/bsb_tables.tsv and
archive/bgb.docx. This script does not edit those files and does not
edit a Hebrew word. After the chapters are written it calls
apply_less_exotic.py, which may move a Byzantine or Textus Receptus
reading quoted in a Greek footnote into the line, and then
apply_red_speech.py, which keeps a red span inside one verse and
leaves the narrator's asides outside it, and apply_psalm_superscription.py,
which sets a psalm dedication as an italic heading before verse 1. Running this script
again repeats those steps from prepared/. It also:

- puts each chapter in canon/NN-BBB/CC.md
- turns a Berean section heading into a Markdown heading, with the
  parallel reference as a subtitle ``#### (John 1:1–5; Hebrews 11:1–3)``
- rewrites footnote ids from the English book slug to the USFM code
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from books import BOOKS, BY_CHAPTER_NAME, BY_SLUG, chapter_filename, note_letter  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CANON = ROOT / "canon"
SOURCES = (
    ROOT / "prepared" / "hebrew-ot.md",
    ROOT / "prepared" / "greek-nt.md",
)
EDITION = "berean"
FN_RE = re.compile(r"\[\^((?:[A-Za-z0-9]+_)*)(\d+)_(\d+)_([a-z]+)\]")
# Romans 9:7 calls the same cross-reference twice, with nothing between the calls.
REPEATED_CALL = re.compile(r"(\[\^[^\]]+\])\1+")
DEF_RE = re.compile(
    r"^\[\^((?:[A-Za-z0-9]+_)*)(\d+)_(\d+)_([a-z]+)\]:\s*(.*)$"
)
DEFINITIONS: dict[str, str] = {}
# Calls of these notes are removed. The notes explain an English rendering.
ENGLISH_NOTES: set[str] = set()
_TEXTUAL_NOTE = re.compile(
    r"^(?:BYZ\b|TR\b|NE\b|NA\b|SBL\b|WH\b|BGB\b|MT\b|LXX\b|DSS\b|SP\b|"
    r"GOC\b|ECM\b|Also attested|Some |Many |Most |Texts vary|The earliest|"
    r"Hebrew;|Cited in |See |cf\. )"
)
_CITATION = re.compile(
    r"^(?:[1-3] )?(?:Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|"
    r"Judges|Ruth|Samuel|Kings|Chronicles|Ezra|Nehemiah|Esther|Job|"
    r"Psalm|Psalms|Proverbs|Ecclesiastes|Song of Solomon|Isaiah|Jeremiah|"
    r"Lamentations|Ezekiel|Daniel|Hosea|Joel|Amos|Obadiah|Jonah|Micah|"
    r"Nahum|Habakkuk|Zephaniah|Haggai|Zechariah|Malachi|Matthew|Mark|Luke|"
    r"John|Acts|Romans|Corinthians|Galatians|Ephesians|Philippians|"
    r"Colossians|Thessalonians|Timothy|Titus|Philemon|Hebrews|James|Peter|"
    r"Jude|Revelation) \d+:\d+"
)


_BOOK = (
    r"(?:[1-3] )?(?:Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|"
    r"Judges|Ruth|Samuel|Kings|Chronicles|Ezra|Nehemiah|Esther|Job|"
    r"Psalm|Psalms|Proverbs|Ecclesiastes|Song of Solomon|Isaiah|Jeremiah|"
    r"Lamentations|Ezekiel|Daniel|Hosea|Joel|Amos|Obadiah|Jonah|Micah|"
    r"Nahum|Habakkuk|Zephaniah|Haggai|Zechariah|Malachi|Matthew|Mark|"
    r"Luke|John|Acts|Romans|Corinthians|Galatians|Ephesians|Philippians|"
    r"Colossians|Thessalonians|Timothy|Titus|Philemon|Hebrews|James|"
    r"Peter|Jude|Revelation|Esdras)"
)
_FIRST_REF = rf"{_BOOK} \d+(?::\d+(?:[-–]\d+)?)?(?:,\s*\d+(?::\d+(?:[-–]\d+)?)?)*"
_NEXT_REF = rf"(?:{_BOOK} )?\d+(?::\d+(?:[-–]\d+)?)?(?:,\s*\d+(?::\d+(?:[-–]\d+)?)?)*"
_REFS = re.compile(rf"^(?P<refs>{_FIRST_REF}(?:;\s*{_NEXT_REF})*)(?P<rest>.*)$")


def english_edition_note(text: str) -> bool:
    """True when the note explains the English edition, not the line.

    ``Or worm`` offers another English word for a Greek word that is already
    in the verse. A note that names another text, or cites a passage, stays.
    """
    text = text.strip()
    if text.startswith((
        "Some translators",
        "Most translators",
        "Some texts continue",
        "Some texts break",
        "MT; or ",
    )):
        return True
    # Jasher 88 is a modern book, not the book named in Joshua 10.
    if re.fullmatch(r"See Jasher \d+:\d+\.?", text):
        return True
    # The next verse already cites the parallel. Luke 17:35 cites the field
    # parallel, which belongs on verse 36.
    if text in {
        "See Mark 9:29.",
        "See Luke 19:10.",
        "See Isaiah 66:24, Mark 9:48.",
        "See Matthew 6:15.",
        "See Matthew 27:15 and Mark 15:6.",
        "See Matthew 24:40.",
    }:
        return True
    return not (_TEXTUAL_NOTE.match(text) or _CITATION.match(text))


# Readings whose Hebrew is already in this edition. A gloss is not turned
# back into Hebrew. LXX Greek is quoted from Swete in lxx_swete.tsv.
_OT_READINGS = {
    "Some Hebrew manuscripts <i>Abdon</i>; see Joshua 21:30.": (
        "Some MT manuscripts read עַבְדּוֹן. See Joshua 21:30."
    ),
    "Many Hebrew manuscripts (see also Psalm 18:10); most Hebrew manuscripts <i>He was seen</i>": (
        "Many MT manuscripts read וַיֵּדֶא. See Psalm 18:10. Most MT manuscripts read וַיֵּרָא."
    ),
    "Some Hebrew manuscripts; MT <i>Hilez</i>; parallel text at Joshua 21:15 <i>Holon</i>": (
        "MT reads חִילֵז. Joshua 21:15 reads חֹלֹן."
    ),
    "Some manuscripts omit this question.": (
        "Some manuscripts do not include הֲיַסְגִּרֻנִי בַעֲלֵי קְעִילָה בְיָדוֹ."
    ),
    "Some manuscripts <i>For this is like the waters of Noah</i>": (
        "Some manuscripts read כִּימֵי. MT reads כִּי־מֵי."
    ),
    "Job 38:3 and Job 40:7": "Quotes Job 38:3 and Job 40:7.",
}


_WITNESS_ORDER = (
    ("DSS", r"\bDSS\b"),
    ("SP", r"\bSP\b"),
    ("Syriac", r"\bSyriac\b"),
    ("Vulgate", r"\bVulgate\b"),
    ("Targum", r"\bTargum\b"),
    ("Arabic", r"\bArabic\b"),
)


def load_lxx_swete() -> dict[str, tuple[str, bool, bool]]:
    """Swete's Greek for an LXX note, keyed by the source footnote id.

    The Greek was read from Swete. ``absent`` means that Greek is what
    Swete prints where the English gloss is not in his text. ``omit``
    means Swete's text does not include the phrase.
    """
    path = Path(__file__).resolve().parent / "lxx_swete.tsv"
    table: dict[str, tuple[str, bool, bool]] = {}
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        if not line.strip():
            continue
        ident, greek, absent, omit = line.split("\t")
        if greek:
            table[ident] = (greek, absent == "1", omit == "1")
    return table


LXX_SWETE = load_lxx_swete()


def load_lxx_locus() -> dict[str, str]:
    """Swete's printed reference when it is not this edition's verse.

    The address is the verse number in Swete's text. A Hebrew number
    that Swete prints only in parentheses is not included.
    """
    path = Path(__file__).resolve().parent / "lxx_locus.tsv"
    table: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        if not line.strip():
            continue
        ident, ref = line.split("\t")
        table[ident] = ref
    return table


LXX_LOCUS = load_lxx_locus()


def apply_lxx_locus(text: str, ident: str) -> str:
    ref = LXX_LOCUS.get(ident)
    if not ref or not re.search(r"\bLXX\b", text):
        return text
    marked = f"LXX ({ref})"
    if marked in text:
        return text
    return re.sub(r"\bLXX\b", marked, text, count=1)


def _ensure_period(text: str) -> str:
    """Add a sentence period unless the italic already ends with one."""
    if re.search(r"[.?!](?:</i>)?\s*$", text):
        return text
    return text + "."


def _finish_clause(bit: str) -> str:
    bit = re.sub(r"\s+", " ", bit).strip(" ,;")
    if not bit:
        return ""
    if bit[0].islower():
        bit = bit[0].upper() + bit[1:]
    return bit if bit.endswith(".") else bit + "."


def _english_list(names: list[str]) -> str:
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + ", and " + names[-1]


def _scripture_ref(text: str) -> str:
    """The scripture reference at the start of ``text``.

    A witness name or the word ``and`` before the reference is skipped.
    The reference stops before a remark such as ``and similarly`` or
    ``and Syriac``.
    """
    text = re.sub(
        r"^(?:(?:LXX|SP|Syriac|Vulgate|DSS|Targum(?: Yonaton)?|"
        r"Arabic|Hebrew|MT|and|,)\s+)+",
        "",
        text.lstrip(),
        flags=re.I,
    )
    # ", and 34" is another verse. "and 1 Samuel" is the next book:
    # a bare number stops only when a capitalized name follows it.
    verse = re.match(
        r"(?i)((?:the total in )?verses?\s+\d+(?:[-–]\d+)?"
        r"(?:\s*(?:,|,?\s+and)\s+\d+(?:[-–]\d+)?(?!(?-i:\s+[A-Z][a-z])))*)",
        text,
    )
    if verse:
        ref = re.sub(r"\s+", " ", verse.group(1)).strip()
        rest = text[verse.end() :]
        more = re.match(
            rf"(?i)((?:\s*(?:,|,?\s+and)\s+{_BOOK}\s+\d+"
            rf"(?::\d+(?:[-–]\d+)?)?)*)",
            rest,
        )
        if more and more.group(1).strip():
            ref += re.sub(r"\s+", " ", more.group(1))
        return ref.strip(" ,")
    more = rf"(?:\s*(?:,|,?\s+and)\s+(?:{_BOOK}\s+)?\d+(?::\d+(?:[-–]\d+)?)?)*"
    book = re.match(rf"(?i)({_BOOK}\s+\d+(?::\d+(?:[-–]\d+)?)?{more})", text)
    if book:
        return re.sub(r"\s+", " ", book.group(1)).strip(" ,")
    return ""


def _citation_bits(plain: str) -> list[str]:
    found: list[str] = []
    cited = re.search(r"(?i)\bcited in\s+(.+?)(?:\.|$)", plain)
    if cited:
        found.append(_finish_clause("Cited in " + cited.group(1)))
    also = re.search(
        r"(?i)\balso in verses?\s+\d+(?:[-–]\d+)?"
        r"(?:\s*(?:,|,?\s+and)\s+\d+(?:[-–]\d+)?)*",
        plain,
    )
    if also:
        found.append(_finish_clause(also.group(0)))
    also_refs: list[str] = []
    also_at: int | None = None
    for match in re.finditer(r"(?i)\bsee(?: also)?\b", plain):
        ref = _scripture_ref(plain[match.end() :])
        if not ref or not re.search(r"\d", ref):
            continue
        if match.group(0).lower().endswith("also"):
            if also_at is None:
                also_at = len(found)
                found.append("")
            also_refs.append(ref)
            continue
        found.append(_finish_clause(f"See {ref}"))
    if also_refs and also_at is not None:
        found[also_at] = _finish_clause("See also " + _english_list(also_refs))
    parallel = re.search(r"(?i)parallel text at\s+([^.;]+)", plain)
    if parallel:
        found.append(_finish_clause("See " + parallel.group(1)))
    unique: list[str] = []
    for bit in found:
        if bit and bit not in unique:
            unique.append(bit)
    return unique


def _commentary_bits(plain: str) -> list[str]:
    found: list[str] = []
    note = re.search(r"Note that .+", plain)
    if note:
        found.append(_finish_clause(note.group(0)))
    probably = re.search(r"probably including [^.;]+", plain)
    if probably:
        found.append(_finish_clause(probably.group(0)))
    return [bit for bit in found if bit]


def lxx_note(text: str, greek: str, absent: bool, omit: bool) -> str:
    """Quote Swete and keep the cross-reference in English.

    SP, Syriac, Vulgate, and the other witnesses stay named. Their
    wording is not invented from the English gloss. When Swete does not
    have that gloss, only Swete's own Greek is quoted.
    """
    plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()
    if omit:
        head = f"LXX does not include {greek}."
        names: list[str] = []
    else:
        head = f"LXX reads {greek}."
        names = []
        if not absent:
            names = [
                label
                for label, pattern in _WITNESS_ORDER
                if re.search(pattern, plain)
            ]
    parts: list[str] = []
    listed = _english_list(names)
    # "Vulgate." before the Greek left it unclear which text that witness
    # follows. The name stays. No Latin or Syriac is invented.
    if listed and not omit:
        parts.append(f"LXX reads {greek} (similarly {listed}).")
    else:
        parts.append(head)
    parts.extend(_citation_bits(plain))
    parts.extend(_commentary_bits(plain))
    return " ".join(parts)


_FNV_SPAN = re.compile(r"<span\s+class=\|fnv\|>.*?</span>", re.I)
_TRANSLATOR_GLOSS = re.compile(
    r";\s*(?:some|many|most) translators\s*<i>.*?</i>",
    re.I,
)


def strip_leaked_note_markup(text: str) -> str:
    """Drop verse-number HTML the English edition left inside a note.

    ``<span class=|fnv|>18</span>`` is that edition's verse label, not
    part of the note. The English rendering wrapped around those labels
    goes with them. A cross-reference written before it stays.
    """
    if "fnv" not in text and "<span" not in text:
        return text
    text = _FNV_SPAN.sub("", text)
    text = re.sub(r"</?span[^>]*>", "", text, flags=re.I)
    text = _TRANSLATOR_GLOSS.sub("", text)
    text = re.sub(r"<i>\s*(?:\.\.\.)?\s*</i>", "", text)
    text = re.sub(r"\s+", " ", text).strip(" ;")
    return text


def polish_note(text: str, ident: str = "") -> str:
    """Keep cross-references in English and mark a source as a quotation.

    ``Cited in Romans 4:17`` stays. ``Isaiah 7:14`` becomes
    ``Quotes Isaiah 7:14.`` LXX Greek comes from Swete. Another witness
    is not given wording this edition does not have.
    """
    text = strip_leaked_note_markup(re.sub(r"\s+", " ", text.strip()))
    text = re.sub(r",(\s*</i>)", r"\1", text)
    lxx = LXX_SWETE.get(ident)
    if lxx is not None:
        greek, absent, omit = lxx
        text = lxx_note(text, greek, absent, omit)
    elif text in _OT_READINGS:
        text = _OT_READINGS[text]
    elif text.startswith(("Cited in ", "See ", "cf. ")):
        text = _ensure_period(text)
    else:
        match = _REFS.match(text)
        if match is not None:
            refs, rest = match.group("refs"), match.group("rest")
            if rest.startswith(".") or rest.startswith(";"):
                text = f"Quotes {refs}{rest}"
                if not text.endswith("."):
                    text += "."
            elif rest == "":
                text = f"Quotes {refs}."
    return apply_lxx_locus(text, ident)


def footnote_id(match: re.Match[str]) -> str:
    book = BY_SLUG.get(match.group(1).rstrip("_"))
    if book is None:
        raise SystemExit(f"unknown footnote book {match.group(1)!r}")
    return f"{book.usfm}_{match.group(2)}_{match.group(3)}_{match.group(4)}"
CHAPTER_RE = re.compile(r"^## (.+) (\d+)\s*$")
HEADING_RE = re.compile(r"^(#{3,4})\s+(.*)$")
TAG_RE = re.compile(r"</?span[^>]*>", re.I)
BR_RE = re.compile(r"<br\s*/?>", re.I)


def rewrite_ids(text: str) -> str:
    def call(match: re.Match[str]) -> str:
        ident = footnote_id(match)
        if ident in ENGLISH_NOTES:
            return ""
        return f"[^{ident}]"

    text = FN_RE.sub(call, text)
    text = re.sub(r" {2,}", " ", text)
    return REPEATED_CALL.sub(r"\1", text)


def clean_heading(line: str) -> list[str]:
    match = HEADING_RE.match(line)
    level, raw = match.group(1), match.group(2)
    body = TAG_RE.sub("", raw)
    body = BR_RE.sub("\n", body).replace("*", "")
    parts = [part.strip() for part in body.split("\n") if part.strip()]
    title = parts[0]
    out = [f"{level} {title}", ""]
    if len(parts) > 1:
        parallel = parts[1].strip()
        if parallel.startswith("(") and parallel.endswith(")"):
            parallel = parallel[1:-1].strip()
        out.extend([f"#### ({parallel})", ""])
    return out


def record_definition(defined: re.Match[str]) -> None:
    ident = footnote_id(defined)
    note = defined.group(5)
    if english_edition_note(note):
        ENGLISH_NOTES.add(ident)
        return
    DEFINITIONS[ident] = polish_note(note, ident)


def chapters_of(text: str) -> list[tuple[object, int, list[str]]]:
    found: list[tuple[object, int, list[str]]] = []
    book = None
    number = None
    buf: list[str] = []

    def flush() -> None:
        nonlocal buf
        if book is None or number is None:
            buf = []
            return
        while buf and not buf[0].strip():
            buf.pop(0)
        while buf and not buf[-1].strip():
            buf.pop()
        # Definitions sit after the verses, so the English notes are known
        # only once the chapter is complete.
        buf = [rewrite_ids(line) for line in buf]
        found.append((book, number, buf))
        buf = []

    for raw in text.splitlines():
        if raw.startswith("# "):
            flush()
            book = BY_CHAPTER_NAME[raw[2:].strip()]
            number = None
            continue
        chapter = CHAPTER_RE.match(raw)
        if chapter:
            flush()
            name, num = chapter.group(1), int(chapter.group(2))
            if book is None or name != book.chapter_name:
                raise SystemExit(f"chapter heading {raw!r} outside {book}")
            number = num
            continue
        if number is None:
            defined = DEF_RE.match(raw)
            if defined:
                record_definition(defined)
            continue
        defined = DEF_RE.match(raw)
        if defined:
            record_definition(defined)
            continue
        if raw.startswith("### ") or raw.startswith("#### "):
            buf.extend(clean_heading(raw))
        else:
            buf.append(raw)
    flush()
    return found


def drop_english_calls(text: str) -> str:
    """Remove a call whose definition was set aside as an English gloss.

    The id is already the published form. ``rewrite_ids`` has run.
    """
    def call(match: re.Match[str]) -> str:
        if match.group(1) in ENGLISH_NOTES:
            return ""
        return match.group(0)

    text = re.sub(r"\[\^([0-9A-Z]+_\d+_\d+_[a-z]+)\]", call, text)
    return re.sub(r" {2,}", " ", text)


def render(book, number: int, body: list[str]) -> str:
    # A definition at the end of the source is known only after every
    # chapter has been split. Drop its call here, before the notes are listed.
    body = [drop_english_calls(line) for line in body]
    lines = [
        "<!--",
        f"edition: {EDITION}",
        f"book: {book.folder}",
        f"chapter: {number}",
        f"lang: {book.lang}",
        "-->",
        "",
        f"## {book.chapter_name} {number}",
        "",
        *body,
    ]
    seen: list[str] = []
    for match in re.finditer(r"\[\^([0-9A-Z]+_\d+_\d+_[a-z]+)\]", "\n".join(body)):
        ident = match.group(1)
        if ident not in seen:
            seen.append(ident)
    if seen:
        lines.append("")
        for ident in seen:
            note = DEFINITIONS.get(ident)
            if note is None:
                raise SystemExit(f"missing footnote {ident}")
            lines.append(f"[^{ident}]: {note}")
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return assign_chapter_letters(text.rstrip() + "\n")


NOTE_ID_RE = re.compile(r"^([0-9A-Z]+)_(\d+)_(\d+)_[a-z]+$")
CALL_RE = re.compile(r"\[\^([0-9A-Z]+_\d+_\d+_[a-z]+)\](?!:)")
ANY_ID_RE = re.compile(r"\[\^([0-9A-Z]+_\d+_\d+_[a-z]+)\]")


def assign_chapter_letters(text: str) -> str:
    """Published ids use the chapter's note order, not the source letter.

    The verse stays the verse the call is attached to. A call that sits in
    a heading already carries the first verse of that section.
    """
    seen: list[str] = []
    for match in CALL_RE.finditer(text):
        ident = match.group(1)
        if ident not in seen:
            seen.append(ident)
    mapping: dict[str, str] = {}
    for index, ident in enumerate(seen):
        parsed = NOTE_ID_RE.match(ident)
        if not parsed:
            raise SystemExit(f"bad note id {ident}")
        mapping[ident] = (
            f"{parsed.group(1)}_{parsed.group(2)}_{parsed.group(3)}_"
            f"{note_letter(index)}"
        )

    def repl(match: re.Match[str]) -> str:
        ident = match.group(1)
        return f"[^{mapping.get(ident, ident)}]"

    return ANY_ID_RE.sub(repl, text)


def write_titles() -> None:
    front = ROOT / "front"
    front.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Book titles",
        "",
        "Berean publishes these English names. They are not written into the",
        "chapter files. `pipeline/build_bible.py --original` uses them.",
        "The reading index uses `Psalms` for the book Berean heads as `Psalm`.",
        "",
    ]
    for book in BOOKS:
        lines.extend([f"## {book.folder}", "", book.chapter_name, ""])
    (front / "titles.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_index() -> None:
    lines = [
        "# Canon",
        "",
        "Each number opens a chapter.",
        "",
    ]
    for book in BOOKS:
        folder = CANON / book.folder
        numbers = sorted(
            int(path.stem) for path in folder.glob("*.md") if path.stem.isdigit()
        )
        if not numbers:
            continue
        lines.extend([f"## {book.modern_name}", ""])
        width = min(10, len(numbers))
        cells = [
            f"[{n}](canon/{book.folder}/{chapter_filename(book.folder, n)})"
            for n in numbers[:width]
        ]
        if width == 10:
            cells.extend("" for _ in range(0))
        lines.append("| " + " | ".join(cells) + " |")
        lines.append("|" + "|".join("---" for _ in range(width)) + "|")
        rest = numbers[width:]
        while rest:
            row, rest = rest[:10], rest[10:]
            padded = [
                f"[{n}](canon/{book.folder}/{chapter_filename(book.folder, n)})"
                for n in row
            ]
            padded.extend("" for _ in range(10 - len(padded)))
            lines.append("| " + " | ".join(padded) + " |")
        lines.append("")
    (ROOT / "CANON.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> int:
    if CANON.exists():
        for path in CANON.rglob("*.md"):
            path.unlink()
    written = 0
    for source in SOURCES:
        if not source.is_file():
            print(f"missing {source}", file=sys.stderr)
            return 1
        for book, number, body in chapters_of(source.read_text(encoding="utf-8")):
            dest = CANON / book.folder / chapter_filename(book.folder, number)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(render(book, number, body), encoding="utf-8")
            written += 1
    write_titles()
    write_index()
    from apply_less_exotic import apply_tree  # noqa: E402
    from apply_witness import apply_tree as apply_witness  # noqa: E402
    from apply_plain_notes import apply_tree as apply_plain  # noqa: E402
    from apply_brackets import apply_tree as apply_brackets  # noqa: E402
    from apply_red_speech import apply_tree as apply_red  # noqa: E402
    from apply_psalm_superscription import apply_tree as apply_psalms  # noqa: E402
    from greek_orthography import apply_late_notes, apply_reading_orthography  # noqa: E402

    swapped = apply_tree()
    witnessed = apply_witness()
    adjusted = 0
    for path in sorted(CANON.rglob("*.md")):
        original = path.read_text(encoding="utf-8")
        revised = apply_reading_orthography(original)
        if revised != original:
            path.write_text(revised, encoding="utf-8")
            adjusted += 1
    plain = apply_plain()
    brackets = apply_brackets()
    late = 0
    for path in sorted(CANON.rglob("*.md")):
        original = path.read_text(encoding="utf-8")
        revised = apply_late_notes(original)
        if revised != original:
            path.write_text(revised, encoding="utf-8")
            late += 1
    reddened = apply_red()
    psalms = apply_psalms()
    print(f"chapters {written}", file=sys.stderr)
    print(
        f"less-exotic {sum(' edit ' in f' {line}' for line in swapped)}",
        file=sys.stderr,
    )
    print(f"witness {witnessed}", file=sys.stderr)
    print(f"orthography {adjusted}", file=sys.stderr)
    print(f"plain {plain}", file=sys.stderr)
    print(f"brackets {brackets}", file=sys.stderr)
    print(f"late-notes {late}", file=sys.stderr)
    print(f"red-speech {reddened}", file=sys.stderr)
    print(f"psalm-superscription {psalms}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
