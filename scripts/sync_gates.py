#!/usr/bin/env python3
"""sync_gates.py — Keep the Zero-Crash Gate A/B/C text identical in both places.

`SKILL.md` section 0 is the CANONICAL source of the gate text.
`docs/XBOX_LANDMINES.md` carries a mirror copy (it ships as a standalone
drop-in checklist). Historically the two drifted; this script ends that.

Zero external dependencies (Python 3.8+ stdlib only).

Usage:
  sync_gates.py --check    # CI gate: exit 1 + diff when the two copies differ
  sync_gates.py --write    # rewrite the gate region in docs/XBOX_LANDMINES.md
"""

import argparse
import difflib
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CANONICAL = REPO / "SKILL.md"
MIRROR = REPO / "docs" / "XBOX_LANDMINES.md"

START = re.compile(r"^### Gate A\b")
END = re.compile(r"^(## |---\s*$)")


def extract_region(path):
    """Return (start_idx, end_idx, lines) of the Gate A..C region."""
    lines = path.read_text(encoding="utf-8").splitlines()
    start = None
    for i, l in enumerate(lines):
        if START.match(l):
            start = i
            break
    if start is None:
        sys.exit(f"error: no '### Gate A' section found in {path}")
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if END.match(lines[j]):
            end = j
            break
    # trim trailing blank lines from the region
    region = lines[start:end]
    while region and not region[-1].strip():
        region.pop()
    return start, end, region


def main():
    ap = argparse.ArgumentParser(description="Sync Gate A/B/C text: SKILL.md (canonical) -> docs/XBOX_LANDMINES.md")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true", help="exit 1 with a diff when the copies differ")
    g.add_argument("--write", action="store_true", help="overwrite the mirror region with the canonical text")
    args = ap.parse_args()

    _, _, canon = extract_region(CANONICAL)
    m_start, m_end, mirror = extract_region(MIRROR)

    if canon == mirror:
        print(f"OK   gates in sync ({len(canon)} lines, canonical: {CANONICAL.name})")
        return 0

    if args.check:
        diff = difflib.unified_diff(mirror, canon,
                                    f"{MIRROR.relative_to(REPO)} (mirror)",
                                    f"{CANONICAL.name} (canonical)",
                                    lineterm="")
        print("FAIL gate text drift between SKILL.md and docs/XBOX_LANDMINES.md — "
              "run: python3 scripts/sync_gates.py --write")
        print("\n".join(diff))
        return 1

    # --write: replace the mirror region with the canonical region
    lines = MIRROR.read_text(encoding="utf-8").splitlines()
    # keep one blank line between the gate region and what follows
    tail = lines[m_end:]
    while tail and not tail[0].strip():
        tail.pop(0)
    new_lines = lines[:m_start] + canon + [""] + tail
    MIRROR.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    print(f"updated {MIRROR.relative_to(REPO)}: gate region rewritten from {CANONICAL.name} ({len(canon)} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
