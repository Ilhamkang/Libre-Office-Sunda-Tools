# Tests

- `accept.txt` — words and derived forms that must be accepted.
- `reject.txt` — Indonesian-only or non-standard forms that must be rejected.
- `corpus_sample.txt` — a short Sundanese text used to measure token coverage.
- `../data/known_overgeneration.txt` — known false positives from the source
  lexicon's broad flag assignment; reported but not failed yet.

`corpus_sample.txt` is adapted from the Sundanese Wikipedia article
["Basa Sunda"](https://su.wikipedia.org/wiki/Basa_Sunda), licensed under
CC BY-SA. It is included only as a small regression corpus.

Run the checks with:

```sh
pip install -r requirements-dev.txt
python3 scripts/check_dict.py
```

The corpus coverage threshold defaults to 85% and can be overridden with
`MIN_COVERAGE=0.90`.
