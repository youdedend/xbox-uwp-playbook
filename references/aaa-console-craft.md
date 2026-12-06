# AAA Xbox Dev Mode Console Craft (Pillars 2, 4, 5, 6 & XAG Standards)

Sourced from official **Microsoft Xbox Accessibility Guidelines (XAG 101 & XAG 102)**, Microsoft Learn (`GetGamingDeviceModelInformation`, `Designing for TV`, `Tailoring for Xbox`), `KytyPS5`, `gow3_xbox`, `XStation-UWP`, `UWP-Spider-Launcher`, and crash-safe game-save engineering research.

---

## 1. Series S vs. Series X Auto-Detection & 3-Preset Architecture (Pillar 2)

`GetGamingDeviceModelInformation()` (`#include <gamingdeviceinformation.h>`, link `OneCore.Lib`) is officially supported in **both Win32 and UWP apps**:

```cpp
#include <gamingdeviceinformation.h>

enum class XboxHardwareTier { DesktopOrUnknown, XboxOne, SeriesS, SeriesX };

inline XboxHardwareTier DetectXboxHardware() noexcept {
    GAMING_DEVICE_MODEL_INFORMATION info{};
    if (FAILED(GetGamingDeviceModelInformation(&info)) ||
        info.vendorId != GAMING_DEVICE_VENDOR_ID_MICROSOFT) {
        return XboxHardwareTier::DesktopOrUnknown;
    }
    switch (info.deviceId) {
    case GAMING_DEVICE_DEVICE_ID_XBOX_SERIES_S:
    case GAMING_DEVICE_DEVICE_ID_XBOX_SERIES_S_DEVKIT:
        return XboxHardwareTier::SeriesS;
    case GAMING_DEVICE_DEVICE_ID_XBOX_SERIES_X:
    case GAMING_DEVICE_DEVICE_ID_XBOX_SERIES_X_DEVKIT:
        return XboxHardwareTier::SeriesX;
    default:
        return XboxHardwareTier::XboxOne;
    }
}
```

### Hardware-Aware Defaults (Both Consoles Share the 5,120 MiB UWP Game Mode RAM Cap!)
- **Xbox Series S** (~4 TFLOPS, 20 RDNA2 CUs, lower GPU bandwidth):
  - **Performance:** 720p (or 540p for heavy PS4 titles) + FSR 1 → 1080p/1440p, 60 FPS target, reduced shadow/mip detail.
  - **Balanced (Default on Series S):** 720p–900p + FSR 1 → TV res, **locked 30 FPS** (flat 33.3 ms), safe RAM headroom.
  - **Quality:** 1080p native, locked 30 FPS (warn if approaching 5,120 MiB wall).
- **Xbox Series X** (~12 TFLOPS, 52 RDNA2 CUs):
  - **Performance:** 1080p + FSR 1 → 4K, 60 FPS target.
  - **Balanced (Default on Series X):** 1080p–1440p + FSR 1 → 4K, 30 or 60 FPS depending on CPU/title.
  - **Quality:** 1440p–4K (watch the 5,120 MiB shared RAM limit — 4K render targets can push `gow3_xbox`/`KytyPS5` into swap!).
- **UX rule:** Show **Performance / Balanced / Quality** as the primary choice; put advanced toggles (FSR sharpness, mip bias, overlay, VRR) under an expandable **Advanced** drawer.

---

## 2. Crash-Loop Safe Mode & Boot Guard (Pillar 4)

Never let a bad setting, corrupt shader cache, or broken mod trap a couch player in an infinite crash loop:

1. **Arm on game launch:** Before starting the emulator/game, write a tiny `LocalState\boot_guard.flag` (`FlushFileBuffers`) containing `{"stage":"booting","timestamp":...,"crash_count":N+1}`.
2. **Clear on stability:** After **15 seconds** of healthy presented frames, delete `boot_guard.flag` (or reset `crash_count = 0`).
3. **Auto-trigger Safe Recovery Menu:** On startup, if `boot_guard.flag` already exists (`crash_count >= 1`), **do NOT auto-launch the game**. Instead open a calm, controller-driven **Safe Recovery Screen** showing the last crash milestone from `<app>_boot.log` and 4 one-click actions:
   - `(A)` **Launch with Safe Defaults** (720p, 30 FPS, mods/patches off)
   - `(X)` **Clear Shader / Pipeline Cache** (keeps saves!)
   - `(Y)` **Export Logs to USB / `D:\DevelopmentFiles`**
   - `(B)` **Continue Normally**

---

## 3. Bulletproof Atomic Save-Data Writer (Pillar 5)

Power cuts, Xbox PLM 5-second suspend kills, or transient USB write hiccups must **NEVER** corrupt a 40-hour save file.

