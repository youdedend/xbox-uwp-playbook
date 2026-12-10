---
name: xbox-uwp-lab
description: 'Sourced playbook and engineering reference for porting C/C++ and Rust software (especially PS4/PS5/PS3/PC emulators, static recomps like ps3recomp, and graphical apps) to Xbox Series X|S Developer Mode (UWP). Covers the 5-step wrap-don''t-fork recipe, AppContainer/W^X JIT limits, UWP filesystem (...FromApp APIs, D:\DevelopmentFiles, never StorageFolder), >5,120 MiB memory (64 KiB KernelBase VEH demand-commit, xbox-swap, LZ4-compressed paging), SraKmd_arden D3D12 SM 6.4 hardware limits & guards (G-guard set), D3D11On12 overlays, SDL3-UWP 3.4.20, mesa-uwp 26.2.2+ (26.3.1 latest), dawn-uwp, angle, libuwp, Device Portal REST deploy, fast parallel rolling Pre-release CI (36 CI rules), and 70 verified live Xbox Series S/X hardware landmines. Includes a port-class matrix + 12-question intake that tailor gates and rule subsets to ANY port class (engines: Unity IL2CPP / Godot 3 / GameMaker, .NET/MonoGame, Qt 5.15, WebView2 shells, media players, CLI tools). Three operating modes: START a new port, RESUME an existing port (port-state ledger + resume protocol), and ANSWER questions (129-entry cited FAQ). Triggers: Xbox UWP, Xbox Dev Mode, port to Xbox, UWP emulator, Device Portal, AppContainer, SDL3-uwp, uwp-dep, Rust UWP, VirtualAllocFromApp, broadFileSystemAccess, xbox-swap, KytyPS5, Mesa Dozen, ps3recomp, Unity UWP, Godot UWP, GameMaker UWP, MonoGame, Qt UWP, WebView2 UWP, port class matrix, port intake, resume xbox port, continue port, port status, xbox uwp faq, answer xbox questions, بورت للاكسبوكس، تطويع UWP، إكسبوكس ديف مود.'
---
# Xbox Dev Mode UWP Porting Lab

Sourced engineering reference derived from `marcelofrau/xbox-uwp-lab`, deeply enriched with **22 shipping 2025–2026 Xbox Dev Mode UWP repositories** (`Cosmo/KytyPS5`, `Cosmo/gow3_xbox`, `Cosmo/uncharted_xbox`, `JYRS20/WWHD-UWP`, `BBCPrince/XStation-UWP`, `XboxEmulationHub/xbox-swap`, `Pedro1234-code/DesktopMode_uwp`, `BBCPrince/UWP-Spider-Launcher`, `Cosmo/xb-homebrew-vault`, `XboxEmulationHub/devmodewiki`, `XboxEmulationHub/SDL3-UWP`, `XboxEmulationHub/mesa-uwp`, `XboxEmulationHub/dawn-uwp`, `XboxEmulationHub/angle`, `XboxEmulationHub/libuwp`, `XboxEmulationHub/uwp-dep`, `XboxEmulationHub/xbsx2-windows-dependencies`, `XboxEmulationHub/XBSX2`, `XboxEmulationHub/dolphin`, `XboxEmulationHub/RetroArch`, `XboxEmulationHub/dusklight-uwp`, `BBCPrince/xenia-uwp-netplay`), and hardened with real Xbox Series S hardware bring-up lessons from `BloodborneXbox`, `GR2TOXBOX`, `P.T.Xbox`, and `DemonSoulsXbox`.

Use bundled `references/*.md` via `get_skill_resources` when you need deep citations, exact code patterns, or full walkthroughs.

---

## How to Use This Skill — Three Operating Modes

Identify your mode BEFORE writing code. This skill is built to be the single most helpful companion for starting a port, resuming one, or answering Xbox UWP questions — pick the lane:

**Mode 1 — START a new port.** Run the intake first: `scripts/xbox_port_intake.py` (or `references/port-intake.md` by hand) → classify with `references/port-class-matrix.md` → prove the toolchain with ordered spikes (§7) → execute the 5-step recipe (§1) under Gates A/B/C (§0) using ONLY the sliced rule set the matrix marks applicable (emulator rules don't burden app ports, and vice versa). Deliverable of session 1: green spike + `PORT_CHECKLIST.md` + `templates/PORT_STATE.md` started.

**Mode 2 — RESUME / CONTINUE an existing port.** Do NOT restart the recipe. Follow `references/port-state-and-resume.md`: (1) discover state — read `PORT_STATE.md`/`AGENTS.md`/CI/logs and run `scripts/xbox_preflight_audit.py --scorecard` as ground truth over any docs; (2) verify claims (auditor greps, manifest `--check`, signing sanity — landmine #9); (3) if broken, triage via `scripts/xbox_log_triage.py` + `scripts/xbox_deploy.py` log pulls and map failures to `docs/XBOX_LANDMINES.md` before touching source; (4) continue at the first unfinished gate item and update `templates/PORT_STATE.md` in the same commit as every change.

**Mode 3 — ANSWER Xbox UWP / porting questions.** Start with `references/faq.md` (~129 indexed Q&As with citations), then follow its pointers into the deep references and landmine catalog. Always cite (landmine #N or `file`). If the corpus doesn't cover something, say so explicitly and propose a verification spike — never fabricate `SraKmd_arden`/AppContainer behavior.

**Mode 3b — STUCK MID-PORT? Problem-first router.** Match what is in front of you, in order:

1. **An error code or exact error string** (`0x87e10008`, `MSVSMON.EXE`, `E_FAIL`, `0x80073CF9`…) → `grep` it through `references/faq.md` first (error-shaped Q titles: Q101, Q113), then `rules.json` `title`/`fix` fields, then `references/ci-uwp-failure-playbook.md` for build/CI errors.
2. **A crash or boot log** → `python3 scripts/xbox_log_triage.py <log>` (HRESULT + landmine-signature decoder), map hits to `docs/XBOX_LANDMINES.md`. **No log at all?** The logging contract is missing — apply `references/logging-and-diagnostics.md` (Gate A1) first; never debug blind.
3. **A symptom, no log** → this table:

| Symptom | First stop | Deep dive |
|---|---|---|
| Crashes at/just after startup | Gate A below (line-1 boot log, heap-allocate state, Frame 1 first) | FAQ Q109 (TDF `Windows.Xbox` crash); `references/devmode-limitations.md` "Release-build subsystem trap" |
| Silent / crackling / stalled audio | FAQ Q45/Q47; rules #17 (WASAPI deadlock) & #61 (XAudio2 static link + `CoInitializeEx` on workers) | `references/port-class-matrix.md` audio lane |
| Killed for memory / OOM | §2 memory split (App 1 GB vs Game 5,120 MiB) + swap lane | FAQ Q98–Q99; `references/xbox-memory-swap-and-io.md` |
| Black screen / frozen first frame | Gate A (present Frame 1 ≤ ~250 ms watchdog) | G-guard set (`references/ps4-ps5-recomp-ports.md` §C); `references/uwp-graphics-and-middleware.md` |
| Files missing / `Access denied` / empty USB | §3 (never `StorageFolder`; `...FromApp` + ACL probe) | `references/filesystem.md`; rules #19/#70 |
| Device removed / TDR on pipeline work | §8 #1 (`GetCachedBlob`/`CreatePipelineLibrary` bans) | G-guard set (`references/ps4-ps5-recomp-ports.md` §C) |
| Deploy / signing / CI red | Q101/Q113 + §5 | `references/ci-uwp-failure-playbook.md`; `references/deploy.md` |
| Gamepad focus / input dead | §9 + `references/xbox-input-haptics-plm.md` | FAQ Q112 (USB mouse whitelist); WebView2 `gamepadInputEmulation` (Q110) |
| Build always slow / rebuilds everything | `references/build-iteration-protocol.md` (never clean after a failure; stage-aware retries; keep sccache/vcpkg warm) | CI playbook rules 15/22/23 (`/Z7` not `/Zi`, caches) |
| Agent claims "done / it works" without proof | §0b Verification Before Done (iron law: evidence before claims) | `references/verification-before-done.md` (claim→evidence table); Gate A1 logging contract |
| Log just ends / app closes with no crash line | Q129 (fastfail leaves no record · silent guards · `exit`) — and date the deployed build from its log strings first | `references/verification-before-done.md`; `scripts/xbox_log_triage.py` on the tail |

4. **Nothing matches** → say "unknown" explicitly, propose a small verification spike (spike template per lane), and write the verified result back into the corpus (FAQ entry or landmine) in the same commit.

---

## 0. MANDATORY Zero-Crash v1 & First-Launch Pre-Flight Gate

**NEVER ship a v1 Xbox UWP build until BOTH gates below are 100% implemented and verified in CI.** These two gates eliminate >90% of all "crashes on first app open" and "crashes on first game launch" bugs before the MSIX ever touches a console:

### Iron Laws (claim discipline)

1. **Evidence before claims.** NO "it works / fixed / passing / done" claim without fresh verification evidence from THIS session — identify the proving command, run it, read it, then claim (§0b).
2. **Never debug blind.** No log → logging contract (A1) first. A bug without a log is an unknown, not a bug.
3. **The debugger lies.** Memory and lifecycle limits are OFF under the VS debugger (FAQ Q120) — every memory/suspension claim is verified **deployed**.
4. **Silent failure is a bug.** Every HRESULT gets logged (`XLOG_HR`); a swallowed error returns later as a mystery crash.

### Gate A — App Startup Survival (Zero Crash Before Frame 1)
1. **Line-1 write-through boot log:** Open append-only `LocalState\<app>_boot.log` (`CreateFile2FromAppW` + `WriteFile` + `FlushFileBuffers`) on line 1 of `WinMain`/`wWinMain`, wrapped in SEH + `winrt::hresult_error`/`Platform::Exception^` + `std::exception` handlers, BEFORE SDL/D3D12/window init. **Full logging contract from build #1** (`references/logging-and-diagnostics.md`): `XLOG_HR` no-silent-failure discipline, crash handlers, Device Portal crash dumps ON.
2. **Safe WinRT entry + heap allocation:** Always `winrt::make<T>()` (never stack-allocated `winrt::implements`) or `[Platform::MTAThread]` in C++/CX; heap-allocate `App`/emulator state (`std::make_unique`) to avoid overflowing the 1 MiB UWP main-thread stack.
3. **Present Frame 1 first:** Activate `CoreWindow` and present Frame 1 **before** any USB scan, asset loading, or shader warming (beats Xbox's ~250 ms PLM activation watchdog).
4. **Compile-time D3D12 wiring `#error`:** Add `#if defined(<UWP_MACRO>) && !defined(<D3D12_MACRO>) #error ... #endif` so D3D12 factories can never silently compile out.
5. **Startup D3D12 self-test:** On init, verify FL 11.0 / SM 6.4, non-null `pAdapter` passed to `D3D12MA::CreateAllocator` (with `ALLOCATOR_FLAG_NONE` fallback), and a 1-dispatch compute + fence round-trip before touching guest code.
6. **Automated CI binary/import audit:** Fail CI if any packaged `.exe`/`.dll` imports desktop `VCRUNTIME140.dll` (must be `VCRUNTIME140_APP.dll` / `/MD`), forbidden desktop DLLs, or misses required packaged DLLs (`dxil.dll`, `SDL3.dll`, VCLibs).
7. **In-place upgrade signing from Build #1:** Commit ONE stable Dev Mode test `.pfx` (preferring GitHub Secrets if set) + auto-increment `Package.appxmanifest` `Version` via `0.1.${{ github.run_number }}.0`.

### Gate B — First-Content-Launch Survival (Zero Crash Entering the App's Primary Content)
*(Class-conditional: items 2–3 apply when the port runs guest code / JIT or manages large guest memory; item 4 applies to the native D3D12 / Dozen / dawn lanes — for D3D11/ANGLE/engine lanes substitute the D3D11 guard set. Slice rules per port class via `references/port-class-matrix.md`.)*
1. **Leaf-first `CreateDirectories`:** Create leaf first; recurse to parent ONLY on `ERROR_PATH_NOT_FOUND` (never walk from drive root `Q:\Users\...`).
2. **Unit-tested central W^X helper:** Every post-seal hook, detour, relocation, or patcher goes through `VirtualProtectFromApp(PAGE_READWRITE)` → write → `FlushInstructionCache` → `VirtualProtectFromApp(PAGE_EXECUTE_READ)`. Zero `PAGE_EXECUTE_READWRITE` anywhere; verify with a host unit test + grep gate in CI.
3. **Unit-tested 5,120 MiB memory clamp:** Clamp guest memory cleanly to Xbox's 5,120 MiB pool AND test BOTH `new_size < old_size` and `new_size == old_size` (equal-ceiling no-shrink) in host unit tests.
4. **Hardwired Xbox D3D12 (`SraKmd_arden`) guards:** Zero `CreateReservedResource`/`UpdateTileMappings` on buffers (use 32 MiB slabs), zero `GetCachedBlob()`, zero `CreatePipelineLibrary()`, `bSupportsLogicOp = false`, no 96-bit RGB32 textures, no constant-alpha blend factors, swapchain ≤ `3840×2160`, compute LDS ≤ 32 KiB, bounded 1.5–2s GPU fence waits.
5. **Zero I/O under mutexes & zero cross-thread GPU/copy deadlocks:** Snapshot under mutex, write/rename unlocked; present thread never runs guest copies; copy threads never wait on GPU thread.
6. **Auto-scan `D:\DevelopmentFiles` + USB** and validate folder writability before saving caches.

### Gate C — First-Try-Green GitHub Actions UWP CI Gate (Zero Wasted Runs)
*(Full 36-item catalog in `references/ci-uwp-failure-playbook.md` — includes lessons from `KytyPS5`, `gow3_xbox`, `XBSX2`, `dusklight-uwp`, `xbsx2-windows-dependencies`)*
1. Stage manifest strictly as **`AppxManifest.xml`** (strict XML order: `Identity`→`Properties`→`Dependencies`→`Resources`→`Applications`→`Capabilities`, `<rescap:Capability>` last).
2. Explicitly select **`...\x64\{makeappx,signtool}.exe`** (never blind `-Recurse`), find VS/`dumpbin` via `vswhere`, never pass `signtool /td` without `/tr`, and never let PowerShell pipes swallow `$LASTEXITCODE`.
3. Compile `/ZW` files as **C++17** (never C++20), define **`NOMINMAX`** + **`_CRT_SECURE_NO_WARNINGS`**, build Lua 5.1 with **`-DLUA_ANSI`**, guard ImGui `ShowWindow` + SDL3 HIDAPI `LoadLibraryA`, and use HLSL **`mad()`** (not `fma()`).
4. Pin standard actions (`@v4`), never spawn detached build shells in CI, strip duplicate PDBs/`.lib`s before `makeappx`, keep every release `.zip` strictly minimal (**ONLY** `.msix`/`.appx` + required `Dependencies` + `.cer` when needed; keep logs/PDBs in separate artifacts), `sleep` between release delete/create, and run Ninja with **`-k 0`** + local precheck BEFORE pushing.

---

## 0b. Verification Before Done — the claim law

**BEFORE claiming any status** ("builds", "runs on Xbox", "bug fixed", "port works", "faster now"):

1. **IDENTIFY** the one command/observation that proves the claim.
2. **RUN it fresh** — this session, full output, deployed context where it matters (the VS debugger disables memory/lifecycle limits — FAQ Q120).
3. **READ it** — exit code, failure counts, log markers (`XBOX_LOG_STAGE` reached, no `Fatal`/`XLOG_HR` errors).
4. **MATCH** output to the claim. If it doesn't confirm: state the **actual** status with its evidence — never the hoped-for one.
5. **CITE** the evidence where the claim travels (`PORT_STATE.md`, PR text, report): `proved by: <command> → <result>, <date>`.

*Skip any step = a guess wearing a claim's clothes.* Claim→evidence table (what counts as proof for "bug fixed", "memory fits", "port works", …): `references/verification-before-done.md`.

## 1. The 5-Step Port Recipe

Every working Xbox UWP port converges on five structural moves (details: `references/port-recipe.md`):

1. **Wrap, don't fork.** Keep upstream as a `STATIC` library (or `DLL` loaded via `LoadPackagedLibrary`) and create a separate UWP target that owns the WinRT entry point (`IFrameworkViewSource`/`IFrameworkView` or `SDL_WinRTRunApp`). Keeps upstream mergeable.
2. **Add `Package.appxmanifest` in the UWP target folder.**
   - Declare `rescap` namespace, `Executable="$targetnametoken$.exe"`, `EntryPoint="<Namespace>.App"`.
   - Pin `MinVersion="10.0.17763.0"` (required by `broadFileSystemAccess`).
   - Full tile/logo asset set (44/71/150/310 + splash + store logo) at exact sizes is a hard gate (`APPX1619`), or use an assetless MSIX for spikes.
3. **Force Store / AppContainer mode + CRT swap.**
   - **MSBuild:** `<AppContainerApplication>true</AppContainerApplication>`, `<ApplicationType>Windows Store</ApplicationType>`.
   - **CMake:** `set(CMAKE_SYSTEM_NAME WindowsStore)` and `set(CMAKE_SYSTEM_VERSION 10.0.19041.0)` (or build with SDK `10.0.26100.0` while keeping `WindowsTargetPlatformMinVersion=10.0.19041.0` or `10.0.17763.0`).
   - **CRT swap:** Always use `/MD` (verify `VCRUNTIME140_APP.dll` via `dumpbin /DEPENDENTS`, never desktop `VCRUNTIME140.dll`, squash lingering `/MT`). Link `vccorlib(d).lib` **before** `msvcrt(d).lib` with matching `/nodefaultlib:` flags.
   - **CPU tuning for Xbox Series X|S:** Target `x86-64-v3` (AVX2, FMA, BMI), tuned for Zen 2, with ThinLTO in Release builds (`KytyPS5`).
   - **`/ZW` scoping:** Enable `/ZW` **only** on the WinRT shell TU (or use C++/WinRT with `clang-cl`, since `/ZW` is MSVC-only); keep it off everywhere else.
4. **Force-include a POSIX/CRT shim header (`/FI`).** Inject a single prefix header (e.g. `uwp_prefix.h`) providing missing symbols (`clock_gettime`, `ssize_t`, `strcasecmp`, `S_ISDIR`, `dirent`, `unistd.h`, `strings.h`, 2-arg `mkdir`, `ftruncate`).
5. **Deploy over Device Portal (port `11443`), not Visual Studio Remote Debugger.** Use Device Portal REST API + out-of-band TCP log sidecar (ports `9000–9009`, `xb-homebrew-vault` XRay) + immediate write-through `LocalState` boot logs.

---

## 2. Hard Platform Limitations & Breakthrough Solutions (Xbox Dev Mode / AppContainer)

Check these **before** assuming a failure is a toolchain or code bug (full citations: `references/devmode-limitations.md`, `references/ps4-ps5-recomp-ports.md`, `references/xbox-memory-swap-and-io.md`):

- **App Mode vs. Game Mode memory split:** `<rescap:Capability Name="expandedResources" />` unlocks **5,120 MiB** in Game Mode.
- **Exceeding 5,120 MiB via Swap + LZ4 Compressed RAM:**
  - `KytyPS5` runs PS5 games inside 5 GiB using **64 KiB demand-committed lazy windows** + a **512 MiB LZ4-compressed RAM read cache** (~20 µs restore) in front of a swap file (~600 µs restore) + mip-dropping large read-only textures + D3D12 hardware video decode (~150 MiB saved).
  - `XboxEmulationHub/xbox-swap` provides a drop-in `o1heap` + `VirtualAlloc2FromApp(MEM_RESERVE_PLACEHOLDER)` + VEH + `FILE_FLAG_NO_BUFFERING` swap allocator for cold CPU allocations >5 GiB.
- **Strict W^X for JIT / dynarec / guest code:**
  - `PAGE_EXECUTE_READWRITE` is rejected; plain `VirtualAlloc`/`VirtualProtect` fail in AppContainer.
  - Require `<Capability Name="codeGeneration" />`; allocate `VirtualAllocFromApp(..., PAGE_READWRITE)` → emit/patch → `FlushInstructionCache` → `VirtualProtectFromApp(..., PAGE_EXECUTE_READ)`.
- **No dynamic loading outside the package:** DLLs can ONLY be loaded from the **app package** (`LoadPackagedLibrary`) or **`LocalState`** — NEVER from USB (`E:\`).
- **Display lies on Xbox:** `CoreWindow` always reports `1920x1080`, even at 4K. Query HDMI mode via `HdmiDisplayInformation`, `libuwp`'s **`uwp_GetCachedRefreshRate()`** (never poll WinRT every frame!), or **`XboxEmulationHub/SDL3-UWP` (`uwp-3.4.20`)** which returns real TV resolution from `SDL_GetWindowSize`. Strictly clamp swapchain ≤ `3840 × 2160` (larger removes the device).
- **Graphics backend reality (`SraKmd_arden`):**
  - Native D3D12 (or Mesa Dozen / `dawn-uwp` / `angle`) caps at **Feature Level 11.0 / Shader Model 6.4**.
  - **NO** Agility SDK, **NO** DXR, **NO** Enhanced Barriers, **NO** `bSupportsLogicOp`, **NO** `ID3D12PipelineState::GetCachedBlob()`, **NO** `CreatePipelineLibrary`, **NO** 16-bit shader ops, **NO** 64-bit atomics, **NO** barycentrics, **NO** mesh shaders, **NO** SM 6.6 dynamic heap indexing.
- **Startup activation watchdog (~225–250 ms):** Reach activated state and present Frame 1 fast. Guard `OutputDebugString` in release builds.
- **Input & Loopback:** Use `Windows.Gaming.Input.Gamepad`, `xinputuap.lib`, or SDL3-UWP. Native USB Mouse APIs on Xbox require Microsoft's CN on the signing cert (`DesktopMode_uwp`). Loopback exemption can be enabled from any phone/PC via SSH (`DevToolsUser` + VS PIN): `CheckNetIsolation.exe LoopbackExempt -a -n="<PFN>"`.

---

## 3. Filesystem Strategy on Xbox UWP

Full details: `references/filesystem.md`, `references/xbox-memory-swap-and-io.md`.

- **Never use WinRT `StorageFolder` for arbitrary drive/path traversal on Xbox.** Use `<fileapifromapp.h>` (`CreateFile2FromAppW`, `FindFirstFileExFromAppW`, etc.) with `broadFileSystemAccess` + `removableStorage` + `expandedResources` + `codeGeneration`. **Note:** Microsoft's limitations page lists `broadFileSystemAccess` as *unsupported on Xbox* while shipping Dev Mode ports declare it and rely on `removableStorage` + `...FromApp` — never rely on `broadFileSystemAccess` alone (conflict C1 in `references/learn-uwp-xbox-deep-dive.md`).
- **Internal storage auto-discovery (`KytyPS5`, `gow3_xbox`):** Auto-scan **`D:\DevelopmentFiles`** (up to 3 levels deep) in addition to USB drives (`E:\`) — the Xbox folder picker hides `D:\DevelopmentFiles`, even though apps may read it directly!
- **Linux-copied USB trap (`devmodewiki`):** NTFS USB drives populated from Linux often lack Xbox `ALL APPLICATION PACKAGES` read ACLs and fail silently; probe writability/readability at startup and alert the user (`xenia-uwp-netplay`, `xb-homebrew-vault`).
- **Zero-USB transfers (`UWP-Spider-Launcher`, `XStation-UWP`):** Built-in local Wi-Fi HTTP/WebSocket folder receiver lets users upload dumps from a phone/PC browser directly into Xbox storage.

---

## 4. Toolchain, Middleware & Ecosystem

Details: `references/stack-inventory.md`, `references/uwp-graphics-and-middleware.md`, `references/mature-emulator-patterns.md`.

- **Graphics backend decision tree (any port — full tree in `references/port-class-matrix.md` §3):** Prefer **D3D11 FL 11.0** (`CoreWindow` DXGI swapchain / SDL3-UWP / ANGLE / engine-managed) — it dodges most `SraKmd_arden` landmines by construction and only needs the small D3D11 guard set (landmines #16, #35, #50, #65). Go **native D3D12 only** when you own the renderer and need it (full G-guard set), **Vulkan → Mesa Dozen** (landmine #51), **WebGPU → dawn-uwp**, **OpenGL/GLES → ANGLE or mesa-uwp**, **software/GDI → D3D11 dynamic-texture blit** (no GDI on UWP).

- **`XboxEmulationHub/SDL3-UWP` (`uwp-3.4.20`; latest `uwp-3.4.22`):** TV output resolution via `SDL_GetWindowSize`, minimal UWP picker, fixes joystick busy-loop.
- **`XboxEmulationHub/mesa-uwp` (`uwp-26.2.2` recipe baseline; latest `uwp-26.3.1`) & Mesa Dozen:** Build with `--uwp` or MSVC `/DELAYLOAD:user32.dll /DELAYLOAD:gdi32.dll /DELAYLOAD:shell32.dll /DELAYLOAD:version.dll delayimp.lib` (`gow3_xbox`). Apply `WWHD-UWP`'s `dzn_descriptor_set.c` `used_set_count` reset patch for big CPU savings.
- **`XboxEmulationHub/dawn-uwp` (WebGPU)**, **`XboxEmulationHub/angle` (GLES 2/3)**, **`XboxEmulationHub/libuwp`**, **`XboxEmulationHub/uwp-dep`**.

---

## 5. Signing & Device Portal Deployment

Details: `references/deploy.md`, `references/xbox-memory-swap-and-io.md`.

- Device Portal REST API: `https://<xbox-ip>:11443` (NOT `10343`). Note `0x80073D02` dependency-settle quirk (`xb-homebrew-vault`): verify against `InstalledPackages` rather than polling forever.

---

## 6. Rust on Xbox UWP

Details: `references/rust-uwp.md`, `references/spikes-rust.md`.

---

## 7. Port Intake, Class Selection & Spike-First Workflow

0. **Classify the port first.** Run the 12-question intake (`references/port-intake.md`, or `scripts/xbox_port_intake.py` for a tailored `PORT_CHECKLIST.md`) and slice the gates/guard-sets/landmine subsets per class with `references/port-class-matrix.md` (emulator/recomp, SDL/native, engine exports, .NET/MonoGame, Qt, WebView2, media player, CLI tool).
0b. **Survey the port base (advisory).** If the project has other ports/versions (intake Q2f), check whether a better base exists — a D3D12 recompilation, source port, or homebrew port can pre-prove whole lanes (`references/port-base-selection.md`, `ports.matheusbrauna.com.br`). **Recommend with an effort delta; never force** — record the choice in `PORT_STATE.md` and back it fully.
1. Prove the environment with ordered spikes (`references/spikes-sdl3.md`, `references/spikes-rust.md`).
2. Research dossiers: disqualifying questions first (`references/port-class-matrix.md` §7 — e.g. UE5 and Godot 4 have no UWP export, Qt 6 dropped the UWP backend, desktop .NET 5+/Electron can't run in AppContainer) with real `file:line` citations.

---

## 8. Cross-Project Real Xbox Series S/X Hardware Landmines (Verified Live — Top 15 of 70)

**The full 70-rule catalog lives in `docs/XBOX_LANDMINES.md` — ALWAYS check and prevent every rule that the port-class matrix marks applicable before shipping a build.** The 15 condensed below are the historical core:

1. **C++/WinRT `CoreApplication::Run` stack fastfail:** NEVER pass a stack-allocated `winrt::implements` (`GameViewSource{}`) to `CoreApplication::Run(...)` — ALWAYS use `winrt::make<T>()`. In C++/CX (`/ZW`), ALWAYS annotate `WinMain` with `[Platform::MTAThread]`.
2. **D3D12MA v3 `pAdapter` & `SetResource(nullptr)` bugs:** `D3D12MA::CreateAllocator` ALWAYS requires a non-null `pAdapter` (`IDXGIAdapter*`) or returns `E_INVALIDARG`. Never call `allocation->SetResource(nullptr)` when `ppvResource == nullptr`; use D3D12MA's two-reference pattern (`IID_PPV_ARGS(&raw)`). Fall back from `ALLOCATOR_FLAG_DEFAULT_POOLS_NOT_ZEROED` to `ALLOCATOR_FLAG_NONE`.
3. **Post-seal strict W^X write fault:** Once guest `.text` is sealed to `PAGE_EXECUTE_READ`, EVERY post-load hook, detour, relocation, PLT resolver, or PRX patcher MUST wrap writes in `VirtualProtectFromApp(PAGE_READWRITE)` → write → `FlushInstructionCache` → `VirtualProtectFromApp(PAGE_EXECUTE_READ)`.
4. **Xbox D3D12 driver (`umd12ddi_arden` / `SraKmd_arden`) traps:**
   - **NEVER** use `CreateReservedResource` + `UpdateTileMappings` on D3D12 buffers (`umd12ddi_arden` asserts). Use compact on-demand **32 MiB committed slabs** + fence-deferred retirement (and free replaced arenas — `gow3_xbox` fixed a 460 MiB/hr leak!).
   - **NEVER** call `ID3D12PipelineState::GetCachedBlob()` OR `CreatePipelineLibrary()` (both cause device removed).
   - **NEVER** create **96-bit RGB32 textures** (removes device — widen to 128-bit), **constant-alpha blend factors** (fails PSO with `E_INVALIDARG`), **swapchains > 3840×2160** (removes device), **`bSupportsLogicOp = true`**, or **compute LDS > 32 KiB** (`KytyPS5` G1/G4/G8/G15, `dolphin`).
   - **BC texture array small-mip copy bug & broken predication (`KytyPS5`):** CPU-write small BC texture array layers; avoid D3D12 predication on Series X.
   - **64-lane waves & SM 6.4 helper lanes (`KytyPS5`):** Mask 32-lane programs to their half-wave; exclude helper lanes from `S_WQM` `EXEC` words or waterfall loops hang the GPU.
   - **NEVER** wait `INFINITE` on GPU fences (1.5–2s timeout, check `GetDeviceRemovedReason()`, halt guest GPU on hang). Never treat `UINT64_MAX` (device-removed sentinel) as completed retirement.
   - **`DXGI_PRESENT_DO_NOT_WAIT` + `DXGI_ERROR_WAS_STILL_DRAWING` is NOT a GPU hang:** Treat as normal vsync pacing; never log as `gpu hung` or spam logs.
5. **No disk I/O under coordinator/worker mutexes & no cross-thread GPU/copy deadlocks:** Snapshot under mutex, release mutex, then write/rename unlocked. Present thread must NEVER run guest memory copies; copy threads must NOT wait on the GPU thread (`gow3_xbox`, `uncharted_xbox`).
6. **AppContainer `CreateDirectories` ancestor-walk trap:** Never walk from drive root (`Q:\Users\...` returns `ERROR_ACCESS_DENIED` above `LocalState`). Create leaf first; recurse to parent ONLY on `ERROR_PATH_NOT_FOUND`.
7. **1 MiB UWP main-thread stack & zero-log silent boot death:** Heap-allocate large `App`/emulator structs (`std::make_unique`). ALWAYS open a write-through, append-only `LocalState\<app>_boot.log` on **line 1 of `WinMain`/`wWinMain`** with SEH + WinRT + C++ exception capture BEFORE SDL/D3D12 init.
8. **`clang-cl` + Store CMake traps:** Never place UWP compile definitions only inside `elseif(MSVC)` (`clang-cl` enters `if(Clang)` first). Never pass MSVC-only `/experimental:c11atomics` to `clang-cl`. UCRT lacks POSIX 2-arg `mkdir` and `ftruncate`. Verify `VCRUNTIME140_APP.dll` (never desktop `VCRUNTIME140.dll`).
9. **In-place MSIX/APPX upgrades on Xbox Dev Mode (NEVER force uninstall & wipe `LocalState`):**
   - Auto-increment `Package.appxmanifest` `Version` on every CI build (`0.1.${{ github.run_number }}.0`).
   - NEVER regenerate a random `New-SelfSignedCertificate` per CI run. Prefer `XBOX_CERT_PFX_BASE64` + `XBOX_CERT_PFX_PASSWORD` secrets if set, and fall back to ONE committed Dev Mode test `.pfx` (like `DolphinWinRT_TemporaryKey.pfx` / `KytyPS5` public test key, OpenSSL PKCS#12 `-certpbe PBE-SHA1-3DES -keypbe PBE-SHA1-3DES -macalg sha1` + Code Signing EKU `1.3.6.1.5.5.7.3.3`).
10. **Branch hygiene (NEVER branch from stale `main`):** Always fast-forward from the latest verified `arena/*` branch and verify `git log` contains all prior milestone commits before editing.
11. **Pre-clamped memory maps (`SetupMemoryRegions` equal-ceiling trap):** Guard shrink logic with `if (new_size < old_size)` and `it != map.end()` so equal-size console ceilings never assert.
12. **Compile-time D3D12 factory wiring guard:** Always pair UWP targets with `#if defined(<UWP_MACRO>) && !defined(<D3D12_MACRO>) #error ... #endif` so D3D12 factories can never silently compile out.
13. **Xbox Threading & Audio Timing (`KytyPS5`):** Pin GPU thread to its own core (SMT sibling idle), keep guest threads at normal priority and GPU/interrupt threads above normal. For guest sleeps ≥ 2 OS ticks, sleep until 1 tick early then yield (fixes 48 kHz audio underruns). Never spawn threads inside Windows APCs (queue to dispatcher thread).
14. **Precompile Ordering & Ubershader Caps (`KytyPS5`, `dolphin`):** Build largest pipelines first (and on the idle GPU core) before gameplay; cap ubershader texgen/dual-src/early-depth permutations on Xbox so `SraKmd_arden` doesn't OOM during compilation.
15. **ATRAC9 & Storage Hygiene (`KytyPS5`, `gow3_xbox`, `XStation-UWP`):** Pad split ATRAC9 decode buffers with 16 spare bytes (`LibAtrac9` over-reads up to 3 bytes); retry transient USB save writes for up to 2s; auto-discover `D:\DevelopmentFiles` in addition to USB.

---

## 9. Game-Adaptive 10-Foot Console UI (Impeccable + UI-UX-Pro-Max + XAG 101/102)

Full design system & per-game tokens: `references/xbox-console-ui-design.md`.
- **Commit to the game's visual world from Build #1** (write `DESIGN.md` + centralized `ThemeTokens` struct; zero default gray ImGui chrome, zero nested cards, zero emoji icons, zero kicker clutter).
- **Official Microsoft XAG 101/102 + TV-Safe specs:** 5% overscan margins (`96×54 px` @ 1080p), console body text **≥ 26 px @ 1080p / ≥ 52 px @ 4K** (scalable to 200%), hero 48–64 px, contrast **≥ 4.5:1** (`≥ 3:1` large/inactive, `≥ 7:1` high-contrast), tabular digits on all FPS/RAM/shader telemetry, single bottom Xbox button-hint bar, 100% controller navigation (≤ 6 clicks edge-to-edge), smooth ~150 ms ease-out focus transitions.
- **Experience vs. Operate:** Full-bleed atmospheric backdrop (user's `pic1.png` + dark scrim or game-palette gradient) on launcher Home; clean high-contrast side drawer over dimmed gameplay for in-game Settings/Quick Menu.
- **Crisp Xbox Dashboard Tiles & Splash Art:** Ship high-DPI game-specific PNG assets (`300×300` / `620×300` / `620×620` / `1240×600` splash, center-cropped with Lanczos — **NEVER** stretched, blurry, tiny placeholders, or unrelated icons) with `AppxManifest.xml` `BackgroundColor` matched to `ThemeTokens.bg`.

---

## 10. AAA Xbox Console Craft & 4-Question Engineer Protocol

Deep dives: `references/aaa-console-craft.md`, `references/xbox-input-haptics-plm.md`, `references/xbox-hdr-vrr-framepacing.md`.
- **Input & Haptics:** Scaled **radial (circular) deadzones** (`DirectXTK12` pattern, 12–15% inner) + exponential stick curves + **Xbox Impulse Triggers** (`LeftTrigger`/`RightTrigger`) + subtle XAudio2 UI micro-SFX + auto-pause on controller disconnect.
- **UWP PLM (`Suspending` 5s deadline):** `GetDeferral()` → pause & zero rumble → `IXAudio2::StopEngine()` → flush atomic saves → drain D3D12 / `IDXGIDevice3::Trim()` → `deferral.Complete()`. Reset `dt` timer on `Resuming`.
- **Frame Pacing, VRR & HDR10:** Use **DXGI 1.3 Waitable Swapchains** (`GetFrameLatencyWaitableObject` waited *before* input/render), hybrid QPC pacer for flat 30/60/120 Hz, `DXGI_PRESENT_ALLOW_TEARING` (only with `SyncInterval=0`), HDR10 (`R10G10B10A2_UNORM` + `G2084_NONE_P2020` + 200–250 nit UI paper-white), and hidden-by-default performance overlay.
- **Series S vs. Series X Presets:** Detect via `GetGamingDeviceModelInformation()` (`OneCore.Lib`); ship **Performance / Balanced / Quality** presets with FSR 1/3 scaling.
- **Crash-Loop Safe Mode & Atomic Saves:** Arm `LocalState\boot_guard.flag` on launch (clear after 15 s healthy play) to auto-open Safe Recovery on crash loop; write saves via same-volume `.tmp` → `FlushFileBuffers` → `.bak` rotation → atomic rename with 2 s USB retry + CRC32.
- **4 Mandatory Pre-Feature Questions:** (1) *Couch Test* (controller-only, ≤ 6 clicks, ≥ 26 px, ≥ 4.5:1)? (2) *Interrupt Test* (Guide/Suspending 5s, controller unplug, power loss)? (3) *Series S 2-Hour Test* (< 5,120 MiB, flat frame pacing, zero leaks/deadlocks)? (4) *Recovery Test* (exact `LocalState` log + Safe Mode instead of crash loop)?

---

## Bundled Resources

Fetch on demand via `get_skill_resources`:
- `references/aaa-console-craft.md` *(NEW — Series S/X presets, Crash-Loop Safe Mode, Atomic Saves, XAG 101/102, Zero-PC FTUE & 4-Question Protocol)*
- `references/xbox-input-haptics-plm.md` *(NEW — Radial deadzones, Impulse Triggers, UI micro-SFX, Controller disconnect & UWP PLM 5s deferral)*
- `references/xbox-hdr-vrr-framepacing.md` *(NEW — DXGI 1.3 Waitable Swapchains, VRR ALLOW_TEARING, flat 30/60/120 Hz pacing, HDR10 PQ & FSR ratios)*
- `references/phone-to-xbox-workflow.md` *(NEW — Zero-PC Phone-to-Xbox QR/Wi-Fi log server, browser upload & phone SSH)*
- `scripts/xbox_preflight_audit.py` *(Zero-dependency Python guardrail auditor + `--scorecard` 0–100% Readiness Scorecard + `--json` machine-readable report)*
- `scripts/xbox_log_triage.py` *(NEW — Automated Xbox boot/crash log HRESULT & landmine decoder)*
- `scripts/xbox_deploy.py` *(NEW — Cross-platform Device Portal `:11443` deployer & LocalState log puller)*
- `scripts/gen_dev_cert.sh` *(NEW — Zero-PC OpenSSL `.pfx`/`.cer` generator with `PBE-SHA1-3DES` + Code Signing EKU for Windows `signtool.exe`)*
- `references/port-class-matrix.md` *(NEW — Port-class decision matrix: per-class recipes for emulators/recomps, SDL/native games, engine exports (Unity IL2CPP / Godot 3 / GameMaker), .NET/MonoGame, Qt 5.15, WebView2 shells, media players, CLI tools + graphics backend decision tree + disqualifying questions)*
- `references/port-intake.md` *(NEW — 12-question port intake: answer before line 1; maps answers to the exact gate/rule slice)*
- `references/community-resources.md` *(NEW — curated external map: Microsoft windows-dev-docs Xbox tree, system-resources/capability/URI-activation docs, walbourn DirectX-UWP blog, Xbox-ATG-Samples, DirectXTK12 DeviceResources, wiki.sternx.dev guides, SirMangler Xenia Canary UWP build recipe — each mapped to the playbook section it strengthens)*
- `references/learn-uwp-xbox-deep-dive.md` *(NEW — Microsoft Learn corpus digest: official App/Game resource budgets, `hevcPlayback` 3.25 GB media tier, unsupported-API table, `0x87e10008`, PlayReady-only DRM, SUA/MUA, and 5 docs-vs-reality conflicts C1–C5)*
- `references/logging-and-diagnostics.md` *(NEW — Logging Contract from build #1: four sinks (boot log + crash handlers + Device Portal crash dumps + live tail), `XLOG_HR` silent-failure ban, stage markers, retrieval map, one-time smoke test — never retrofit logging, never chase errors that never hit disk)*
- `references/port-base-selection.md` *(NEW — Better-Base recommendations (ADVISORY, never forced): survey all existing ports of a game (Native Ports catalog `ports.matheusbrauna.com.br`, PCGamingWiki, GitHub recomp/source-port topics), rank bases by proven transferable work, effort-delta language, non-forced protocol)*
- `references/build-iteration-protocol.md` *(NEW — never pay 10 minutes twice: a failed build is the best cache — fix → same command (incremental 5–20% of full), stage-aware retries at pack/sign, keep build tree + sccache(`/Z7`) + vcpkg binary cache warm, externalize caches in stateless sandboxes, clean builds only for the §5 cases)*
- `references/learn-uwp-xbox-full-tree-audit.md` *(NEW — exhaustiveness pass over the ENTIRE windows-dev-docs + winrt-related source trees + git-archaeology recovery of Microsoft's archived xbox-apps docs: official system-resources text (debugger disables memory limits, 2-second bg rule, Series D3D12-for-apps), known-issues traps (blocked ports 57344–65535 silently dropped, Parental Controls kill deploy, retail-encrypted copy 0x80070005), LOFS loose-file inner loop, Device Portal ETW/auto-username, GameDVR/AppRecording)*
- `references/faq.md` *(NEW — ~129 indexed Q&As with citations: Dev Mode basics, memory, filesystem, W^X, graphics, audio, input, networking, PLM, CI/signing, deploy/debug, engines, performance, process, official-Learn facts — the Mode 3 answer-first index)*
- `references/port-state-and-resume.md` *(NEW — Mode 2 resume protocol: state discovery, claim verification, log-first triage, ledger discipline for continuing an existing port)*
- `templates/PORT_STATE.md` *(NEW — living per-port ledger: stack decisions, gate status with evidence, landmine mitigations, open problems with exact log lines, hardware test log, next steps)*
- `scripts/xbox_port_intake.py` *(NEW — zero-dependency automated intake → tailored `PORT_CHECKLIST.md` + `--json` report with class diagnosis, stack recommendation, waivers, landmine checkbox subset (loaded from `rules.json`); `--strict` exits 2 on disqualifiers)*
- `scripts/corpus_integrity_check.py` *(NEW — corpus integrity gate: dangling file paths, cited FAQ/landmine/G IDs that don't exist, orphaned reference files, headline-count drift — run before shipping corpus edits)*
- `scripts/postprocess_unity_manifest.py` *(NEW — Unity UWP export manifest post-processor: `rescap` capabilities, MinVersion, `0.1.{build}.0` versioning, schema order; `--check` CI gate)*
- `scripts/sync_gates.py` *(NEW — keeps Gate A/B/C text in sync: `SKILL.md` §0 canonical → `docs/XBOX_LANDMINES.md` mirror; `--check` in CI)*
- `references/xbox-networking.md` *(NEW — UWP networking capability matrix, loopback `CheckNetIsolation` exemption, LAN server/phone-workflow patterns, LAN multiplayer)*
- `.github/workflows/selftest.yml` *(NEW — repo self-test CI: intake/manifest/gate-sync/auditor smoke tests)*
- `AGENTS.md` *(NEW — 10-line agent router: START/RESUME/ANSWER mode selection + mandatory routing)*
- `rules.json` *(NEW — machine-readable source of truth: Gates A/B/C items + 70 landmines with id/title/primary/tags/severity/fix; loaded by `xbox_port_intake.py`, filterable by any agent)*
- `references/xbox-console-ui-design.md` *(Game-adaptive 10-foot Xbox TV UI system from Impeccable + UI-UX-Pro-Max)*
- `references/ci-uwp-failure-playbook.md` *(36 GitHub Actions UWP first-try-green fixes from 50+ real failed runs + KytyPS5/gow3_xbox/XBSX2/dusklight-uwp/xbsx2-windows-dependencies)*
- `references/ps4-ps5-recomp-ports.md` *(NEW — KytyPS5, gow3_xbox, uncharted_xbox, WWHD-UWP, XStation-UWP)*
- `references/xbox-memory-swap-and-io.md` *(NEW — xbox-swap, DesktopMode_uwp, UWP-Spider-Launcher, xb-homebrew-vault, devmodewiki, libuwp)*
- `references/uwp-graphics-and-middleware.md` *(NEW — SDL3-UWP 3.4.20, mesa-uwp 26.2.2, dawn-uwp, angle, uwp-dep, xbsx2-windows-dependencies)*
- `references/mature-emulator-patterns.md` *(NEW — XBSX2, dolphin, RetroArch, dusklight-uwp, xenia-uwp-netplay)*
- `references/devmode-limitations.md`
- `references/port-recipe.md`
- `references/filesystem.md`
- `references/stack-inventory.md`
- `references/install-guide.md`
- `references/deploy.md`
- `references/rust-uwp.md`
- `references/spikes-sdl3.md`
- `references/spikes-rust.md`
- `scripts/provision-uwp.cmd`