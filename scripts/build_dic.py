#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate su_ID.dic from data/lexicon.tsv.

Run from the repository root:
    python3 scripts/build_dic.py
"""

from __future__ import annotations

import csv
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEXICON_TSV = ROOT / "data" / "lexicon.tsv"
AFF_FILE = ROOT / "su_ID.aff"
DIC_FILE = ROOT / "su_ID.dic"


def sort_key(word: str) -> tuple[str, str]:
    decomposed = unicodedata.normalize("NFD", word.lower())
    plain = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
    return plain, word


def affix_flags(aff_path: Path) -> set[str]:
    """Return the affix-class flags declared by PFX/SFX headers."""
    flags: set[str] = set()
    for raw in aff_path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) >= 4 and parts[0] in {"PFX", "SFX"} and parts[2] in {"Y", "N"}:
            flags.add(parts[1])
        if len(parts) >= 2 and parts[0] in {"FORBIDDENWORD", "KEEPCASE", "NEEDAFFIX", "CIRCUMFIX"}:
            flags.add(parts[1])
    return flags


def read_lexicon(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        required = {"lemma", "flags", "source", "notes"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise SystemExit(f"{path}: expected columns {sorted(required)}")
        return list(reader)


def main() -> int:
    defined_flags = affix_flags(AFF_FILE)
    rows = read_lexicon(LEXICON_TSV)

    errors: list[str] = []
    seen: dict[str, str] = {}
    used_flags: set[str] = set()
    clean: list[tuple[str, str]] = []

    for line_no, row in enumerate(rows, start=2):
        lemma = (row.get("lemma") or "").strip()
        flags = (row.get("flags") or "").strip()
        if not lemma:
            errors.append(f"line {line_no}: empty lemma")
            continue
        if lemma != lemma.strip():
            errors.append(f"line {line_no}: lemma has leading/trailing whitespace: {lemma!r}")
        # multiword nomina are allowed when no affix flags are attached
        if any(c.isspace() for c in lemma) and any(flags[i:i+2] not in {"Kc", "Fx"} for i in range(0, len(flags), 2)):
            errors.append(f"line {line_no}: multiword lemma cannot have affix flags: {lemma!r}")
        if "/" in lemma:
            errors.append(f"line {line_no}: lemma contains '/': {lemma!r}")
        key = lemma.lower()
        if key in seen:
            errors.append(
                f"line {line_no}: duplicate lemma {lemma!r} (first seen at line {seen[key]})"
            )
            continue
        seen[key] = str(line_no)

        if len(flags) % 2:
            errors.append(f"line {line_no}: flags must be 2-char groups: {flags!r}")
        for index in range(0, len(flags), 2):
            flag = flags[index : index + 2]
            used_flags.add(flag)
            if flag not in defined_flags:
                errors.append(
                    f"line {line_no}: undefined affix flag {flag!r} on {lemma!r}"
                )
        clean.append((lemma, flags))

    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 1

    clean.sort(key=lambda item: sort_key(item[0]))
    lines = [str(len(clean))]
    lines.extend(f"{lemma}/{flags}" if flags else lemma for lemma, flags in clean)
    DIC_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")

    flagged = sum(1 for _, flags in clean if flags)
    print(f"{DIC_FILE}: {len(clean)} entries ({flagged} with flags)")
    print(f"affix flags used: {', '.join(sorted(used_flags))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
