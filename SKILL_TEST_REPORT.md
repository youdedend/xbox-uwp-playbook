# SKILL Live Test Report — 2026-12-09

Independent audit of the playbook's factual reliability ("infection level") and
findability. Method: every check re-verified against primary sources (cloned
`MicrosoftDocs/windows-dev-docs` @ main, archived-doc git recovery at `233c4a1d`,
live GitHub API, live MS Q&A pages) — no self-referential greps.

## Scores

| Test | Result |
|---|---|
| Citation audit — official docs (live tree) | **16/16 PASS** |
| Citation audit — archived docs (git recovery) | **7/7 PASS** |
| Citation audit — MS Q&A quotes (live re-fetch) | **2/2 verbatim** (1032066 PWA, 40325 mouse; 1414189 MSVSMON verified at ingestion) |
| Version pins (live GitHub branch check) | **4/4 exist**: `XboxEmulationHub/SDL3-UWP` `uwp-3.4.20`/`uwp-3.4.22`, `XboxEmulationHub/mesa-uwp` `uwp-26.2.2`/`uwp-26.3.1` |
| Cold-start router quiz (10 symptoms → 10 routes) | **10/10** (+4/4 target-file content checks) |
| Adversarial (UE5 disq, never-force, A1 logging gate) | **3/3** |
| Real-repo E2E (OpenLara through intake) | Completed — **2 gaps found & fixed** (below) |
| Fabricated citations found | **0** |

## E2E: OpenLara (github.com/XProger/OpenLara)

Facts from the repo: multi-platform engine-less C++ source port (3DS/GBA/PSV/PSP/
GCW0/web/…), **ships an in-tree UWP target** (`src/platform/xb1/` —
`ApplicationType: Windows Store`, D3D11 via `__UWP__` in `core.h`, XAudio in
`xb1/main.cpp`). Intake answers derived from the tree (cls=sdl, renderer=d3d11,
audio=xaudio2, build=msbuild, ports=homebrew, jit=no, assets=external).

Good: correct lanes (D3D11 guard set, XAudio2, W^X + memory waivers), tailored
gates, checkbox landmine subset, spike plan, advisory better-base line with the
never-forced footer, zero warnings/disqualifiers.

**Gaps found → fixed in this commit:**
1. Better-base advice pointed only at *external* catalogs — missing the cheapest
   base of all: the project's **own in-tree platform/console targets** (for
   OpenLara that's the ready-made `xb1` UWP shell). → `survey` text now leads
   with "check the project's own tree first"; `port-base-selection.md` gained a
   "Step 0 — look inside the project's own tree first".
2. `cls=sdl` stack line unconditionally prescribed SDL3-UWP — wrong when the tree
   already ships a raw CoreWindow/D3D11 UWP shell. → now qualified: build on the
   existing shell instead of re-plumbing through SDL.

## Test-harness corrections (not skill defects)

Two quiz checks initially "failed" due to my grep patterns (`say "unknown"` has
quotations; the never-force string lives in `scripts/xbox_port_intake.py`'s
checklist header and `port-base-selection.md`, phrased "ADVISORY, NEVER FORCED").
After pattern correction all pass. Recorded so the harness isn't misread as drift.

## Remaining risks (untestable offline)

- No run against real Xbox hardware (deploy/triage scripts, Device Portal flows).
- Version pins verified to exist today; they will rot — re-verify before big upgrades.
- Agent *compliance* (does a live agent follow the gates/router?) can only be
  proven by a fresh-conversation session with a real port.

## Round 2 — structural test (fresh-agent simulation, `scripts/corpus_integrity_check.py`)

Path/ID integrity across 53 files: 0 dangling paths, 0 dangling FAQ/landmine/G IDs,
0 orphans, counts consistent. Scenario walk (START/RESUME/black-screen/error-code/
Electron-disq) lands correctly. **One real defect found & fixed:** the corpus routed
black-screen cases to "G1–G15" but the guard table only numbered 4 of its 13 rows
(upstream numbering lost in transcription) — all 11 range claims now say "G-guard
set", with an explicit provenance note so no agent invents missing G-numbers.
