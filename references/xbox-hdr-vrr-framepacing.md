# Xbox D3D12 Frame-Pacing, VRR (`ALLOW_TEARING`), HDR10 & FSR Presets (Pillar 3)

Sourced from Microsoft Learn (`Reduce latency with DXGI 1.3 swap chains`, `Swap Chains`), **`microsoft/Xbox-ATG-Samples`** (`UWPSamples/Graphics/SimpleHDR_UWP12/DeviceResources.cpp`), Special K SwapChain Science, and AMD GPUOpen FidelityFX FSR.

---

## 1. Waitable Swapchains & Flat Frame-Pacing (Eliminating Judder)

**Core console principle:** A locked **30 FPS** with flat **33.33 ms** frame times feels dramatically smoother than an unlocked **28–47 FPS** with erratic frame times.

### Official DXGI 1.3 Low-Latency Waitable Swapchain Pattern (Microsoft Learn)
1. **Create with `DXGI_SWAP_CHAIN_FLAG_FRAME_LATENCY_WAITABLE_OBJECT`** (plus `DXGI_SWAP_CHAIN_FLAG_ALLOW_TEARING` if supported):
   - *Trap:* `DXGI_SWAP_CHAIN_FLAG_FRAME_LATENCY_WAITABLE_OBJECT` **cannot** be added or removed in `ResizeBuffers` — always pass the exact same flag bit on every resize.
2. **Set per-swapchain max latency via `IDXGISwapChain2::SetMaximumFrameLatency`:**
   - **`1`** = lowest input latency (ideal when CPU + GPU combined < frame budget).
   - **`2`** = enables CPU/GPU pipelining to hold 60 FPS when CPU < 16.7 ms and GPU < 16.7 ms individually, but CPU + GPU > 16.7 ms.
3. **Wait BEFORE rendering each frame (including Frame 1!):**
   ```cpp
   // Wait on the swapchain BEFORE polling input & building the frame, not after Present!
   WaitForSingleObjectEx(m_frameLatencyWaitableObject, 1000 /*ms*/, TRUE);
   PumpCoreWindowEvents();
   PollInputAndUpdate();
   RenderFrame();
   PresentFrame();
   ```
   Waiting *before* input/render ensures the player sees their freshest controller input on the very next scanout instead of queuing stale frames behind the compositor.

### Accurate 30 / 60 / 120 FPS Frame-Pacer (No `Sleep()` Overshoot!)
- Windows/Xbox `Sleep(ms)` wakes on coarse OS timer ticks (a 5 ms sleep often takes 6 ms, causing 33.3 ms → 36 ms judder and audio underruns).
- **Hybrid sleep + spin/yield pacer (`KytyPS5` & Special K pattern):**
  - Measure target deadline `next_frame_qpc` using `QueryPerformanceCounter`.
  - If remaining time > `2.0 ms`, `Sleep(1)` (or `WaitableTimer` with high resolution) until within ~1.5–2.0 ms of deadline, then `_mm_pause()` / `SwitchToThread()` spin to the exact QPC deadline.
  - On 60 Hz non-VRR TVs, a 30 FPS cap can use `Present(2, 0)` (every 2nd vblank) for rock-solid 33.33 ms cadence.

---

## 2. Variable Refresh Rate (VRR / `ALLOW_TEARING`) on Xbox Series X|S

Verified from `microsoft/Xbox-ATG-Samples/UWPSamples/Graphics/SimpleHDR_UWP12/DeviceResources.cpp`:
1. **Query support at startup:**
   ```cpp
   BOOL allowTearing = FALSE;
   ComPtr<IDXGIFactory5> factory5;
   if (SUCCEEDED(dxgiFactory.As(&factory5))) {
       factory5->CheckFeatureSupport(DXGI_FEATURE_PRESENT_ALLOW_TEARING, &allowTearing, sizeof(allowTearing));
   }
   ```