### Mandatory 6-Step UWP Atomic Save Protocol
1. **Same-volume temp file:** Write to `<save_dir>\<name>.tmp` on the **exact same drive/folder** as `<save_dir>\<name>` (cross-volume renames are NOT atomic!).
2. **Envelope with version + CRC32:** Prepend a tiny header (`magic`, `version`, `payload_size`, `crc32`) for port-owned settings/metadata (for raw guest save files, store a companion `.crc` or verify size > 0).
3. **Force to media:** Call `FlushFileBuffers(hTmp)` BEFORE `CloseHandle(hTmp)` so data actually leaves OS write buffers.
4. **Preserve rolling `.bak`:** Copy or hard-link the previous valid save to `<name>.bak` before replacing.
5. **Atomic replace with 2-second USB retry (`KytyPS5` pattern):** Call `MoveFileExW(tmp, dst, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)` (or `ReplaceFileW` / `...FromAppW` equivalent), retrying up to **2,000 ms** on `ERROR_SHARING_VIOLATION` / `ERROR_ACCESS_DENIED` (Xbox USB drives transiently refuse writes for 100–500 ms).
6. **Auto-fallback on load:** If `<name>` is missing, 0-byte, or fails CRC32 on load, transparently fall back to `<name>.bak` and notify the user calmly.

---

## 4. Official Xbox Accessibility Guidelines (XAG 101 & 102) & Zero-PC FTUE (Pillar 6)

Verified directly from Microsoft Learn (`xbox-accessibility-guidelines/101`, `102`, `designing-for-tv`, `turn-off-overscan`):

### Official Microsoft Console Typography & Contrast Spec
- **Minimum Console Body Text at Launch (XAG 101):** **`26 px` at 1080p** / **`52 px` at 4K** (scalable up to **`200%`** without 2-axis scrolling; line width `≤ 80` chars, line spacing `≥ 1.5`, paragraph spacing `≥ 2×`).
- **Minimum Contrast Ratios (XAG 102):**
  - Standard text & UI controls: **`4.5:1`**
  - Large text (`≥ 52 px` @ 1080p / `≥ 104 px` @ 4K) & inactive text: **`3:1`**
  - High-Contrast Mode: **`≥ 7:1`**
  - Over non-solid backgrounds (cover art), always place a **dark gradient scrim** (`≥ 70–85%` opacity behind text) and measure against the brightest pixel behind the text.
  - Never rely on color alone (pair red/green status with an icon + text label).
- **TV-Safe Area (`Designing for TV`):**
  - Keep all interactive/essential UI inside the **outer 5% safe margin** (`96 px` left/right, `54 px` top/bottom at 1080p; `48 epx` / `27 epx` at 200% XAML scale).
  - For XAML UWP apps, opt into edge-to-edge backgrounds via `ApplicationView::GetForCurrentView().SetDesiredBoundsMode(ApplicationViewBoundsMode::UseCoreWindow)` and apply safe-area margins to content panels.
  - Max **6 D-pad clicks** to cross the screen; never use 1-pixel horizontal lines that shimmer on TVs; never use `Tooltip` on TV.

### Zero-PC 3-Second Couch Onboarding (FTUE)
1. **Auto-discover on boot (async after Frame 1!):** Scan **`D:\DevelopmentFiles`** (up to 3 folders deep, since Xbox's folder picker hides it) + all mounted USB drives (`E:\`, `F:\`).
2. **Dump found:** Land directly on the game-themed hero screen with **`(A) Play`** focused — zero setup menus blocking the player.
3. **Dump not found:** Show a calm, 3-step visual onboarding screen:
   - `(A)` **Browse USB Folder** (system folder picker)
   - `(X)` **Upload Over Wi-Fi** (optional built-in local HTTP/browser receiver like `UWP-Spider-Launcher` so phone-only users need zero PC/USB)
   - `(Y)` **Rescan `D:\DevelopmentFiles` & USB**
   - Explicitly warn if a selected NTFS USB folder is read-only (Linux-copied ACL trap).

---

## 5. The AAA Console Engineer Protocol (4 Mandatory Questions Before Coding Any Feature)

Every AI agent using this playbook must answer these 4 questions before designing or implementing any Xbox UWP feature:
1. **Couch Test:** *Can a player 10 feet away with ONLY an Xbox controller use this comfortably in ≤ 6 clicks, with ≥ 26 px text (1080p) and ≥ 4.5:1 contrast?*
2. **Interrupt Test:** *What happens if the player hits the Xbox Guide button (`Suspending` 5s deadline), unplugs the controller, or pulls the power cord mid-save?*
3. **Series S 2-Hour Test:** *Does this stay under 5,120 MiB RAM with zero arena leaks, flat frame pacing, and zero GPU/copy deadlocks after 2 hours on Series S?*
4. **Recovery Test:** *If this fails on real hardware, will it log the exact error to `LocalState` and boot into Safe Recovery instead of an unrecoverable crash loop?*
