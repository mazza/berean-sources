# Quality

Checked with `python3 pipeline/verify.py` after `pipeline/build_canon.py`.

| Check | Result |
|---|---|
| 66 books, 1 189 chapters | pass |
| Verse numbers increase in every chapter | pass |
| 31 104 verse markers | pass |
| 6 075 footnotes, each marker defined once in its chapter, ids unique | pass |
| No book title inside `canon/` | pass |
| `CANON.md` links every chapter file | pass |
| `front/titles.md` has all 66 books | pass |
| All 16 restored verses in `pipeline/critical_verses.tsv` are in the Greek text | pass |
| No U+FFFD | pass |
| `extra/tables-original-order.tsv` matches the sha256 and size in `manifest.json` | pass |
| Red spans stay inside one verse, and a verse number is not inside one | pass |
| Edition marks `‹ › « » 〈 〉 ⧼ ⧽ ⇔ ‿ ¦` and a spelling star stay out of the reading and out of the notes | pass |

The Greek text is taken from `archive/bgb.docx` and the Hebrew from `archive/bsb_tables.tsv`. The scripts write `prepared/`. `hebrew_tsv_to_markdown.py` then applies `pipeline/ot-layout.json`, which adds the paragraph, poetry, and letter layout and does not change a Hebrew or Aramaic word. `build_canon.py` calls `apply_less_exotic.py`, `apply_witness.py`, `apply_plain_notes.py`, and `apply_red_speech.py` after the chapters are written. The less-exotic step puts a Byzantine or Textus Receptus reading into the Greek line when a footnote quotes one and the join is unambiguous, and it records the Nestle reading in that note. A red saying keeps the added words inside the span. `apply_witness.py` moves the edition marks into notes and records Nestle 1904 where the line differs. `apply_plain_notes.py` replaces those marks, and the spelling star, with a short English sentence, checked against `pipeline/nestle1904.tsv` and the SBL text in `tmp/sources/SBLGNT`. `apply_red_speech.py` closes a span at a verse or chapter break and opens it again after the next verse number when the saying continues. The Hebrew line is not edited. Running the Greek steps again changes nothing. The chapter split changes markup and footnote ids. The reading line keeps one order and one spelling. What the old marks meant is in `docs/notation.md`. `pipeline/errata.tsv` corrects a few Greek spellings, and the coverage scripts supply the Protestant verse numbers and the clauses the Berean notes attest. On 16 September 2026 the continuous Greek file passed the structure, Unicode, and Eulexis wordlist checks recorded in the bible-sources quality file (CLEAN, exit 0). The check that runs in this repository is `python3 pipeline/verify.py`.

3 John has 15 verses and Revelation 12 has 18. Those two numbers are Protestant versification supplied by `apply_protestant_coverage.py`. They are not rows in `pipeline/critical_verses.tsv`. The 16 verses on that list are in the body, each with a note. 1 John 5:7–8 in the body is the Scrivener 1894 wording, with an attestation note on verse 7.

This is not a critical edition and not the English Berean Standard Bible. Section headings and parallel references are Berean's. The words of Jesus keep the red marking Berean used.
