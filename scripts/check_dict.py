#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate the generated Hunspell dictionary and run regression checks.

Run from the repository root:
    python3 scripts/check_dict.py

Optional but recommended:
    pip install -r requirements-dev.txt

Without spylls the structural checks still run; lookup and corpus-coverage
checks are skipped.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIC_FILE = ROOT / "su_ID.dic"
AFF_FILE = ROOT / "su_ID.aff"
ACCEPT_FILE = ROOT / "tests" / "accept.txt"
REJECT_FILE = ROOT / "tests" / "reject.txt"
CORPUS_FILE = ROOT / "tests" / "corpus_sample.txt"
KNOWN_OVERGEN_FILE = ROOT / "data" / "known_overgeneration.txt"


def affix_flags(aff_path: Path) -> set[str]:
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


def read_words(path: Path) -> list[str]:
    if not path.exists():
        return []
    words: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            words.append(line)
    return words


def check_structure() -> tuple[list[str], int]:
    errors: list[str] = []
    defined_flags = affix_flags(AFF_FILE)
    lines = DIC_FILE.read_text(encoding="utf-8").splitlines()
    if not lines or not lines[0].isdigit():
        return [f"{DIC_FILE}: first line must be an entry count"], 0

    declared = int(lines[0])
    entries = lines[1:]
    if len(entries) != declared:
        errors.append(
            f"{DIC_FILE}: first line says {declared}, file contains {len(entries)} entries"
        )

    seen: dict[str, int] = {}
    for line_no, line in enumerate(entries, start=2):
        if not line.strip():
            errors.append(f"{DIC_FILE}:{line_no}: empty entry")
            continue
        lemma, _, flags = line.partition("/")
        if any(c.isspace() for c in lemma) and any(flags[i:i+2] not in {"Kc", "Fx"} for i in range(0, len(flags), 2)):
            errors.append(f"{DIC_FILE}:{line_no}: multiword lemma cannot have affix flags {line!r}")
        if "/" in flags:
            errors.append(f"{DIC_FILE}:{line_no}: unexpected '/' in flags: {line!r}")
        key = lemma.lower()
        if key in seen:
            errors.append(
                f"{DIC_FILE}:{line_no}: duplicate lemma {lemma!r} "
                f"(first seen at line {seen[key]})"
            )
        else:
            seen[key] = line_no
        if len(flags) % 2:
            errors.append(f"{DIC_FILE}:{line_no}: flags not 2-char groups: {line!r}")
        for index in range(0, len(flags), 2):
            flag = flags[index : index + 2]
            if flag not in defined_flags:
                errors.append(
                    f"{DIC_FILE}:{line_no}: undefined affix flag {flag!r} on {lemma!r}"
                )
    return errors, len(entries)


def check_lookup() -> tuple[list[str], list[str]]:
    try:
        from spylls.hunspell import Dictionary
    except ImportError:
        print("warning: spylls not installed; skipping lookup and coverage checks")
        print("         install with: pip install -r requirements-dev.txt")
        return [], []

    dictionary = Dictionary.from_files(str(ROOT / "su_ID"))
    failures: list[str] = []
    notes: list[str] = []

    for word in read_words(ACCEPT_FILE):
        if not dictionary.lookup(word):
            failures.append(f"expected accepted but rejected: {word}")

    for word in read_words(REJECT_FILE):
        if dictionary.lookup(word):
            failures.append(f"expected rejected but accepted: {word}")

    known = read_words(KNOWN_OVERGEN_FILE)
    if known:
        accepted = [word for word in known if dictionary.lookup(word)]
        notes.append(
            f"known overgeneration examples still accepted: {len(accepted)}/{len(known)}"
        )

    if CORPUS_FILE.exists():
        text = CORPUS_FILE.read_text(encoding="utf-8")
        tokens = [token.lower() for token in re.findall(r"[A-Za-zÉé'’\-]+", text)]
        total = len(tokens)
        known_tokens = sum(1 for token in tokens if dictionary.lookup(token))
        coverage = known_tokens / total if total else 0.0
        threshold = float(os.environ.get("MIN_COVERAGE", "0.85"))
        notes.append(
            f"corpus coverage: {known_tokens}/{total} tokens "
            f"({coverage:.1%}, minimum {threshold:.1%})"
        )
        if total and coverage < threshold:
            failures.append(
                f"corpus coverage {coverage:.1%} is below minimum {threshold:.1%}"
            )

    return failures, notes


def main() -> int:
    errors, entry_count = check_structure()

    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
    else:
        print(f"structure ok: {entry_count} entries")

    lookup_failures, notes = check_lookup()
    for note in notes:
        print(note)
    for failure in lookup_failures:
        print(f"error: {failure}", file=sys.stderr)

    if errors or lookup_failures:
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
