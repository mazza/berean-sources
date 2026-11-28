# Berean sources

This text is for someone revising a translation or starting one. It is the Hebrew, Aramaic, and Greek of Scripture, set out so the shape of the writing is visible and the variant readings a translator has to weigh are in the notes.

It is drawn from Berean Bible materials and published here as chapter Markdown. This is **not** an official repository of Berean Bible or Bible Hub. They dedicated the texts to the public domain (CC0) on 30 April 2023 so that other people could use them. The repository is named `berean-sources` because the Old Testament, the New Testament, and the morphology table come from different files on their site. It is not the Berean Standard Bible, the Berean Literal Bible, the Berean Study Bible, the Berean Greek Bible, or the Berean Interlinear Bible.

Berean ask that a work which varies from their official text not use the Berean name. This text does vary, in the ways described below. The name of the repository only identifies the CC0 source.

## What is in the line

The Hebrew and Aramaic are the Masoretic text Berean distributes, in the Westminster Leningrad Codex tradition. The Hebrew wording is not edited. A New Testament quotation is not rewritten toward the Hebrew.

The Greek base is Nestle 1904, the open text the Berean Greek Bible starts from. The line does not always stay with that base. Where a footnote already quotes a Byzantine or Textus Receptus reading, and the join is unambiguous, that reading is what the line prints, and the note records Nestle. A note that says the early manuscripts lack a clause does not remove the clause. The less familiar critical reading stays in the note. The aim is to put the fuller, more familiar form in front of the translator, and to leave the other form where it can be seen, without choosing the harder reading on the translator's behalf.

Verses widely printed in the Byzantine text and the Textus Receptus, and absent from Nestle 1904, are printed in the chapter with a footnote. There are sixteen, listed in [`pipeline/critical_verses.tsv`](pipeline/critical_verses.tsv). The words are not in brackets. A Berean note that records a Byzantine or Textus Receptus clause is also placed in that verse, so a Protestant edition is not missing its wording. The account of the woman caught in adultery (John 7:53–8:11) and the longer ending of Mark are in the line on that principle. 1 John 5:7–8 includes the heavenly witnesses in the wording of Scrivener 1894, with an attestation note on verse 7.

3 John 15 and Revelation 12:18 are a separate renumbering, not rows on that list. The sentences were already in the Berean download. `apply_protestant_coverage.py` gives them the Protestant verse numbers.

A spelling the line already has, and Nestle 1904 does not, stays in the line. The note says what Nestle prints and, where the public SBL text could be checked, what SBL prints. The note does not claim that NA or ECM agree. Those editions were not used to assert a reading. Where a spelling star in the source sat on a form that is simply Nestle's own spelling, no note is made. The details are in [`docs/notation.md`](docs/notation.md).

In the notes, TR covers both Scrivener's 1894 text and Stephanus. Where those two were checked and they differ, the note names the one that has the phrase. BYZ was checked against Robinson-Pierpont 2018.

Footnote identifiers follow the order of the notes in the chapter: `a`, `b`, through `z`, then `aa`. The letter is not a label from the Berean file, and it is not a private final letter kept aside for generated notes.

## How the text is laid out

The Berean tables do not lay out the Old Testament. Paragraphs, poetry, lists of names, and letters quoted inside a narrative were added here, on the same plan as the Greek. The line breaks are those of the VFE Old Testament, one decision per verse, stored in `pipeline/ot-layout.json`. `apply_ot_layout.py` applies them. It does not change a Hebrew or Aramaic word. This is a reading layout for someone following the text. It is not the petuhah and setumah division of the Leningrad manuscript.

A letter quoted inside the narrative, in either testament, is a Markdown blockquote (`>`). The address stays outside the block. In the Greek that is the letter in Acts 15, the letter in Acts 23, and the seven messages in Revelation 2–3. James 1 stays an ordinary epistle opening. `apply_nt_letters.py` does this for the Greek and does not change a Greek word.

The words of Jesus keep the red marking Berean used. A saying that runs into the next verse closes before the verse number and opens again after it. `apply_red_speech.py` does that. It does not change a Greek word. The narrator stays outside the red in Luke 15:11 (`Εἶπεν δέ`), in the parenthesis of John 7:22, and at Matthew 24:15 and Mark 13:14 (`ὁ ἀναγινώσκων νοείτω`).

## Where to look

