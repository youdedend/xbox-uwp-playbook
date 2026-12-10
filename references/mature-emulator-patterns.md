# Mature Shipping Xbox UWP Emulators & Engine Ports

Production-proven UWP patterns mined from:
- **`XboxEmulationHub/XBSX2`** (`master`, 140★) — PS2 emulator (PCSX2 fork) on Xbox Series X|S & Xbox One
- **`XboxEmulationHub/dolphin`** (`master`, 81★) — GameCube/Wii emulator on Xbox UWP
- **`XboxEmulationHub/RetroArch`** (`master`, 89★) — Multi-core libretro UWP frontend
- **`XboxEmulationHub/dusklight-uwp`** (`uwp-compat`, 24★) — Twilight Princess decomp/engine port on UWP
- **`BBCPrince/xenia-uwp-netplay`** (`Blades-UWP`) — Xbox 360 emulator on UWP with Netplay & Blades UI
- **`SirMangler/xenia`** (`canary_experimental`, `xenia-canary-uwp` shell) — Xenia Canary UWP; the community's step-by-step build recipe is transcribed in `references/community-resources.md` §5

---

## 1. `XboxEmulationHub/XBSX2` — Production UWP Architecture

- **Event loop & display scaling (`d1cc48b`, `fea5155`):**
  - Remove redundant/extra vsync calls in the UWP event loop; detect real refresh rate once and handle display scaling + resize cleanly on `CoreWindow` size changes.
  - Keep `WINRT_XBOX` preprocessor guard cleanly separated from desktop Windows (`b0d3ed0`).
- **Storage & disc drive (`9c4f3a6`, `3d2db25`, `642344e`):**
  - Enumerate accessible UWP root directories cleanly by iterating drive letters and filtering non-accessible system drives on Xbox.
  - Even the **Xbox optical disc drive** can be read in UWP CDVD (`642344e`).
- **UI & Input (`1af7bb8`, `c14cca3`, `616c672`):**
  - Split UWP WinRT host boilerplate cleanly out of `main.cpp`.
  - Expose an explicit **"Show Keyboard"** action on text input boxes instead of auto-triggering virtual keyboards unexpectedly.
  - Uses `3rdparty/d3d12memalloc`, `3rdparty/winwil` (WIL C++/WinRT helpers), and UWP-safe random (`3rdparty/libzip/lib/zip_random_uwp.c`, using `BCryptGenRandom` instead of forbidden desktop crypto APIs).
- **CI dependency pattern:** Builds all UWP deps via `.github/workflows/scripts/uwp/build-dependencies-uwp.bat` and `.github/workflows/windows_build_uwp.yml`.

---

## 2. `XboxEmulationHub/dolphin` — Xbox D3D12 Ubershader & Logic-Op Workarounds

- **Logic ops MUST be disabled on Xbox UWP (`26529d8`, `9ccf444`):**
  - Set `bSupportsLogicOp = false` for all UWP/Xbox D3D12 backends — Xbox Dev Mode D3D12 does not support `D3D12_RENDER_TARGET_BLEND_DESC::LogicOpEnable`.
- **Xbox Ubershader Complexity Limits (`Source/Core/VideoCommon/XboxUberShaderWorkarounds.cpp`):**
  - Xbox's D3D12 shader compiler (`SraKmd_arden`) chokes or OOMs on overly complex ubershader permutations (high texgen counts combined with dual-source blending or early depth).
  - Dolphin caps precompiled permutations conservatively on `WINRT_XBOX`:
    - Exclusive Ubershaders: `max_texgens = 8`, `with_dual_src = 6`, `with_early_depth = 6`.
    - Hybrid Ubershaders: `max_texgens = 6`, `with_dual_src = 4`, `with_early_depth = 4`.
    - Default/safe: `4 / 4 / 4`, requiring passthrough geometry shaders to bound compilation complexity.
- **Persistent dev signing key in repo (`Source/DolphinWinRT/DolphinWinRT_TemporaryKey.pfx`):** Confirms the standard Visual Studio/Xbox homebrew convention of committing a stable dev-mode `.pfx` so CI builds upgrade in-place without wiping `LocalState`.
- **WinRT virtual keyboard (`Source/Core/UICommon/ImGuiMenu/WinRTKeyboard.cpp`)** and **ImGui Frontend** (`Source/DolphinWinRT/`).
- *(Note: `XboxEmulationHub/dolphin` is archived; active successor is `danprice142/dolphin-uwp`.)*

---

## 3. `XboxEmulationHub/RetroArch` — Robust D3D11/D3D12, Audio/Media & Input Guardrails

- **Recent stability fixes directly relevant to Xbox UWP frontends:**
  - `e1737cf`: D3D11 readback must reject mismatched extents after a cached redraw.
  - `9fc70fe`, `64b3ddd`: Release held keys when input driver tears down; preserve sub-frame mouse clicks.
  - `adf77c0`: Perform swapchain/refresh-rate restarts strictly on the **main UI thread**.
  - `81ffc56`, `99b2adc`: Retain video decoder setup across streaming page discards / decoder restarts.

---

## 4. `XboxEmulationHub/dusklight-uwp` — Clean CMake UWP Port Pattern

- **Minimal, clean `platforms/uwp/` overlay structure:**
  - `platforms/uwp/CMakeLists.txt` + `platforms/uwp/main.cpp` + `platforms/uwp/Package.appxmanifest` + `platforms/uwp/cmake/AssetDeploy.cmake` + `platforms/uwp/cmake/UwpAbseilLibs.cmake`.
  - **CRT hygiene (`1fb7768`):** Explicitly squash any lingering `/MT` static-CRT flags across all subprojects/dependencies so every translation unit uses `/MD`.
  - **In-app file browser (`48d193d`):** Build a controller-navigable in-app file browser for disc image and data folder selection (more reliable on Xbox than the system picker, which hides `D:\DevelopmentFiles`).
  - **Pre-seeded pipeline cache (`730acbd`):** Ship or seed an initial pipeline descriptor cache to cut first-run stutter.

---

## 5. `BBCPrince/xenia-uwp-netplay` — D3D12 SM 5.1 Precompiled Kernels & UWP Netplay

- **UWP Netplay (`f56cb32`):** Proves multiplayer networking/sockets work in Xbox Dev Mode UWP when manifest network capabilities (`internetClient`, `privateNetworkClientServer`) are declared and WinSock2 calls avoid desktop-only APIs.
- **Pre-baked D3D12 helper shaders (`src/xenia/gpu/shaders/bytecode/d3d12_5_1/*.h`):** Ships precompiled DXBC/SM 5.1 compute & pixel helper shaders as C headers (resolve, texture load/untile, depth store, gamma/FXAA) so zero runtime shader compilation is needed for emulator utility passes on Xbox!
- **Writable-folder validation (`0169e2b`):** Explicitly probe and alert the user if a selected USB/data folder isn't writable (prevents silent save/cache loss on NTFS drives missing Xbox ACLs).
- **`.zar` archive support (`e718cf7`):** Supports compressed `.zar` game archives directly in the frontend (same format used by `KytyPS5` for space savings + faster sequential reads on Xbox).
