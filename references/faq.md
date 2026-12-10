# Xbox UWP Porting FAQ — Answer-First Knowledge Index

~90 questions the skill can answer immediately, grouped by topic. Each answer is self-contained with a pointer for depth. Citation convention: **landmine #N** = `docs/XBOX_LANDMINES.md`, **G-guard set** = `references/ps4-ps5-recomp-ports.md` §C guards (four keep upstream numbers G1/G4/G8/G15; the rest of the table is the same set, unnumbered in transcription), file names = `references/` or `scripts/`. When an answer says **verify on hardware**, the corpus has no evidence and you should propose a spike instead of guessing.

---

## 1. Dev Mode & Platform Basics

**Q1. What is Xbox Developer Mode?**
A retail console mode that lets you sideload and run UWP apps (homebrew, emulators, ports) via Device Portal. Reversible: `Dev Home → Quick Actions → Leave Dev Mode` returns to retail; nothing is lost. Retail games/Store apps don't run while in Dev Mode.

**Q2. How do I activate Dev Mode on a Series X|S?**
Install the **Xbox Dev Mode** app (the green one — *not* the older "Dev Mode Activation", which is Xbox One-only) → note the 6-digit code → register the console at `partner.microsoft.com/xboxconfig/devices` → "Agree and activate" → back on Xbox: "Switch and restart". Console must be fully updated and signed in. Source: Microsoft activation guides (2025–2026).

**Q3. Does Dev Mode cost money?**
Individual developer registration with Partner Center has historically been a one-time fee (~$19 US, varies by region). Microsoft's newer `storedeveloper.microsoft.com` flow documents a **free** individual/hobbyist enrollment (requires ID + selfie verification). Check both entry points; regional pricing/flow varies. Limited activation slots per account (program terms: ~3 consoles).

**Q4. Can I play retail games while in Dev Mode?**
No — Dev Mode and Retail Mode are exclusive. Switching is free and non-destructive (`Leave Dev Mode` / `Switch and restart`). Factory reset also removes Dev Mode registration.

