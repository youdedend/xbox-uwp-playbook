# AGENTS.md — Router (read before ANY code in this repo or any Xbox UWP port)

This repo is the `xbox-uwp-lab` skill. Do not improvise Xbox UWP behavior — route through the playbook.

1. **Pick your mode before writing code:** `START` a new port · `RESUME` an existing port · `ANSWER` a question.
2. **START** → run `scripts/xbox_port_intake.py` (or `references/port-intake.md`) → classify with `references/port-class-matrix.md` → spikes → Gates A/B/C (`SKILL.md` §0) using only the sliced rule set.
3. **RESUME** → read `references/port-state-and-resume.md` + any `PORT_STATE.md` (`templates/PORT_STATE.md`); run `python3 scripts/xbox_preflight_audit.py . --scorecard` as ground truth over any docs; triage broken ports with `scripts/xbox_log_triage.py` before touching source.
4. **ANSWER** → `references/faq.md` first (~96 cited Q&As), then its pointers. Cite (landmine #N or `file`). If unknown: say so and propose a verification spike — **never fabricate `SraKmd_arden`/AppContainer behavior**.
5. **Gates A & C always apply.** All other rules apply per the intake slice. Machine-readable rules: `rules.json` (source of truth for `scripts/`). Canonical gate text: `SKILL.md` §0 (mirror: `docs/XBOX_LANDMINES.md`, sync via `scripts/sync_gates.py`).

Full entry point: [`SKILL.md`](SKILL.md). If this file is copied into a port repo, keep the links to the playbook (or vendor `docs/XBOX_LANDMINES.md` + `scripts/xbox_preflight_audit.py` alongside).
