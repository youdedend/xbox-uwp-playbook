# AGENTS.md — working in this repository

This repository is a **skill corpus** for porting software to Xbox Series X|S
Developer Mode (UWP). `SKILL.md` is the entry point; `references/` is the cited
knowledge base; `scripts/` is the verifiable tooling.

## Rules for agents working on this repo

1. **Read `SKILL.md` first** — its router and modes decide where things go.
2. **Evidence before claims.** Never report corpus edits as done/working without
   running the checks (§0b of SKILL.md, `references/verification-before-done.md`).
3. **Never fabricate platform facts.** Every Xbox/UWP claim needs a cited source
   with a date; unknowns go "say unknown → propose a verification spike → write
   the verified result back" — never invented `SraKmd_arden`/AppContainer behavior.
4. **Before committing corpus edits**, run:
   - `python3 scripts/corpus_integrity_check.py` (paths, FAQ/landmine/G IDs, orphans, counts)
   - `python3 scripts/sync_gates.py --check` (Gate text mirrors)
   - the standard battery (py_compile, intake fixtures incl. `--strict` exit 2,
     postprocess, `xbox_preflight_audit.py --scorecard`)
5. **`rules.json` is the machine source of truth** for landmines and gates;
   SKILL.md §0 is canonical prose for gates — after editing either, run
   `python3 scripts/sync_gates.py --write` and keep both consistent.
6. **Headline counts must match reality** (FAQ entries, landmine count) — the
   integrity checker enforces the claims in SKILL.md/README.md.
