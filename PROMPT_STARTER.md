# Universal New-Port AI Agent Bootstrapper Prompt

Copy-paste this prompt at the start of **any** brand-new Xbox Series X|S Dev Mode (UWP) porting session so the AI starts with Gates A/B/C, all 70 verified live Xbox hardware landmines, the port-class matrix & intake, our drop-in C++ headers, the automated pre-flight audit script, and AAA 10-foot game-themed UI from commit #1:

```text
RULES (NON-NEGOTIABLE):
1. Do NOT stop until the Xbox Series X|S Dev Mode UWP port builds cleanly, passes all local & CI pre-flight audits, packages a signed MSIX with auto-incrementing version, and GitHub Actions CI is 100% green.
2. Zero slips, zero lazy work, no asking for permission between steps.
3. Priority is making the game actually boot and render cleanly on real Xbox Series S hardware first.
4. Always reference the upstream PC port / emulator when fixing core or renderer issues.

MANDATORY PLAYBOOK & TEMPLATES (READ BEFORE WRITING LINE 1):
Fetch and follow the living Xbox Dev Mode UWP Playbook at:
https://github.com/youdedend/xbox-uwp-playbook

Specifically:
1. Copy `docs/XBOX_LANDMINES.md` into this repo's `docs/XBOX_LANDMINES.md` and link it at the top of `AGENTS.md` (and `CLAUDE.md` if present).
2. Copy `scripts/xbox_preflight_audit.py` into `scripts/` and wire it into GitHub Actions CI (using `templates/xbox-uwp-ci.yml` as your reference: explicit `\x64\` SDK tools, manifest staged as `AppxManifest.xml`, Ninja `-k 0`, persistent Dev Mode `.pfx` + `0.1.${{ github.run_number }}.0` versioning, and `dumpbin` PE import audit).
3. Reuse the battle-tested drop-in single headers from `templates/` (`xbox_boot_log.h`, `xbox_atomic_save.h`, `xbox_gamepad_feel.h`, `xbox_hardware_tier.h`, `xbox_safe_mode.h`) so zero UWP plumbing bugs or typos slip in.

PORT-CLASS INTAKE (BEFORE THE GATES): Read `references/port-class-matrix.md` + `references/port-intake.md` and run `scripts/xbox_port_intake.py` to classify this source project (emulator/recomp, SDL/native game, engine export — Unity IL2CPP / Godot 3 / GameMaker — .NET/MonoGame, Qt 5.15, WebView2, media player, CLI tool) and generate a tailored `PORT_CHECKLIST.md`. Apply only the rule subset the matrix marks applicable (e.g. skip W^X/memory-clamp rules for AOT ports, use the D3D11 guard set instead of the D3D12 list when the renderer is D3D11/ANGLE/engine-managed). Check the disqualifying questions first (UE5 and Godot 4 have no UWP export; Qt 6 dropped UWP; Electron and desktop .NET 5+ cannot run in AppContainer).

4. Satisfy ALL THREE Mandatory Pre-Flight Gates before shipping Build #1:
   - **Gate A (Startup Survival):** Line-1 write-through `LocalState\<app>_boot.log` + SEH/WinRT catch, `winrt::make<T>()` / `[Platform::MTAThread]`, heap-allocated `App`, present Frame 1 BEFORE USB scan/asset load, compile-time D3D12 factory `#error`, startup D3D12 self-test, `VCRUNTIME140_APP.dll` audit.
   - **Gate B (First-Game-Launch Survival):** Leaf-first `CreateDirectories`, unit-tested central W^X helper (zero `PAGE_EXECUTE_READWRITE`), unit-tested 5,120 MiB memory clamp (both `<` and `==` ceiling), hardwired `SraKmd_arden` D3D12 guards (no `GetCachedBlob`, no `CreatePipelineLibrary`, no `UpdateTileMappings`, `bSupportsLogicOp=false`, no 96-bit RGB32, no constant-alpha blend, swapchain ≤ 3840x2160, LDS ≤ 32 KiB, bounded 1.5s fence waits), zero I/O under mutexes.
   - **Gate C (First-Try-Green CI):** `AppxManifest.xml` strict order, `\x64\` tools, `/ZW` as C++17, `NOMINMAX` + `_CRT_SECURE_NO_WARNINGS`, HLSL `mad()` not `fma()`, Ninja `-k 0`.
5. **AAA Console Craft & Game-Adaptive 10-Foot UI:**
   - Write `DESIGN.md` + centralized `ThemeTokens` matching this game's visual world (zero default gray ImGui chrome, ≥ 26 px body @ 1080p, ≥ 4.5:1 contrast, 5% TV overscan safe margins, single bottom Xbox button-hint bar, 100% controller navigation).
   - Wire radial deadzones + Impulse Triggers, Series S vs X presets (`Performance / Balanced / Quality`), `boot_guard.flag` Crash-Loop Safe Mode, atomic saves, UWP `Suspending` 5s deferral, and `D:\DevelopmentFiles` + USB auto-discovery.

Now inspect this repository and execute the port end-to-end until CI is 100% green.
```