2. **Create swapchain with `DXGI_SWAP_EFFECT_FLIP_DISCARD` + `DXGI_SWAP_CHAIN_FLAG_ALLOW_TEARING`**, and keep the flag on `ResizeBuffers`.
3. **Present rules:**
   - **VRR / Uncapped (sync interval 0):** `swapChain->Present(0, DXGI_PRESENT_ALLOW_TEARING);` (NEVER pass `DXGI_PRESENT_ALLOW_TEARING` with `SyncInterval > 0` — DXGI rejects it with `DXGI_ERROR_INVALID_CALL`!).
   - **VSync locked (sync interval 1 or 2):** `swapChain->Present(1, 0);` (or `Present(2, 0)` for 30 FPS on 60 Hz).
   - **Never mislabel `DXGI_ERROR_WAS_STILL_DRAWING` as a GPU hang** if `DXGI_PRESENT_DO_NOT_WAIT` is used.

---

## 3. Official Xbox HDR10 Pipeline (`SimpleHDR_UWP12`)

1. **Detect HDR10 display mode:**
   - Query `IDXGIOutput6::GetDesc1(&desc)` and check `desc.ColorSpace == DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020`, OR query `HdmiDisplayInformation::GetForCurrentView().GetCurrentDisplayMode().ColorSpace() == HdmiDisplayColorSpace::BT2020`.
2. **Swapchain format & color space:**
   - **HDR10:** `DXGI_FORMAT_R10G10B10A2_UNORM` + `swapChain3->SetColorSpace1(DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020)`.
   - **SDR fallback:** `DXGI_FORMAT_R8G8B8A8_UNORM` (or `B8G8R8A8_UNORM`) + `DXGI_COLOR_SPACE_RGB_FULL_G22_NONE_P709`.
   - **Clamp resolution strictly ≤ `3840 × 2160`** (`KytyPS5` G8: larger removes the device!).
3. **UI Paper-White Calibration:**
   - Never blast SDR white `(1.0, 1.0, 1.0)` straight into ST.2084 PQ (would output blinding 10,000 nits!).
   - Scale UI luminance to **Paper White** (default **200–250 nits**, user slider 80–400 nits) before applying the ST.2084 PQ OETF curve, and convert Rec.709 primaries to Rec.2020.

---

## 4. AMD FidelityFX FSR Scaling Presets (Series S vs. Series X)

Official AMD FSR standard render-scale ratios:
| FSR Quality Mode | Scale Factor | Internal @ 1080p | Internal @ 1440p | Internal @ 4K (2160p) |
|---|---|---|---|---|
| **Native / Ultra Quality (FSR 1)** | `1.3x` (77%) | `1477 × 831` | `1970 × 1108` | `2954 × 1662` |
| **Quality** | `1.5x` (67%) | `1280 × 720` | `1706 × 960` | `2560 × 1440` |
| **Balanced** | `1.7x` (59%) | `1129 × 635` | `1506 × 847` | `2259 × 1270` |
| **Performance** | `2.0x` (50%) | `960 × 540` | `1280 × 720` | `1920 × 1080` |

- **Xbox Dev Mode practical guidance:**
  - **FSR 1 (EASU + RCAS):** Zero motion-vector requirement, works on SM 6.4 D3D12, tiny ~0.3–0.6 ms GPU cost — ideal universal upscaler for any PS3/PS4/PC port (`KytyPS5`, `BloodborneXbox`).
  - **FSR 3.1:** Best when the port already exports depth + motion vectors (e.g., `KytyPS5`, `uncharted_xbox`).
  - **Always render 2D HUD / Quick Menu / Overlays at native output resolution** *after* upscaling so text stays razor sharp on 4K TVs!

---

## 5. Hidden-By-Default Console Performance Overlay
- **Off by default** so gameplay looks like an official retail release.
- Toggle via `RS + LT` or `View + Menu` → Overlay (`Off` / `Compact FPS` / `Full Frame-Time + RAM/Swap Graph`).
- Show: FPS (tabular digits), frame time (ms) + 120-frame sparkline highlighting hitches > 1.5× target, RAM used / 5,120 MiB, swap/GPU budget, and active preset.
