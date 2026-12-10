# UWP Graphics & Middleware Stack (SDL3, Mesa, Dawn, ANGLE, uwp-dep)

Verified UWP patches, build flags, and middleware patterns mined from:
- **`XboxEmulationHub/SDL3-UWP`** (`uwp-3.4.20`, updated 2026-12-06; latest branch `uwp-3.4.22` / tag `release-uwp-3.4.22-1`)
- **`XboxEmulationHub/mesa-uwp`** (`uwp-26.2.2` recipe baseline; latest `uwp-26.3.1` — version snapshot verified 2026-12-09)
- **`XboxEmulationHub/dawn-uwp`** (`uwp-compat`)
- **`XboxEmulationHub/angle`** (`main`)
- **`XboxEmulationHub/uwp-dep`** (`basic_essential`)
- **`XboxEmulationHub/xbsx2-windows-dependencies`** (`main`)

---

## 1. `XboxEmulationHub/SDL3-UWP` (`uwp-3.4.20`)

- **Replaces older `uwp-3.4.16`:** Updated to upstream SDL **3.4.20** with 3 clean consolidated UWP commits on top:
  1. `329bd4f` — Consolidated UWP/WinRT backend changes (`VisualC-WinRT/SDL-UWP.sln`, `SDL-UWP.vcxproj`, `docs/README-winrt.md`).
  2. `752a76d` — **WinRT/UWP: Xbox TV output via `GetWindowSize`** (returns true HDMI TV output resolution directly from `SDL_GetWindowSize` instead of CoreWindow's hardcoded 1920×1080!).
  3. `ec2e0e7` — **Minimal UWP file/folder picker implementation** built into SDL3-UWP.
- **Upstream 3.4.20 fixes valuable on Xbox:**
  - `0bf801b`: Fixes `SDL_joystick` thread busy-looping on Windows while a device change is pending.
  - Rounded refresh rate fix (previously backported to `uwp-dep`) + improved Switch/Flydigi/GameSir controller support.
- **Note for SDL3 UWP ports (`P.T.Xbox`, `GR2TOXBOX`, etc.):** Upgrading to `XboxEmulationHub/SDL3-UWP` `uwp-3.4.20` gives automatic Xbox TV resolution reporting via `SDL_GetWindowSize` and removes joystick-thread CPU spin.

---

## 2. `XboxEmulationHub/mesa-uwp` (`uwp-26.2.2`)

- **Provides OpenGL-on-D3D12 + Vulkan-on-D3D12 (Dozen) + `spirv_to_dxil` for UWP/Xbox.**
- **Exact UWP Meson build command (`README.rst`):**
  ```sh
  python3 meson.py setup build_release --wipe --backend=vs --uwp --buildtype=release \
    -Dcpp_std=vc++17 -Dcpp_args=["'/D _XBOX_UWP'"] -Dc_args=["'/D _XBOX_UWP'"] \
    -Db_pch=false -Dc_winlibs=[] -Dcpp_winlibs=[]
  python3 meson.py install -C build_release
  ```
  (Requires a UWP-aware Meson fork supporting `--uwp`, or WSL MinGW cross-build as in `XStation-UWP` / delay-load MSVC build as in `gow3_xbox`.)
- **Key UWP/Xbox files & NIR/D3D12 patches (commit `34732bb`):**
  - **Xbox screen & framebuffer:** `src/gallium/drivers/d3d12/d3d12_dxgi_xbox_screen.cpp`, `src/gallium/winsys/d3d12/wgl/d3d12_wgl_framebuffer_uwp.cpp`, `d3d12_wgl_framebuffer_xbox.cpp`.
  - **UWP GDI & util shims:** `src/gallium/winsys/uwp/{gdi_uwp.cpp,gdi_uwp.h,uwpgdi.h}`, `src/gallium/targets/wgl/dummy_uwp.cpp`, `src/util/uwp_util.{cpp,h}`.
  - **Critical NIR lowering passes touched for Xbox D3D12 SM 6.4:** `nir_lower_non_uniform_access.c`, `nir_lower_point_size.c`, `nir_lower_robust_access.c`, `nir_lower_ssbo.c`, `nir_opt_shared_vars_to_subgroup.c`, plus `d3d12_compiler.cpp`, `d3d12_nir_passes.c`, `d3d12_root_signature.cpp`, `d3d12_screen.cpp`.
- **Packaged DLLs for OpenGL-over-Mesa on UWP:** `libgallium_wgl.dll`, `libglapi.dll`, `opengl32.dll`, `z-1.dll` placed alongside the `.exe`.

---

## 3. `XboxEmulationHub/dawn-uwp` (`uwp-compat`)

- **Google Dawn (WebGPU C/C++ implementation + Tint WGSL compiler) running natively on Xbox D3D12.**
- **Minimal UWP patch footprint (commit `a369a9c` — only 5 files!):**
  - `CMakeLists.txt` & `src/dawn/native/CMakeLists.txt`
  - `src/dawn/native/d3d/PlatformFunctions.cpp` (replaces desktop `LoadLibrary` with UWP-legal `LoadPackagedLibrary` / direct links)
  - `src/dawn/native/d3d12/ComputePipelineD3D12.cpp` & `RenderPipelineD3D12.cpp` (disables Xbox-forbidden pipeline library / unsupported SM features)
  - Links `uwp/libuwp.lib` (`uwp/libuwp.h`) for display/window helpers.
- **When to use:** Ideal backend for modern WebGPU/WGSL engines or projects targeting `webgpu.h` on Xbox without writing raw D3D12.

---

## 4. `XboxEmulationHub/angle` (`main`)

- **Conformant OpenGL ES 2.0 / 3.0 / 3.1 on UWP via D3D11 (`src/libANGLE/renderer/d3d/d3d11/winrt/`):**
  - Native WinRT window integration: `CoreWindowNativeWindow.cpp`, `SwapChainPanelNativeWindow.cpp`, `InspectableNativeWindow.cpp`, `NativeWindow11WinRT.cpp`, and `src/common/system_utils_winuwp.cpp`.
- **When to use:** Best lightweight drop-in for mobile/GLES2/GLES3 engines (Android/iOS ports) targeting Xbox UWP without Mesa's full desktop OpenGL weight.

---

## 5. `XboxEmulationHub/uwp-dep` & `XboxEmulationHub/xbsx2-windows-dependencies`

- **`XboxEmulationHub/uwp-dep` (`basic_essential` branch):**
  - Prebuilt x64 UWP dependency pack with a ready-to-use `CMakeLists.txt` wrapper containing: `libuwp.dll`/`libuwp.lib` (with cached refresh rate), `SDL3-UWP`, `SDL2-UWP` (`SDL_config_winrt.h`, `SDL_config_xbox.h`), `mesa`, `dxil.dll`, and `GLFW`.
- **`XboxEmulationHub/xbsx2-windows-dependencies`:**
  - CI pattern for building heavy UWP third-party dependencies once on `windows-2025-vs2026` runners via `repository_dispatch` and publishing them as a GitHub Release archive, keeping main emulator CI builds fast (minutes instead of hours).
  - **CI reliability tip (`d837ab2`, `ffd43b4`):** Do not spawn detached child processes to build deps in CI (hides stdout/failure logs), and wait briefly after deleting an old GitHub release tag before recreating it so GitHub's API doesn't race.

---

## 6. Battle-Tested Xbox Series X|S D3D12 Performance & Stability Patterns (`jadyx` / Eden-Xbox)

Proven across hundreds of hours of real Xbox Series X|S Dev Mode testing:
1. **Placed Texture Pools (`-97.2%` creation hitch):** Replace per-texture `CreateCommittedResource` with `CreatePlacedResource` inside 64 MiB DEFAULT pools (separate Normal textures from RT/DS for Resource Heap Tier 1), coalescing retired ranges after fence completion. Cut 648 texture creations from `438.7 ms` to `12.4 ms`. Under memory pressure (`>4,600/5,120 MiB`), collect retired ranges BEFORE growing heaps and fall back to compact aligned heap sizes.
2. **Lazy Attachment & Special Views (`-96.2%` view hitch):** Create RTV/DSV only for actual render-target views and materialize special SRVs (e.g., 3D-as-2D-array) lazily on demand (`68.3 ms` → `2.6 ms` for 724 views).
3. **Pipeline Compile Instrumentation & Background Workers:** Pipeline stalls can eat >75% of gameplay time. Instrument every compile `>= 250 ms` with split timings `(frontend / queue / translator / DXIL signing / driver PSO create)` and run DXIL translation/signing on bounded background workers pinned to guest cores.
4. **DRED Off by Default + Lightweight 128-Entry CPU Submit Ring:** On `SraKmd_arden`, DRED adds 2–5% overhead yet returns `0 command lists` on `0x887A0006` (`DEVICE_HUNG`). Keep DRED opt-in (`dred=1`) and log a lightweight CPU ring of `(fence, PSO/shader hashes, ops)` instead.
5. **Safe Post-Hang Exit:** Never destroy D3D12 `Scheduler`/`Renderer` objects after `0x887A0006` (triggers AV inside `umd12ddi_arden.dll+0x30363`); flush logs and `TerminateProcess` cleanly.
6. **5 GB Memory-Pressure Survival (`Cemu-UWP`):** Evict cold textures under pressure, split large staging uploads and submit early, retry failed texture allocations after evicting cold textures, throttle concurrent pipeline compiles near the RAM ceiling, and run `HeapCompact()` on the process heap. In async "Smooth" shader mode, never stall the render thread on a new shader (skip/pop-in 1 frame late).
7. **Built-In Lightweight 250 Hz CPU Sampling Profiler (`jadyx`):** Since neither `xperf` nor `PIX` works on Xbox Dev Mode UWP, suspend each named thread 250×/s for ~20 µs, copy its stack, resume immediately (`<1%` overhead), and unwind off-thread (sampling blocked threads 32× less).


