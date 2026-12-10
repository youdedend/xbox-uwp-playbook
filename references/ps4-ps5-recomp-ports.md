# PS4, PS5 & Static-Recomp Native Ports on Xbox Series X|S (UWP)

Verified real-hardware engineering patterns mined from 5 active 2026 Xbox Dev Mode ports:
- **`Cosmo/KytyPS5`** (`xbox-on-upstream-2026-12-04-d3e32515-compact`) — PS5 translation layer on Xbox Series X|S (native D3D12 + `spirv_to_dxil`)
- **`Cosmo/gow3_xbox`** (`xbox-on-upstream-2026-10-20-9749bd5`) — God of War III Remastered (PS4, SpartanPort) on Xbox Series X|S (Mesa Dozen)
- **`Cosmo/uncharted_xbox`** (`xbox`) — Uncharted: Nathan Drake Collection (PS4) on Xbox Series X|S (Mesa Dozen)
- **`JYRS20/WWHD-UWP`** (`main`) — Zelda WWHD static recomp on Xbox Series S (30 FPS playable, on-console Clang+Python prep, Mesa Dozen)
- **`BBCPrince/XStation-UWP`** (`main`) — Multi-title PS4 native runtime host (Bloodborne 1.09 @ 58–60 FPS 540p, Uncharted 1, TLOU Remastered, GoW 2018, Detroit)

---

## 1. `Cosmo/KytyPS5` — Hardware-Verified Series X|S D3D12 & Memory Playbook

Source: `XBOX_CHANGES.md`, `docs/d3d12-backend.md`.

### A. CPU, Threading & Build Flags (Massive Real FPS Gains)
- **Compiler targeting:** Build UWP + all static libs with **`x86-64-v3` (AVX2, FMA, BMI), tuned for Zen 2, + ThinLTO** in Release builds.
- **Dedicated GPU Core + Priority Hierarchy:** On Xbox UWP (3 app cores), pin the **GPU thread to the last core with its SMT sibling idle**, keep all other threads on the other 2 cores, keep **all guest threads at normal priority**, and put **GPU + interrupt threads above normal**. Guest worker threads at high priority starve kernel lock holders. Measured gain: heavy PS5 menu **1.3 → 17.2 FPS**; gameplay **21.6 → 23.8 FPS**.
- **Precompile scheduling:** Sort known pipelines by **largest shader code first** and build the largest on the idle GPU core before gameplay starts (reduced startup compile time **153.5s → 101.8s**; cut session compile stalls **95s → 5.3s**).
- **Sleep granularity fix:** Host `Sleep()` wakes on whole OS ticks (a 5 ms sleep takes 6 ms). For guest sleeps ≥ 2 ticks, sleep until 1 tick before deadline and yield for the remainder (fixed audio stream **42,700 → 48,000 Hz**).
- **Windows APC signal freeze fix:** Never spawn a handler thread inside a Windows APC (steals wait wake-ups and freezes GC stop-the-world games). Queue the signal from the APC to a dedicated dispatcher thread.
- **Zero root frames & red-zone protection:** Run module `init`/`fini` on a zero root frame (same as entry/threads), and protect red-zone locals accessed below `rsp` through `rbp`.
- **ATRAC9 split-job crash:** `LibAtrac9` reads up to 3 bytes past input — pad split-job input buffers with **16 spare bytes**.
- **`.zar` archive read-ahead:** Use a 64 KiB stream buffer with Windows read-ahead (1 read per block instead of 16; cut loading screen **190s → 50–100s**).

### B. Guest Memory Under 5,120 MiB (Demand Commit + LZ4 Compressed RAM + Swap File)
- **64 KiB demand-committed lazy windows:** Reserve guest VA upfront (before any worker threads exist; auto-restart if host allocations split a fixed guest range), commit 64 KiB windows on first touch, and answer page-watcher faults from per-window flags instead of `VirtualQuery` (**1–2 FPS → 4+ FPS** in fault-heavy scenes).
- **Pager + LZ4-compressed RAM read cache:** Evict coldest 64 KiB windows to a swap file when above `guest_ram_budget_mb`, fronted by an optional **LZ4-compressed RAM pool** (e.g., 512 MiB). Compressed RAM restores a window in **~20 µs vs ~600 µs** from disk (heavy menu **9.6 → 17.2 FPS**, 0 bad copies).
- **Host copies over protected pages:** Temporarily unprotect watched pages during host copies and restore protections afterwards so image write-backs never deadlock waiting on themselves.
- **D3D12 hardware video decode (FFmpeg D3D12):** Offloads 1080p H.264 to console hardware decoder and saves **~150 MiB** RAM.
- **Texture mip dropping:** Drop finest mip levels of large read-only textures (never GPU-written render targets) to save massive GPU RAM with minimal visual loss.

