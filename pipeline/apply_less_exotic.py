#!/usr/bin/env python3
"""Put the less exotic Greek reading in the chapter line.

``build_canon.py`` writes the Berean Greek Bible. Its base is Nestle
1904. This step runs after that and can be run again: a footnote that
already quotes the Nestle reading is left alone.

A Byzantine or Textus Receptus reading quoted in the footnote moves
into the verse when it can be joined at the footnote without guessing.
The footnote keeps the Berean witness and adds what Nestle 1904 does. A note
that says the early manuscripts lack a clause does not remove it. Those
clauses are the restored verses, including John 7:53–8:11 and Mark
9:44 and 9:46.

The Hebrew chapters stay the Masoretic text. A New Testament quotation
of the Old Testament is not rewritten toward the Hebrew. Word-order
notes, compound-word notes, and English glosses stay as printed.

A red span that already wraps the saying stays wrapped. Words added at
a footnote are placed inside that span, and a closing tag that sat
between the edited words and the footnote is kept. ``apply_red_speech.py``
then keeps each span inside one verse.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANON = ROOT / "canon"
NOTE_RE = re.compile(r"^\[\^([^\]]+)\]:\s*(.*)$")
TAG_RE = re.compile(r"<[^>]+>")
CALL_RE = re.compile(r"\[\^[^\]]+\]")
RED_OPEN = '<span style="color:#FF0000">'
RED_CLOSE = "</span>"
KEPT_MARKUP_RE = re.compile(r"<[^>]+>|\[\^[^\]]+\]")
GREEK_RE = re.compile(r"[\u0370-\u03FF\u1F00-\u1FFF]")
ALREADY = re.compile(r"many early MSS lack|Also attested in|Attested in", re.I)
NT_BOOK = re.compile(r"4[1-9]|[5-6][0-9]")


def has_greek(text: str) -> bool:
    return GREEK_RE.search(text) is not None


def plain(text: str) -> str:
    text = TAG_RE.sub("", text)
    text = CALL_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def words(text: str) -> list[str]:
    return [part for part in plain(text).split(" ") if part]


def greek_phrase(text: str) -> str:
    """Drop the English remark that follows the Greek."""
    text = text.strip().rstrip(".")
    text = re.split(r"\s+(?:TR|BYZ|SBL|NE|NA|WH)\b", text, maxsplit=1)[0]
    text = re.split(r"\s+[A-Za-z]{3,}", text, maxsplit=1)[0]
    return text.strip(" .,;")


def action_for(note: str) -> tuple[str, str] | None:
    """``omit``, ``include``, or ``read``, plus the Greek phrase."""
    if (
        ALREADY.search(note)
        or note.startswith("NE ")
        or "NE does not include" in note
        or "NE reads" in note
        or "NE includes" in note
    ):
        return None
    match = re.match(r"^(.*)\bdo(?:es)? not include\s+(.+)$", note)
    if match and re.search(r"\b(BYZ|TR)\b", match.group(1)) and has_greek(match.group(2)):
        phrase = greek_phrase(match.group(2))
        return ("omit", phrase) if has_greek(phrase) else None
    match = re.match(
        r"^(?:(?:[A-Z]+(?:, | and |, and ))*)?(?:BYZ and TR|BYZ|TR) includes?\s+(.+)$",
        note,
    )
    if match:
        phrase = greek_phrase(match.group(1))
        return ("include", phrase) if has_greek(phrase) else None
    match = re.match(
        r"^(?:(?:WH|NE|NA|SBL)(?:, | and |, and ))*(?:BYZ and TR|BYZ|TR)\s+([^;]+)",
        note,
    )
    if match:
        phrase = greek_phrase(match.group(1))
        if phrase.startswith("include") or not has_greek(phrase):
            return None
        return ("read", phrase)
    return None


def _strip(text: str) -> tuple[str, list[int]]:
    out: list[str] = []
    index: list[int] = []
    i = 0
    while i < len(text):
        if text.startswith("<", i):
            end = text.find(">", i)
            if end == -1:
                break
            i = end + 1
            continue
        if text.startswith("[^", i):
            end = text.find("]", i)
            if end == -1:
                break
            i = end + 1
            continue
        out.append(text[i])
        index.append(i)
        i += 1
    return "".join(out), index


def _fold_map(stripped: str) -> tuple[str, list[int]]:
    """Collapse whitespace. Each folded index points at a stripped index."""
    folded: list[str] = []
    mapping: list[int] = []
    i = 0
    while i < len(stripped):
        if stripped[i].isspace():
            if folded and folded[-1] != " ":
                folded.append(" ")
                mapping.append(i)
            i += 1
            continue
        folded.append(stripped[i])
        mapping.append(i)
        i += 1
    if folded and folded[-1] == " ":
        folded.pop()
        mapping.pop()
    return "".join(folded), mapping


def find_span(stripped: str, phrase: str) -> tuple[int, int] | None:
    folded, mapping = _fold_map(stripped)
    target, _ = _fold_map(phrase)
    pos = folded.find(target)
    if pos == -1:
        return None
    start = mapping[pos]
    end_pos = pos + len(target)
    end = mapping[end_pos] if end_pos < len(mapping) else len(stripped)
    return start, end


def raw_span(raw: str, phrase: str, last: bool = False) -> tuple[int, int] | None:
    stripped, index = _strip(raw)
    folded, mapping = _fold_map(stripped)
    target, _ = _fold_map(phrase)
    pos = folded.rfind(target) if last else folded.find(target)
    if pos == -1 or not mapping:
        return None
    start = index[mapping[pos]]
    end_pos = pos + len(target)
    if end_pos < len(mapping):
        end = index[mapping[end_pos]]
    else:
        end = len(raw)
        # step back over a footnote or tag that _strip skipped at the end
        while end > start and raw[end - 1] in ">]":
            if raw[end - 1] == ">":
                left = raw.rfind("<", start, end)
                if left == -1:
                    break
                end = left
            else:
                left = raw.rfind("[^", start, end)
                if left == -1:
                    break
                end = left
    return start, end


def _tidy(text: str) -> str:
    text = re.sub(r" {2,}", " ", text)
    text = re.sub(r" +([,.;·:])", r"\1", text)
    return text


def _markup(text: str) -> str:
    """Tags and footnote calls. The words around them are not copied."""
    return "".join(KEPT_MARKUP_RE.findall(text))


def _trailing_red_close(text: str) -> int | None:
    """Index of a red ``</span>`` that ends ``text``, aside from whitespace."""
    close_at = text.rfind(RED_CLOSE)
    if close_at == -1 or text[close_at + len(RED_CLOSE) :].strip():
        return None
    stack: list[str] = []
    i = 0
    while i < close_at:
        if text.startswith(RED_OPEN, i):
            stack.append("red")
            i += len(RED_OPEN)
            continue
        if text.startswith(RED_CLOSE, i):
            if stack:
                stack.pop()
            i += len(RED_CLOSE)
            continue
        match = re.match(r"<span\b[^>]*>", text[i:])
        if match:
            stack.append("other")
            i += match.end()
            continue
        i += 1
    if not stack or stack[-1] != "red":
        return None
    return close_at


def _split_tail(tokens: list[str]) -> tuple[list[str], str]:
    """Variant words, then the clause punctuation and what follows it."""
    head: list[str] = []
    for index, token in enumerate(tokens):
        head.append(token)
        if any(mark in token for mark in ("·", ".", "”", ";")):
            return head, " ".join(tokens[index + 1 :])
    return head, ""


def note_words(text: str) -> str:
    """Greek for a note. A comma after the phrase is the sentence, not the reading."""
    kept = [part.strip(",;·.") for part in text.split()]
    return " ".join(part for part in kept if part)


def finish_note(original: str, clause: str) -> str:
    """Keep the Berean witness and add what Nestle 1904 does."""
    original = re.sub(r",\s*$", "", original.strip())
    if clause in original:
        return original
    if original and not original.endswith("."):
        original += "."
    return f"{original} {clause}" if original else clause


def apply_phrase(
    verse: str, ident: str, kind: str, phrase: str, original: str = ""
) -> tuple[str, str] | None:
    marker = f"[^{ident}]"
    if marker not in verse or plain(phrase) in plain(verse):
        return None
    if kind == "omit":
        if find_span(_strip(verse)[0], phrase) is None:
            return None
        span = raw_span(verse, phrase)
        if span is None:
            return None
        start, end = span
        return _tidy(verse[:start] + verse[end:]), finish_note(
            original, f"NE includes {note_words(phrase)}."
        )

    before, after = verse.split(marker, 1)
    if kind == "include":
        suffix = _suffix_words(plain(before), phrase)
        inserted = " ".join(words(phrase)[suffix:]) if suffix else phrase
        if not inserted:
            return None
        # The footnote sits on a red saying. The added words belong in it.
        close_at = _trailing_red_close(before)
        if close_at is not None:
            head = before[:close_at].rstrip()
            return (
                _tidy(head + " " + inserted + RED_CLOSE + marker + after),
                finish_note(original, f"NE does not include {note_words(inserted)}."),
            )
        if after.lstrip().startswith(RED_OPEN):
            return (
                _tidy(
                    before.rstrip()
                    + " "
                    + RED_OPEN
                    + inserted
                    + RED_CLOSE
                    + marker
                    + after
                ),
                finish_note(original, f"NE does not include {note_words(inserted)}."),
            )
        return (
            _tidy(before.rstrip() + " " + inserted + " " + marker + after),
            finish_note(original, f"NE does not include {note_words(inserted)}."),
        )

    visible = plain(before)
    bw, pw = words(visible), words(phrase)
    best: tuple[int, int] | None = None
    for length in range(1, min(len(bw), len(pw)) + 1):
        chunk = pw[:length]
        if len(chunk) == 1 and len(re.sub(r"[^\u0370-\u03FF\u1F00-\u1FFF]", "", chunk[0])) < 6:
            continue
        for start in range(len(bw) - length + 1):
            if bw[start : start + length] == chunk:
                end = start + length
                if best is None or end > best[0] or (end == best[0] and length > best[1]):
                    best = (end, length)
    if best is None:
        return None
    end, length = best
    shared = " ".join(pw[:length])
    nestle_words, kept = _split_tail(words(visible)[end:])
    rest = " ".join(pw[length:])
    if not rest and not nestle_words:
        return None
    if len(nestle_words) > 4:
        return None
    cut = raw_span(before, shared, last=True)
    if cut is None:
        return None
    _start, cut_end = cut
    mark = ""
    if nestle_words:
        found = re.search(r"[·.”;]+$", nestle_words[-1])
        if found:
            mark = found.group(0)
            nestle_words[-1] = nestle_words[-1][: -len(mark)]
    # ``raw_span`` stops before a tag that follows the shared words, so the
    # closing red span lives in this tail. Keep the tag. The replaced words
    # are the Nestle reading and stay in the note.
    tags = _markup(before[cut_end:])
    new_before = before[:cut_end].rstrip()
    if rest:
        new_before += " " + rest
    new_before += mark
    if kept:
        new_before += " " + kept
    new_before += tags
    joiner = "" if new_before.endswith(">") else " "
    nestle = note_words(" ".join(word for word in nestle_words if word))
    clause = f"NE reads {nestle}." if nestle else f"NE does not include {note_words(rest)}."
    return _tidy(new_before + joiner + marker + after), finish_note(original, clause)


def _suffix_words(before: str, phrase: str) -> int:
    bw, pw = words(before), words(phrase)
    best = 0
    for length in range(1, min(len(bw), len(pw)) + 1):
        if bw[-length:] == pw[:length]:
            best = length
    if best == 1 and len(re.sub(r"[^\u0370-\u03FF\u1F00-\u1FFF]", "", pw[0])) < 6:
        return 0
    return best


def new_note(kind: str, nestle: str, phrase: str) -> str:
    phrase = note_words(phrase)
    nestle = note_words(nestle)
    if kind == "omit":
        return f"NE includes {phrase}."
    if kind == "include" or not nestle:
        added = nestle or phrase
        return f"NE does not include {phrase if kind == 'include' else added}."
    return f"NE reads {nestle}."


def transform(text: str) -> tuple[str, list[str]]:
    lines = text.splitlines()
    notes: dict[str, tuple[int, str]] = {}
    for index, line in enumerate(lines):
        match = re.match(r"^\[\^([^\]]+)\]:\s*(.*)$", line)
        if match:
            notes[match.group(1)] = (index, match.group(2))
    log: list[str] = []
    for ident, (index, note) in notes.items():
        act = action_for(note)
        if act is None:
            continue
        kind, phrase = act
        where = next(
            (n for n, line in enumerate(lines) if f"[^{ident}]" in line and not line.startswith("[^")),
            None,
        )
        if where is None:
            log.append(f"skip {ident}: no marker")
            continue
        result = apply_phrase(lines[where], ident, kind, phrase, note)
        if result is None:
            log.append(f"skip {ident}: {kind} {phrase[:70]}")
            continue
        updated, note_text = result
        lines[where] = updated
        lines[index] = f"[^{ident}]: {note_text}"
        log.append(f"edit {ident}: {note_text[:80]}")
    body = "\n".join(lines)
    if text.endswith("\n"):
        body += "\n"
    return body, log


def apply_tree(canon: Path = CANON) -> list[str]:
    log: list[str] = []
    for path in sorted(canon.rglob("*.md")):
        if not NT_BOOK.match(path.parent.name[:2]):
            continue
        text = path.read_text(encoding="utf-8")
        updated, chapter_log = transform(text)
        if updated != text:
            path.write_text(updated, encoding="utf-8")
        log.extend(f"{path.parent.name}/{path.name} {line}" for line in chapter_log)
    return log


def main() -> int:
    if "--dry-run" in sys.argv:
        edits = 0
        for path in sorted(CANON.rglob("*.md")):
            if not NT_BOOK.match(path.parent.name[:2]):
                continue
            _updated, chapter_log = transform(path.read_text(encoding="utf-8"))
            for line in chapter_log:
                print(f"{path.parent.name}/{path.name} {line}")
                if "edit " in line:
                    edits += 1
        print(f"edits {edits}", file=sys.stderr)
        return 0
    log = apply_tree()
    print(f"less-exotic notes {sum(' edit ' in f' {line}' for line in log)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
