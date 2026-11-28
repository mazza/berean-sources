# Notice

This repository is not published by Berean Bible or Bible Hub.

The Hebrew, Aramaic, and Greek wording comes from materials Berean Bible
dedicated to the public domain under CC0 1.0 on 30 April 2023
(https://berean.bible/terms.htm). The downloads this pipeline reads are stored
in `archive/` with their sha256: the Berean tables TSV and the Berean Greek
Bible DOCX. Their URLs are in `manifest.json`. Those `berean.bible/downloads`
addresses now return 404. The same files are also published at
`https://bereanbible.com/bsb_tables.tsv` and `https://greekbible.org/bgb.docx`.
Backup copies from 28 November 2026 are listed in the README: the tables at
`https://web.archive.org/web/20261128124107/https://bereanbible.com/bsb_tables.tsv`
and the Greek DOCX at
`https://web.archive.org/web/20261128123943/https://greekbible.org/bgb.docx`.
The Greek backup matches `archive/bgb.docx`. The tables backup differs only in
two English glosses.

`prepared/` is the continuous Markdown built from those files. The table in
original-language order is `extra/tables-original-order.tsv`, written by
`pipeline/reorder_tables.py`. That file is word-level morphology. The Markdown
export leaves it beside the reading text.

The Hebrew and Aramaic line is the Masoretic text. Its paragraph, poetry, and
letter layout was added here. The Greek line keeps a Byzantine or Textus
Receptus reading when a note already quotes one, and it includes verses that
Nestle 1904 does not print, each with a footnote. `prepared/` stays the Nestle
extraction. Because of these choices, this text is not a verbatim copy of the
Berean Greek Bible. Berean ask that a derivative work not use the Berean name.
The repository is named `berean-sources` to identify the CC0 source, and the
README states that it is not their official text.

The Markdown structuring, the footnote identifiers, and the scripts are
dedicated to the public domain under CC0 1.0 (LICENSE).

`pipeline/verse_limits.tsv` is the Protestant verse maxima from the
Copenhagen Alliance versification file `eng.json`, © Copenhagen Alliance,
licensed CC BY-SA 4.0. It records how many verses each chapter has in that
numbering. It is not Bible wording.
