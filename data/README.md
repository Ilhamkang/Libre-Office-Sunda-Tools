# Data files

- `lexicon.tsv` — master lexicon. Columns:
  - `lemma` — headword as written in the dictionary.
  - `flags` — Hunspell affix flags, concatenated two-character groups.
  - `source` — `hunspell-su`, `local`, or `manual`.
  - `notes` — provenance or review note.
- `phrases.txt` — multi-word expressions kept out of the Hunspell `.dic`.
- `review_queue.tsv` — heuristic review list; nothing here is removed
  automatically.
- `known_overgeneration.txt` — forms currently accepted by the broad flag
  assignment but expected to be rejected after the morphology audit.

Regenerate the master TSV from the vendored sources:

```sh
python3 scripts/import_sources.py
```

Then regenerate the Hunspell dictionary:

```sh
python3 scripts/build_dic.py
```

`su_ID.dic` is a build artifact. Edit `lexicon.tsv` (or the importer) rather
than editing `su_ID.dic` directly.
