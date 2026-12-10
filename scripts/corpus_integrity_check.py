#!/usr/bin/env python3
"""Corpus integrity checker for the Xbox UWP playbook.

Verifies the structural invariants a fresh agent relies on when it follows
SKILL.md: every referenced file path resolves, every cited FAQ number exists,
every cited landmine ID is real, no reference file is orphaned (unfindable),
and the headline counts in SKILL.md / README.md match reality.

Usage:
  python3 scripts/corpus_integrity_check.py          # human report, exit 1 on violations
  python3 scripts/corpus_integrity_check.py --quiet  # exit code only

Warnings (orphans) do not fail the check; violations do.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_EXTS = {".md", ".py", ".json", ".yml", ".yaml", ".h", ".sh", ".ps1", ".xml"}
SCAN_DIRS = ["references", "templates", "scripts", "docs"]
SCAN_FILES = ["SKILL.md", "README.md"]


def scan_files():
    files = [ROOT / f for f in SCAN_FILES if (ROOT / f).exists()]
    for d in SCAN_DIRS:
        for p in sorted((ROOT / d).rglob("*")):
            if p.is_file() and p.suffix in TEXT_EXTS and "__pycache__" not in p.parts:
                files.append(p)
    return files


def main():
    quiet = "--quiet" in sys.argv
    files = scan_files()
    violations, warnings = [], []

    rules = json.loads((ROOT / "rules.json").read_text(encoding="utf-8"))
    rule_ids = {r["id"] for r in rules["landmines"]}
    faq_text = (ROOT / "references" / "faq.md").read_text(encoding="utf-8")
    faq_qs = {int(m) for m in re.findall(r"^\*\*Q(\d+)\.", faq_text, re.M)}

    path_re = re.compile(
    r"(?<![A-Za-z0-9_\-/\\])(?:references|templates|scripts|docs)/"
    r"[A-Za-z0-9_.\-/]+\.(?:md|py|json|yml|yaml|h|sh|ps1|xml)"
)
    # Upstream-repo relative source citations (shadPS4, SDL3-uwp docs) that reuse our
    # local dir prefixes; they describe other repos, not this one.
    UPSTREAM_CITATIONS = {
        "docs/d3d12-backend.md",
        "docs/COMPATIBILITY.md",
        "docs/RUNTIMES.md",
        "docs/README-winrt.md",
    }
    q_re = re.compile(r"\bQ(\d{2,3})\b")  # Q2b-style labels have no boundary; intake Q1-Q12 skipped by design
    lm_re = re.compile(r"landmines?\s*#(\d{1,2})\b")
    g_re = re.compile(r"\bG(\d{1,2})\b")

    g_doc = (ROOT / "references" / "ps4-ps5-recomp-ports.md").read_text(encoding="utf-8")
    g_ids = {int(m) for m in re.findall(r"\bG(\d{1,2})\b", g_doc)}

    mentioned = {}  # path -> {source files}
    for f in files:
        rel = f.relative_to(ROOT).as_posix()
        text = f.read_text(encoding="utf-8", errors="replace")
        for m in path_re.findall(text):
            if m in UPSTREAM_CITATIONS:
                continue
            mentioned.setdefault(m, set()).add(rel)
            if not (ROOT / m).exists():
                violations.append(f"{rel}: dangling path -> {m}")
        if rel != "references/faq.md":
            for n in q_re.findall(text):
                n = int(n)
                if n >= 13 and n not in faq_qs:
                    violations.append(f"{rel}: cites Q{n} but faq.md has no Q{n}")
        for n in lm_re.findall(text):
            if int(n) not in rule_ids:
                violations.append(f"{rel}: cites landmine #{n} but rules.json has no #{n}")
        if rel != "references/ps4-ps5-recomp-ports.md":
            for n in g_re.findall(text):
                if int(n) not in g_ids:
                    violations.append(f"{rel}: cites G{n} but ps4-ps5-recomp-ports.md has no G{n}")

    # Orphans: reference files never mentioned by any OTHER file (unfindable content)
    for p in sorted((ROOT / "references").glob("*.md")):
        rel = p.relative_to(ROOT).as_posix()
        sources = mentioned.get(rel, set()) - {rel}
        if not sources:
            warnings.append(f"orphan: {rel} is never referenced by any other file")

    # Headline counts must match reality
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for label, blob in (("SKILL.md", skill), ("README.md", readme)):
        for claimed in re.findall(r"(\d+)[- ]entry cited FAQ|~?(\d+) indexed Q&As", blob):
            n = int(claimed[0] or claimed[1])
            if n != len(faq_qs):
                violations.append(f"{label}: claims {n} FAQ entries, faq.md has {len(faq_qs)}")

    if not quiet:
        print(f"scanned {len(files)} files | FAQ entries: {len(faq_qs)} | landmines: {len(rule_ids)}")
        for v in violations:
            print("VIOLATION " + v)
        for w in warnings:
            print("WARN      " + w)
        if not violations:
            print(f"OK — 0 violations, {len(warnings)} warnings")
    sys.exit(1 if violations else 0)


if __name__ == "__main__":
    main()
