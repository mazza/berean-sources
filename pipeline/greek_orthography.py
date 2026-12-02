"""Greek accent rules that do not depend on an edition.

An oxytone acute becomes grave when another word follows in the same clause,
and the acute returns before punctuation. An enclitic does not trigger the
grave: a grave before an enclitic returns to the acute. Before an enclitic,
a properispomenon or a proparoxytone gains an acute on its last syllable.
A circumflex is otherwise left as it is. A handful of forms are repaired
because the accent they carry cannot belong to that word.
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
# οὔ “no” is not here: it takes a smooth breathing and an acute, or a grave
# when another word follows. A circumflex on it is the other word, οὗ.
LEXICAL = (
    # ἑσταώς contracts to the oxytone ἑστώς. The circumflex belongs to
    # ἑστῶσα and ἑστῶτος, not to this nominative. Sandhi then graves it
    # when another word follows, as in ἐφεστὼς.
    ("ἑστῶς", "ἑστώς"),
    ("Ἑστῶς", "Ἑστώς"),
    ("Κηρῦξαι", "Κηρύξαι"),
    ("κηρῦξαι", "κηρύξαι"),
    ("κήρυξ", "κῆρυξ"),
    ("Κήρυξ", "Κῆρυξ"),
    ("τεσσερακονταέτης", "τεσσερακονταετὴς"),
    ("Ἀλεξανδρινῷ", "Ἀλεξανδρίνῳ"),
    ("Μαριάν", "Μαρίαν"),
    ("αἰωνας", "αἰῶνας"),
    ("ἱνα", "ἵνα"),
    ("Γαββαθα", "Γαββαθᾶ"),
    # The aorist is a long penult before a short ending, so the accent is
    # circumflex. Luke 9:55 is the only place the acute was printed.
    ("εἴπεν", "εἶπεν"),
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


# Second vowel of a diphthong. The accent, when there is one, sits on it.
_DIPHTHONG = {
    ("α", "ι"), ("ε", "ι"), ("ο", "ι"), ("υ", "ι"),
    ("α", "υ"), ("ε", "υ"), ("η", "υ"), ("ο", "υ"), ("ω", "υ"),
}


def _syllables(word: str) -> list[tuple[str, int]]:
    """Each syllable as ``(accent, index of its last vowel)`` in NFD."""
    nfd = unicodedata.normalize("NFD", word)
    vowels: list[tuple[int, str, str]] = []
    i = 0
    while i < len(nfd):
        if nfd[i] not in VOWELS:
            i += 1
            continue
        accent = "none"
        j = i + 1
        while j < len(nfd) and unicodedata.category(nfd[j]) == "Mn":
            name = unicodedata.name(nfd[j], "")
            if "ACUTE" in name or "OXIA" in name or "TONOS" in name:
                accent = "acute"
            elif "GRAVE" in name or "VARIA" in name:
                accent = "grave"
            elif "PERISPOMENI" in name:
                accent = "circ"
            j += 1
        vowels.append((i, nfd[i].lower(), accent))
        i = j
    syllables: list[tuple[str, int]] = []
    for index, (pos, vowel, accent) in enumerate(vowels):
        if syllables and vowel in "ιυ":
            prev_pos, prev_vowel, prev_accent = vowels[index - 1]
            between = nfd[prev_pos + 1 : pos]
            pair = (prev_vowel, vowel)
            if pair in _DIPHTHONG and all(unicodedata.category(ch) == "Mn" for ch in between):
                kept = accent if accent != "none" else prev_accent
                syllables[-1] = (kept, pos)
                continue
        syllables.append((accent, pos))
    return syllables


def _enclitic_throwback(word: str) -> str:
    """Acute on the ultima before an enclitic, when the accent stands further back."""
    syllables = _syllables(word)
    if not syllables or syllables[-1][0] != "none":
        return word
    penult_circ = len(syllables) >= 2 and syllables[-2][0] == "circ"
    antepenult_acute = (
        len(syllables) >= 3
        and syllables[-3][0] == "acute"
        and syllables[-2][0] == "none"
    )
    if not penult_circ and not antepenult_acute:
        return word
    nfd = unicodedata.normalize("NFD", word)
    at = syllables[-1][1] + 1
    return unicodedata.normalize("NFC", nfd[:at] + "\u0301" + nfd[at:])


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


def _has_accent(word: str) -> bool:
    for ch in unicodedata.normalize("NFD", word):
        name = unicodedata.name(ch, "")
        if any(token in name for token in ("ACUTE", "OXIA", "TONOS", "GRAVE", "VARIA", "PERISPOMENI")):
            return True
    return False


def _following(text: str, index: int) -> tuple[str, str, str]:
    """What follows a word: kind, folded form, and the surface word."""
    match = TRANSPARENT.match(text, index)
    rest = text[match.end():]
    if not rest:
        return "pause", "", ""
    if rest[0] in PAUSE:
        return "pause", "", ""
    word = GREEK.match(rest)
    if word:
        surface = word.group()
        return "word", _fold(surface), surface
    return "other", "", ""


# Phrases in the converted chapter that join two readings into Greek neither
# reading prints. Each source occurs once, before the sandhi pass.
REPAIRS = (
    ("‘Ναὶ’ ναί,’ οὒ’ ‘Οὔ·’", "ναὶ ναί, οὒ οὔ·"),
    ("‹πολλοὺς› ὄχλον", "‹πολλοὺς› ὄχλους"),
    ("〈εἰς〉 θανάτῳ", "θανάτῳ"),
    (
        "ἕνεκεν τοῦ μου[^Matthew_19_29_ns] </span>[^Matthew_19_29_nb]"
        '<span style="color:#FF0000"> ὀνόματός,',
        "ἕνεκεν τοῦ ὀνόματός μου[^Matthew_19_29_ns],",
    ),
    (
        "[^Matthew_19_29_nb]: BGB marks a word-order variant here: μου ⇔ ὀνόματός.\n",
        "",
    ),
)


# English and heading fixes. The count is how many times the source must occur.
REPLACE_ALL = (
    ("Judges 20:18-23; 2 Samuel 2:12-32; 2 Chronicles 13:4-19; ", "", 2),
    ("Luke 16:18-18", "Luke 16:18", 1),
    ("A roman copper coin", "a Roman copper coin", 1),
    ("οἱ οἰκιακοὶ αὐτοῦ.", "οἱ οἰκιακοὶ αὐτοῦ.’", 1),
    ("μὴ ἐξέλθητε· Ἰδοὺ ἐν τοῖς ταμείοις,’", "μὴ ἐξέλθητε· ‘Ἰδοὺ ἐν τοῖς ταμείοις,’", 1),
    (
        'ἀπεδήμησεν. Εὐθέως </span>\n\n**16** <span style="color:#FF0000">Πορευθεὶς',
        'ἀπεδήμησεν. Εὐθέως </span>\n\n**16** <span style="color:#FF0000">πορευθεὶς',
        1,
    ),
    ("ἐταράχθησαν. ὁ\n\nδὲ εὐθὺς", "ἐταράχθησαν. ὁ δὲ εὐθὺς", 1),
    (
        "‘Ἀφίενταί σου αἱ ἁμαρτίαι, ἢ εἰπεῖν ‘Ἔγειρε",
        "‘Ἀφίενταί σου αἱ ἁμαρτίαι,’ ἢ εἰπεῖν ‘Ἔγειρε",
        1,
    ),
    (
        'Τὸ <span style="color:#FF0000">“Κοράσιον,',
        '<span style="color:#FF0000">“Τὸ κοράσιον,',
        1,
    ),
    (
        "ἐπηρώτα αὐτόν Εἴ τι βλέπεις;",
        'ἐπηρώτα αὐτὸν <span style="color:#FF0000">“Εἴ τι βλέπεις;”</span>',
        1,
    ),
    (
        "εἶπεν Φωνήσατε αὐτόν.",
        'εἶπεν <span style="color:#FF0000">“Φωνήσατε αὐτόν.”</span>',
        1,
    ),
    ("‹Τί εἴπωμεν› Ἐὰν", "‹Τί εἴπωμεν;› Ἐὰν", 1),
    ("τὰ ἱμάτια αὐτοῦ ‹ἴδια›", "τὰ ἱμάτια τὰ ‹ἴδια›", 1),
    ("Ραββουνι", "Ῥαββουνί", 2),
    (
        "BYZ and TR include and your speech is similar",
        "BYZ and TR include καὶ ἡ λαλιά σου ὁμοιάζει",
        1,
    ),
    # A blank line split the article from δέ. The sentence is one clause.
    ("ὄνομά ἐστιν;”</span> ὁ\n\nδὲ εἶπεν", "ὄνομά ἐστιν;”</span> ὁ δὲ εἶπεν", 1),
    ("Ἀκολούθει μοι.”</span> ὁ\n\nδὲ εἶπεν", "Ἀκολούθει μοι.”</span> ὁ δὲ εἶπεν", 1),
    ("Ποῖα;”</span> οἱ\n\nδὲ εἶπαν", "Ποῖα;”</span> οἱ δὲ εἶπαν", 1),
    ("“‹Κύριε› Ἐπίτρεψόν", "“‹Κύριε›, Ἐπίτρεψόν", 1),
    (
        'λέγων Ἡ <span style="color:#FF0000">“Παῖς, ἔγειρε.”</span>',
        'λέγων <span style="color:#FF0000">“Ἡ παῖς, ἔγειρε.”</span>',
        1,
    ),
    ("Καὶ ἐρεῖ ‘Λέγων ὑμῖν Οὐκ οἶδα", "Καὶ ἐρεῖ λέγων ὑμῖν ‘Οὐκ οἶδα", 1),
    ("προσηύχετο Ὁ ‘Θεός,", "προσηύχετο ‘Ὁ Θεός,", 1),
    ("λέγων Ὁ ‘Θεός,", "λέγων ‘Ὁ Θεός,", 1),
    # The bread clause and the fish clause are two questions. Without the
    # stop, λίθον and ἰχθύν sit in one predicate.
    (
        "λίθον ἐπιδώσει αὐτῷ</span>[^Luke_11_11_d]"
        '<span style="color:#FF0000"> ἰχθύν,',
        "λίθον ἐπιδώσει αὐτῷ;</span>[^Luke_11_11_d]"
        '<span style="color:#FF0000"> ἢ ἰχθύν,',
        1,
    ),
    # τίς belongs to Nestle's singular verb. SBL's plural has no τίς.
    ("〈τίς〉 τί διεπραγματεύσαντο", "τί διεπραγματεύσαντο", 1),
)


# After a Byzantine clause is moved into a saying, the Nestle stop can sit
# in the middle of that saying. These put the stop at the end of the speech.
READING_REPAIRS = (
    (
        "μοιχᾶται.” καὶ ὁ ἀπολελυμένην γαμήσας μοιχᾶται",
        "μοιχᾶται· καὶ ὁ ἀπολελυμένην γαμήσας μοιχᾶται.”",
    ),
    (
        "πίνειν;” ἢ τὸ βάπτισμα ὃ ἐγὼ βαπτίζομαι βαπτισθῆναι",
        "πίνειν, ἢ τὸ βάπτισμα ὃ ἐγὼ βαπτίζομαι βαπτισθῆναι;”",
    ),
    (
        "εἰς τὴν βασιλείαν τοῦ Θεοῦ εἰσελθεῖν· τοὺς πεποιθότας ἐπὶ χρήμασιν",
        "τοὺς πεποιθότας ἐπὶ χρήμασιν εἰς τὴν βασιλείαν τοῦ Θεοῦ εἰσελθεῖν·",
    ),
    (
        "σκανδαλισθήσεσθε, ἐν ἐμοὶ ἐν τῇ νυκτὶ ταύτῃ",
        "σκανδαλισθήσεσθε ἐν ἐμοὶ ἐν τῇ νυκτὶ ταύτῃ,",
    ),
    (
        "Γαλιλαῖος εἶ.” καὶ ἡ λαλιά σου ὁμοιάζει",
        "Γαλιλαῖος εἶ, καὶ ἡ λαλιά σου ὁμοιάζει.”",
    ),
    # The comma closed Nestle's shorter clause and was left in front of
    # the object the line adds.
    (
        "τοῖς ἀνθρώποις, (τὰ παραπτώματα αὐτῶν) οὐδὲ",
        "τοῖς ἀνθρώποις (τὰ παραπτώματα αὐτῶν), οὐδὲ",
    ),
    # πολλά modifies ὤμοσεν. It is not the first word of Herod's oath.
    (
        "ὤμοσεν αὐτῇ “[Πολλὰ] Ὅτι",
        "ὤμοσεν αὐτῇ πολλὰ “Ὅτι",
    ),
    # ἤδη opens the next clause. A paragraph break split it from ὁ θερίζων.
    (
        "θερισμόν. ἤδη</span>\n\n**36**",
        "θερισμόν· ἤδη</span>\n**36**",
    ),
    # The participle continues the sentence. Nestle's stop stayed in front of it.
    (
        "ἱεροῦ. διελθὼν διὰ μέσου αὐτῶν· καὶ παρῆγεν οὕτως",
        "ἱεροῦ, διελθὼν διὰ μέσου αὐτῶν· καὶ παρῆγεν οὕτως.",
    ),
    ("ἀγαπᾷ, με τὸν λόγον", "ἀγαπᾷ με, τὸν λόγον", ),
    (
        "εἶπεν Ἡ <span style=\"color:#FF0000\">“Ἐμὴ διδαχὴ",
        "εἶπεν <span style=\"color:#FF0000\">“Ἡ ἐμὴ διδαχὴ",
    ),
    ("ἔλεγεν “Βροντὴν γεγονέναι·”", "ἔλεγεν βροντὴν γεγονέναι·", ),
    (
        "ὄψεσθέ με.” ὅτι ὑπάγω πρὸς τὸν πατέρα",
        "ὄψεσθέ με, ὅτι ὑπάγω πρὸς τὸν πατέρα.”",
    ),
    ("Ἐκραύγασαν οὖν “Ἐκεῖνοι Ἆρον", "Ἐκραύγασαν οὖν ἐκεῖνοι “Ἆρον", ),
    # Οὐ makes the charge a question. The capital stayed from Nestle's shorter sentence.
    (
        "“[Οὐ] Παραγγελίᾳ παρηγγείλαμεν ὑμῖν μὴ διδάσκειν ἐπὶ τῷ ὀνόματι τούτῳ, καὶ ἰδοὺ",
        "“[Οὐ] παραγγελίᾳ παρηγγείλαμεν ὑμῖν μὴ διδάσκειν ἐπὶ τῷ ὀνόματι τούτῳ; Καὶ ἰδοὺ",
    ),
    # αὐτῶν ἡμῶν joins two genitives. Byzantine reads the dative ἡμῖν.
    ("[αὐτῶν] ἡμῶν", "[αὐτῶν] ἡμῖν"),
    # Τὸν opens the spirit's reply. μὲν is not the first word of it.
    ("Τὸν “[Μὲν] Ἰησοῦν", "“Τὸν [μὲν] Ἰησοῦν"),
    # The tribune's sentence has ended. Paul's reply is ὁ δὲ Παῦλος.
    ("ἐκτησάμην.” ὁ\n\nδὲ Παῦλος", "ἐκτησάμην.”\n\nὉ δὲ Παῦλος"),
    # ἐγώ is the subject of εἰμι. The comma closed Nestle's shorter clause.
    ("εἰμι, [ἐγὼ] ᾧ", "εἰμι [ἐγὼ], ᾧ"),
    # The angel's speech continues through the Textus Receptus clause.
    (
        "θάλασσαν.” οὗτος λαλήσει σοι τί σε δεῖ ποιεῖν",
        "θάλασσαν. οὗτος λαλήσει σοι τί σε δεῖ ποιεῖν.”",
    ),
    # Τὸν opens the quotation from Malachi.
    ("γέγραπται Τὸν “Ἰακὼβ", "γέγραπται “Τὸν Ἰακὼβ"),
    # The ὅτι after γράφει and the ὅτι before the quotation are not both read.
    (
        "γράφει ὅτι τὴν δικαιοσύνην τὴν ἐκ",
        "γράφει τὴν δικαιοσύνην τὴν ἐκ",
    ),
    # Nestle's stop was left in front of the spirit clause.
    (
        "σώματι ὑμῶν. καὶ ἐν τῷ πνεύματι ὑμῶν, ἅτινά ἐστιν τοῦ θεοῦ",
        "σώματι ὑμῶν, καὶ ἐν τῷ πνεύματι ὑμῶν, ἅτινά ἐστιν τοῦ Θεοῦ.",
    ),
    # ὅτι introduces the quotation. μέν belongs inside it, with the letters.
    (
        "“Ὅτι Αἱ ἐπιστολαί” μέν, φησίν, “Βαρεῖαι",
        "Ὅτι “Αἱ ἐπιστολαί μέν,” φησίν, “βαρεῖαι",
    ),
    # ἐμοί is dative, and so is the name coordinated with it.
    ("ἐμοὶ καὶ Βαρνάβα κοινωνίας", "ἐμοὶ καὶ Βαρνάβᾳ κοινωνίας"),
    # Nestle's stop stayed in front of the sons-of-disobedience clause.
    (
        "τοῦ Θεοῦ· ἐπὶ τοὺς υἱοὺς τῆς ἀπειθείας",
        "τοῦ Θεοῦ ἐπὶ τοὺς υἱοὺς τῆς ἀπειθείας·",
    ),
    # The separated adjective agrees with πόλει.
    ("ἐν Ἱερα πόλει", "ἐν Ἱερᾷ πόλει"),
    # Verse 7 continues the command. The participle hangs on παρακάλει.
    (
        "σωφρονεῖν\n\n**7** Περὶ πάντα",
        "σωφρονεῖν·\n**7** περὶ πάντα",
    ),
    # The psalm line needs its comma, and the quotation its close.
    ("τῶν χειρῶν σου", "τῶν χειρῶν σου,"),
    ("ὑποκάτω τῶν ποδῶν αὐτοῦ.", "ὑποκάτω τῶν ποδῶν αὐτοῦ.”"),
    ("Τοῦ ποιῆσαι ὁ Θεός,", "Τοῦ ποιῆσαι, ὁ Θεός,"),
    ("αἰῶνα·—’”", "αἰῶνα.’” —"),
    ("μνησθῶ ἔτι.", "μνησθῶ ἔτι.”"),
    ("υἱὸν ὃν παραδέχεται.", "υἱὸν ὃν παραδέχεται.”"),
    # στεῖρα is nominative, so Sarah is nominative with it.
    ("αὐτῇ Σάρρᾳ [στεῖρα]", "αὐτὴ Σάρρα [στεῖρα]"),
    # Nestle's stop was left between the verb and its dative.
    (
        "προσεκύνησαν. ζῶντι εἰς τοὺς αἰῶνας τῶν αἰώνων",
        "προσεκύνησαν ζῶντι εἰς τοὺς αἰῶνας τῶν αἰώνων.",
    ),
    # The fire comes from heaven, from God. Both traditions have ἀπό.
    ("ἐκ τοῦ οὐρανοῦ τοῦ θεοῦ", "ἐκ τοῦ οὐρανοῦ ἀπὸ τοῦ Θεοῦ"),
    # ἰδού does not open this sentence. Καί does.
    ("Καὶ Ἰδοὺ ἔρχομαι", "Καὶ ἰδοὺ ἔρχομαι"),
    # The dash resumes the narrator. It is not part of the voice.
    ("εὐδόκησα,—”", "εὐδόκησα,”—"),
    # καί opens the sentence, so μή is no longer its first word.
    ("[καὶ] Μὴ θαυμάζετε", "[Καὶ] μὴ θαυμάζετε"),
    # This edition capitalizes the title, as in the previous verse.
    ("Ἰησοῦν χριστὸν ἐν σαρκὶ", "Ἰησοῦν Χριστὸν ἐν σαρκὶ"),
    # The first member of the series ends before οὓς δέ.
    ("διακρινομένους\n**23**", "διακρινομένους,\n**23**"),
)

# The footnote call between the words is not part of the Greek. Each source
# must occur once in a chapter, or not at all.
REGEX_REPAIRS = (
    (
        r"(μονογενὴς υἱ[όὸ]ς)( \[\^[^\]]+\]) ὢν",
        r"\1\2, ὁ ὢν",
    ),
    (
        r"εἶπεν αὐτῇ, Ἡ(\[\^[^\]]+\]) <span style=\"color:#FF0000\">“Γύναι",
        "εἶπεν αὐτῇ,\\1 <span style=\"color:#FF0000\">“Γύναι",
    ),
    # Ἵνα τί is the first line of the psalm. The quote had started at Τί.
    (
        r"εἰπὼν Ἵνα((?:\[\^[^\]]+\])*)\n\n> &nbsp;&nbsp;&nbsp;&nbsp;‘Τί",
        "εἰπὼν\n\n> &nbsp;&nbsp;&nbsp;&nbsp;‘Ἵνα\\1 τί",
    ),
    # The kick against the goads ends before ἀλλὰ ἀνάστηθι.
    (
        r"(σκληρόν σοι πρὸς κέντρα λακτίζειν)(</span>)",
        "\\1·\\2",
    ),
    # The Nestle comma closed the verse. The added clause now ends it.
    (
        r"λέγοντες περιτέμνεσθαι καὶ τηρεῖν τὸν νόμον((?:\s*\[\^[^\]]+\])+)\n> \*\*25\*\*",
        "λέγοντες περιτέμνεσθαι καὶ τηρεῖν τὸν νόμον,\\1\n> **25**",
    ),
    # καὶ μείναντες replaces the connective δέ.
    (
        r"Τρωγυλλίῳ( \[\^[^\]]+\]) τῇ δὲ ἐχομένῃ",
        "Τρωγυλλίῳ,\\1 τῇ ἐχομένῃ",
    ),
    # τῷ δὲ Παύλῳ is one phrase. Nestle's second τῷ was left beside it.
    (
        r"τῷ δὲ( \[\^[^\]]+\]) ἐπετράπη τῷ Παύλῳ",
        "τῷ δὲ Παύλῳ\\1 ἐπετράπη",
    ),
    # ᾗ and ὅτε are alternate ways to open the clause. The line keeps ὅτε.
    (
        r"ἐν ᾗ(\[\^[^\]]+\]) ἡμέρᾳ",
        "ἐν ἡμέρᾳ\\1",
    ),
    # The day clause ends before the eating clause. καὶ is in every open edition.
    (
        r"κυρίῳ οὐ φρονεῖ( \[\^[^\]]+\]) ὁ ἐσθίων",
        "κυρίῳ οὐ φρονεῖ·\\1 καὶ ὁ ἐσθίων",
    ),
    # The second μή is SBL's μή from the other clause. It reverses this one.
    (
        r"ἐὰν μὴ(\[\^[^\]]+\]) φάγωμεν περισσεύομεν\.(\[\^[^\]]+\])",
        "ἐὰν φάγωμεν περισσεύομεν.",
    ),
    # The psalm quotation closes before verse 29.
    (
        r"Τοῦ γὰρ κυρίου ἡ γῆ καὶ τὸ πλήρωμα αὐτῆς( \[\^[^\]]+\])\n\*\*29\*\* συνείδησιν",
        "“Τοῦ γὰρ Κυρίου ἡ γῆ καὶ τὸ πλήρωμα αὐτῆς.”\\1\n**29** Συνείδησιν",
    ),
    # τῇ is dative. The noun kept Nestle's nominative.
    (
        r"τῇ(\[\^[^\]]+\]) διακονία τῆς κατακρίσεως",
        "τῇ\\1 διακονίᾳ τῆς κατακρίσεως",
    ),
    # δι’ cannot stand before τῆς. SBL elides only when the article is absent.
    (
        r"δι’(\[\^[^\]]+\]) τῆς(\[\^[^\]]+\]) ἐπαγγελίας\.(\[\^[^\]]+\])",
        "διὰ τῆς ἐπαγγελίας.\\3",
    ),
    # The imperative closes the verse.
    (
        r"Ἀφίστασο ἀπὸ τῶν τοιούτων( \[\^[^\]]+\])",
        "Ἀφίστασο ἀπὸ τῶν τοιούτων.\\1",
    ),
    # SBL's δι’ αὑτοῦ follows the power. Nestle's αὐτοῦ is the possessive.
    (
        r"δυνάμεως δι’(\[\^[^\]]+\]) αὐτοῦ,",
        "δυνάμεως, δι’\\1 αὑτοῦ",
    ),
    # δῆλον is added before ὅτι. It does not take ὅτι's place.
    (
        r"δῆλον( \[\^[^\]]+\]) οὐδὲ",
        "δῆλον\\1 ὅτι οὐδὲ",
    ),
    # The added Amen closes the letter.
    (
        r"Ἀμήν( \[\^[^\]]+\])",
        "Ἀμήν.\\1",
    ),
    # The whole reply is one speech. εἰμι carries the breathing on iota.
    (
        r"Ἐγώ ἐιμι τὸ Α καὶ τὸ Ω, ὁ πρῶτος καὶ ὁ ἔσχατος· καί</span>(\[\^[^\]]+\]) <span style=\"color:#FF0000\">“Ὃ",
        "“Ἐγώ εἰμι τὸ Α καὶ τὸ Ω, ὁ πρῶτος καὶ ὁ ἔσχατος· καὶ</span>\\1 <span style=\"color:#FF0000\">ὃ",
    ),
    # The comma closed Nestle's shorter clause. ὅτι still follows the title.
    (
        r"ὁ ἦν, καὶ ὁ ἐρχόμενος( \[\^[^\]]+\])",
        "ὁ ἦν καὶ ὁ ἐρχόμενος,\\1",
    ),
    # ἀρχὴ καὶ τέλος belongs to the speech, and λέγει introduces it.
    (
        r"Ὦ,” ἀρχὴ καὶ τέλος( \[\^[^\]]+\]) λέγει",
        "Ὦ, ἀρχὴ καὶ τέλος,”\\1 λέγει",
    ),
    # The dative names the readers. It stands with ὑμῖν, not after the purpose.
    (
        r"ἔγραψα ὑμῖν ἵνα εἰδῆτε ὅτι ζωὴν ἔχετε αἰώνιον, καὶ ἵνα πιστεύητε εἰς τὸ ὄνομα τοῦ Υἱοῦ τοῦ Θεοῦ,( \[\^[^\]]+\]) τοῖς πιστεύουσιν εἰς τὸ ὄνομα τοῦ Υἱοῦ τοῦ Θεοῦ\.",
        "ἔγραψα ὑμῖν τοῖς πιστεύουσιν εἰς τὸ ὄνομα τοῦ Υἱοῦ τοῦ Θεοῦ, ἵνα εἰδῆτε ὅτι ζωὴν ἔχετε αἰώνιον, καὶ ἵνα πιστεύητε εἰς τὸ ὄνομα τοῦ Υἱοῦ τοῦ Θεοῦ\\1.",
    ),
)

NOTE_REPAIRS = (
    # No manuscript ends Mark after verse 9. The short ending stops at verse 8.
    (
        "Some manuscripts end the Gospel of Mark after verse 8 or 9.",
        "Some early manuscripts end the Gospel of Mark after verse 8.",
    ),
    ("Many Sources", "Many sources"),
    # The words in the line are the Greek the other editions lack.
    (
        "SBL, NE, WH, and BYZ do not include as their God",
        "SBL, NE, WH, and BYZ do not include αὐτῶν θεός.",
    ),
    ("NE does not include Σιδῶνος Καὶ.", "NE does not include καὶ Σιδῶνος."),
    # ἤ opens the next question. It is not part of the bread clause Nestle lacks.
    (
        "NE does not include ἄρτον μὴ λίθον ἐπιδώσει αὐτῷ ἢ.",
        "NE does not include ἄρτον μὴ λίθον ἐπιδώσει αὐτῷ.",
    ),
    # τί is no longer the first word of the quotation.
    ("Ἵνα‿ Τί", "Ἵνα‿ τί"),
    # The line spells the word in lowercase, after Τὸν.
    ("NE does not include Μὲν.", "NE does not include μὲν."),
    # The acute returns before the comma.
    ("NE does not include ἐγὼ.", "NE does not include ἐγώ."),
    # Nestle's article is nominative, and so is its noun.
    ("NE reads ἡ.", "NE reads ἡ διακονία."),
    # The two-word place name is a dative, agreeing with πόλει.
    ("Ἱερα‿ πόλει", "Ἱερᾷ‿ πόλει"),
    # The breathing of εἰμι sits on the iota. The note quotes the clause twice.
    (
        "TR includes Ἐγώ ἐιμι τὸ Α καὶ τὸ Ω, ὁ πρῶτος καὶ ὁ ἔσχατος· καί. NE does not include Ἐγώ ἐιμι τὸ Α καὶ τὸ Ω ὁ πρῶτος καὶ ὁ ἔσχατος καί.",
        "TR includes Ἐγώ εἰμι τὸ Α καὶ τὸ Ω, ὁ πρῶτος καὶ ὁ ἔσχατος· καί. NE does not include Ἐγώ εἰμι τὸ Α καὶ τὸ Ω ὁ πρῶτος καὶ ὁ ἔσχατος καί.",
    ),
    # δέκα carries an acute.
    ("ἑξακόσιοι δεκα ἕξ", "ἑξακόσιοι δέκα ἕξ"),
    # The title is capitalized, as in the rest of the letter.
    (
        "BYZ and TR Ἰησοῦν χριστὸν ἐν σαρκὶ ἐληλυθότα. NE does not include χριστὸν ἐν σαρκὶ ἐληλυθότα.",
        "BYZ and TR Ἰησοῦν Χριστὸν ἐν σαρκὶ ἐληλυθότα. NE does not include Χριστὸν ἐν σαρκὶ ἐληλυθότα.",
    ),
    # Nestle's readers are named after the statement, not after ὑμῖν.
    (
        "NE does not include καὶ ἵνα πιστεύητε εἰς τὸ ὄνομα τοῦ Υἱοῦ τοῦ Θεοῦ.",
        "NE reads ὑμῖν ἵνα εἰδῆτε ὅτι ζωὴν ἔχετε αἰώνιον τοῖς πιστεύουσιν εἰς τὸ ὄνομα τοῦ Υἱοῦ τοῦ Θεοῦ.",
    ),
    ("NA does Not include δὲ", "NA does not include δὲ"),
    # The second sentence repeats the first. NE is one of those editions.
    (
        "SBL, WH, and NA do not include Ἀμήν. NE does not include Ἀμήν.",
        "SBL, WH, NE, and NA do not include Ἀμήν.",
    ),
    # Initial rho takes the rough breathing.
    ("ῤεραντισμένον", "ῥεραντισμένον"),
    # The omission note had no sentence period.
    (
        "BYZ and TR κατακαήσεται; SBL, NE, WH ἔργα εὑρεθήσεται",
        "BYZ and TR κατακαήσεται; SBL, NE, WH ἔργα εὑρεθήσεται.",
    ),
    # Verse 35 is the mill. The field, and Matthew 24:40, are verse 36.
    (
        "NE does not include δύο ἔσονται ἐν τῷ ἀγρῷ ὁ εἷς παραληφθήσεται καὶ ὁ ἕτερος ἀφεθήσεται.",
        "NE does not include δύο ἔσονται ἐν τῷ ἀγρῷ ὁ εἷς παραληφθήσεται καὶ ὁ ἕτερος ἀφεθήσεται. See Matthew 24:40.",
    ),
    # The Byzantine phrase keeps ὅτι. Nestle lacks only δῆλον.
    (
        "BYZ and TR κόσμον, δῆλον. NE reads ὅτι.",
        "BYZ and TR κόσμον, δῆλον ὅτι. NE does not include δῆλον.",
    ),
    (
        "NE does not include καὶ μείναντες ἐν Τρωγυλλίῳ.",
        "NE does not include καὶ μείναντες ἐν Τρωγυλλίῳ. NE reads τῇ δὲ ἐχομένῃ.",
    ),
    (
        "NE does not include ὁ ἑκατόνταρχος παρέδωκεν τοὺς δεσμίους τῷ στρατοπεδάρχῃ τῷ δὲ.",
        "NE does not include ὁ ἑκατόνταρχος παρέδωκεν τοὺς δεσμίους τῷ στρατοπεδάρχῃ. NE reads ἐπετράπη τῷ Παύλῳ.",
    ),
)


# A reading repair can make a bracket note true but incomplete. The marker
# must be in that chapter's line, and the old note once in its definitions.
LATE_NOTES = (
    (
        "τοῖς τέκνοις αὐτῶν ἡμῖν",
        "NE does not include αὐτῶν.",
        "NE does not include αὐτῶν. NE reads ἡμῶν.",
    ),
    (
        "γράφει τὴν δικαιοσύνην τὴν ἐκ",
        "NE reads νόμου ὁ. NE does not include αὐτὰ.",
        "NE reads γράφει ὅτι τὴν. NE reads νόμου ὁ. NE does not include αὐτὰ.",
    ),
    (
        "αὐτὴ Σάρρα στεῖρα",
        "NE does not include στεῖρα.",
        "NE does not include στεῖρα. NE reads αὐτῇ Σάρρᾳ.",
    ),
)


# An elided preposition keeps the apostrophe. κατά, διά, and παρά are
# full forms: the stem here is a whole word, then a vowel.
_ELISION_STEM = (
    "ἀλλ|ἀπ|ἐπ|μεθ|μετ|καθ|δι|ἐφ|ἀφ|ὑπ|ὑφ|ἀνθ|ἀντ|κατ|παρ|"
    "Ἀλλ|Ἀπ|Ἐπ"
)
_ELISION_BEFORE_VOWEL = re.compile(
    rf"(?<![\u0370-\u03FF\u1F00-\u1FFF])({_ELISION_STEM})"
    rf"(?=\s+([\u0370-\u03FF\u1F00-\u1FFF]+))"
)
_ELISION_BEFORE_PERIOD = re.compile(
    r"(?<![\u0370-\u03FF\u1F00-\u1FFF])(δι|ἐφ|ἀφ)(?=\.)"
)
_APOSTROPHE = "\u2019"


def _vowel_word(word: str) -> bool:
    for ch in unicodedata.normalize("NFD", word):
        if unicodedata.category(ch) == "Mn":
            continue
        return ch.lower() in "αεηιουω"
    return False


def _coronis(stem: str, source: str) -> str:
    """Use the coronis this note already quotes, otherwise U+2019."""
    if (stem + "\u1fbd") in source or (stem + "\u1fbf") in source:
        return "\u1fbd"
    return _APOSTROPHE


def restore_note_elision(tail: str) -> str:
    """Put the coronis back on an elided word in a footnote.

    The tokenizers keep the Greek letters and drop the apostrophe, so
    ἀλλ’ ἐπὶ was published as ἀλλ ἐπὶ. The full forms κατά, διά, and
    παρά are not stems: a letter still follows them. A stem that the
    note already quotes with the Greek koronis keeps that character.
    """
    source = tail

    def before_vowel(match: re.Match[str]) -> str:
        if not _vowel_word(match.group(2)):
            return match.group(0)
        return match.group(1) + _coronis(match.group(1), source)

    def before_period(match: re.Match[str]) -> str:
        return match.group(1) + _coronis(match.group(1), source)

    tail = _ELISION_BEFORE_VOWEL.sub(before_vowel, tail)
    return _ELISION_BEFORE_PERIOD.sub(before_period, tail)


def quote_hestos(tail: str) -> str:
    """ἑστώς is an oxytone. Grave only when a Greek word follows in the note."""

    def repl(match: re.Match[str]) -> str:
        word = match.group(0)
        if word.startswith("Ἑ"):
            acute, grave = "Ἑστώς", "Ἑστὼς"
        else:
            acute, grave = "ἑστώς", "ἑστὼς"
        nxt = tail[match.end() :]
        if re.match(r"\s*[\u0370-\u03FF\u1F00-\u1FFF]", nxt):
            return grave
        return acute

    return re.sub(
        r"(?<![\u0370-\u03FF\u1F00-\u1FFF])[ἑἙ]στῶς(?![\u0370-\u03FF\u1F00-\u1FFF])",
        repl,
        tail,
    )


def acute_when_alone(tail: str) -> str:
    """A cited word takes the acute when no Greek word stands next to it.

    Before a period, or before English such as ``and``, the grave is the
    pause form. Ἐλιακεὶμ stays grave in ``Ἐλιακείμ Ἐλιακεὶμ`` because the
    Greek word before it is part of the same quotation.
    """

    def repl(match: re.Match[str]) -> str:
        word = match.group(0)
        accent = (_ultima(word) or ("none", 0, 0))[0]
        if accent != "grave":
            return word
        before = tail[: match.start()]
        after = tail[match.end() :]
        if re.search(r"[\u0370-\u03FF\u1F00-\u1FFF]\s*$", before):
            return word
        if re.match(r"\s*[\u0370-\u03FF\u1F00-\u1FFF]", after):
            return word
        return _set_ultima(word, "acute")

    return re.sub(
        r"(?<![\u0370-\u03FF\u1F00-\u1FFF])[\u0370-\u03FF\u1F00-\u1FFF]+",
        repl,
        tail,
    )


def dedupe_note_sentences(tail: str) -> str:
    """Drop a sentence that repeats the previous one in the same note.

    Accent repair can make ``NE reads Δαυεὶδ`` and ``NE reads Δαυείδ``
    the same sentence. One of them stays.
    """
    ending = "\n" if tail.endswith("\n") else ""
    lines: list[str] = []
    for line in tail.splitlines():
        if "]: " not in line:
            lines.append(line)
            continue
        prefix, body = line.split("]: ", 1)
        kept: list[str] = []
        # A spaced dot in ". . ." is not the end of a sentence.
        for part in re.split(r"(?<=[^\s.]\.)\s+", body):
            if part and part not in kept:
                kept.append(part)
        lines.append(prefix + "]: " + " ".join(kept))
    return "\n".join(lines) + ending


def apply_late_notes(text: str) -> str:
    """Add what Nestle reads when a repair has already changed the line."""
    head, sep, tail = text.partition("\n[^")
    for marker, source, target in LATE_NOTES:
        if marker not in head:
            continue
        count = tail.count(source)
        if count != 1:
            raise SystemExit(f"late note matched {count}, expected 1: {source}")
        tail = tail.replace(source, target, 1)
    if sep:
        tail = dedupe_note_sentences(
            acute_when_alone(quote_hestos(restore_note_elision(tail)))
        )
    return head + sep + tail


def _repairs(text: str) -> str:
    for source, target in REPAIRS:
        count = text.count(source)
        if count != 1:
            raise SystemExit(f"orthography repair matched {count}, expected 1: {source[:48]!r}")
        text = text.replace(source, target, 1)
    for source, target, expected in REPLACE_ALL:
        count = text.count(source)
        if count != expected:
            raise SystemExit(
                f"orthography repair matched {count}, expected {expected}: {source[:48]!r}"
            )
        text = text.replace(source, target)
    return text


def _lexical(text: str) -> str:
    for source, target in LEXICAL:
        text = re.sub(
            rf"(?<![\u0370-\u03FF\u1F00-\u1FFF]){re.escape(source)}(?![\u0370-\u03FF\u1F00-\u1FFF])",
            target,
            text,
        )
    return text


# The second μή in 1 Corinthians 8:8 is not a reading. Drop its two notes.
NOTE_LINE_REPAIRS = (
    (
        r"\n\[\^[^\]]+\]: ‹SBL› μὴ\.\n\[\^[^\]]+\]: NE reads ἐὰν φάγωμεν\.",
        "",
    ),
)


def apply_reading_orthography(text: str) -> str:
    """Apply the rules to the reading. Footnote definitions stay as written.

    A phrase moved into the line from a note can end on an acute that was
    right only because the note ended there. The reading is checked again
    after that move. Phrase repairs have already run on the prepared file.
    """
    for source, target in NOTE_LINE_REPAIRS:
        found = list(re.finditer(source, text))
        if len(found) > 1:
            raise SystemExit(
                f"note repair matched {len(found)}, expected at most 1: {source[:48]!r}"
            )
        if len(found) == 1:
            text = re.sub(source, target, text, count=1)
    head, sep, tail = text.partition("\n[^")
    for source, target in NOTE_REPAIRS:
        count = tail.count(source)
        if count > 1:
            raise SystemExit(
                f"note repair matched {count}, expected at most 1: {source[:48]!r}"
            )
        if count == 1:
            tail = tail.replace(source, target, 1)
    for source, target in READING_REPAIRS:
        count = head.count(source)
        if count > 1:
            raise SystemExit(
                f"reading repair matched {count}, expected at most 1: {source[:48]!r}"
            )
        if count == 1:
            head = head.replace(source, target, 1)
    for source, target in REGEX_REPAIRS:
        found = list(re.finditer(source, head))
        if len(found) > 1:
            raise SystemExit(
                f"reading repair matched {len(found)}, expected at most 1: {source[:48]!r}"
            )
        if len(found) == 1:
            head = re.sub(source, target, head, count=1)
    if "διὰ τῆς ἐπαγγελίας" in head:
        # The elision note and the article note described the fused reading.
        tail = re.sub(
            r"\n\[\^[^\]]+\]: BGB marks a spelling updated from Nestle where NA and SBL agree: δι’\*\.",
            "",
            tail,
            count=1,
        )
        tail = re.sub(
            r"\n\[\^[^\]]+\]: 〈NE〉 τῆς\.",
            "",
            tail,
            count=1,
        )
        old = "NE reads διὰ."
        if tail.count(old) > 1:
            raise SystemExit(f"note repair matched {tail.count(old)}, expected at most 1: {old}")
        tail = tail.replace(old, "SBL reads δι’ ἐπαγγελίας.", 1)
    if "δυνάμεως, δι’" in head and "αὑτοῦ" in head:
        marked = "‹SBL› δι’."
        if tail.count(marked) > 1:
            raise SystemExit(f"note repair matched {tail.count(marked)}, expected at most 1")
        tail = tail.replace(marked, "NE reads αὐτοῦ.", 1)
    # The fuller note already says NE lacks these words.
    fuller = "SBL, NE, WH, and BYZ do not include αὐτῶν θεός."
    combined = head + sep + tail
    if fuller in combined:
        match = re.search(
            r"\n\[\^([^\]]+)\]: NE does not include αὐτῶν θεός\.\n",
            combined,
        )
        if match:
            ident = match.group(1)
            combined = combined.replace(match.group(0), "\n")
            combined = combined.replace(f"[^{ident}]", "")
            combined = re.sub(r" {2,}", " ", combined)
            head, sep, tail = combined.partition("\n[^")
    revised = apply_greek_orthography(head, repairs=False) + sep + tail
    # Dropping a note leaves a gap in the chapter's letter order.
    from build_canon import assign_chapter_letters
    return assign_chapter_letters(revised)


def apply_greek_orthography(text: str, *, repairs: bool = True) -> str:
    """Repair accent sandhi and a few accents the morphology does not allow."""
    if repairs:
        text = _repairs(text)
    text = _lexical(text)
    parts: list[str] = []
    last = 0
    for match in GREEK.finditer(text):
        word = match.group()
        new = word
        if not (len(word) > 1 and word.isupper()):
            kind, folded, surface = _following(text, match.end())
            accent = (_ultima(word) or ("none", 0, 0))[0]
            # τίς and ἔστι carry their own accent, so they are not enclitic here.
            if (
                kind == "word"
                and folded in ENCLITIC
                and _fold(word) not in ENCLITIC
                and surface
                and not _has_accent(surface)
            ):
                new = _enclitic_throwback(word)
                accent = (_ultima(new) or ("none", 0, 0))[0]
                # The grave was right only while a non-enclitic followed.
                if accent == "grave":
                    new = _set_ultima(new, "acute")
                    accent = "acute"
            if (
                kind == "word"
                and folded not in ENCLITIC
                and _fold(word) not in INTERROGATIVE
                and accent == "acute"
            ):
                new = _set_ultima(new, "grave")
            elif kind == "pause" and accent == "grave":
                new = _set_ultima(new, "acute")
        parts.append(text[last:match.start()])
        parts.append(new)
        last = match.end()
    parts.append(text[last:])
    return "".join(parts)