### C. Hardware-Verified Series X|S D3D12 Driver Limits (`SraKmd_arden`, G-guard set (13 verified limits))

> **Numbering provenance:** the upstream `SraKmd_arden` research list numbered 15
> guards (G1–G15). The transcription kept numbers on four entries (**G1, G4, G8,
> G15**); the remaining rows below are limits from that same list whose numbers did
> not survive. Apply the table **as a set** — and never invent missing G-numbers.
| Limit / Hardware Bug | Verified Workaround |
|---|---|
| **No `ID3D12PipelineLibrary` (`CreatePipelineLibrary` removes device)** | Never use `CreatePipelineLibrary` or `GetCachedBlob()` on Xbox; cache translated DXIL on disk and rebuild PSOs across background workers. |
| **G1: 96-bit RGB32 textures remove device** | Widen 96-bit textures to 128-bit on upload, narrow on readback (96-bit vertex inputs are fine). |
| **G4: Constant-alpha blend factors fail PSO (`E_INVALIDARG`)** | Never emit `D3D12_BLEND_BLEND_FACTOR` constant-alpha on UWP. |
| **G8: Swapchain > 3840×2160 removes device** | Clamp swapchain dimensions strictly to `3840 × 2160`; query TV mode so 4K doesn't stay stuck at CoreWindow's 1080p lie. |
| **G15: Compute LDS > 32 KiB** | Clamp guest compute group shared memory to 32 KiB and warn once. |
| **BC texture array copy bug on Series X** | GPU copies misplace small mip/layers of BC texture arrays (shiny surfaces look like mirrors). Detect via startup self-test and CPU-write small BC array levels. |
| **Predication broken on Series X** | Replace D3D12 predication for selected fast clears with compute-selected draws. |
| **64-lane waves & SM 6.4 helper lanes** | Xbox runs 64-lane waves (2×32-lane waves packed); mask lane ops to own half. SM 6.4 wave ops exclude helper lanes — `S_WQM` `EXEC` words must exclude helper lanes or waterfall loops hang the GPU! |
| **No SM 6.6 dynamic heap indexing** | Use a fixed 65,536-entry storage-buffer descriptor table (not unbounded, which triggers 64-UAV validator issues) + `WaveReadLaneFirst` waterfall loop + 2-level BDA page table (32 MiB instead of 768 MiB flat). |
| **No 64-bit atomics (SM 6.4)** | Emulate via a 4 MiB lock-word table operating on two 32-bit dwords. |
| **No 16-bit shader ops / barycentrics / mesh shaders / tessellation points / DXR** | Lower 16-bit to 32-bit (`lower_16bit_ops`); emulate NGG/mesh/geometry shaders via compute + vertex fetch; compute-pass tessellation; skip DXR. |
| **Upload ring sizing** | Use 64 MiB upload ring when GPU budget < 4 GiB (512 MiB on desktop); give oversized uploads their own transient buffer. |
| **GPU hang watchdog** | Bracket every draw/dispatch with a GPU trace slot; if GPU wait > 5s, log unfinished pipeline + dump its shaders + DRED before Xbox kills the app. |
| **Public test key signing** | Sign CI releases with a stable public test key + strictly increasing version so every update installs over the previous build keeping saves/caches. |

---

## 2. `Cosmo/gow3_xbox` & `Cosmo/uncharted_xbox` — PS4 Ports via Mesa Dozen

- **Deadlock fixes for real gameplay:**
  - **Combat freeze fix (`gow3_xbox` `dee1c10`, `uncharted_xbox` `6f291d9`):** The present thread must NEVER execute guest memory copies, and a copy must never wait on itself.
  - **Loading-screen hang fix (`gow3_xbox` `a56acd6`, `uncharted_xbox` `6cb43aa`):** Copy threads must NOT wait for the GPU thread.
  - **Thread-wait hang dump (`gow3_xbox` `c878318`):** On hang detection, write what every thread is waiting for to `LocalState\threads.txt`.
