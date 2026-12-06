# Xbox Memory Swap (>5,120 MiB), Native Input, Launchers & Dev Mode Wiki

Verified engineering patterns mined from:
- **`XboxEmulationHub/xbox-swap`** (`src/fmalloc.cpp`, `src/fmalloc.h`)
- **`Pedro1234-code/DesktopMode_uwp`** (`README.md`, `Win32Bridge`)
- **`BBCPrince/UWP-Spider-Launcher`** (`source/WifiReceiver.cs`, `source/UsbFolderSource.cs`, `asset-preparation/`)
- **`Cosmo/xb-homebrew-vault`** (Device Portal automation, XRay TCP log streaming, Android/PC sideloading)
- **`XboxEmulationHub/devmodewiki`** (`worleydls-uwp-porting-notes.mdx`, `xbox-uwp-development.mdx`, `compiling-mesa-guide.mdx`)
- **`XboxEmulationHub/libuwp`** (`src/libuwp.cpp`, `src/libuwp.h`, `src/picker.cpp`)

---

## 1. `XboxEmulationHub/xbox-swap` — Allocating Beyond 5,120 MiB on Xbox UWP

Source: `src/fmalloc.cpp`, `src/fmalloc.h` (`o1heap` + file-backed VEH demand paging).

### How It Works
1. **Swap file creation (`open_map_file`):** Opens a single backing file via `CreateFileFromAppW` with `FILE_ATTRIBUTE_NORMAL | FILE_FLAG_NO_BUFFERING` (bypassing OS file cache so the swap file itself doesn't eat into the 5,120 MiB RAM budget!), pre-extended with `SetFilePointerEx` + `SetEndOfFile` + writing 1 byte at EOF.
2. **Placeholder VA reservation (`nemory_mapping_init`):**
   - Reserves the full virtual address range (e.g., >5 GiB) with `VirtualAlloc2FromApp(nullptr, nullptr, size, MEM_RESERVE | MEM_RESERVE_PLACEHOLDER, PAGE_NOACCESS, nullptr, 0)`.
   - Splits the placeholder into `MAPFILE_PAGE_SIZE` (4 KiB) placeholder chunks using `VirtualFree(addr, 0, MEM_RELEASE | MEM_PRESERVE_PLACEHOLDER)`.
   - Commits a fixed working set (`MAPFILE_MAX_LOADED_BYTES` = 512 MiB) of live pages via `VirtualAlloc2FromApp(..., MEM_COMMIT | MEM_RESERVE | MEM_REPLACE_PLACEHOLDER, PAGE_READWRITE, ...)`.
3. **Demand paging via Vectored Exception Handler (`ShadowExceptionHandler`):**
   - Registers `AddVectoredExceptionHandler(TRUE, &ShadowExceptionHandler)` (explicitly forward-declared with `extern "C" WINBASEAPI` under `#ifdef _XBOX_UWP` since UWP headers hide the declaration even though the symbol links!).
   - On page fault inside `[fmalloced_base, fmalloced_base + size)`: acquires `CRITICAL_SECTION`, writes the victim page to the swap file via `WriteFile` + `OVERLAPPED` offset, releases the victim back to a placeholder (`VirtualFree(victim, 0, MEM_RELEASE | MEM_PRESERVE_PLACEHOLDER)`), commits the faulting page with `MEM_REPLACE_PLACEHOLDER`, reads its contents from the swap file via `ReadFile`, and returns `EXCEPTION_CONTINUE_EXECUTION`.
4. **O(1) deterministic heap (`o1heap`):** Wraps the virtual arena in `o1heapInit(fmalloced_base, max_size)` providing `fmalloc` / `ffree` / `frealloc`.

### Production Caveats & Improvements (Compare with `Cosmo/KytyPS5` Pager)
- **4 KiB vs 64 KiB granularity:** Splitting gigabytes into 4 KiB placeholders creates hundreds of thousands of kernel VADs and hits Xbox's mapped-view/VAD limits. Prefer **64 KiB windows** (like `KytyPS5`) and add an **LZ4-compressed RAM cache** in front of the swap file (20 µs restore vs 600 µs disk I/O).
- **Eviction policy:** `xbox-swap`'s current `ShadowExceptionHandler` uses round-robin `time % views.size()`; upgrading to LRU / oldest-unreferenced (`views_last_swap`) avoids thrashing hot pages.
- **Best use case:** Cold CPU-side guest allocations, asset caches, or decompressed buffers — NEVER put active D3D12 GPU-visible heaps or lock-critical kernel structs in swap-backed memory.

---

## 2. `Pedro1234-code/DesktopMode_uwp` — Native USB Mouse, Loopback SSH & Win32 Bridge

- **Native USB Mouse on Xbox UWP (`README.md`):** Xbox restricts raw/native USB Mouse APIs in UWP unless the signing certificate uses Microsoft's CN (a critical quirk for desktop-style shells; standard games using `CoreWindow` pointer/gamepad APIs do not need this).
- **Loopback exemption via Xbox SSH (no PC required — works from any phone SSH client):**
  - Connect via SSH to Xbox IP on LAN: User `DevToolsUser`, Password = Visual Studio PIN shown on Dev Home.
  - Run: `CheckNetIsolation.exe LoopbackExempt -a -n="<PackageFamilyName>"` (must be re-run after each console reboot).
- **Sandboxed Win32 PE loader (`Win32Bridge`):** Maps a virtual `drive_c` inside `LocalState`, binding/stubbing Win32 exports without touching real Xbox OS paths or registry.

---

## 3. `BBCPrince/UWP-Spider-Launcher` — Zero-PC Wi-Fi/USB Transfers & On-Console Asset Prep

- **Three bring-your-own-files flows:**
  1. **USB folder import** (`UsbFolderSource.cs`) — direct folder or ZIP.
  2. **Local Wi-Fi receiver** (`WifiReceiver.cs`, `WifiProtocol.cs`, `WifiFolderTransfer.cs`) — Xbox opens a local HTTP/WebSocket receiver, pairs with a browser on phone/PC, and streams entire game folders with resumable progress (no ZIP required, no USB needed!).
  3. **On-console asset & shader-recipe preparation** (`asset-preparation/`): Exact SHA/version verification, texture resampling (`TextureConvert.cpp`, `ResampledTexture.cs` via DirectXTex) and LOD/mip downsampling (`ModelLod.cs`) to fit heavy PC/PS4 titles inside Xbox's 5 GiB limit, plus local pipeline reconstruction from TSV recipes.

---

## 4. `Cosmo/xb-homebrew-vault` — Device Portal Quirks & Live TCP Diagnostics

- **Device Portal dependency install quirk (`0x80073D02`):** Polling `/api/app/packagemanager/state` after installing a framework dependency can hang forever on `0x80073D02` (resource in use) even when the dependency already settled; always verify against `InstalledPackages` and resolve bundle identity from `AppxBundleManifest` before terminate/verify.
- **XRay / Inspector live debugging:** Out-of-band TCP log streaming + command REPL on ports `9000–9009` lets developers inspect live Xbox logs from PC or Android without touching USB or Visual Studio Remote Debugger.
- **USB NTFS permission wizard:** Applies `icacls` permissions automatically so Xbox Dev Mode apps can read/write external USB drives without `AccessDenied`.

---

## 5. `XboxEmulationHub/devmodewiki` & `XboxEmulationHub/libuwp` — Essential UWP Gotchas

From `worleydls-uwp-porting-notes.mdx` & `XboxEmulationHub/libuwp`:
- **CRT check (`dumpbin /DEPENDENTS`):** Every UWP binary/DLL MUST import `VCRUNTIME140_APP.dll` (with `_APP`), NOT desktop `VCRUNTIME140.dll`. Always compile with `/MD` or `/MDd` (never `/MT`, though MinGW-compiled DLLs shipping their own runtime can work as an escape hatch).
- **DLL load paths on Xbox:** DLLs can ONLY be loaded from the **app package directory** or **`LocalState`** — loading DLLs from external USB (`E:\`) is **not supported**.
- **Linux-copied USB files trap (`devmodewiki` `b660449`):** Game dumps copied onto an NTFS USB drive from Linux often lack Windows/Xbox NTFS ACLs (`ALL APPLICATION PACKAGES` read permission), causing silent startup failures on Xbox until permissions are fixed.
- **SDL keyboard trap:** Unexpected virtual keyboard popups on Xbox are almost always caused by accidental `SDL_StartTextInput()` calls.
- **`libuwp` (`src/libuwp.h` / `src/libuwp.cpp` / `src/picker.cpp`):**
  - `uwp_GetScreenSize` + `uwp_SetScreenSize` (with mutex protection and backup display resolution query).
  - **`uwp_GetCachedRefreshRate()`** (`6bacc41`): ALWAYS cache the HDMI refresh rate instead of polling WinRT `HdmiDisplayInformation` every frame (heavy polling kills frame time!).
  - `LoadLibrary` UWP helper (`a24bbaf`) and file/folder picker wrappers (`f0b4ea2`).