**Q5. What is the difference between App Mode and Game Mode?**
Memory and resources. Apps get ~1 GiB; games get **5,120 MiB** (`<rescap:Capability Name="expandedResources" />`) plus more CPU/GPU. Enable `Settings → Dev Home → "Treat UWP apps as games by default"` once, or reinstalls silently revert to the 1 GiB cap (landmine #33). Official numbers: Microsoft's [system resources for UWP apps and games on Xbox One](https://learn.microsoft.com/en-us/previous-versions/windows/uwp/launch-resume/system-resources-for-uwp-apps-and-games).

**Q6. Series S vs Series X — what actually differs for my port?**
Same OS, same APIs, same 5,120 MiB ceiling. S has less GPU power and is the support floor — design presets for it (`templates/xbox_hardware_tier.h`, `GetGamingDeviceModelInformation()`, `references/aaa-console-craft.md`). Several landmines (#18, #30) were measured on Series S.

**Q7. Can I publish my UWP port to the Xbox Store?**
No — Microsoft no longer accepts UWP games in the Xbox Store. This playbook targets **Dev Mode sideloading**. Store publishing goes through ID@Xbox / GDK / XVC, a different pipeline entirely (`port-class-matrix.md` §7.6).

**Q8. Where does my app's data live on the console?**
`LocalState` = `Q:\Users\...\AppData\Local\Packages\<PackageFamilyName>\LocalState` (use `ApplicationData::Current->LocalFolder` or `LOCALAPPDATA` semantics via `...FromApp` APIs). Space is limited — big caches go to USB (landmine #31, `references/filesystem.md`).

**Q9. How many UWP apps can I sideload?**
Practically limited by console storage; Dev Mode has no small app-count cap. Partner Center activation slots limit *consoles*, not apps (**verify on hardware** for exact current limits).

**Q10. What Windows version is the Xbox UWP stack?**
Xbox OS with the UWP/WinRT stack; target `MinVersion="10.0.17763.0"` (required by `broadFileSystemAccess`) and build with SDK `10.0.19041.0`+ / `10.0.26100.0` (`references/port-recipe.md` step 2–3).

**Q11. Do I need Visual Studio on the deployment PC?**
No — `scripts/xbox_deploy.py` deploys over Device Portal REST (`:11443`) from any OS, and `scripts/gen_dev_cert.sh` generates certs on Linux/macOS/Termux. VS Build Tools are only needed to *build* (`references/install-guide.md`).

**Q12. Can my app launch or communicate with other apps on the console?**
AppService/URI-launch interop between sideloaded packages is **verify on hardware**; the proven app-to-app/user channels are LAN sockets and shared USB files (`references/xbox-networking.md`). For registering a URI scheme (`myapp:`) handler, see Microsoft's [handle URI activation](https://github.com/MicrosoftDocs/windows-dev-docs/blob/main/hub/apps/develop/launch/handle-uri-activation.md) doc.

## 2. Memory

**Q13. How much memory can my app use?**
App Mode ≈ 1 GiB. Game Mode + `expandedResources` = **5,120 MiB commit ceiling** — a hard limit (SKILL §2). D3D12 allocations share this same UMA pool (landmine #47).

**Q14. My app runs out of memory at ~5 GiB. Is this a leak?**
Not necessarily — it's the ceiling. Clamps (Gate B #3), the memory-pressure survival pattern (landmine #32), and the `xbox-swap` lane exist for this. Check `MemoryManager.AppMemoryUsage`-style telemetry (cached, not polled per frame — #63).

**Q15. Can I get MORE than 5,120 MiB?**
Not as commit. The escape hatches: `xbox-swap` (`o1heap` + VEH + `FILE_FLAG_NO_BUFFERING` swap file), a 512 MiB LZ4-compressed RAM read cache (`KytyPS5`), mip-dropping, and D3D12 hardware video decode savings — `references/xbox-memory-swap-and-io.md`, SKILL §2.

**Q16. My app reserves 8 GiB of virtual address space for guest memory. Problem?**
Reserve is fine; commit is capped. Do NOT section-alias fastmem (double-counts — landmine #37). Prefer private demand-commit: reserve `MEM_RESERVE`, commit ≤64 MiB chunks on touch, 64 KiB chunks via VEH for huge guest regions (landmine #64).

**Q17. Why does my equal-ceiling memory map assert?**
`SetupMemoryRegions`-style shrink logic must guard `if (new_size < old_size)` — at the console ceiling `new_size == old_size` must be a no-op (Gate B #3, landmine #11).

**Q18. Where should shader caches / recompiled code go?**
The drive with the most free space — typically USB `E:\` — with graceful fallback to `LocalState` (landmine #31). Never inside the MSIX.

**Q19. Does GPU memory count against the 5 GiB?**
Yes — Xbox is UMA; D3D12 resources/heaps/PSOs share the pool. Instrument allocations (landmine #47 pattern) instead of guessing.

**Q20. What do I do when allocation starts failing near the limit?**
Landmine #32: evict cold textures → split large uploads → retry after eviction → throttle concurrent PSO compiles → `HeapCompact()`. Also reclaim retired heaps *before* shader compilation (landmine #27).

## 3. Filesystem & Storage

**Q21. What API do I use to read/write files?**
`<fileapifromapp.h>`: `CreateFile2FromAppW`, `FindFirstFileExFromAppW`, etc., with `removableStorage` (+ `broadFileSystemAccess` as shipping ports declare it — but MS's [limitations page](https://learn.microsoft.com/en-us/uwp/extension-sdks/uwp-limitations-on-xbox) lists it as unsupported on Xbox; conflict C1 in `references/learn-uwp-xbox-deep-dive.md`). **Never** WinRT `StorageFolder` for drive traversal on Xbox (SKILL §3, `references/filesystem.md`).

**Q22. What is `D:\DevelopmentFiles` and why scan it?**
Internal dev storage the Xbox folder picker hides but apps may read directly. Auto-scan it (up to 3 levels) in addition to USB — `KytyPS5`, `gow3_xbox` (SKILL §3).

**Q23. What format should my USB drive be?**
NTFS is the proven format for UWP app access; if you populate it from Linux, fix ACLs — drives often lack `ALL APPLICATION PACKAGES` read permission and fail silently (landmines + `references/filesystem.md`). exFAT/FAT32 mount for media; FAT32 caps files at 4 GB. Retail "Format Storage Device" makes a drive Xbox game storage — **invisible to UWP apps**, don't do that.

**Q24. How do I create nested directories?**
Leaf first; recurse to the parent **only** on `ERROR_PATH_NOT_FOUND`. Walking from `Q:\Users\...` down returns `ERROR_ACCESS_DENIED` (Gate B #1, landmine #6).

**Q25. `GetFinalPathNameByHandle()` returns empty and junction checks explode. Why?**
It returns empty on Xbox UWP, and AppContainer can't inspect reparse points above `LocalState` — skip ancestor attribute checks entirely (landmine #29).

**Q26. How does the user choose a game/content folder?**
WinRT `FolderPicker` is unreliable on Xbox (landmine #19) — build a 10-foot folder browser over `FindFirstFileExFromAppW` (`E:\`, `D:\`, `LocalState`), accept ANY folder, persist the choice atomically.

**Q27. How do I get multi-GB files onto the console without a USB stick?**
Built-in Wi-Fi HTTP/WebSocket upload receiver from a phone/PC browser (`UWP-Spider-Launcher`, `XStation-UWP`), or Device Portal's file explorer (has a ~2 GB per-file web-upload cap — verify). MSIX body itself must stay ≤ 4 GB (landmines #44, #69).

## 4. Code Execution & Loading

**Q28. Can I JIT / dynarec on Xbox UWP?**
Yes, within strict W^X: declare `<Capability Name="codeGeneration" />`, allocate `VirtualAllocFromApp(..., PAGE_READWRITE)` → emit → `FlushInstructionCache` → `VirtualProtectFromApp(..., PAGE_EXECUTE_READ)` (SKILL §2, Gate B #2).

**Q29. Why is `PAGE_EXECUTE_READWRITE` failing?**
It's forbidden in AppContainer. Every post-seal hook/patch/relocation must use the central W^X helper (RW → write → flush → RX). Zero occurrences allowed; CI greps for it (landmine #3, Gate B #2).

**Q30. Can I `LoadLibrary` a DLL from USB?**
No. DLLs load only from the package (`LoadPackagedLibrary`) or `LocalState`. Desktop `LoadLibraryEx` search paths fail inside AppContainer (landmine #45).

**Q31. `GetModuleHandle` is banned. How do I find an already-loaded DLL?**
Walk `PEB->Ldr->InMemoryOrderModuleList`, resolving via `KernelBase.dll` through `VirtualQuery` + `api-ms-win-core-libraryloader` — never import desktop `kernel32.dll` for this (landmines #48, #64).

**Q32. `AddVectoredExceptionHandler` returns NULL. Fatal?**
No — it returns NULL in AppContainer and that's not a boot error. For fixed-RAM consoles, skip VEH demand-commit entirely and `MEM_COMMIT` regions eagerly in ≤64 MiB RW chunks (landmine #59).

**Q33. Which scripting runtimes work?**
Lua 5.1 (`-DLUA_ANSI`) — yes. **LuaJIT: interpreter mode only** (`-DLUAJIT_DISABLE_JIT`) or route through the W^X helper. WASM: AOT or interpreter (wasm3-class). Python/Java: no mainstream lane (heavy port or disqualify — `port-class-matrix.md` §7.2).

## 5. Graphics

**Q34. Which graphics API should the port use?**
Follow the decision tree (`port-class-matrix.md` §3): **D3D11 FL 11.0 first** (engine-managed counts) — it dodges most `SraKmd_arden` landmines; then ANGLE (GLES), Mesa Dozen (Vulkan), dawn (WebGPU); native D3D12 only if you own the renderer and need it (then the full guard list applies).

**Q35. Does Vulkan work on Xbox UWP?**
Yes, via Mesa Dozen (`vulkan_dzn.dll` on D3D12). Apply the Dozen patch checklist: 16-bit precision, aligned vertex inputs (repack before D3D12 IA), depth-surface handling, PSO compatibility (landmine #51), plus the `dzn_descriptor_set.c` `used_set_count` patch (`WWHD-UWP`).

**Q36. Does OpenGL work?**
Yes: GLES 2/3 via **ANGLE** (D3D11 backend) or desktop-GL via **mesa-uwp** (WGL, `--uwp`, delayload `user32/gdi32/shell32/version`) — `references/uwp-graphics-and-middleware.md`.

**Q37. What are the D3D12 hard limits on Xbox (`SraKmd_arden`)?**
FL 11.0 / SM 6.4. **No** Agility SDK, DXR, Enhanced Barriers, logic ops, `GetCachedBlob()`, `CreatePipelineLibrary`, 16-bit shader ops, 64-bit atomics, barycentrics, mesh shaders, SM 6.6 dynamic heap indexing. Plus: no 96-bit RGB32 textures, no constant-alpha blend factors, swapchain ≤ 3840×2160, compute LDS ≤ 32 KiB (SKILL §2, G-guard set).

**Q38. Why did the device get removed (`0x887A0005`/`0x887A0007`/`0x887A0006`)?**
Checklist: `ALLOW_TEARING` toggled (#16) · `GetCachedBlob`/`CreatePipelineLibrary` called (#4) · swapchain > 3840×2160 (#4) · `CreateReservedResource` on buffers (#4) · GPU hang (#22/#23) · tiny committed-resource storms (#38) · micro-upload `ExecuteCommandLists` storms (#62). Check `GetDeviceRemovedReason()`; after removal, flush logs and `TerminateProcess` — never run D3D12 destructors (landmine #23).

**Q39. `CoreWindow` reports 1920×1080 but the TV is 4K. How do I get the real mode?**
It always lies on Xbox. Query `HdmiDisplayInformation::GetCurrentDisplayMode()`, use `libuwp`'s `uwp_GetCachedRefreshRate()` (never poll WinRT per frame), or SDL3-UWP's `SDL_GetWindowSize`. Disable 200% layout scaling via `ApplicationViewScaling::TrySetDisableLayoutScaling(true)` (landmine #35).

**Q40. Can I use `DXGI_PRESENT_ALLOW_TEARING` for VRR?**
**Never** on UWP `CoreWindow` swapchains — instant device reset on `SraKmd_arden` (landmine #16). Toggle VSync via `Present(sync_interval, 0)` (`1` vs `0`) only. For VRR/HDR/frame pacing design, use `references/xbox-hdr-vrr-framepacing.md` (waitable swapchains, hybrid QPC pacer).

**Q41. How do I output HDR10?**
`R10G10B10A2_UNORM` + `DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020`, UI paper-white 200–250 nits; sanitize `NaN`/`Inf` before `R11G11B10_FLOAT` targets (landmine #42). Full recipe: `references/xbox-hdr-vrr-framepacing.md`.

**Q42. Can I use ASTC textures?**
No native D3D12 ASTC. CPU decode → 4× VRAM bloat + hitches; instead transcode ASTC→BC3 in a GPU compute pass (landmine #43).

**Q43. ImGui draws stretched triangles / shows the font atlas everywhere.**
Two classic bugs: single upload VB/IB shared across 3 frames-in-flight (use 3 per-frame slices fenced) and binding texture slot 0 instead of each `ImDrawCmd`'s `GetTexID()` (landmine #58).

**Q44. My D3D11On12/D2D overlay breaks or draws nothing.**
Explicit `PRESENT → RENDER_TARGET` barrier before D3D11On12 acquisition (back to `PRESENT` on release), per-buffer fences at overlay↔game handoff, resync `GetCurrentBackBufferIndex()`, text-free Frame 1, packaged fonts via in-memory DirectWrite streams (landmines #65, #56).

## 6. Audio

**Q45. Which audio API should I use?**
Native **XAudio2 2.9**: `xaudio2.lib` static link, `CoInitializeEx(COINIT_MULTITHREADED)` on audio workers, `StopEngine()`/`StartEngine()` on PLM suspend/resume (landmines #17, #61, #41).

**Q46. WASAPI deadlocks my app at boot. Why?**
`WASAPI_ProxyToManagementThread` waits unbounded on Xbox UWP — it never returns. Route audio through XAudio2 instead (landmine #17). Same redirect for OpenAL (use its XAudio2 backend) and SDL audio (verify the UWP backend routes to XAudio2).

**Q47. Audio underruns/crackles at 48 kHz.**
Guest/thread sleeps ≥ 2 OS ticks should sleep 1 tick early then yield; pin GPU thread separately; keep audio threads above normal priority (landmine #13).

**Q48. How do I add controller rumble / Impulse Triggers?**
`Windows.Gaming.Input` `Vibration` (`LeftMotor`/`RightMotor`) + `Gamepad`'s `LeftTrigger`/`RightTrigger` impulses; zero rumble on suspend and controller disconnect (`references/xbox-input-haptics-plm.md`, `templates/xbox_gamepad_feel.h`).

**Q49. UI sounds feel cheap. What's the console-grade pattern?**
Subtle XAudio2 micro-SFX on focus/confirm/back + radial deadzones + ~150 ms focus transitions (`references/xbox-console-ui-design.md`, `references/aaa-console-craft.md`).

## 7. Input & Text

**Q50. Which controller API?**
`Windows.Gaming.Input.Gamepad`, `xinputuap.lib`, or SDL3-UWP. Cache pads via `GamepadAdded`/`GamepadRemoved` — never poll `Gamepad::Gamepads()` per frame on the UI thread (landmine #63).

**Q51. Can I use a USB mouse/keyboard?**
Only if the signing cert carries Microsoft's CN (partner-managed, `DesktopMode_uwp` precedent) — otherwise design gamepad-first. Don't assume HID APIs work with a self-signed cert.

**Q52. Pressing B quits my whole app!**
`B` fires `SystemNavigationManager::BackRequested`; unhandled = app terminate. Register a handler and mark `Handled(true)` at startup (landmine #28).

**Q53. UI buttons double-trigger on screen transitions.**
Rising-edge detection (`now && !prev`), latch `prev = current_held` (**never** `prev = 0`), 150–160 ms LB/RB cooldowns (landmine #53).

**Q54. How do I get on-screen text input?**
`CoreTextEditContext` + `InputPane` (native Xbox OSK) with an in-app controller-keyboard fallback (landmine #34).

## 8. Networking

**Q55. Can my app use the internet?**
Yes — `<Capability Name="internetClient" />`, WinSock fine. Full matrix: `references/xbox-networking.md`.

**Q56. Can I run an HTTP/WebSocket server on the LAN?**
Yes — `internetClientServer` and/or `privateNetworkClientServer`. Shipping proof: the Wi-Fi log server (`:8080`), XRay sidecars (`9000–9009`), upload receivers (`references/phone-to-xbox-workflow.md`).

**Q57. Why is `127.0.0.1` dead?**
Loopback is blocked in AppContainer. Exempt: `CheckNetIsolation.exe LoopbackExempt -a -n="<PFN>"` from the Xbox SSH shell (DevToolsUser + VS PIN). Re-apply after OS updates (`references/xbox-networking.md` §2).

**Q58. Does LAN multiplayer work?**
Direct TCP/UDP sockets between Xbox and LAN devices — yes (`xenia-uwp-netplay`). Xbox Live multiplayer services — **not** for Dev Mode sideloads. Design direct-socket netcode (`references/xbox-networking.md` §4).

**Q59. How do I get logs off the console?**
Easiest: built-in Wi-Fi log server → phone browser `http://<xbox-ip>:8080/logs`. Or Device Portal download (`scripts/xbox_deploy.py`) — if downloads are 0 bytes, the app isn't using `FILE_SHARE_READ|WRITE|DELETE` (landmine #20). Or USB mirror.

## 9. Lifecycle & Robustness

**Q60. What happens when the user presses the Guide button?**
PLM `Suspending` with a **5-second** deferral: `GetDeferral()` → pause + zero rumble → `IXAudio2::StopEngine()` → flush atomic saves → drain D3D12 + `IDXGIDevice3::Trim()` → `Complete()`. Reset `dt` on `Resuming` (landmine #41, `references/xbox-input-haptics-plm.md`).

**Q61. My app crashes silently on first launch — no error anywhere.**
Gate A: line-1 write-through `LocalState\<app>_boot.log` before ANY init, with SEH+WinRT+C++ exception capture. Also check `winrt::make<T>()` (stack `winrt::implements` fastfails — landmine #1) and the 1 MiB main-thread stack (heap-allocate big structs — landmine #7).

**Q62. My app crash-loops and I can't reach any menu.**
Arm `LocalState\boot_guard.flag` on launch; clear after 15 s healthy play; on trip, auto-open Safe Recovery instead of re-crashing (`templates/xbox_safe_mode.h`, `references/aaa-console-craft.md`).

**Q63. Saves corrupt on power loss / USB yank.**
Atomic save writer: same-volume `.tmp` → `FlushFileBuffers` → `.bak` rotation → atomic rename, 2 s USB retry, CRC32 (`templates/xbox_atomic_save.h`, landmines #15/#66).

**Q64. The console hard-freezes when my app hangs.**
Keep the hard watchdog ≤ 3,500 ms (10 s lets Dev Mode freeze the console); never hold `gpu_mutex` across disk I/O or PSO creation; `Present()` must `try_lock_for(25ms)` and bail (landmine #57). Emergency exit must drain logs to BOTH LocalState and USB (landmine #66).

**Q65. How do I survive a GPU hang (`0x887A0006`)?**
DRED is empty AND costly on arden — keep it off; maintain your own 128-entry CPU submit ring (fence/PSO hashes/ops); on hang: log, `GetDeviceRemovedReason()`, halt guest GPU, `TerminateProcess` cleanly (landmines #22, #23).

## 10. Build, Packaging & Signing

**Q66. Which toolchain do I need?**
Visual Studio Build Tools + the UWP workload (CLI provisioning: `scripts/provision-uwp.cmd`, `references/install-guide.md`). CMake: `CMAKE_SYSTEM_NAME=WindowsStore`. MSVC or `clang-cl` (mind the `if(Clang)` ordering trap — landmine #8).

**Q67. `/MT` or `/MD`?**
Default: `/MD` with `VCRUNTIME140_APP.dll` (never desktop `VCRUNTIME140.dll` — CI audit fails it). Alternative: static CRT `/MT` + `/NODEFAULTLIB` + `WindowsApp.lib` drops the VCLibs dependency entirely (landmine #34, `TTT2-UWP`).

**Q68. Can `/ZW` files use C++20?**
No — compile `/ZW` TUs as C++17 (Gate C). Scope `/ZW` to the WinRT shell TU only, or use C++/WinRT + `clang-cl` (SKILL §1 step 3).

**Q69. `makeappx` fails with APPX1619 / asset errors.**
Full tile set at exact sizes (44/71/150/310 + splash + store logo) is a hard gate; use an assetless MSIX for spikes. Stage the manifest strictly as `AppxManifest.xml` with schema element order (`Identity→…→Capabilities`, `<rescap:Capability>` last) — `scripts/postprocess_unity_manifest.py --check` automates this for Unity (Gate C, `references/ci-uwp-failure-playbook.md`).

**Q70. How does signing work without Visual Studio?**
`scripts/gen_dev_cert.sh` (OpenSSL PKCS#12: `-certpbe PBE-SHA1-3DES -keypbe PBE-SHA1-3DES -macalg sha1`, Code Signing EKU `1.3.6.1.5.5.7.3.3`) → `signtool` on Windows/CI. **ONE** stable `.pfx` forever — prefer CI secrets, fallback to a committed Dev Mode test key (landmine #9).

**Q71. My update wiped all user data. What happened?**
You force-uninstalled or broke in-place upgrade: version didn't bump or the cert changed. Auto-increment `0.1.${{ github.run_number }}.0`, never regenerate certs (landmine #9).

**Q72. `signtool`/PowerShell CI keeps failing weirdly.**
Classic four: `signtool /td` without `/tr`; blind `-Recurse` finding the wrong `makeappx`/`signtool` (select explicit `\x64\` paths); PowerShell pipes swallowing `$LASTEXITCODE`; duplicate PDBs/`.lib`s bloating the package. All in `references/ci-uwp-failure-playbook.md` (36 rules).

**Q73. The MSIX is huge / Device Portal uploads are slow.**
Audit packed contents (`unzip -l *.msix | sort -k1 -n -r | head`) — landmine #69 found 250 MB of unused Whisper models + CJK fonts in one "14 MB" app. Keep the package to code + essential assets; content goes to USB/`D:\DevelopmentFiles` (landmine #44).

## 11. Deploy & Debug

**Q74. How do I deploy to the console?**
Device Portal REST at `https://<xbox-ip>:11443` (**not** 10343): `scripts/xbox_deploy.py` handles CSRF, `.msix`+`.cer` upload, launch, and log pull from any OS (`references/deploy.md`).

**Q75. Install fails with `0x80073D02`.**
Dependency-settle quirk — verify against `InstalledPackages` instead of polling forever (`xb-homebrew-vault`, `references/deploy.md`).

**Q76. How do I debug on the console?**
Dev Mode debugging is unreliable (no Page Heap, flaky debugger). The winning pattern: rich boot/runtime logs + log triage + the in-app canary heap guard (landmine #46) + offline stateful D3D12 COM mock on your PC (landmine #52) + `scripts/xbox_log_triage.py` for HRESULT→rule mapping.

**Q77. How do I get a shell on the Xbox?**
SSH as `DevToolsUser` with your Visual Studio PIN (phone works — `references/phone-to-xbox-workflow.md`). Used for `CheckNetIsolation` loopback exemptions and emergency file access.

**Q78. What is `0x8007067D` in my font/DirectWrite code?**
`ERROR_CROSS_PARTITION_VIOLATION` — custom `IDWriteFontFileLoader` reopened the TTF from outside the partition. Load packaged fonts via `CreateFile2FromAppW` into in-memory `IDWriteFontFileStream`s (landmine #56).

## 12. Engines & Languages

**Q79. Can I port a Unity game?**
Yes — UWP IL2CPP export (D3D11). Post-process the generated manifest with `scripts/postprocess_unity_manifest.py` (rescap caps, versioning, order). AOT → no W^X work. Still wire `BackRequested` (landmine #28).

**Q80. Can I port an Unreal Engine 5 project?**
No — UE5 has no UWP target (the old Microsoft UE4 UWP fork is unpublished). Disqualifier (`port-class-matrix.md` §7.1). Store path for UE is Win32 + GDK, which Dev Mode sideloading can't use.

**Q81. Can I port a Godot game?**
Godot **3.x** — yes (community UWP path; GLES2 via ANGLE; see the Godot lessons in `references/devmode-limitations.md`). Godot **4.x** — no UWP export; disqualify or plan a heavy custom shell.

**Q82. GameMaker?**
Yes — GMS2 UWP export generates a VS C++/CX package; apply Gate C; the static-CRT option (landmine #34) helps.

**Q83. Qt app?**
Qt **5.15** `winrt` backend only (ANGLE/D3D11) — Qt 6 removed UWP support officially. Qt Quick + custom 10-foot UX + `CoreTextEditContext` OSK (`port-class-matrix.md` §5.5).

**Q84. C# / MonoGame / FNA?**
UWP .NET (`Microsoft.NETCore.UniversalWindowsPlatform`, .NET Native) or MonoGame `WindowsUniversal` — yes. Desktop .NET 5+ — no (AppContainer). FNA needs real porting (desktop-first FNA3D).

**Q85. Rust?**
Yes — C++/WinRT shell + Tier 3 `staticlib`; full recipe and pitfalls in `references/rust-uwp.md` + `references/spikes-rust.md`.

**Q86. Electron / Node app?**
No — Electron can't run in AppContainer. WebView2 UWP + native C++ shell is the web lane; remember gamepad input never reaches JS (landmine #36 — poll `Windows.Gaming.Input` natively and bridge at 60 Hz).

**Q87. Media player (libmpv / ffmpeg / VLC-class)?**
Yes — winrt-compatible ffmpeg builds, hardware decode via Media Foundation / `ID3D11VideoDevice` (no desktop DXVA2), audio via XAudio2 (WASAPI-based players deadlock — #17). Multi-GB media on USB (`port-class-matrix.md` §5.7).

## 13. Performance & Threading

**Q88. How many cores can my threads use?**
Dev Mode exposes 4 physical cores / 8 threads on Series S-class hardware. Reserve **2 cores** for OS/UI/watchdog (Core 0: `TIME_CRITICAL` watchdog + dead-man; Core 1: UI/Present); guest/worker pools ≤ 4 cores; background warm-up ≤ 1 thread at `IDLE` during gameplay (landmines #18, #30, #63).

**Q89. Shader compilation causes huge hitches.**
Precompile largest PSOs first (idle GPU core) before gameplay; cap ubershader permutations; compiler threads ≤ 2; lazy RTV/DSV creation; Placed-Resource pools instead of per-resource `CreateCommittedResource` (landmines #14, #24, #25, #40).

**Q90. `Present()` spikes 200+ ms randomly.**
Micro-upload storms: never `ExecuteCommandLists()` + `Signal()` per 4/8-byte GPU write — coalesce into the open command list and flush on draw/dispatch/present/batch-cap (landmine #62). Also check disk I/O under `gpu_mutex` (#57) and `CreateCommittedResource` storms (#24/#38).

**Q91. How do I do Performance/Balanced/Quality presets?**
Detect the model (`GetGamingDeviceModelInformation()`, `OneCore.Lib`) and ship tiered presets + FSR scaling (`templates/xbox_hardware_tier.h`, `references/aaa-console-craft.md`).

## 14. Process & Using This Playbook

**Q92. Where do I start a brand-new port?**
Mode 1 (`SKILL.md`): intake (`scripts/xbox_port_intake.py`) → class recipe (`references/port-class-matrix.md`) → spikes → 5-step recipe → Gates A/B/C → CI. Start answer-first: `references/faq.md` covers most early questions.

**Q93. How do I continue a half-finished port?**
Mode 2: `references/port-state-and-resume.md` — discover state, verify claims with `xbox_preflight_audit.py --scorecard`, triage with `xbox_log_triage.py`, keep `templates/PORT_STATE.md` updated every session. Never restart from scratch.

**Q94. Which of the 70 landmines apply to MY port?**
The intake decides: `scripts/xbox_port_intake.py` emits your checkbox subset; the applicability table in `port-class-matrix.md` §6 shows the mapping. Gate A and Gate C always apply.

**Q95. How do I know when the port is done?**
The 4-Question Console Engineer Protocol (`references/aaa-console-craft.md`): Couch Test (controller-only, ≤6 clicks), Interrupt Test (Guide/suspend/power loss), Series S 2-Hour Test (memory, pacing, leaks), Recovery Test (logs + Safe Mode, no crash loop) — plus `xbox_preflight_audit.py --scorecard` and a green CI.

**Q96. The FAQ doesn't cover my question. What now?**
Say so explicitly — never fabricate `SraKmd_arden`/AppContainer behavior. Search the deep references (`references/*.md`, `docs/XBOX_LANDMINES.md`), and if still unknown, propose a small verification spike (there is a spike template for every lane) and record the result back into the corpus.

**Q97. Where are the canonical external resources (official docs, samples, community guides)?**
`references/community-resources.md` — the curated map: Microsoft's `windows-dev-docs` Xbox tree, the system-resources/Capability/URI-activation docs, walbourn's DirectX-and-UWP blog, `Xbox-ATG-Samples`, `DirectXTK12` DeviceResources, the wiki.sternx.dev setup guides, the SirMangler Xenia Canary UWP build recipe, and community-recommended fundamentals tracks. Cross-referenced to the playbook section each one strengthens.

## 15. Official Microsoft Learn Facts (deep-research pass, `references/learn-uwp-xbox-deep-dive.md`)

**Q98. What are the official memory/CPU/GPU budgets?**
**App Mode:** 1 GB foreground (**128 MB background**), share of 2–4 CPU cores, share of **45% of the GPU**. **Game Mode:** 5 GB, **4 exclusive + 2 shared CPU cores**, full GPU cycles, D3D12 at HW FL 11.0 (system-resources doc). An era-specific caveat from Unity staff: full GPU "only applies with Game Mode AND DirectX 12" — verify GPU budget for D3D11 lanes on Series hardware (conflict C4 in the deep-dive).

**Q99. Is there a memory tier beyond Game Mode's 5 GB?**
For media apps, yes: the `hevcPlayback` manifest capability allocates **3.25 GB** for 4K/HEVC playback apps — but the app can no longer run simultaneously with games (mutual suspend/close) and must choose between background music and 4K video (hevc-xbox doc). HEVC-enabled apps also get Xbox-only `extendedMemory` telemetry (graphics partition info on Series S|X).

**Q100. Which UWP APIs are unsupported on Xbox?**
A long official list (all callable, all fail gracefully): `broadFileSystemAccess` (conflict C1 — see Q21), FolderPicker (official backing for landmine #19), HumanInterfaceDevice APIs (Q51 nuance), Bluetooth, WiFi/WiFiDirect APIs, NFC/proximity, OCR, printing, POS, radios, SMS/VOIP, roaming settings (never sync), tile/badge notifications + `SecondaryTile`, toasts (3 lines only), Share contract, Casting/DialProtocol (conflict C3), `Windows.Graphics.Capture`, Inking, LockScreen, connectivity-info APIs, Cortana `VoiceCommands`, key-credential APIs, and more. Full table: [UWP features not supported on Xbox](https://learn.microsoft.com/en-us/uwp/extension-sdks/uwp-limitations-on-xbox) (last updated 2021 — check against live behavior).

**Q101. Deployment fails with `0x87e10008`. What now?**
**No user signed in** on the console — sign in and redeploy. Also: Visual Studio must use **Universal (Unencrypted Protocol)** in the Debug tab's Authentication dropdown; ping the console; wired networking deploys fastest (Xbox FAQ).

**Q102. Which DRM and codecs can my media app use?**
**PlayReady is the only DRM on Xbox** (no Widevine/FairPlay). Codecs: H264 1080p60 High; HEVC 4K60 Main/Main10 (all consoles except the original Xbox One); VP9 4K60 Profile 2 (One X + Series); VC1/MPEG2/MPEG4 1080p60. Streaming: MPEG-DASH (recommended), HLS, Smooth Streaming (inbox only). Detect capability via `ProtectionCapabilities.IsTypeSupported(..., "com.microsoft.playready.hardware")`.

**Q103. What are SUA and MUA?**
Xbox's two UWP user models: **Single-User Apps** relaunch on account switch with per-user data; **Multi-User Apps** run under a generic account with shared data and survive account switches. Choose deliberately for launcher-class apps (application-architecture doc).

**Q104. Why does my package version's 4th digit change after install?**
Xbox rewrites the revision component with a device-specific value (e.g. `1.0.0.0` → `1.0.0.6`). Identify builds with the first three components; the `0.1.${run}.0` scheme is compatible.

**Q105. Can I build x86 UWP for Xbox?**
No — "Xbox no longer supports x86 app development or x86 app submissions" (Xbox FAQ). x64 only.

**Q106. Why is there a mouse cursor in my app, and why is everything 200% size?**
Xbox UWP enables **mouse mode by default** and auto-scales UWP apps to **200%**. Turn mouse mode off in your UX, respect TV safe margins, and disable layout scaling (`ApplicationViewScaling::TrySetDisableLayoutScaling(true)`, landmine #35).

**Q107. How do I debug WebView2 content in my Xbox UWP app?**
Built-in DevTools can't launch inside a store-signed WebView2 UWP app — use Microsoft's official [remote-debugging recipe](https://learn.microsoft.com/en-us/microsoft-edge/webview2/how-to/remote-debugging-xbox): (1) install the Device Portal root cert (`https://<IP>:11443/config/rootcertificate` → import `rootcertificate.cer` into Trusted Root Certification Authorities, restart Edge); (2) before creating `CoreWebView2`, set `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS = "--enable-features=msEdgeDevToolsWdpRemoteDebugging"`; (3) deploy and launch; (4) open `edge://inspect`, connect to `https://<IP>:11443`, inspect the **Edge** entry (deep-dive §2b.1).

**Q108. Can my app capture or pass through the console's HDMI-in port?**
No. UWP exposes only `HdmiDisplayInformation` (HDMI *output* info); "there is no such api could detect hdmi input, and render it as frame" ([MS Q&A, 2021](https://learn.microsoft.com/en-us/answers/questions/400408/uwp-xbox-app-hdmi-input)). OneGuide-class passthrough is not possible.

**Q109. Should I set `TargetDeviceFamily` to `Windows.Xbox`?**
No — keep `TargetDeviceFamily Name="Windows.Universal"` (as every template here does). Multiple reports ([2024](https://learn.microsoft.com/en-us/answers/questions/1486803/uwp-using-windows-xbox-target-device-family-app-cr)) show `Windows.Xbox` crashes at startup while `Windows.Universal` runs fine.

**Q110. Can I bring my .NET MAUI / PWA / Electron project to Xbox?**
**MAUI:** no — "MAUI for Windows is not built on UWP" ([MS Q&A, 2022](https://learn.microsoft.com/en-us/answers/questions/1065727/why-doesnt-the-maui-app-work-on-xbox)); the port classes are UWP .NET/MonoGame or native (matrix §7.2). **PWA:** no standalone PWA — "I've confirmed with the Xbox Team, there is no plan to support PWA on Xbox" ([MS Q&A, 2022](https://learn.microsoft.com/en-us/answers/questions/1032066/does-pwa-support-xbox-development)); the promised WebView2 support shipped, so wrap the PWA in a WebView2 UWP shell (set `navigator.gamepadInputEmulation = 'keyboard'` for controller focus). **Electron/Node:** no — AppContainer kills it (Q22, disqualifier).

**Q111. Where do crash analytics live for a Store-published Xbox app?**
Partner Center: upload your **symbols** with the `.msixupload` package or crash analytics stay empty; monitor the **Health report**; use the in-app ratings APIs ([partner-center-xbox](https://learn.microsoft.com/en-us/windows/uwp/apps-for-xbox/partner-center-xbox), 2023). Dev-Mode sideloads use `xbox_log_triage.py` instead (SKILL Mode 2).

**Q112. Does a USB mouse / keyboard work in my Xbox UWP app?**
Not as a general capability. Per Microsoft ([Q&A, 2020](https://learn.microsoft.com/en-us/answers/questions/40325/c-uwp-xbox-how-to-add-mouse-support-on-xbox-in-uwp)): "Xbox only provides keyboard and mouse support for some games or applications" (per-title whitelist) and "Xbox can simulate the mouse through Gamepad … please consider optimizing the operation of Gamepad." The cursor of Q106 is that gamepad-simulated mouse mode. Real mouse/keyboard HID needs Microsoft's **CN** on the signing cert (`DesktopMode_uwp`, matrix UI/input row) — without it, design gamepad-first.

**Q113. VS deploy fails with "MSVSMON.EXE does not appear to be running on the remote computer". What fixes it?**
Reported fixes, cheapest first ([Q&A 2023–2024](https://learn.microsoft.com/en-us/answers/questions/1414189/(uwp)(xbox)-unable-to-deploy-uwp-to-xbox-series-s)): (1) **type the console's IP address manually** in VS's remote-machine field instead of the auto-populated device name (the reporter's fix); (2) update the Windows SDK to **10.0.22621 (22H2) or newer** — an Xbox-team MS employee: "older versions of the SDK don't deploy well to Xbox"; (3) check the PC firewall for the remote debugger; (4) reboot the Xbox (debug tools failing to start on-console), factory reset last. Also see Q101 (`0x87e10008`, Universal Unencrypted Protocol).

**Q114. How do I build C/C++ dependencies for UWP (vcpkg)?**
Official vcpkg UWP triplets ([vcpkg docs](https://learn.microsoft.com/en-us/vcpkg/users/platforms/uwp), 2024): `x64-uwp` (community `x64-uwp-static-md`), built with `CMAKE_SYSTEM_NAME=WindowsStore`, `CMAKE_SYSTEM_VERSION=10.0`, `/DWINAPI_FAMILY=WINAPI_FAMILY_APP`, `/DUNICODE /D_UNICODE`, `_WIN32_WINNT=0x0A00`. Use the **`cppwinrt` vcpkg port** instead of the SDK's often-stale headers; `VS_WINRT_COMPONENT` enables `/ZW`. Win32 calls must use the app-partition-safe forms (`CreateFile2`/`...FromApp`, not `CreateFileW` — SKILL §3). x86/arm triplets exist but **x86 is dead on Xbox** (Q105).

**Q115. How do I guarantee every error gets logged from the first build (no retrofits)?**
Apply the logging contract (`references/logging-and-diagnostics.md`) at build #1: copy `templates/xbox_boot_log.h`, call `BootLog::Get().Open(LocalState)` on **line 1** + `InstallCrashHandlers()` + `XBOX_LOG_STAGE(...)` phase markers; log every failing HRESULT with `XLOG_HR` (silent-failure ban); enable Device Portal **crash dumps** on day one; run the one-time logging smoke test (contract §5). After that, every debugging session is pure retrieval (contract §4 map) — no logging work ever again.

**Q116. My app crashed but the log has nothing useful — where else do errors live?**
Check, in order (`references/logging-and-diagnostics.md` §4): (1) **Device Portal crash dumps** — enable per-app; `dbghelp`/`MiniDumpWriteDump` cannot run in AppContainer so this is the *only* minidump source; (2) the **last stage marker/FATAL line** — if even that is missing, the process died before handlers (PLM kill / OOM): check the memory lane + suspend events (Q98–Q99); (3) **CI artifacts** — makeappx/signtool/build logs upload on failure (Gate C). Then run `scripts/xbox_log_triage.py` over whatever you pulled. If none of these exist, the logging contract was never applied — do Q115 first.

**Q117. The game I'm porting already has ports on other platforms — should I start from one of those instead of the original source?**
**Maybe — the skill recommends, never forces.** Survey all versions (Q118), then rank by proven transferable work: a **full recompilation/render-HLE (D3D11/D3D12)** pre-proves the graphics lane; a **source port/reimplementation** pre-proves portability and the build system; a **Switch/Vita-class homebrew port** pre-proves memory discipline and no-JIT habits. Phrase it as an effort delta ("base B solves the graphics lane; remaining ≈ UWP shell + memory clamp"), check the **license first**, and record the team's choice in `PORT_STATE.md`. If they pick the harder base anyway, proceed with full support — re-survey only if that base fails its PC proof twice (`references/port-base-selection.md`).

**Q118. Where do I find all the existing ports of a game?**
Start with the **Native Ports catalog** — [ports.matheusbrauna.com.br](https://ports.matheusbrauna.com.br/) — 642 unofficial *console games running natively on PC* (source-level/recompilation ports, each with declared project status), filterable by source console (Xbox 360: 217, Xbox: 66, PS2: 60, PS3: 42, N64: 48, Switch: 41…) and by game. Then **PCGamingWiki** (engine/renderer per game), **GitHub topics** `recomp` / `source-port` / `decompilation`, and homebrew databases (Switch homebrew, VitaDB, gamebrew.org) for weak-hardware ports. Wired into intake **Q2f** (`references/port-base-selection.md` §2).

**Q119. My build takes 10+ minutes on every attempt. Why, and how do I iterate faster?**
Because attempt #2 threw away attempt #1's cache — clean-rebuild habit (`rm -rf build`, `/t:Rebuild`), monolithic commands re-run after a *last-stage* failure, and no timing feedback to notice the waste. Builds are **incremental by default**: fix → re-run the **same** command (`cmake --build .` / `msbuild /m /t:Build` / `ninja`) and expect **5–20%** of full time; if the failure was at pack/sign/audit, re-run **only that stage** (seconds). Keep the caches warm: `build/` tree, sccache (`/Z7` not `/Zi`), `VCPKG_DEFAULT_BINARY_CACHE`; in stateless sandboxes externalize them and record locations in `PORT_STATE.md`. Clean builds are for §5 cases only (toolchain change, PCH weirdness) — even then keep sccache/vcpkg warm. Full protocol: `references/build-iteration-protocol.md`.

## 16. Full-Tree Audit Facts (official doc sources, `references/learn-uwp-xbox-full-tree-audit.md`)

**Q120. My app passes memory tests under the debugger but dies deployed. Why?**
**Memory constraints don't apply while running under the Visual Studio debugger** (official system-resources doc) — and lifecycle timing constraints are likewise disabled. Always verify memory + suspension behavior **deployed** (Ctrl+F5 deploy-without-debug). Also: on Xbox you get **2 seconds** after `MemoryManager.AppMemoryUsageLimitChanging` (1024 MB → 128 MB on backgrounding) to drop under the new limit or you're suspended/terminated — handle it, plus `AppMemoryUsageIncreased/Level` (High/OverLimit → free memory; `Window.Content = null` + `GC.Collect` for XAML).

**Q121. My socket binds fine but no traffic arrives. What now?**
Xbox blocks port range **[57344–65535]** — binding *appears to succeed* but traffic is **silently dropped** ([known-issues](https://github.com/MicrosoftDocs/windows-dev-docs/blob/main/uwp/xbox-apps/frequently-asked-questions.yml), archived). Bind **port 0** (system picks) or use [1025–49151] avoiding IANA conflicts. Also check Parental Controls (Q122) and Q113 for deploy-side networking.

**Q122. VS deploy/launch fails only on this console — or first-deploy asks for a PIN. Explain.**
**Parental Controls ON breaks VS deploy/launch** (official known-issues): deploy once with them off, then launch from the console with the PIN — the permission is sticky until sign-out. First-ever deploy needs **PIN-pairing**: Dev Home → Home tab → Quick actions → **"Show Visual Studio pin"**. Also Q101 (signed-in user, `0x87e10008`) and Q113 (MSVSMON/IP/SDK).

**Q123. My file copy works in Dev Mode but throws `0x80070005` after publishing. Why?**
Package contents are **encrypted on retail Xbox but not in Dev Mode**: `StorageFile.CopyAsync` of an encrypted package file to an unencrypted destination fails with `UnauthorizedAccessException 0x80070005` (official known-issues). Copy via your own read/write streams instead, and test this path on retail-like conditions.

**Q124. Can I test my app without packaging/signing every iteration?**
Yes — **loose file registration (LOFS)**, officially supported on Xbox: Device Portal Apps Manager → "Register from Network Share" (or `WinAppDeployCmd registerfiles -remotedeploydir <share> -ip <IP>`, or local `Add-AppxPackage -Register`). Static assets hot-swap (relaunch to see); code changes still compile; mapped drives unsupported (use UNC); final validation still uses a signed package. Pair with Ctrl+F5 (deploy-without-debug) — see `references/build-iteration-protocol.md` and `learn-uwp-xbox-full-tree-audit.md` §3.

**Q125. How do I script Device Portal and see live diagnostics?**
REST: CSRF blocks scripted non-GETs — use an **`auto-` prefixed username** (`curl -u auto-admin:pw`) to bypass, or cookie→`X-CSRF-Token`; WebSockets need `Origin == Host`; Xbox = HTTPS **11443**. Live diagnostics: **File explorer** (LocalState logs), **Performance** page, **ETW logging page** (live providers + CSV export), **Performance tracing** (WPR `.ETL`). Close the app before uninstalling or reinstall breaks (official Device Portal doc, 2025).

**Q126. Can my game capture video/screenshots (Game DVR style)?**
Yes, two official paths (`learn-uwp-xbox-full-tree-audit.md` §3): system GameDVR (`AppCapture.SetAllowedAsync` to opt out, `CapturingChanged` events) and app-initiated `Windows.Media.AppRecording.AppRecordingManager` — including **historical/retroactive capture** — writing files you control. Requires the **Windows Desktop Extensions for the UWP** reference + `AppRecordingContract 1.0` check, and `appCaptureSettings` is a rescap. `Windows.Graphics.Capture` stays unsupported (Q100).

**Q127. Background audio + long-running background work — what are the rules?**
Add `backgroundMediaPlayback` (**`uap3:Capability`**) for single-process bg audio (non-`MediaPlayer` engines must integrate SMTC manually); stay under the 128 MB bg limit (Q120's 2-second rule applies). `ExtendedExecutionSession`: only one at a time (second → `0x8007139F`), revocable anytime, `ExtendedExecutionForegroundSession` is not Store-usable, and **Xbox enters Connected Standby after 1 hour** by default. Games in background get suspended/terminated — only "concurrent" apps (bg-music class) keep the 128 MB lane.

**Q128. My agent (or I) say "it works" but give no proof. How do I force verification?**
Apply **§0b Verification Before Done** — the iron law: *no completion claims without fresh verification evidence*. Before any status claim: identify the proving command → run it fresh (deployed where it matters — the debugger disables memory/lifecycle limits, Q120) → read exit codes and log markers → match to the claim → cite the evidence in the report/`PORT_STATE.md`. Claim→evidence table: `references/verification-before-done.md`. If the evidence doesn't confirm it, state the actual status — never the hoped-for one.

**Q129. My log just… ends. No crash line, no error. What now?**
A trustworthy write-through tail with no `[crash]` line means a *silent* termination — one of three classes (live case: `DemonSoulsXbox`, 2026-12). (1) **Fastfail** — e.g. `0xC0000409` (multi-rect `ClearRenderTargetView` on Xbox) kills the process instantly and leaves **no crash record in the app log** (handlers are bypassed); the last flushed line is your only in-app trace. (2) **A silent early-return guard** — one-shot flags / `SetLaunchError`-and-return paths that log nothing; grep every `return`/`exit` reachable after the last logged line (a guard moved above setup logging once turned a verbose "launch cancelled" into one-line silence). (3) `exit()`/`ExitProcess` on an error path. **Before reading source, date the deployed build**: unique log strings bracket the commit range of the binary the console is actually running — HEAD may contain code that build never had. Finally verify the tail itself is trustworthy (per-line `FlushFileBuffers` + `FILE_FLAG_WRITE_THROUGH`, Gate A1) before claiming anything "cannot be lost" — and remember durability ≠ coverage: audit which paths can terminate *without* a log line.

**Settle "did it actually crash?" without trusting the app's logging** — use OS-level sources (Q125): (a) **Device Portal crash dumps** are captured by the OS, app-independent — enable them, reproduce, then check for a dump in the launch timeframe: a dump means a real abnormal death (fastfail included — it bypasses app handlers but the OS still sees it); *no dump while dumps are enabled* means the process did not die abnormally and the silent-path theory holds; (b) **ETW** (Device Portal ETW page) records process start/stop and exception events live, exportable to CSV; (c) **WPR performance traces** capture process lifetime. App-side complements: the `*_boot_prev.log` rotation (previous session's tail) and any in-app log export.