- **Memory leak & budget fixes:**
  - **Free replaced GPU arenas (`gow3_xbox` `0864f22`, `uncharted_xbox` `5c74fc1`):** Failing to free a smaller GPU arena replaced by a larger one leaked **~460 MiB/hour**!
  - **Reclaim unused pools (`gow3_xbox` `97d4f3e`, `574ecdf`):** Lazy page states, texture headroom, evict-and-retry, reclaim DMA page-table window & texture page-table pool.
  - **First-OOM diagnostic (`uncharted_xbox` `a617b28`):** Dump all active GPU allocations on the first allocation failure.
  - **Nested indirect buffer coroutine leak (`uncharted_xbox` `1a2bd5b`):** Free coroutine frames of nested indirect buffers.
- **Internal Xbox storage discovery (`gow3_xbox` `8bf8fd0`):** Auto-scan `D:\DevelopmentFiles` (up to 3 levels deep) in addition to USB drives — the one internal Xbox folder UWP apps may read without the folder picker (which hides `D:\DevelopmentFiles`).
- **Building Mesa Dozen cleanly for UWP (`gow3_xbox` `.github/workflows/xbox.yml`):**
  - Link with `['/DELAYLOAD:user32.dll', '/DELAYLOAD:gdi32.dll', '/DELAYLOAD:shell32.dll', '/DELAYLOAD:version.dll', 'delayimp.lib']` so desktop-only DLLs never fail AppContainer static import checks.
  - Use Meson flags `-Dgles1=disabled -Dgles2=disabled -Dspirv-tools=disabled -Dmicrosoft-clc=disabled -Dbuild-tests=false -Dzlib=disabled -Dzstd=disabled -Dexpat=disabled -Db_ndebug=true -Db_vscrt=mt -Dmin-windows-version=10`.
- **Release tag sorting trick:** Pad the 4th version field (HHMM) to 4 digits in GitHub release tags (e.g., `0819`) because GitHub sorts tags lexicographically, while keeping `Package.appxmanifest` version free of leading zeros.

---

## 3. `BBCPrince/XStation-UWP` — Multi-Title PS4 Runtime Host (Bloodborne @ 58–60 FPS)

- **Bloodborne 1.09 proven Xbox Series X tuning (`docs/COMPATIBILITY.md`, `engines/CUSA00552/defaults/`):**
  - **58–60 FPS** at 540p with dynamic shadows off (no mods), defaulting to 30 FPS cap for stability.
  - **On-console lighter texture generation (`0.1.4.86`):** Generates reduced-memory textures locally from the user's dump on first play (preserving originals) to stay cleanly under the 5,120 MiB wall.
  - **16 dedicated memory/paging tuning knobs (`engines/CUSA00552/defaults/`):** `memory-budget-mode`, `memory-copy-scratch`, `memory-cpu-host-pages`, `memory-heap-trim`, `memory-host-commit`, `memory-idle-batch`, `memory-idle-buffers`, `memory-staging-pressure`, `memory-texture-pressure`, `memory-zero-uploads`, `shader-warmup-mode`, `signal-wait-mode`, `xbox-memory-backend`.
  - **Bloodborne 0.1.4.80 stability fixes (`docs/RUNTIMES.md`):** Layered compressed-texture allocation, concurrent memory writes, cached paging read-ahead, and shader-cache preparation.
  - **Architecture:** C++/WinRT MSVC UWP host + MSYS2 CLANG64 title runtime DLLs + WSL-cross-built Mesa 26.2.4 Dozen (`vulkan_dzn.dll`), with automatic LLVM DLL dependency discovery and console log export without requiring a USB drive.

---

## 4. `JYRS20/WWHD-UWP` — On-Console Static Recomp & Mesa Dozen Patches

- **Playable 30 FPS on Xbox Series S** via Mesa Dozen / D3D12.
- **Embedded on-console preparation (`platforms/uwp-clang`, `platforms/uwp-python`, `platforms/uwp-extract`):** Ships embedded LLVM/Clang 20.1.8 (`llvm-20.1.8-uwp.patch`), CPython 3.11.17 (`cpython-3.11.17-uwp.patch`), and an in-memory linker (`memory_link.cpp`) so users prepare their own disc dump directly on the Xbox without a PC.
- **Critical Mesa Dozen performance patch (`platforms/uwp-game/patches/mesa-uwp-descriptor-reset.patch`):**
  - In `src/microsoft/vulkan/dzn_descriptor_set.c`, `vkResetDescriptorPool` looped over `pool->set_count` (every allocated slot) instead of `pool->used_set_count` (live high-water mark). Iterating only `0..pool->used_set_count` eliminates massive wasted CPU work on every descriptor pool reset!
- **SDL WGI input patch (`platforms/uwp-game/patches/sdl-wgi-input.patch`)** and **Pro Controller default mapping** for UWP.
