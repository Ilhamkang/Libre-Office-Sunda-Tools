#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the master lexicon from the imported sources.

Sources:
  * vendor/hunspell-su/su_ID.dic  (upstream Sundanese corpus, MPL-2.0)
  * dictionary_SU.txt             (legacy local word list)
  * data/sacadibrata.tsv          (optional, ignored generated input; word forms only)

The output is data/lexicon.tsv.  The Hunspell .dic file is generated from
that TSV by scripts/build_dic.py, so the TSV is the single source of truth.

Run from the repository root:
    python3 scripts/import_sources.py
"""

from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_DIC = ROOT / "vendor" / "hunspell-su" / "su_ID.dic"
LEGACY_DIC = ROOT / "dictionary_SU.txt"

LEXICON_TSV = ROOT / "data" / "lexicon.tsv"
SACADIBRATA_TSV = ROOT / "data" / "sacadibrata.tsv"  # optional ignored generated input

# Entries that need an explicit flag assignment. These are the obvious
# undergeneration/overgeneration cases found while testing against the
# Sundanese corpus and against the patterns in Tatabasa Sunda Kiwari.
FLAG_FIXES: dict[str, str] = {
    "tulis": "D0K0M0PNa0e0k0n0",   # ditulis, nulis, tulisan, panulis, ...
    "turun": "D0M0a0e0k0n0",       # diturunkeun
    "guna": "D0K0M0a0e0k0n0",      # ngagunakeun
    "ulik": "K0M0a0n0",            # ulikan, diulik
    "dahar": "D0M0Kaa0e0k0n0",     # ngadahar, kadaharan, dahareun
    "pangaruh": "K0a0n0",          # kapangaruhan
    "baca": "D0K0M0a0k0",          # maca, dibaca, bacaan
    "geulis": "Kae0M0n0",          # ngageulis, kageulisan, geulisna
    "imah": "n0",                  # imahna; avoid diimah/kaimah/paimah
}

# Extra derivational flags for roots whose patterns are illustrated in
# Tatabasa Sunda Kiwari. These are merged with the flags from the corpus.
FLAG_ADDITIONS: dict[str, str] = {
    "tumbak": "PNM0",       # panumbak, numbak
    "cekel": "PN",          # panyekel
    "patil": "PN",          # pamatil
    "layar": "B0",          # balayar
    "rempug": "B0",         # barempug
    "beungeut": "SI",       # sibeungeut
    "duruk": "SI",          # siduruk
    "gerendeng": "TG",      # tinggerendeng
    "jorélat": "TGPT",      # tingjorélat, patingjorélat
    "burudul": "TGPT",      # tingburudul, patingburudul
    "awak": "PG",           # pangawak
    "agung": "PG",          # pangagung
    "tani": "P6",           # pertanian
    "atur": "P6",           # peraturan
    "dusun": "Pa",          # padusunan
    "gawé": "Pa",           # pagawéan
    "guyub": "Pa",          # paguyuban
    "lembur": "P4",         # pilemburan
    "ruruh": "P4",          # piruruhan
    "huma": "Pe",           # pihumaeun
    "hujan": "Pe",          # pihujaneun
    "reueus": "Pe",         # pireueuseun
    "seuri": "Q3",          # pikaseurieun
    "lucu": "Q3",           # pikalucueun
    "cinta": "Q1",          # pikacinta, dipikacinta, mikacinta
    "indung": "R1",         # piindung, dipiindung, kapiindung
    "éling": "R1",          # piéling, dipiéling, kapiéling
    "alus": "P8",           # pangalusna
    "bedah": "M1",          # ngabedah
    "barak": "M1",          # ngabarak
    "golér": "M0",          # ngagolér
    "huit": "M0",           # ngahuit
    "jorag": "M0",          # ngajorag
    "lamar": "M0",          # ngalamar
    "rakit": "M0",          # ngarakit
    "wajit": "M0",          # ngawajit
    "yuga": "M0",           # ngayuga
    "guling": "T0",         # tiguling
    "dua": "M0",            # ngadua
    "rojong": "PN",         # pangrojong
    "hakan": "PN",          # panghakan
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
    # Roots cited in Tatabasa Sunda Kiwari but missing from the corpus.
    "manah": ("M0", "root from grammar example"),
    "nyatakeun": ("M0", "derived root from grammar example"),
    "bom": ("NG", "monosyllabic root"),
    "cét": ("NG", "monosyllabic root"),
    "cap": ("NG", "monosyllabic root"),
    "bar": ("NG", "monosyllabic root"),
    # Infixes cannot be expressed as Hunspell PFX/SFX rules, so the
    # lexicalised examples from the grammar are listed explicitly.
    "dalahar": ("", "infix -ar- form (dahar)"),
    "arabus": ("", "infix -ar- form (abus)"),
    "tinulis": ("", "infix -in- form (tulis)"),
    "sinerat": ("", "infix -in- form (serat)"),
    "tinemu": ("", "infix -in- form (temu)"),
    "tumetep": ("", "infix -um- form (tetep)"),
    "lumampah": ("", "infix -um- form (lampah)"),
    "gumantung": ("", "infix -um- form (gantung)"),
    # Irregular or coalesced derivations cited in the grammar.
    "titsolédat": ("", "ti- form with consonant cluster (solédat)"),
    "kamulyan": ("", "ka--an with /aa/ -> /a/ coalescence (mulya)"),
    "kanoman": ("", "ka--an with /aa/ -> /a/ coalescence (anom)"),
    "pamilon": ("", "pa--an with /ua/ -> /o/ coalescence (milu)"),
    "palaturan": ("", "per--an allomorph (atur)"),
    "paradaban": ("", "per--an allomorph (adab)"),
    "pangbarakan": ("", "paN-an form (barak)"),
    "pamatuhan": ("", "paN-an form (patuh)"),
    "panyawéran": ("", "paN-an form (sawér)"),
    "pangantén": ("", "paN-an form with coalescence (antian)"),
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


def merge_flags(existing: str, extra: str) -> str:
    """Append two-character flags that are not already present."""
    if len(existing) % 2 or len(extra) % 2:
        raise ValueError(f"flags must be 2-char groups: {existing!r}, {extra!r}")
    groups = [existing[index : index + 2] for index in range(0, len(existing), 2)]
    for index in range(0, len(extra), 2):
        flag = extra[index : index + 2]
        if flag not in groups:
            groups.append(flag)
    return "".join(groups)


def sort_key(word: str) -> tuple[str, str]:
    """Case/accent-insensitive sort key for stable, readable output."""
    decomposed = unicodedata.normalize("NFD", word.lower())
    plain = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
    return plain, word


def read_upstream() -> dict[str, dict[str, str]]:
    lines = UPSTREAM_DIC.read_text(encoding="utf-8").splitlines()
    if not lines or not lines[0].isdigit():
        raise SystemExit(f"{UPSTREAM_DIC}: first line must be an entry count")
    count = int(lines[0])
    entries = lines[1 : 1 + count]
    if len(entries) != count:
        raise SystemExit(f"{UPSTREAM_DIC}: expected {count} entries, got {len(entries)}")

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
            "source": "hunspell-su",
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



def read_sacadibrata() -> list[tuple[str, str]]:
    """Return (form, kind) for clean single-token Satjadibrata forms.

    Reads an optional ignored generated input file if present, and preserves
    already-imported `source=sacadibrata` rows from the current lexicon.
    Nothing here reads or requires generated work files in the repo.
    """
    out: list[tuple[str, str]] = []
    seen: set[str] = set()

    def add(form: str, kind: str, status: str = "valid", source: str = "sacadibrata") -> None:
        form = form.strip()
        kind = kind.strip()
        if not form:
            return
        if source != "sacadibrata" and status != "valid":
            return
        if status and status != "valid" and source != "sacadibrata":
            return
        if any(c.isspace() for c in form) or "/" in form:
            return
        key = form.lower()
        if key in seen:
            return
        seen.add(key)
        out.append((form, kind))

    for path in (SACADIBRATA_TSV, LEXICON_TSV):
        if not path.exists():
            continue
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            for row in reader:
                source = (row.get("source") or "").strip()
                status = (row.get("status") or "").strip()
                # generated extraction file
                if "form" in (reader.fieldnames or []):
                    add(row.get("form") or "", row.get("kind") or "", status, source or "sacadibrata")
                # current master lexicon
                elif source == "sacadibrata":
                    add(row.get("lemma") or "", row.get("notes") or "", "valid", source)
    return out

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
    entries = read_upstream()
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

    # Satjadibrata (Kamus Basa Sunda, 2005) lemmas and sublemmas.
    # Only clean single-token word forms are imported; definitions and
    # multiword examples are kept out of the Hunspell dictionary.
    for form, kind in read_sacadibrata():
        key = form.lower()
        if key in entries:
            # keep existing curated flags/source; do not mutate existing rows
            continue
        entries[key] = {
            "lemma": form,
            "flags": "",
            "source": "sacadibrata",
            "notes": kind,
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

    for lemma, flags in FLAG_ADDITIONS.items():
        key = lemma.lower()
        if key in entries:
            entries[key]["flags"] = merge_flags(entries[key]["flags"], flags)
            entries[key]["notes"] = "flag addition"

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
            row = [
                item["lemma"],
                item["flags"],
                item["source"],
                item["notes"],
            ]
            # Omit empty trailing fields so generated TSV lines stay clean.
            while row and not row[-1]:
                row.pop()
            handle.write("\t".join(row) + "\n")

    # Multiword phrases and review notes are not spellchecker package data
    # and are intentionally not emitted as generated work files.
    print(f"{LEXICON_TSV}: {len(ordered)} entries")


if __name__ == "__main__":
    main()
