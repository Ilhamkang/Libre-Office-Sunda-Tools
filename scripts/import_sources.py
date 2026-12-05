#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the master lexicon from the imported sources.

Sources:
  * vendor/almamang/su_ID.dic  (hunspell-su, MPL-2.0)
  * dictionary_SU.txt          (legacy local word list)

The output is data/lexicon.tsv.  The Hunspell .dic file is generated from
that TSV by scripts/build_dic.py, so the TSV is the single source of truth.

Run from the repository root:
    python3 scripts/import_sources.py
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALMAMANG_DIC = ROOT / "vendor" / "almamang" / "su_ID.dic"
LEGACY_DIC = ROOT / "dictionary_SU.txt"

LEXICON_TSV = ROOT / "data" / "lexicon.tsv"
PHRASES_TXT = ROOT / "data" / "phrases.txt"
REVIEW_TSV = ROOT / "data" / "review_queue.tsv"

# Entries that need an explicit flag assignment.  These are the obvious
# undergeneration cases found while testing against a Sundanese corpus.
FLAG_FIXES: dict[str, str] = {
    "tulis": "D0K0M0PNa0e0k0n0",   # ditulis, nulis, tulisan, panulis, ...
    "turun": "D0M0a0e0k0n0",       # diturunkeun
    "guna": "D0K0M0a0e0k0n0",      # ngagunakeun
    "ulik": "K0M0a0n0",            # ulikan, diulik
    "dahar": "D0K0M0P0PIS0a0e0k0n0",
    "pangaruh": "K0a0n0",          # kapangaruhan
}

# Extra headwords/roots that the source lexicon did not have yet.  Keep the
# list small and reviewable; large additions belong in a separate dataset.
MANUAL_ENTRIES: dict[str, tuple[str, str]] = {
    "wae": ("", "particle variant"),
    "teh": ("", "particle variant"),
    "kituna": ("", "word"),
    "pikahareun": ("", "word"),
    "ngabédakeun": ("", "exact derived form"),
    "ngaliwatan": ("", "exact derived form"),
    "pangaruh": ("K0a0n0", "flag fix"),
    "susastra": ("K0a0", "root"),
    "foném": ("n0", "root"),
    "minangka": ("", "word"),
    "malayu": ("", "word"),
    "maké": ("", "word"),
    "populasi": ("", "loanword"),
    "parahyangan": ("", "proper noun"),
    "ciamis": ("", "proper noun"),
    "parahiangan": ("", "proper noun"),
}

# Phrases that should stay as phrases.  Hunspell tokenises on spaces, so these
# are documentation/future phrase data, not .dic entries.
MANUAL_PHRASES = [
    "di imah",
    "ka imah",
    "di mana",
]

# Heuristic review flags only; nothing here is deleted automatically.
INDONESIAN_CANDIDATES = {
    "yang",
    "tidak",
    "untuk",
    "dari",
    "rumah",
    "makan",
    "kapan",
    "dengan",
    "dalam",
    "karena",
    "sudah",
    "bapak",
    "adalah",
    "ialah",
    "siapa",
    "bagaimana",
    "mengapa",
}


def split_entry(line: str) -> tuple[str, str]:
    """Split a Hunspell dictionary line into (lemma, flags)."""
    base, _, flags = line.partition("/")
    return base.strip(), flags.strip()


def sort_key(word: str) -> tuple[str, str]:
    """Case/accent-insensitive sort key for stable, readable output."""
    decomposed = unicodedata.normalize("NFD", word.lower())
    plain = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
    return plain, word


def read_almamang() -> dict[str, dict[str, str]]:
    lines = ALMAMANG_DIC.read_text(encoding="utf-8").splitlines()
    if not lines or not lines[0].isdigit():
        raise SystemExit(f"{ALMAMANG_DIC}: first line must be an entry count")
    count = int(lines[0])
    entries = lines[1 : 1 + count]
    if len(entries) != count:
        raise SystemExit(f"{ALMAMANG_DIC}: expected {count} entries, got {len(entries)}")

    result: dict[str, dict[str, str]] = {}
    for line in entries:
        if not line.strip():
            continue
        base, flags = split_entry(line)
        key = base.lower()
        if key in result:
            continue
        result[key] = {
            "lemma": base,
            "flags": flags,
            "source": "almamang",
            "notes": "",
        }
    return result


def read_legacy() -> tuple[list[str], list[str]]:
    words: list[str] = []
    phrases: list[str] = []
    for line in LEGACY_DIC.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        # Drop any accidental tab-separated annotation.
        line = line.split("\t", 1)[0].strip()
        if " " in line:
            phrases.append(line)
        else:
            words.append(line)
    return words, phrases


def add_review(queue: list[tuple[str, str, str, str]], entry: dict[str, str]) -> None:
    base = entry["lemma"]
    reasons: list[str] = []
    if not any(c in "aeioué" for c in base.lower()):
        reasons.append("no_vowel")
    if len(base) >= 18:
        reasons.append("very_long")
    if any(c in "qxvz" for c in base.lower()):
        reasons.append("non_native_letters")
    if base.startswith("'"):
        reasons.append("leading_apostrophe")
    if len(base) == 1:
        reasons.append("single_letter")
    if base[:1].isupper():
        reasons.append("uppercase_initial")
    if base.lower() in INDONESIAN_CANDIDATES:
        reasons.append("indonesian_candidate")
    if reasons:
        queue.append((base, entry["flags"], entry["source"], ",".join(reasons)))


def main() -> None:
    entries = read_almamang()
    legacy_words, legacy_phrases = read_legacy()

    for word in legacy_words:
        key = word.lower()
        if key not in entries:
            entries[key] = {
                "lemma": word,
                "flags": "",
                "source": "local",
                "notes": "legacy local list",
            }

    for lemma, flags in FLAG_FIXES.items():
        key = lemma.lower()
        if key in entries:
            entries[key]["flags"] = flags
            entries[key]["notes"] = "flag fix"
        else:
            entries[key] = {
                "lemma": lemma,
                "flags": flags,
                "source": "manual",
                "notes": "flag fix",
            }

    for lemma, (flags, note) in MANUAL_ENTRIES.items():
        key = lemma.lower()
        entries[key] = {
            "lemma": lemma,
            "flags": flags,
            "source": "manual",
            "notes": note,
        }

    ordered = sorted(entries.values(), key=lambda item: sort_key(item["lemma"]))
    LEXICON_TSV.parent.mkdir(parents=True, exist_ok=True)
    with LEXICON_TSV.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write("lemma\tflags\tsource\tnotes\n")
        for item in ordered:
            handle.write(
                f"{item['lemma']}\t{item['flags']}\t{item['source']}\t{item['notes']}\n"
            )

    phrases = sorted(
        set(legacy_phrases) | set(MANUAL_PHRASES), key=sort_key
    )
    PHRASES_TXT.write_text("\n".join(phrases) + "\n", encoding="utf-8")

    review: list[tuple[str, str, str, str]] = []
    for item in ordered:
        add_review(review, item)
    with REVIEW_TSV.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write("lemma\tflags\tsource\treasons\n")
        for row in review:
            handle.write("\t".join(row) + "\n")

    print(f"{LEXICON_TSV}: {len(ordered)} entries")
    print(f"{PHRASES_TXT}: {len(phrases)} phrases")
    print(f"{REVIEW_TSV}: {len(review)} entries flagged for review")


if __name__ == "__main__":
    main()
