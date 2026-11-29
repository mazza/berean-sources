"""Greek accent rules that do not depend on an edition.

An oxytone acute becomes grave when another word follows in the same clause,
and the acute returns before punctuation. An enclitic does not trigger the
grave: the acute stays, including the extra acute an enclitic throws back.
A circumflex is left as it is. A handful of forms are repaired because the
accent they carry cannot belong to that word.
"""

from __future__ import annotations

import re
import unicodedata

GREEK = re.compile(r"[\u0370-\u03FF\u1F00-\u1FFF]+")
VOWELS = set("αεηιουωΑΕΗΙΟΥΩ")
# Editorial brackets and quotation marks are not the end of a clause.
# The apostrophe ’ is a pause only when it closes a quotation; an elided
# word has no ultima accent for that pause to restore.
TRANSPARENT = re.compile(
    r"(?:\s+|<[^>]+>|\[\^[^\]]+\]|&nbsp;|\*\*\d+\*\*|[>()\[\]‹›«»“‘])*"
)
PAUSE = set(",.;:··!?”’—–")


def _fold(word: str) -> str:
    chars = []
    for ch in unicodedata.normalize("NFD", word):
        if unicodedata.category(ch) == "Mn":
            continue
        chars.append(ch.lower())
    return "".join(chars).replace("ς", "σ")


def _forms(words: str) -> frozenset[str]:
    return frozenset(_fold(word) for word in words.split())


# An oxytone keeps its acute before an enclitic.
ENCLITIC = _forms(
    "μου σου με μοι σε σοι "
    "εἰμὶ εἰμι ἐστὶ ἐστι ἐστὶν ἐστιν ἐσμὲν ἐσμεν ἐστὲ ἐστε εἰσὶ εἰσι εἰσὶν εἰσιν "
    "τις τὶ τι τινὸς τινος τινὶ τινι τινα τινὰ τινὲς τινες τινὰς τινας τινῶν τινων "
    "τισὶ τισι τισὶν τισιν "
    "τε γε που ποτὲ ποτε πώς πως "
    "φημὶ φημι φησὶ φησι φησὶν φησιν φασὶ φασι φασὶν φασιν"
)
# An interrogative keeps its acute before the next word.
INTERROGATIVE = _forms(
    "τίς τις τί τι τίνα τινα τίνος τινος τίνι τινι τίνας τινας τίνες τινες τίνων τινων "
    "ποῦ που πῶς πως πότε ποτε πόθεν ποθεν ποῖ ποι"
)

# Whole words. The grave or the syllable cannot be the accent of this form.
LEXICAL = (
    # Nominative of the perfect participle is circumflex, never grave.
    ("ἑστὼς", "\u1f11\u03c3\u03c4\u1ff6\u03c2"),
    ("Ἑστὼς", "\u1f19\u03c3\u03c4\u1ff6\u03c2"),
    # The particle “no” is οὔ, circumflex. Acute and grave are not its accent.
    ("\u039f\u1f54", "\u039f\u1f56"),
    ("\u03bf\u1f52", "\u03bf\u1f57"),
    ("\u039f\u1f52", "\u039f\u1f56"),
    ("Κηρῦξαι", "Κηρύξαι"),
    ("κηρῦξαι", "κηρύξαι"),
    ("κήρυξ", "κῆρυξ"),
    ("Κήρυξ", "Κῆρυξ"),
    ("τεσσερακονταέτης", "τεσσερακονταετὴς"),
    ("Ἀλεξανδρινῷ", "Ἀλεξανδρίνῳ"),
    ("Μαριάν", "Μαρίαν"),
    ("αἰωνας", "αἰῶνας"),
    ("ἱνα", "ἵνα"),
)


def _ultima(word: str) -> tuple[str, int, int] | None:
    """Accent of the last vowel and the span of its combining marks.

    The span is ``(start, end)`` in the NFD string, covering the vowel and
    the marks that follow it. ``None`` when the word has no vowel.
    """
    nfd = unicodedata.normalize("NFD", word)
    start = None
    accent = "none"
    i = 0
    while i < len(nfd):
        ch = nfd[i]
        if unicodedata.category(ch) != "Mn":
            if ch in VOWELS:
                start = i
                accent = "none"
            i += 1
            continue
        name = unicodedata.name(ch, "")
        if start is not None:
            if "ACUTE" in name or "OXIA" in name or "TONOS" in name:
                accent = "acute"
            elif "GRAVE" in name or "VARIA" in name:
                accent = "grave"
            elif "PERISPOMENI" in name:
                accent = "circ"
        i += 1
    if start is None:
        return None
    return accent, start, len(nfd)


def _set_ultima(word: str, accent: str) -> str:
    found = _ultima(word)
    if found is None:
        return word
    current, start, _end = found
    if current == accent or current == "circ" or current == "none":
        return word
    mark = "\u0301" if accent == "acute" else "\u0300"
    nfd = unicodedata.normalize("NFD", word)
    out = []
    i = start + 1
    out.append(nfd[: i])
    while i < len(nfd) and unicodedata.category(nfd[i]) == "Mn":
        name = unicodedata.name(nfd[i], "")
        if "ACUTE" in name or "OXIA" in name or "TONOS" in name or "GRAVE" in name or "VARIA" in name:
            out.append(mark)
        else:
            out.append(nfd[i])
        i += 1
    out.append(nfd[i:])
    return unicodedata.normalize("NFC", "".join(out))


def _following(text: str, index: int) -> tuple[str, str]:
    """What follows a word: ``("word", folded)``, ``("pause", "")``, or ``("other", "")``."""
    match = TRANSPARENT.match(text, index)
    rest = text[match.end():]
    if not rest:
        return "pause", ""
    if rest[0] in PAUSE:
        return "pause", ""
    word = GREEK.match(rest)
    if word:
        return "word", _fold(word.group())
    return "other", ""


def _lexical(text: str) -> str:
    for source, target in LEXICAL:
        text = re.sub(
            rf"(?<![\u0370-\u03FF\u1F00-\u1FFF]){re.escape(source)}(?![\u0370-\u03FF\u1F00-\u1FFF])",
            target,
            text,
        )
    return text


def apply_reading_orthography(text: str) -> str:
    """Apply the rules to the reading. Footnote definitions stay as written.

    A phrase moved into the line from a note can end on an acute that was
    right only because the note ended there. The reading is checked again
    after that move.
    """
    head, sep, tail = text.partition("\n[^")
    return apply_greek_orthography(head) + sep + tail


def apply_greek_orthography(text: str) -> str:
    """Repair accent sandhi and a few accents the morphology does not allow."""
    text = _lexical(text)
    parts: list[str] = []
    last = 0
    for match in GREEK.finditer(text):
        word = match.group()
        new = word
        if not (len(word) > 1 and word.isupper()):
            kind, folded = _following(text, match.end())
            accent = (_ultima(word) or ("none", 0, 0))[0]
            if (
                kind == "word"
                and folded not in ENCLITIC
                and _fold(word) not in INTERROGATIVE
                and accent == "acute"
            ):
                new = _set_ultima(word, "grave")
            elif kind == "pause" and accent == "grave":
                new = _set_ultima(word, "acute")
        parts.append(text[last:match.start()])
        parts.append(new)
        last = match.end()
    parts.append(text[last:])
    return "".join(parts)
