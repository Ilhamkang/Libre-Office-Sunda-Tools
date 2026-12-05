#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Extract lemmas and sublemmas from Kamus Basa Sunda (Satjadibrata) 2005.

The PDF itself is not redistributed.  We read its embedded text layer with
``pdftohtml -xml`` and emit *word forms only* (no definitions, examples, or
grammatical prose), with attribution, for inclusion in our own lexicon.

Outputs:
  data/sacadibrata.tsv         single-token lemmas + sublemmas, status=valid
  data/sacadibrata_review.tsv  ambiguous / foreign-marked / malformed spans
  data/sacadibrata_phrases.txt multiword forms (not used for Hunspell .dic)

Usage:
  python3 scripts/extract_sacadibrata.py PATH/TO.pdf [--xml PATH/TO.xml]
  python3 scripts/extract_sacadibrata.py --xml PATH/TO.xml
"""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SOURCE_NAME = "sacadibrata"
SOURCE_TITLE = "Kamus Basa Sunda, R. Satjadibrata (2005, Kiblat Buku Utama)"
FIRST_PAGE = 35  # dictionary body starts here (printed page "A — 35")

# Letters accepted inside Sundanese words.  We keep the Latin loan-word
# letters seen in the source but reject digits, punctuation-only tokens,
# and whitespace.
WORD_RE = re.compile(r"[a-zé'’‘\-]+", re.IGNORECASE)
# source-language markers that indicate an italic form is a foreign original
FOREIGN_LANG = ("W.", "Ind.", "Ar.", "Kw.", "Jw.", "Sskr.", "Port.", "Lat.", "Aj.")
NONWORD_CHARS = ' \t\r\n/\\<>"„“”«»…·•*_+=~^`{}[]()|'


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s)


def clean_text(s: str) -> str:
    s = html.unescape(strip_tags(s))
    s = s.replace("\u00ad", "")          # soft hyphen
    s = s.replace("‐", "-").replace("‑", "-").replace("‒", "-").replace("–", "-").replace("—", "-")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def clean_token(s: str) -> str:
    """Trim surrounding punctuation; keep internal '-' and apostrophe."""
    s = nfc(clean_text(s))
    # drop parenthetical language/sense labels like "(Ind.)" / "(parib.)"
    s = re.sub(r"\s*\([^()]*\)", "", s).strip()
    # strip leading "=", stray colons, brackets, quotes, etc.
    s = s.strip(NONWORD_CHARS + '.,;:!?=')
    s = s.strip("'‘’")
    # remove a trailing comma/period/colon that survived
    s = s.rstrip(".,;:!?")
    s = s.strip()
    return s


def is_word_token(s: str) -> bool:
    if not s or len(s) < 2:
        return False
    if any(c.isspace() for c in s):
        return False
    if any(c.isdigit() for c in s):
        return False
    if not WORD_RE.fullmatch(s):
        return False
    # must start and end with a letter or apostrophe
    if not (s[0].isalpha() or s[0] in "'‘’"):
        return False
    if not (s[-1].isalpha() or s[-1] in "'‘’"):
        return False
    if s.startswith("-") or s.endswith("-"):
        return False
    if s.lower() in {"ind", "w", "ar", "kw", "jw", "sskr", "at", "il"}:
        return False
    return True


def iter_lines(body: str) -> list[tuple[int, int, str]]:
    out = []
    for m in re.finditer(r"<text\b([^>]*)>(.*?)</text>", body, re.S):
        attrs = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
        try:
            top = int(attrs.get("top", 0))
            left = int(attrs.get("left", 0))
        except ValueError:
            continue
        if top < 95:                      # running header row
            continue
        out.append((left, top, m.group(2)))
    return out


@dataclass
class Entry:
    page: int
    headword: str
    lines: list[str] = field(default_factory=list)

    @property
    def raw(self) -> str:
        return "\n".join(self.lines)


def parse_entries(xml_text: str) -> list[Entry]:
    pages = [(int(m.group(1)), m.group(0)) for m in re.finditer(r'<page number="(\d+)"[\s\S]*?</page>', xml_text)]
    entries: list[Entry] = []
    for pno, body in pages:
        if pno < FIRST_PAGE:
            continue
        lines = iter_lines(body)
        if not lines:
            continue
        cols: dict[int, list[tuple[int, int, str]]] = defaultdict(list)
        for left, top, inner in lines:
            cols[0 if left < 300 else 1].append((top, left, inner))
        for col in sorted(cols):
            collines = sorted(cols[col])
            if not collines:
                continue
            margin = min(x[1] for x in collines)
            cur: Entry | None = None
            for top, left, inner in collines:
                s = inner.lstrip()
                s2 = re.sub(r"^(?:<i>\s*</i>|<b>\s*</b>|\s)+", "", s)
                is_head = s2.startswith("<b>") and left <= margin + 4
                if is_head:
                    bm = re.match(r"<b>(.*?)</b>", s2, re.S)
                    if bm:
                        head = clean_token(bm.group(1)).strip(" ,;.:")
                        # skip single-letter section headers like <b>E</b>
                        if len(head) == 1 and not head.isdigit():
                            continue
                        cur = Entry(page=pno, headword=head)
                        entries.append(cur)
                        cur.lines.append(inner)
                        continue
                if cur is not None:
                    cur.lines.append(inner)
    return entries


def raw_italics(raw: str) -> list[tuple[str, int, int]]:
    spans = []
    for m in re.finditer(r"<i>(.*?)</i>", raw, re.S):
        spans.append((clean_text(m.group(1)), m.start(), m.end()))
    return spans


def inside_foreign_paren(raw: str, start: int, end: int) -> bool:
    """Check whether an italic span sits inside (W.)/(Ind.)/(Ar.) etc."""
    for m in re.finditer(r"\([^()]*\)", raw):
        if m.start() < start and end < m.end():
            group = m.group(0)
            if any(mark in group for mark in FOREIGN_LANG):
                return True
    return False


def merge_hyphen_spans(spans: list[tuple[str, int, int]]) -> list[str]:
    """Reconstruct words split across lines inside italic spans."""
    cleaned = [(clean_text(s), a, b) for s, a, b in spans]
    out: list[str] = []
    i = 0
    while i < len(cleaned):
        s, _, _ = cleaned[i]
        while s.endswith("-") and i + 1 < len(cleaned):
            nxt = cleaned[i + 1][0]
            if re.match(r"^[a-zé]", nxt, re.I):
                base = s[:-1]
                # genuine hyphenation for reduplication vs. line-break hyphen
                if nxt.lower().startswith(base.lower()) and len(base) >= 2:
                    s = base + "-" + nxt
                else:
                    s = base + nxt
                i += 1
            else:
                break
        out.append(s)
        i += 1
    return out


def extract(xml_text: str) -> tuple[list[dict], list[dict], list[str]]:
    entries = parse_entries(xml_text)
    valid: list[dict] = []
    review: list[dict] = []
    phrases: list[str] = []

    def emit(form: str, kind: str, headword: str, page: int, raw: str, foreign: bool) -> None:
        original = nfc(clean_text(form))
        token = clean_token(original)
        rec_base = {"form": token, "kind": kind, "headword": headword,
                    "page": page, "source": SOURCE_NAME, "raw": original}
        if foreign:
            review.append({**rec_base, "reason": "foreign_marked"})
            return
        if " " in token or "\t" in token:
            review.append({**rec_base, "reason": "multiword"})
            return
        if not is_word_token(token):
            review.append({**rec_base, "reason": "not_a_word_token"})
            return
        valid.append(rec_base)

    for e in entries:
        head = e.headword
        # ---- lemma ----
        if is_word_token(head):
            emit(head, "lemma", head, e.page, e.raw, foreign=False)
        elif head:
            review.append({"form": head, "kind": "lemma", "headword": head,
                           "page": e.page, "source": SOURCE_NAME,
                           "raw": head, "reason": "not_a_word_token"})
        # multiword headword -> phrase
        if " " in head and len(head) > 1:
            phrases.append(head)
        # ---- sublemmas (italic spans) ----
        spans = [x for x in raw_italics(e.raw) if not inside_foreign_paren(e.raw, x[1], x[2])]
        for s in merge_hyphen_spans(spans):
            # find original span positions for foreign check (best-effort)
            foreign = any(mark in s for mark in FOREIGN_LANG)
            token_probe = clean_token(s)
            if " " in token_probe.strip():
                phrases.append(token_probe)
                review.append({"form": token_probe, "kind": "sublema", "headword": head,
                               "page": e.page, "source": SOURCE_NAME,
                               "raw": s, "reason": "multiword"})
                continue
            emit(s, "sublema", head, e.page, s, foreign=foreign)
    # multiword italic spans are captured as phrases too
    for e in entries:
        for s, _, _ in raw_italics(e.raw):
            t = clean_token(s)
            if " " in t and len(t) > 1:
                phrases.append(t)

    # de-duplicate valid forms by lowercase key, keep first occurrence
    seen = {}
    for rec in valid:
        key = rec["form"].lower()
        seen.setdefault(key, rec)
    valid = sorted(seen.values(), key=lambda r: (unicodedata.normalize("NFD", r["form"].lower()), r["form"]))
    # de-duplicate phrases
    phrases = sorted({p.strip() for p in phrases if p.strip()}, key=lambda s: s.lower())
    return valid, review, phrases


def pdf_to_xml(pdf_path: Path) -> str:
    proc = subprocess.run(
        ["pdftohtml", "-xml", "-hidden", "-stdout", str(pdf_path)],
        check=True, capture_output=True, text=True,
    )
    return proc.stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", nargs="?", help="path to the Satjadibrata PDF")
    ap.add_argument("--xml", help="read pre-extracted pdftohtml XML instead of a PDF")
    ap.add_argument("--out", default=str(ROOT / "data"), help="output directory")
    args = ap.parse_args()

    if args.xml:
        xml_text = Path(args.xml).read_text(encoding="utf-8")
    elif args.pdf:
        xml_text = pdf_to_xml(Path(args.pdf))
    else:
        ap.error("provide a PDF path or --xml")

    valid, review, phrases = extract(xml_text)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    with (out / "sacadibrata.tsv").open("w", encoding="utf-8", newline="\n") as f:
        f.write("form\tkind\theadword\tpage\tsource\tstatus\n")
        for r in valid:
            f.write(f"{r['form']}\t{r['kind']}\t{r['headword']}\t{r['page']}\t{r['source']}\tvalid\n")

    with (out / "sacadibrata_review.tsv").open("w", encoding="utf-8", newline="\n") as f:
        f.write("form\tkind\theadword\tpage\tsource\treason\traw\n")
        seen = set()
        for r in review:
            key = (r.get("form", "").lower(), r.get("kind", ""), r.get("reason", ""))
            if key in seen:
                continue
            seen.add(key)
            f.write("\t".join(str(r.get(k, "")).replace("\t", " ") for k in
                    ("form", "kind", "headword", "page", "source", "reason", "raw")) + "\n")

    (out / "sacadibrata_phrases.txt").write_text(
        "# multiword forms from Satjadibrata; not used for Hunspell .dic\n"
        + "\n".join(phrases) + "\n", encoding="utf-8")

    # raw JSON for reproducibility
    with (out / "sacadibrata_raw.json").open("w", encoding="utf-8") as f:
        json.dump({"valid": valid, "review": review, "phrases": phrases}, f,
                  ensure_ascii=False, indent=1)

    lemmas = sum(1 for r in valid if r["kind"] == "lemma")
    sublemmas = sum(1 for r in valid if r["kind"] == "sublema")
    print(f"valid single-token forms: {len(valid)} (lemmas={lemmas}, sublemmas={sublemmas})")
    print(f"multiword phrases: {len(phrases)}")
    print(f"review rows: {len(review)}")
    print(f"source: {SOURCE_TITLE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
