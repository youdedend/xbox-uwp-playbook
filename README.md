# Xbox Series X|S Dev Mode (UWP) Engineering Playbook & AI Skill

A living, hardware-verified engineering reference and AI coding-agent skill for porting **any C/C++/Rust/C# software** — PS4/PS5/PS3/PC emulators, static recompilations, engine exports (Unity IL2CPP / Godot 3 / GameMaker), SDL/native games, .NET/MonoGame apps, Qt apps, WebView2 shells, media players, and tools — to **Xbox Series X|S Developer Mode (UWP)**.

Built on top of [`marcelofrau/xbox-uwp-lab`](https://github.com/marcelofrau/xbox-uwp-lab), enriched with patterns mined from **22 shipping 2025–2026 Xbox UWP repositories**, and battle-tested on real **Xbox Series S** hardware across active ports (`BloodborneXbox`, `GR2TOXBOX`, `P.T.Xbox`, `DemonSoulsXbox`).

---

## What's Inside

| File | Purpose |
|---|---|
| [`SKILL.md`](SKILL.md) | Full AI agent skill (`xbox-uwp-lab`) — **Section 0: Zero-Crash v1 & First-Launch Pre-Flight Gate**, 5-step port recipe, hard platform limits, and **70 verified live Xbox hardware landmines & superpowers**. |
| [`references/port-class-matrix.md`](references/port-class-matrix.md) | **Port-Class Decision Matrix** — Tailors the playbook to ANY port: per-class recipes (emulators/recomps, SDL/native games, Unity IL2CPP / Godot 3 / GameMaker, .NET/MonoGame/FNA, Qt 5.15, WebView2 shells, media players, CLI tools), the graphics backend decision tree (D3D11-first → ANGLE → Dozen → dawn → native D3D12), per-class rule applicability table, and disqualifying questions (UE5, Godot 4, Qt 6, Electron, desktop .NET 5+). |
| [`references/port-intake.md`](references/port-intake.md) | **12-Question Port Intake** — Answer before writing line 1; maps every answer to the exact gate/guard-set/landmine slice that applies. |
| [`references/community-resources.md`](references/community-resources.md) | **Curated External Resource Map** — Microsoft `windows-dev-docs` Xbox tree, system-resources/capability/URI-activation docs, walbourn's DirectX-and-UWP blog, `Xbox-ATG-Samples`, `DirectXTK12` DeviceResources, wiki.sternx.dev VS2022 guides, the SirMangler Xenia Canary UWP build recipe, and community fundamentals tracks — each mapped to the playbook hook it strengthens. |
| [`references/learn-uwp-xbox-deep-dive.md`](references/learn-uwp-xbox-deep-dive.md) | **Microsoft Learn Deep-Research Digest** — Official resource budgets (App 1 GB/128 MB bg/45% GPU vs Game 5 GB/4+2 cores/full GPU), `hevcPlayback` 3.25 GB media tier, the full unsupported-API table, `0x87e10008` fix, PlayReady-only DRM, SUA/MUA, and 5 docs-vs-reality conflicts (C1–C5) resolved against the hardware landmines. |
| [`references/logging-and-diagnostics.md`](references/logging-and-diagnostics.md) | **Logging Contract (from build #1)** — Four sinks (write-through boot log, crash handler set, Device Portal crash dumps, live tail), the `XLOG_HR` silent-failure ban, stage markers, the retrieval map, and the one-time logging smoke test. Never retrofit logging; never chase an error that never hit disk. |
| [`references/port-base-selection.md`](references/port-base-selection.md) | **Better-Base Recommendations (advisory, never forced)** — When a game already has ports (D3D12 recompilations, source ports, homebrew ports), survey every version (Native Ports catalog, PCGamingWiki, GitHub topics), rank bases by proven transferable work, present an effort delta, and respect the team's choice. |
| [`references/faq.md`](references/faq.md) | **Answer-First FAQ (~118 cited Q&As)** — Dev Mode basics & activation, memory, filesystem, W^X/JIT, graphics (D3D11/D3D12/Vulkan/OpenGL), audio, input, networking, PLM/robustness, build/signing/CI, deploy/debug, engines & languages, performance, process, and official-Learn facts. The Mode 3 index for "answer as much as possible". |
| [`references/port-state-and-resume.md`](references/port-state-and-resume.md) | **Resume Protocol** — How to continue a half-finished port: state discovery (auditor as ground truth), claim verification, log-first triage to landmine fixes, and ledger discipline. |
| [`templates/PORT_STATE.md`](templates/PORT_STATE.md) | **Living Port Ledger** — Per-port continuity contract (stack decisions, gate status with evidence, open problems with exact log lines, hardware test log). Read first, update last, every session. |
| [`AGENTS.md`](AGENTS.md) | **Agent Router (10 lines)** — Mode selection (START / RESUME / ANSWER) + mandatory routing into the intake, resume protocol, and FAQ. Copy into any port repo's root. |
| [`rules.json`](rules.json) | **Machine-Readable Rules (source of truth)** — Gates A/B/C items + all 70 landmines as structured data (`id`, `title`, `primary` group, `tags`, `severity`, `fix`); loaded by `xbox_port_intake.py`, filterable by any agent. |
| [`docs/XBOX_LANDMINES.md`](docs/XBOX_LANDMINES.md) | Standalone drop-in checklist (Gates A/B/C + 70 Hardware Rules) you can copy straight into any Xbox UWP repo's `docs/` and link from `AGENTS.md` / `CLAUDE.md`. |
| [`references/ci-uwp-failure-playbook.md`](references/ci-uwp-failure-playbook.md) | **First-Try-Green GitHub Actions UWP CI Playbook** — 36 recurring `makeappx`/`signtool`/`/ZW`/`WINAPI_FAMILY_APP`/DXC/VCLibs/Pre-release CI lessons mined from real runs + shipping Xbox UWP repos. |
| [`references/xbox-console-ui-design.md`](references/xbox-console-ui-design.md) | **Game-Adaptive 10-Foot Console UI System** — Distilled from `pbakaus/impeccable` + `nextlevelbuilder/ui-ux-pro-max-skill` + shipping Xbox UWP frontends (`ThemeTokens`, TV safe margins, anti-slop bans, real Kenney CC0 Xbox Series `@2x` icons, OFL serif/sans typography, and built-in USB browser). |
| [`references/aaa-console-craft.md`](references/aaa-console-craft.md) | **AAA Xbox Console Craft (Pillars 2, 4, 5, 6)** — `GetGamingDeviceModelInformation` Series S/X presets, `boot_guard.flag` Crash-Loop Safe Mode, 6-step UWP atomic save writer, official Microsoft **XAG 101/102** specs (`26 px` @ 1080p, `4.5:1`/`7:1` contrast), zero-PC FTUE, and the 4-Question Console Engineer Protocol. |
| [`references/xbox-input-haptics-plm.md`](references/xbox-input-haptics-plm.md) | **Console Input, Haptics & PLM (Pillar 1)** — `DirectXTK12` radial deadzones & response curves, Xbox Impulse Triggers, XAudio2 UI micro-SFX, controller-disconnect auto-pause, and UWP `Suspending` 5-second deferral (`Xbox-ATG-Samples`). |
| [`references/xbox-hdr-vrr-framepacing.md`](references/xbox-hdr-vrr-framepacing.md) | **Frame-Pacing, VRR & HDR10 (Pillar 3)** — DXGI 1.3 Waitable Swapchains, `ALLOW_TEARING` VRR, flat 30/60/120 Hz hybrid QPC pacer, official HDR10 ST.2084 PQ + paper-white calibration (`SimpleHDR_UWP12`), and AMD FidelityFX FSR scaling presets. |
| [`references/ps4-ps5-recomp-ports.md`](references/ps4-ps5-recomp-ports.md) | Real-hardware D3D12 (`SraKmd_arden` Guards G1–G15), LZ4-compressed RAM swap paging, dedicated GPU core pinning, and Mesa Dozen fixes from `KytyPS5`, `gow3_xbox`, `uncharted_xbox`, `WWHD-UWP`, and `XStation-UWP`. |
| [`references/xbox-memory-swap-and-io.md`](references/xbox-memory-swap-and-io.md) | Allocating >5,120 MiB via `xbox-swap` (`o1heap` + VEH + `FILE_FLAG_NO_BUFFERING`), native USB mouse cert quirk (`DesktopMode_uwp`), Wi-Fi folder receiver (`UWP-Spider-Launcher`), `xb-homebrew-vault`, `devmodewiki`, and `libuwp`. |
| [`references/uwp-graphics-and-middleware.md`](references/uwp-graphics-and-middleware.md) | UWP patches & build recipes for `SDL3-UWP` (`uwp-3.4.20`), `mesa-uwp` (`uwp-26.2.2` baseline; `uwp-26.3.1` latest), `dawn-uwp`, `angle`, `uwp-dep`, and `xbsx2-windows-dependencies`. |
| [`references/mature-emulator-patterns.md`](references/mature-emulator-patterns.md) | Production patterns from `XBSX2`, `dolphin`, `RetroArch`, `dusklight-uwp`, and `xenia-uwp-netplay`. |
| [`references/port-recipe.md`](references/port-recipe.md) | The 5-step wrap-don't-fork UWP porting recipe. |
| [`references/devmode-limitations.md`](references/devmode-limitations.md) | Hard AppContainer, W^X JIT, memory, and API limitations on Xbox Dev Mode. |
| [`references/filesystem.md`](references/filesystem.md) | `...FromApp` APIs, `D:\DevelopmentFiles`, USB drives, and why not to use `StorageFolder`. |
| [`references/deploy.md`](references/deploy.md) | Signing & Xbox Device Portal REST API (`:11443`) deployment. |
| [`references/rust-uwp.md`](references/rust-uwp.md) | Rust-on-Xbox-UWP architecture (C++/WinRT shell + Tier 3 `staticlib`). |
| [`references/stack-inventory.md`](references/stack-inventory.md) | Reusable Xbox UWP libraries and dependency stack. |
| [`references/install-guide.md`](references/install-guide.md) | CLI Visual Studio Build Tools provisioning for UWP. |
| [`references/spikes-sdl3.md`](references/spikes-sdl3.md) & [`references/spikes-rust.md`](references/spikes-rust.md) | Minimal verification spikes to prove the toolchain before porting. |
| [`PROMPT_STARTER.md`](PROMPT_STARTER.md) | **1-Paste Universal New-Port Bootstrapper** — Drop into any brand-new Arena AI session so it pulls the templates, audit script, Gates A/B/C, and AAA Console Craft from commit #1. |
| [`scripts/xbox_preflight_audit.py`](scripts/xbox_preflight_audit.py) | **Automated Guardrail Auditor & 19-Point Readiness Scorecard (`--scorecard`, `--strict`, `--json`)** — Zero-dependency Python script for local & CI enforcement (catches `PAGE_EXECUTE_READWRITE`, `GetCachedBlob`, `CreatePipelineLibrary`, `UpdateTileMappings`, HLSL `fma()`, wrong `AppxManifest.xml` order, desktop `VCRUNTIME140.dll`/`MSVCP140.dll`, `LoadLibraryA`, plus advisory warnings for `ALLOW_TEARING`, `FolderPicker`, and `MessageDialog`). |
| [`scripts/xbox_port_intake.py`](scripts/xbox_port_intake.py) | **Automated Port Intake & Tailored Checklist Generator** — Zero-dependency Python walkthrough of the 12 intake questions → `PORT_CHECKLIST.md` + machine-readable `--json` report (class diagnosis, stack recommendation, explicit waivers, checkbox subset of the 70 landmines from `rules.json`); `--strict` exits 2 on disqualifiers. |
| [`scripts/postprocess_unity_manifest.py`](scripts/postprocess_unity_manifest.py) | **Unity UWP Export Manifest Post-Processor** — Injects `rescap` capabilities (`expandedResources`, `codeGeneration`, …), `MinVersion=10.0.17763.0`, `0.1.{build}.0` versioning, and strict schema element order into Unity's generated `Package.appxmanifest`; idempotent, with a `--check` CI gate. |
| [`scripts/sync_gates.py`](scripts/sync_gates.py) | **Gate-Text Sync Guard** — `SKILL.md` §0 is the canonical Gates A/B/C source; `--write` mirrors it into `docs/XBOX_LANDMINES.md`, `--check` fails CI on drift. |
| [`references/xbox-networking.md`](references/xbox-networking.md) | **Networking Consolidated** — UWP capability matrix (client/server/loopback), `CheckNetIsolation` loopback exemption over SSH, LAN server/phone-workflow patterns, LAN multiplayer reality, and internet-client notes. |
| [`.github/workflows/selftest.yml`](.github/workflows/selftest.yml) | **Repo Self-Test CI** — Smoke-tests every script (intake JSON/interactive/`--strict`, manifest post-processor gate + idempotency, gate-sync check, preflight auditor) so the tooling can't rot. |
| [`scripts/xbox_log_triage.py`](scripts/xbox_log_triage.py) | **Automated Console Log Triage Decoder** — Instantly decodes Xbox HRESULTs/NTSTATUS codes and maps `boot.log`/`crash.log`/`loader.log` failures to exact `XBOX_LANDMINES.md` rules & fixes. |
| [`scripts/xbox_deploy.py`](scripts/xbox_deploy.py) | **Cross-Platform Device Portal Deployer & Log Puller** — Zero-dependency Python (`:11443`, CSRF, `.msix`+`.cer` upload, `0x80073D02` dep-settle workaround, app launch, and `LocalState` log download; works on PC, Linux, and Android Termux). |
| [`scripts/gen_dev_cert.sh`](scripts/gen_dev_cert.sh) | **Zero-PC Dev Mode Certificate Generator** — Generates a Windows `signtool.exe`-compatible `.pfx` + DER `.cer` on Linux/macOS/Termux (`PBE-SHA1-3DES` + Code Signing EKU `1.3.6.1.5.5.7.3.3`) so MSIX in-place upgrades never wipe `LocalState`. |
| [`templates/`](templates/) | **9 Drop-In C++20 Single Headers & Golden Pre-release CI Workflow** — `xbox_boot_log.h`, `xbox_atomic_save.h`, `xbox_gamepad_feel.h`, `xbox_hardware_tier.h`, `xbox_safe_mode.h`, `xbox_wifi_log_server.h`, `xbox_d3d12_selftest.h`, `uwp_linux_stubs.h`, `xbox_plm_and_back.h`, and `xbox-uwp-ci.yml`. |
| [`references/phone-to-xbox-workflow.md`](references/phone-to-xbox-workflow.md) | **Zero-PC Phone-to-Xbox Workflow** — Built-in local Wi-Fi QR/HTTP log exporter (`http://<xbox-ip>:8080/logs`), browser dump upload receiver, phone SSH loopback, and zero-PC in-place MSIX updates. |
| [`scripts/provision-uwp.cmd`](scripts/provision-uwp.cmd) | Automated Windows UWP Build Tools provisioning script. |

---

## Using This Repo With Any AI Coding Agent

The skill operates in **three modes** (`SKILL.md`): **START** a new port (intake → class matrix → spikes → gates), **RESUME** an existing port (`references/port-state-and-resume.md` + `templates/PORT_STATE.md` ledger + auditor as ground truth), and **ANSWER** questions (`references/faq.md`, ~118 cited Q&As).

1. **Direct reference:** Point any AI agent to `https://github.com/youdedend/xbox-uwp-playbook` and tell it to read `SKILL.md` and `docs/XBOX_LANDMINES.md` before writing code.
2. **Drop-in repo guardrail:** Copy `docs/XBOX_LANDMINES.md` into your project's `docs/` folder and add at the top of `AGENTS.md`:
   > **MANDATORY:** Read `docs/XBOX_LANDMINES.md` before editing any code and ensure both Zero-Crash Pre-Flight Gates and all applicable rules pass.
3. **As an Antigravity / Agent Skill:** Import this repository directory directly as the `xbox-uwp-lab` skill (`SKILL.md` + `references/` + `scripts/`).

---

## Credits & Upstream Sources

This playbook synthesizes public documentation and open-source engineering from:
[`marcelofrau/xbox-uwp-lab`](https://github.com/marcelofrau/xbox-uwp-lab), `Cosmo/KytyPS5`, `Cosmo/gow3_xbox`, `Cosmo/uncharted_xbox`, `Cosmo/xb-homebrew-vault`, `JYRS20/WWHD-UWP`, `BBCPrince/XStation-UWP`, `BBCPrince/UWP-Spider-Launcher`, `BBCPrince/xenia-uwp-netplay`, `Pedro1234-code/DesktopMode_uwp`, `XboxEmulationHub/xbox-swap`, `XboxEmulationHub/SDL3-UWP`, `XboxEmulationHub/mesa-uwp`, `XboxEmulationHub/dawn-uwp`, `XboxEmulationHub/angle`, `XboxEmulationHub/libuwp`, `XboxEmulationHub/uwp-dep`, `XboxEmulationHub/xbsx2-windows-dependencies`, `XboxEmulationHub/devmodewiki`, `XboxEmulationHub/XBSX2`, `XboxEmulationHub/dolphin`, `XboxEmulationHub/RetroArch`, and `XboxEmulationHub/dusklight-uwp`.
