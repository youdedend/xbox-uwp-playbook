# Port State & Resume Protocol — Continuing an Existing Xbox UWP Port

Most port work happens across many sessions and many agents. This protocol makes "continue an existing port" a first-class operation: discover what is actually true, fix what is broken, and pick up at the first unfinished step — instead of re-running the recipe from scratch or blindly trusting stale docs.

Companion artifacts: `templates/PORT_STATE.md` (the living ledger) and `scripts/xbox_preflight_audit.py` (ground truth).

---

## Phase 0 — Discover State (before touching any code)

Run these in order; they take minutes and prevent days of wrong work:

1. **Read the continuity artifacts** if they exist: `PORT_STATE.md`, `AGENTS.md`, `CLAUDE.md`, `docs/XBOX_LANDMINES.md`, `DESIGN.md`, open issues/PRs, recent `git log --oneline`. Treat them as *claims*, not truth (Phase 1 verifies).
2. **Classify the port from evidence** (not questions): build files (`CMakeLists.txt`, `*.vcxproj`, engine `Packages/`, `export/`), the `Package.appxmanifest`, the CI workflow, renderer includes (`d3d12.h` vs `SDL.h` vs `vulkan`), audio calls (`XAudio2Create` vs `wasapi`). Map to `references/port-class-matrix.md`. If a `PORT_CHECKLIST.md` from `scripts/xbox_port_intake.py` exists, adopt its class and waivers.
3. **Establish ground truth with the auditor:**
   ```
   python3 scripts/xbox_preflight_audit.py <repo-root> --scorecard
   ```
   The scorecard tells you which gate items are actually present in code — do not trust the README's claims over this.
4. **Locate the evidence of on-hardware work:** `LocalState` logs (`*_boot.log`, `runtime.log`), CI run history, release `.msix` versions. Note the latest *verified-on-hardware* build, which may lag HEAD.

Deliverable of Phase 0: a one-paragraph **state summary** ("class X, gates A done except A5, broken on boot since commit Y, last good build Z") posted to the user before any fix.

## Phase 1 — Verify Claims (trust nothing until checked)

- **Grep gates over docs:** `PAGE_EXECUTE_READWRITE`, `GetCachedBlob`, `CreatePipelineLibrary`, `UpdateTileMappings`, `ALLOW_TEARING`, `LoadLibraryA`, `StorageFolder`, desktop `VCRUNTIME140` — the auditor does this; run it with `--strict` for the hard set.
- **Manifest reality check:** `python3 scripts/postprocess_unity_manifest.py <manifest> --check` (Unity ports), or verify schema order / `rescap` / `MinVersion` manually against Gate C.
- **Signing sanity (landmine #9):** is there ONE stable `.pfx` (or CI secret), or does CI regenerate certs? Does the version auto-increment? A "works once then wipes saves" report almost always means this.
- **Gate text drift check** applies to this playbook's own docs, not your port — skip unless you vendor `XBOX_LANDMINES.md` and edited it (then diff against upstream).

## Phase 2 — If Broken: Triage, Don't Rewrite

1. **Pull the real logs** before guessing: `scripts/xbox_deploy.py` (Device Portal `:11443`, log download), or the Wi-Fi log server (`http://<xbox-ip>:8080/logs`), or USB `LocalState` copies. Remember landmine #20 (open logs with `FILE_SHARE_READ|WRITE|DELETE`) if downloads are 0 bytes.
2. **Decode the failure:** `scripts/xbox_log_triage.py` maps HRESULTs/NTSTATUS and log signatures to `docs/XBOX_LANDMINES.md` rules and fixes. Start with its mapping before reading source.
3. **Classify the failure** into one of the four classic buckets:
   - **Silent boot death** → Gate A (landmines #1, #7: boot log missing? stack `winrt::implements`? crash before Frame 1?)
   - **Crash entering content** → Gate B (dirs #6, W^X #3, memory #11/#32/#37, renderer guards #4)
   - **Device removed / hang** → D3D12 lane rules (#4, #22–#27, #57, #62) or tearing #16
   - **Data loss / upgrade wipe** → signing & atomic saves (#9, #15, #63)
4. **Fix the minimal way through a gate**, not a rewrite. Never "clean up" working code you cannot test on hardware — each session's diff should be reviewable against one gate/rule.
5. **Verify on the same path the failure happened** (same launch sequence, same USB stick, same TV mode) — and record it in the ledger.

## Phase 3 — Resume Execution

1. Pick the **first unfinished gate item** from `PORT_STATE.md` §3 (or derive the list from the auditor's misses).
2. Work gate-by-gate in Gate A → B → C order; do not polish UI while A3 (Frame 1) is unticked.
3. After every hardware-verified milestone: update `PORT_STATE.md` (§3 evidence, §6 test log, §7 next steps) **in the same commit**.
4. When the user asks "where are we?", answer from `PORT_STATE.md` + auditor output, never from memory.

## Anti-Patterns (each one has burned a real port)

- ❌ Restarting the port "cleanly" over a half-working tree (destroys hardware-learned fixes).
- ❌ Regenerating the signing cert to fix an install error (wipes `LocalState` on upgrade — landmine #9).
- ❌ Uninstalling to fix a stuck install (same wipe). Use version bump + in-place upgrade.
- ❌ "Fixing" `DXGI_ERROR_WAS_STILL_DRAWING` (normal vsync pacing — landmine #4).
- ❌ Treating `GetCompletedValue() == UINT64_MAX` as GPU-finished (device-removed sentinel — #23/#68).
- ❌ Editing vendored upstream code without a marker comment (breaks upstream merges — wrap-don't-fork, `references/port-recipe.md`).
- ❌ Claiming "done" without a hardware test entry in §6 of the ledger.

## Ledger Discipline (the continuity contract)

`templates/PORT_STATE.md` has 7 sections. The rules are simple:

- **Read it first** in every session (Mode 2 in `SKILL.md`).
- **Update it last** in every session, in the same commit as the work it describes.
- **Evidence over assertions:** "A5 done (commit abc, 1-dispatch self-test passes on Series S 2026-12-08)" — not "A5 probably fine".
- **Open problems carry exact log lines** — the next session's triage starts from them.
