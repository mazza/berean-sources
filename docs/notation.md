# Greek notation

The Greek text is the Berean Greek Bible (BGB). Its base is Nestle 1904. Berean prints an inline apparatus for words and for word order. This edition keeps one reading in the line and records the rest as notes. A reading named in a note is what that edition prints. It may match the line. `pipeline/apply_less_exotic.py`, called at the end of `build_canon.py`, moves a Byzantine or Textus Receptus reading quoted in a footnote into the line and leaves the Nestle wording in the note. The less familiar critical reading stays out of the line. Clauses the early manuscripts lack stay in the line when the note already says so. The Hebrew line is the Masoretic text and is not changed. A note that only offers another English rendering, a measure in inches or feet, or the meaning of a name is not kept. It belongs to the Berean Standard Bible. A note that compares another text, names a spelling, or cites a passage stays.

## Abbreviations

The footnotes use the abbreviations Berean prints with the Berean Standard Bible. Their front matter asks readers to see the Berean Bible website for the full account of these sources. The key is [Greek, Hebrew, and Aramaic Sources and Abbreviations](https://en.wikisource.org/wiki/Bible_%28Berean_Standard%29/Greek,_Hebrew_and_Aramaic_Sources_and_Abbreviations):

| Abbreviation | Source |
|---|---|
| NA | Nestle Aland, Novum Testamentum Graece |
| SBL | Society of Biblical Literature, Greek New Testament |
| ECM | Editio Critica Maior, Novum Testamentum Graecum |
| NE | Eberhard Nestle Novum Testamentum Graece |
| WH | Westcott and Hort, New Testament in the Original Greek |
| BYZ | The New Testament in the Original Greek: Byzantine Textform |
| GOC | Greek Orthodox Church, New Testament |
| TR | Scrivener’s Textus Receptus<br>Stephanus Textus Receptus |
| DSS | Dead Sea Scrolls |
| MT | Hebrew Masoretic Text: Westminster Leningrad Codex<br>Hebrew Masoretic Text: Biblia Hebraica Stuttgartensia |
| LXX | Greek OT Septuagint: Swete's Septuagint |
| SP | Samaritan Pentateuch |

Where a note quotes the LXX, the Greek is Henry Barclay Swete's text. Rahlfs is not quoted. When Swete's verse is not the verse of this edition, the note names Swete's reference, as in `LXX (Psalm 31:2)` or `LXX (3 Kingdoms 8:53)`. 1–2 Samuel are 1–2 Kingdoms, and 1–2 Kings are 3–4 Kingdoms. Ezra and Nehemiah are 2 Esdras. A Hebrew number that Swete prints only in parentheses is not that reference.

Abbreviations added in this edition:

| Abbreviation | Source |
|---|---|
| BGB | Berean Greek Bible |

A note names the edition by its abbreviation. The word-order and compound notes begin with BGB. `pipeline/apply_plain_notes.py` then writes that meaning in English. The marks below do not remain in the note or in the line. This section is the record of how that English was chosen.

## Words that stay in the line

A word that is not in Nestle 1904 stays in the line. The note marks it with the last edition, from left to right, that contains it, and says what Nestle 1904 has:

| Mark | Edition |
|---|---|
| `{TR}` | Scrivener, Textus Receptus |
| `⧼BYZ⧽` | Robinson-Pierpont, Byzantine |
| `(WH)` | Westcott and Hort |
| `〈NE〉` | Nestle 1904, when the word is in neither NA nor SBL |
| `[NA]` | Nestle-Aland 28 |
| `‹SBL›` | SBL Greek New Testament |

This file has no `{TR}` braces, no `(WH)`, and no `[NA]`. Those three are in Berean's published legend and are not in `archive/bgb.docx`. Byzantine words use `⧼BYZ⧽` in two places: 1 Corinthians 16:24 and Revelation 22:21. The Nestle brackets are `〈 〉` in the DOCX and `〈 〉` after NFC.

A square bracket or a parenthesis around a Greek phrase is not sentence punctuation and not the `[NA]` siglum. The phrase stays in the line, and the marks come off. Where the verse does not already quote that phrase, the note says Nestle 1904 does not include it, or quotes the Nestle words that stand in its place. A parenthesis that names a parallel passage stays, because that heading is English. Two orphan `]]` closers, at Luke 24:12 and Luke 24:40, are the end of the double brackets Westcott and Hort put around those whole verses. The note says that edition keeps the verse in print and marks it as an interpolation.

`« »` belongs to the word-order note, except one span. The guillemets are not left in the line. The words stay in the order the line already prints. In Mark 16 the guillemets open at verse 9 and close at verse 20, with no arrow. That span is the longer ending. The note says so. Every other `« »` in this file stands next to `⇔`.

A star in the DOCX marks a spelling updated from Nestle where NA and SBL agree. The reading keeps that spelling. Before the English pass, the note is `BGB marks a spelling updated from Nestle where NA and SBL agree: Ἐλθέτω*.` The published note drops the star and does not claim that NA agrees. It says what the line spells, what NE spells, and what SBL spells when the SBL text of the verse can be checked. `apply_witness.py` decides whether that note is kept:

- When the word is the Nestle 1904 spelling, the note is removed. The star does not mark a difference from that text. The uncial titles in Matthew 27:37, Mark 15:26, Luke 23:38, and John 19:19 are this case.
- When the public SBL text has a different word, the published note says that SBL does not spell the line's form. It does not say that SBL agrees. That is John 7:53 and the words in John 8:3–6 and 8:10 that SBL prints differently.
- When only the breathing or accent differs, the note names the Nestle spelling. Acts 1:19 `Ἁκελδαμάχ` and Acts 7:16 `Ἑμμὼρ` are this case.
- When the word is not in the verse in Nestle 1904 at all, the note says that Nestle does not include it. It is not called a spelling update.

Two stars in Revelation 17:5 sit on the uncial article `Ο`, which `pipeline/errata.tsv` corrects to `Η`. Those two are typos, not the spelling the line keeps, so they do not become spelling notes.

## Word order

Where NA or SBL order the words differently, Berean keeps the Nestle order and marks the other order:

```text
«Nestle order» ⇔ «NA and/or SBL order»
```

The arrow is not always between two guillemet spans. Often it stands between two words, or only one side is in guillemets.

The reading keeps the written order and drops the arrow. The pipeline first records the mark as:

```text
BGB marks a word-order variant here: «ἀφιέναι ἁμαρτίας» ⇔ «ἐπὶ τῆς γῆς».
```

`apply_plain_notes.py` then replaces that sentence. The published note names the two orders and, when the SBL text shows it, which phrase comes first in SBL.

The quote takes the guillemet span on each side of the arrow. A comma or a period between the span and the arrow still counts as that span. A side with no guillemets contributes the Greek word on that side. The note does not supply wording the DOCX does not print.

## Compound words

Berean marks a compound-word variant in one of two ways:

```text
Compound ‿ Word
Compound¦word
```

A chain such as `μὲν‿ οὖν‿ γε` is one note. The reading joins on a broken bar and keeps the space of an undertie. The pipeline first records the source as:

```text
BGB marks a compound-word variant here: ὅ¦τι.
```

The published note says what the line prints and what NE and SBL print, as one word or as separate words. It does not keep `‿` or `¦`.

Five marks keep a different spelling. The line uses that reading. The intermediate note quotes the mark:

| Mark | Reading |
|---|---|
| `ἀγαθὸν¦ποιῆσαι` | `ἀγαθὸν ποιῆσαι` |
| `κάτω¦κύψας` | `κάτω κύψας` |
| `Ἄρα¦Γε` | `Ἄραγε` |
| `Μή¦Ποτε` | `Μήποτε` |
| `καθ‿ εἷς` | `καθ’ εἷς` |

A wrong letter, accent, or breathing in the DOCX is corrected from `pipeline/errata.tsv`. These five readings are not rows there. `pipeline/greek_orthography.py` then applies the accent rules of the language: an oxytone acute becomes grave before another word, the acute returns before punctuation, and an enclitic does not move that acute. A circumflex is left alone. The same step repairs a few accents the morphology does not allow, such as the nominative `ἑστῶς`.

A mark at the end of a paragraph quotes the first Greek word of the next line. Acts 4:25 is that case: the line ends at `Ἵνα`, and the note quotes `Ἵνα‿ Τί`.

## Where the notes come from

`pipeline/greek_docx_to_markdown.py` reads `prepared/_work/bgb-edited.docx` and writes the footnotes with the sentences above, including the spelling star. `pipeline/build_canon.py` then gives each note its chapter letter and calls `apply_less_exotic.py`. That step rewrites only the notes whose Byzantine or Textus Receptus reading it moved into the line, and it leaves a red saying's span closed around the words it adds. `apply_witness.py` then takes `‹ ›`, `« »`, `〈 〉` and `⧼ ⧽` out of the reading and leaves the mark in a note. Where the reading differs from Nestle 1904 and the note does not already say so, the note records the Nestle wording. `apply_plain_notes.py` replaces the mark and the spelling star with the English sentence described above, checked against Nestle 1904 and SBL. `apply_red_speech.py` then keeps each red span inside one verse. `prepared/` is left unchanged. The bracket legend Berean publishes with the Greek text is at [greekbible.org](https://greekbible.org/).
