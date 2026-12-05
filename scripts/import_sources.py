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
    "éling": "M0R1",        # ngéling; piéling, dipiéling, kapiéling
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
    # Proper nouns / Sundanese spelling corrections (no push).
    # capitalized administrative names (single-token; multiword is token-wise)
        "Bekasi": ("", "proper noun"),
    "Bogor": ("", "proper noun"),
    "Ciamis": ("", "proper noun"),
    "Cianjur": ("", "proper noun"),
    "Cirebon": ("", "proper noun"),
    "Garut": ("", "proper noun"),
    "Indramayu": ("", "proper noun"),
    "Karawang": ("", "proper noun"),
    "Kuningan": ("", "proper noun"),
    "Majalengka": ("", "proper noun"),
    "Pangandaran": ("", "proper noun"),
    "Purwakarta": ("", "proper noun"),
    "Subang": ("", "proper noun"),
    "Sukabumi": ("", "proper noun"),
    "Sumedang": ("", "proper noun"),
    "Tasikmalaya": ("", "proper noun"),
    "Banjar": ("", "proper noun"),
    "Cimahi": ("", "proper noun"),
    "Depok": ("", "proper noun"),
    "Lebak": ("", "proper noun"),
    "Pandeglang": ("", "proper noun"),
    "Serang": ("", "proper noun"),
    "Tangerang": ("", "proper noun"),
    "Cilegon": ("", "proper noun"),
    "Selatan": ("", "proper noun"),
    # Administrative / kingdom / sultanate terms.
    # Capitalized holders seen in systematic Wikipedia/Wikidata/KPU sources.
    "Sutardjo": ("", "Sutardjo Kertohadikusumo"), "Kertohadikusumo": ("", "Sutardjo Kertohadikusumo"),
    "Datuk": ("", "Datuk Djamin"), "Djamin": ("", "Datuk Djamin"), "Murdjani": ("", "governor"),
    "Sewaka": ("", "R Mas Sewaka / R Mas Sewara"), "Sewara": ("", "R Mas Sewara"), "Bratakusumah": ("", "Ukar Bratakusumah"),
    "Sanusi": ("", "Sanusi Hardjadinata"), "Hardjadinata": ("", "Sanusi Hardjadinata"), "Gandamana": ("", "Ipik Gandamana"),
    "Mashudi": ("", "governor"), "Solihin": ("", "Solihin Gautama Purwanegara"), "Purwanegara": ("", "Solihin Gautama Purwanegara"),
    "Aang": ("", "Aang Kunaefi"), "Kunaefi": ("", "Aang Kunaefi"), "Yogie": ("", "Yogie Suardi Memet"), "Memet": ("", "Yogie Suardi Memet"),
    "Nuriana": ("", "R Nuriana"), "Danny": ("", "Danny Setiawan"), "Setiawan": ("", "Danny Setiawan / Erwan Setiawan"),
    "Heryawan": ("", "Ahmad Heryawan"), "Kamil": ("", "Ridwan Kamil"), "Mulyadi": ("", "Dedi Mulyadi"),
    "Erwan": ("", "Erwan Setiawan"), "Dedi": ("", "Dedi Mulyadi"),
    "Hakamuddin": ("", "Hakamuddin Djamal"), "Hakamudin": ("", "Hakamudin Djamal"), "Djamal": ("", "Djamal"), "Munandar": ("", "Djoko Munandar"), "Djoko": ("", "Djoko Munandar"),
    "Atut": ("", "Ratu Atut Chosiyah"), "Chosiyah": ("", "Ratu Atut Chosiyah"), "Chosiyag": ("", "variant"),
    "Masduki": ("", "Mohammad Masduki"), "Karno": ("", "Rano Karno"), "Rano": ("", "Rano Karno"),
    "Irawan": ("", "Nata Irawan"), "Wahidin": ("", "Wahidin Halim"), "Halim": ("", "Wahidin Halim"),
    "Andika": ("", "Andika Hazrumy"), "Hazrumy": ("", "Andika Hazrumy"), "Hazrumi": ("", "variant"), "Hazrummy": ("", "variant"),
    "Muktabar": ("", "Al Muktabar"), "Ucok": ("", "Ucok Abdulrauf"), "Abdulrauf": ("", "Ucok Abdulrauf"),
    "Andra": ("", "Andra Soni"), "Soni": ("", "Andra Soni"), "Achmad": ("", "Achmad Dimyati Natakusumah"), "Dimyati": ("", "Achmad Dimyati Natakusumah"), "Natakusumah": ("", "Achmad Dimyati Natakusumah"),
    "Dadang": ("", "Dadang Supriatna"), "Supriatna": ("", "Dadang Supriatna"), "Nasser": ("", "Dadang M Nasser"),
    "Jeje": ("", "Jeje Ritchie Ismail"), "Ritchie": ("", "Ritchie Ismail"), "Ismail": ("", "Ismail"),
    "Wiranatakusumah": ("", "Wiranatakusumah"), "Kusumahdilaga": ("", "Kusumahdilaga"), "Martanegara": ("", "Martanegara"),
    "Sumadipradja": ("", "Sumadipradja"), "Suriaputra": ("", "Suriaputra"), "Wiradiputra": ("", "Wiradiputra"),
    "Méméd": ("", "Méméd Ardiwilaga; é taling"), "Ardiwilaga": ("", "Ardiwilaga"), "Anumerta": ("", "Anumerta Masturi"), "Masturi": ("", "Anumerta Masturi"),
    "Sumantri": ("", "Lily Sumantri"), "Sobarna": ("", "Obar Sobarna"), "Jatipermana": ("", "Hatta Jatipermana"),
    # office titles + holders; multiword titles are token-wise
    "Bupati": ("", "proper office title"),
    "Gubernur": ("", "proper office title"),
    "Wali": ("", "proper office title"),
    "Wakil": ("", "proper office title"),
    "Penjabat": ("", "proper office title"),
    "Pelaksana": ("", "proper office title"),
    "Petahana": ("", "proper office title"),
    "Salakanagara": ("", "ancient kingdom"),
    "Kawali": ("", "ancient capital / kingdom site"),
    "Saunggalah": ("", "ancient capital / kingdom site"),
    "Kasepuhan": ("", "Cirebon sultanate branch"),
    "Kacirebonan": ("", "Cirebon sultanate branch"),
    "Kaprabonan": ("", "Cirebon sultanate branch"),
    "Panjalu": ("", "ancient kingdom"),
    "Kendan": ("", "ancient kingdom"),
    "Tembong": ("", "Tembong Agung"),
    "Larang": ("", "Sumedang Larang"),
    "Cirebon": ("", "kingdom + city"),
    "Sumedang": ("", "Sumedang Larang + city"),
    "Kabupatén": ("", "regency; é taling"),

    "Kota": ("", "city"),
    "Kecamatan": ("", "district"),
    "Barat": ("", "west component"),
    "Banten": ("", "province / kingdom"),
    "Jawa Barat": ("", "province name; no morphological split"),
    "Jawa": ("", "province component"),
    "Barat": ("", "west component"),

    "Kasultanan": ("", "sultanate marker"),
    "Kasultanan Banten": ("", "nomina / kasultanan full name; no morphological split"),
    "Sultan": ("", "sultan title"),
    "Sunan": ("", "wali sanga / sultan title"),
    "Sri": ("", "honorific"),
    "Prabu": ("", "king title"),
    "Prabu Siliwangi": ("", "nomina / raja full name; no morphological split"),
    "Raja": ("", "king title"),
    "Ratu": ("", "queen title"),
    "Pakuan": ("", "Pakuan Pajajaran component"),
    "Pakuan Pajajaran": ("", "nomina / karajaan full name; no morphological split"),
    "Pajajaran": ("", "nomina / karajaan name; no morphological split"),
    "Tarumanagara": ("", "nomina / karajaan name; no morphological split"),
    "Galuh": ("", "nomina / karajaan/place name; no morphological split"),
    "Sumedang Larang": ("", "nomina / karajaan name; no morphological split"),
    "Karajaan Galuh": ("", "nomina / karajaan full name; no morphological split"),
    "Karajaan Sunda": ("", "nomina / karajaan full name; no morphological split"),
    "Karajaan Tarumanagara": ("", "nomina / karajaan full name; no morphological split"),
    "Karajaan Sumedang Larang": ("", "nomina / karajaan full name; no morphological split"),
    "Karajaan Cirebon": ("", "nomina / karajaan full name; no morphological split"),
    "Kasultanan Cirebon": ("", "nomina / kasultanan full name; no morphological split"),

    "Karajaan Pajajaran": ("", "nomina / karajaan full name; no morphological split"),
    "Siliwangi": ("", "nomina / raja name; no morphological split"),

    
    "Tarumanagara": ("", "ancient kingdom"),
    "Baduga": ("", "Sri Baduga Maharaja component"),
    "Sri Baduga Maharaja": ("", "nomina / raja full name; no morphological split"),
    "Maharaja": ("", "maharaja title"),
    "Karajaan": ("", "kingdom marker; Karajaan X and X"),
    "Kasultanan": ("", "sultanate marker; Kasultanan X and X"),
    "Pangéran": ("", "prince title; é taling"),
    "Méméd": ("", "proper name; é taling"),
    # all West Java 27 + Banten 8 names as nomina; multiword no affix.
    "Kabupatén Bandung": ("", "nomina; kabupatén/kota"),
    "Kabupatén Bandung Barat": ("", "nomina; kabupatén/kota"),
    "Kabupatén Bekasi": ("", "nomina; kabupatén/kota"),
    "Kabupatén Bogor": ("", "nomina; kabupatén/kota"),
    "Kabupatén Ciamis": ("", "nomina; kabupatén/kota"),
    "Kabupatén Cianjur": ("", "nomina; kabupatén/kota"),
    "Kabupatén Cirebon": ("", "nomina; kabupatén/kota"),
    "Kabupatén Garut": ("", "nomina; kabupatén/kota"),
    "Kabupatén Indramayu": ("", "nomina; kabupatén/kota"),
    "Kabupatén Karawang": ("", "nomina; kabupatén/kota"),
    "Kabupatén Kuningan": ("", "nomina; kabupatén/kota"),
    "Kabupatén Majalengka": ("", "nomina; kabupatén/kota"),
    "Kabupatén Pangandaran": ("", "nomina; kabupatén/kota"),
    "Kabupatén Purwakarta": ("", "nomina; kabupatén/kota"),
    "Kabupatén Subang": ("", "nomina; kabupatén/kota"),
    "Kabupatén Sukabumi": ("", "nomina; kabupatén/kota"),
    "Kabupatén Sumedang": ("", "nomina; kabupatén/kota"),
    "Kabupatén Tasikmalaya": ("", "nomina; kabupatén/kota"),
    "Kota Bandung": ("", "nomina; kabupatén/kota"),
    "Kota Banjar": ("", "nomina; kabupatén/kota"),
    "Kota Bekasi": ("", "nomina; kabupatén/kota"),
    "Kota Bogor": ("", "nomina; kabupatén/kota"),
    "Kota Cimahi": ("", "nomina; kabupatén/kota"),
    "Kota Cirebon": ("", "nomina; kabupatén/kota"),
    "Kota Depok": ("", "nomina; kabupatén/kota"),
    "Kota Sukabumi": ("", "nomina; kabupatén/kota"),
    "Kota Tasikmalaya": ("", "nomina; kabupatén/kota"),
    "Bandung": ("", "nomina; kabupatén/kota"),
    "Bandung Barat": ("", "nomina; kabupatén/kota"),
    "Bekasi": ("", "nomina; kabupatén/kota"),
    "Bogor": ("", "nomina; kabupatén/kota"),
    "Ciamis": ("", "nomina; kabupatén/kota"),
    "Cianjur": ("", "nomina; kabupatén/kota"),
    "Cirebon": ("", "nomina; kabupatén/kota"),
    "Garut": ("", "nomina; kabupatén/kota"),
    "Indramayu": ("", "nomina; kabupatén/kota"),
    "Karawang": ("", "nomina; kabupatén/kota"),
    "Kuningan": ("", "nomina; kabupatén/kota"),
    "Majalengka": ("", "nomina; kabupatén/kota"),
    "Pangandaran": ("", "nomina; kabupatén/kota"),
    "Purwakarta": ("", "nomina; kabupatén/kota"),
    "Subang": ("", "nomina; kabupatén/kota"),
    "Sukabumi": ("", "nomina; kabupatén/kota"),
    "Sumedang": ("", "nomina; kabupatén/kota"),
    "Tasikmalaya": ("", "nomina; kabupatén/kota"),
    "Banjar": ("", "nomina; kabupatén/kota"),
    "Cimahi": ("", "nomina; kabupatén/kota"),
    "Depok": ("", "nomina; kabupatén/kota"),
    "Kabupatén Lebak": ("", "nomina; kabupatén/kota"),
    "Kabupatén Pandeglang": ("", "nomina; kabupatén/kota"),
    "Kabupatén Serang": ("", "nomina; kabupatén/kota"),
    "Kabupatén Tangerang": ("", "nomina; kabupatén/kota"),
    "Kota Cilegon": ("", "nomina; kabupatén/kota"),
    "Kota Serang": ("", "nomina; kabupatén/kota"),
    "Kota Tangerang": ("", "nomina; kabupatén/kota"),
    "Kota Tangerang Selatan": ("", "nomina; kabupatén/kota"),
    "Lebak": ("", "nomina; kabupatén/kota"),
    "Pandeglang": ("", "nomina; kabupatén/kota"),
    "Serang": ("", "nomina; kabupatén/kota"),
    "Tangerang": ("", "nomina; kabupatén/kota"),
    "Cilegon": ("", "nomina; kabupatén/kota"),
    "Tangerang Selatan": ("", "nomina; kabupatén/kota"),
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

    # Generic words that should remain usable in normal lowercase text (not proper names).
    LOWERCASE_COMMON = {
        "kabupatén", "kota", "kecamatan", "bupati", "gubernur", "wali", "wakil",
        "penjabat", "pelaksana", "petahana",
    }
    for lemma, (flags, note) in MANUAL_ENTRIES.items():
        key = lemma.lower()
        existing = entries.get(key)
        preserve_lower = key in LOWERCASE_COMMON
        entries[key] = {
            "lemma": (existing["lemma"] if existing and preserve_lower else lemma),
            "flags": flags,
            "source": "manual",
            "notes": note,
        }
    entries["cianjur"]={"lemma":"Cianjur","flags":"","source":"manual","notes":"proper noun"}

    # user request: do not accept these forms as dictionary lemmas
    REMOVED_FORMS = {"cianjur"}
    ordered_list = [item for key, item in entries.items() if key != "cianjur" or item["lemma"].lower() == "cianjur" and item["lemma"] == "Cianjur"]
    # Hunspell KEEPCASE Kc: proper names are valid only with exact dictionary casing.
    # Do not force KEEPCASE on generic/common words.
    PROPER_NOTE = ("proper noun", "nomina", "karajaan", "regency name", "city name", "province name",
                   "kingdom", "sultanate", "office holder", "governor", "wali kota", "bupati ", "full name",
                   "title", "honorific", "district name")
    for item in ordered_list:
        lemma = item["lemma"]
        note = (item.get("notes") or "").lower()
        is_proper = lemma[:1].isupper() and item["lemma"].lower() not in LOWERCASE_COMMON and (
            any(p in note for p in PROPER_NOTE) or " " in lemma)
        if is_proper and "Kc" not in [item["flags"][i:i+2] for i in range(0,len(item["flags"]),2)]:
            item["flags"] += "Kc"
    ordered = sorted(ordered_list, key=lambda item: sort_key(item["lemma"]))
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
