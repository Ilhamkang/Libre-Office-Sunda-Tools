# Attribution and licensing

This repository combines several sources. File-specific notices take
precedence over the repository-wide `LICENSE`.

## Dictionary data and linguistic reference

- **hunspell-su** by Taufik Rahmadiansyah, commit
  `d335421c6814a28686749ddeb3d65c064fb418db`.
  The original corpus files are available under
  `MPL-2.0 OR GPL-2.0-only OR LGPL-2.1-only`.
  This project uses the **MPL-2.0** option for the derived dictionary data.
  The original corpus files are kept in `vendor/hunspell-su/`.

- The affix and morphology rules are based on **Tatabasa Sunda Kiwari**
  (2003), the modern Sundanese grammar reference. The grammar text is a
  linguistic reference only; it is not redistributed with this package.
- **Kamus Basa Sunda** (Sacadibrata/Satjadibrata) and the legacy
  `dictionary_SU.txt` word list, as referenced by the original repository.
- **Wikikamus Basa Sunda** (<https://su.wiktionary.org>) for part of the
  Sundanese headword list. Wiktionary content is available under CC BY-SA;
  retain attribution when redistributing derived data.
- The original Indonesian dictionary by **Benitius Brevoort** was the basis
  of the earlier LibreOffice Indonesian/Sundanese package. Its historical
  notices are preserved in `info/long-description.txt`.

The source lexicon from `hunspell-su` was compiled with OCR from printed
dictionaries. A license notice in that repository does not by itself resolve
the rights of the original printed works. Before distributing a release,
verify the provenance of the OCR-derived entries or replace them with data
whose licensing is clear.

## Code

Build scripts, tests, and repository tooling are provided under the
repository's `LICENSE` (GNU GPL v3), unless a file says otherwise.

MPL-2.0 is compatible with GPL-3.0, so the combined distribution can be
released under GPL-3.0 while the imported data files retain their MPL-2.0
notice.

## Test corpus

`tests/corpus_sample.txt` is adapted from the Sundanese Wikipedia article
["Basa Sunda"](https://su.wikipedia.org/wiki/Basa_Sunda), licensed under
CC BY-SA.