| Piece | Where |
|---|---|
| Upstream | [Berean Bible downloads](https://berean.bible/downloads.htm), CC0 |
| Terms | [berean.bible/terms.htm](https://berean.bible/terms.htm) |
| Downloads the pipeline reads | `archive/bsb_tables.tsv`, `archive/bgb.docx` |
| Chapters | [CANON.md](CANON.md) |
| Notice and titles | [`front/`](front/) |
| Morphology, original-language order | [`extra/tables-original-order.tsv`](extra/tables-original-order.tsv) |
| Checks | [`QUALITY.md`](QUALITY.md) |
| Greek notation, abbreviations | [`docs/notation.md`](docs/notation.md) |
| Inventory | [`manifest.json`](manifest.json) |

## Path

```text
https://berean.bible/downloads/bsb_tables.tsv
  → pipeline/fetch_archive.py
  → archive/bsb_tables.tsv
       → pipeline/hebrew_tsv_to_markdown.py → prepared/hebrew-ot.md
         (the script then calls apply_ot_layout, using pipeline/ot-layout.json)
       → pipeline/reorder_tables.py         → extra/tables-original-order.tsv

https://berean.bible/downloads/bgb.docx
  → pipeline/fetch_archive.py
  → archive/bgb.docx
       → pipeline/prepare_greek_docx.py      → prepared/_work/bgb-edited.docx
       → pipeline/greek_docx_to_markdown.py  → prepared/greek-nt.md
         (pipeline/errata.tsv, pipeline/critical_verses.tsv;
          the script calls apply_berean_errata, apply_verse_completeness,
          apply_protestant_coverage, and apply_nt_letters —
          they are not separate steps)

prepared/hebrew-ot.md + prepared/greek-nt.md
  → pipeline/build_canon.py → canon/NN-BBB/CC.md
    (the script then calls apply_less_exotic.py, apply_witness.py,
     apply_plain_notes.py, and apply_red_speech.py;
     prepared/ is not rewritten)
```

Those two `berean.bible/downloads` addresses are the ones recorded in `manifest.json`. They now return 404. The files are also published at `https://bereanbible.com/bsb_tables.tsv` and `https://greekbible.org/bgb.docx`. The copies in `archive/` are the ones this text is built from. `fetch_archive.py` downloads again only when the sha256 does not match the manifest, so a newer file at the new address is not taken in silence.

`archive/` keeps the downloads unchanged. `prepared/` is the continuous text. `canon/` is the chapter result. `prepared/_work/` is not stored in Git. The Greek steps need `python-docx`.

Backup copies, captured on 28 November 2026:

```text
https://web.archive.org/web/20261128124107/https://bereanbible.com/bsb_tables.tsv
https://web.archive.org/web/20261128123943/https://greekbible.org/bgb.docx
```

The Greek backup is the same file as `archive/bgb.docx`. The tables backup is the copy dated 27 October 2026. It differs from `archive/bsb_tables.tsv` only in two English glosses in the `BSB version` column. The Hebrew, Aramaic, and Greek cells are the same.

## Rebuild

```bash
python3 pipeline/fetch_archive.py
python3 pipeline/hebrew_tsv_to_markdown.py
python3 pipeline/reorder_tables.py
python3 pipeline/prepare_greek_docx.py
python3 pipeline/greek_docx_to_markdown.py
python3 pipeline/build_canon.py
python3 pipeline/verify.py
```

That reproduces `prepared/`, `extra/tables-original-order.tsv`, and `canon/` from the downloads, then checks the result.

`build_canon.py` calls `apply_plain_notes.py`, which checks SBL readings against the SBL Greek New Testament. That text is not part of this repository. Clone [Faithlife/SBLGNT](https://github.com/Faithlife/SBLGNT) so that `tmp/sources/SBLGNT/data/sblgnt/text/` contains the book files (`Matt.txt`, and the rest). `tmp/` is not stored in Git. Without it, `build_canon.py` stops at the plain-note step. Nestle 1904, used by the same step, is already in `pipeline/nestle1904.tsv`.

## Joined Markdown

```bash
python3 pipeline/build_bible.py [--original] [--testament ot|nt] [--output PATH]
```

`build_bible.py` reads the chapters in `canon/` and writes one Markdown file. `--testament ot` keeps the Hebrew and Aramaic books (folders 01-39). `--testament nt` keeps the Greek books (folders 41-67). Omit it for both. Without `--original` the book titles are the ordinary English names (`# Psalms`). With `--original`, the provenance notice comes first and the book titles are the ones Berean prints (`# Psalm`). The output goes to `dist/`, which is not stored in Git. The file name gains `-original`, `-ot`, and `-nt` to match the options. `--output` replaces that path and keeps the same selection.

The morphology table in `extra/` stays a separate file. Its scope is both testaments, in one original-language order, so `--testament` does not split it. See [`docs/format.md`](docs/format.md).

## License

The Berean source text and this structuring are [CC0 1.0](LICENSE). The verse-maximum table used by the check is Copenhagen `eng.json`, which is CC BY-SA 4.0. It is a count of verses, not the wording. See [`NOTICE.md`](NOTICE.md).
