# Xbox Console Input, Haptics, Micro-SFX & PLM Lifecycle (Pillar 1)

Sourced from **`microsoft/DirectXTK12`** (`Src/GamePad.cpp`), **`microsoft/Xbox-ATG-Samples`** (`UWPSamples/System/SimplePLM_UWP/Main.cpp`), and Microsoft Learn (`How to suspend an app (DirectX and C++)`, `Gamepad and remote interactions`).

---

## 1. Analog Stick Deadzones & Response Curves (No Raw Square Axes!)

Raw thumbstick axes (`[-1, 1]`) cause drift, diagonal snapping, and jerky camera movement. Always use **scaled radial (circular) deadzone** + an **outer deadzone** + a **smooth response curve** (`DirectXTK12/Src/GamePad.cpp`):

```cpp
// Verified pattern from microsoft/DirectXTK12 (Src/GamePad.cpp, DEAD_ZONE_CIRCULAR)
// Recommended inner deadzone: 0.12f–0.15f for modern Series X|S sticks (DirectXTK default: 0.24f for worn Xbox One pads)
struct StickOut { float x; float y; };

inline StickOut ApplyRadialDeadZoneAndCurve(
    float rawX, float rawY,
    float innerDeadZone = 0.14f,
    float outerDeadZone = 0.96f,
    float curveExponent = 1.6f) noexcept
{
    const float mag = std::sqrt(rawX * rawX + rawY * rawY);
    if (mag <= innerDeadZone) {
        return { 0.0f, 0.0f };
    }
    // Rescale [innerDeadZone, outerDeadZone] -> [0, 1] to remove jump discontinuity
    const float clamped = std::min(mag, outerDeadZone);
    const float norm = (clamped - innerDeadZone) / (outerDeadZone - innerDeadZone);
    // Smooth exponential response curve for fine micro-aim + fast full-tilt turn
    const float curved = std::pow(norm, curveExponent);
    const float scale = curved / mag;
    return {
        std::clamp(rawX * scale, -1.0f, 1.0f),
        std::clamp(rawY * scale, -1.0f, 1.0f)
    };
}
```

- **Why radial > axial:** Independent axial deadzones (`DEAD_ZONE_INDEPENDENT_AXES`) create a "+" cross-shaped dead band that causes camera aim to stick horizontally/vertically. Circular radial rescaling preserves smooth 360° diagonal aim.
- **User configurability:** Expose a simple **Stick Deadzone** slider (5%–25%) and **Camera Sensitivity** in Settings.

---

## 2. Xbox Impulse Triggers & Dual-Stage Haptics (`Windows.Gaming.Input`)

Xbox Series X|S controllers have **4 independent vibration motors**: `LeftMotor` (heavy low-frequency rumble), `RightMotor` (high-frequency detail), **`LeftTrigger`**, and **`RightTrigger`** (Impulse Triggers).

```cpp
// Verified pattern from microsoft/DirectXTK12 (Src/GamePad.cpp:704-728)
// ABI::Windows::Gaming::Input::GamepadVibration (or winrt::Windows::Gaming::Input::GamepadVibration)
winrt::Windows::Gaming::Input::GamepadVibration vib{};
vib.LeftMotor    = std::clamp(static_cast<double>(heavyRumble), 0.0, 1.0);
vib.RightMotor   = std::clamp(static_cast<double>(lightRumble), 0.0, 1.0);
vib.LeftTrigger  = std::clamp(static_cast<double>(leftTriggerPulse), 0.0, 1.0);
vib.RightTrigger = std::clamp(static_cast<double>(rightTriggerPulse), 0.0, 1.0);
gamepad.Vibration(vib);
```

- **Always zero vibration on pause, focus loss, and `Suspending`** — otherwise the controller vibrates endlessly while the user is in the Xbox Guide!
- **PS4/PS5 mapping (`Cosmo/KytyPS5`):** Map DualSense adaptive triggers / strong attack resistance onto Xbox `LeftTrigger`/`RightTrigger` Impulse Triggers, and expose a **Vibration Strength** slider (0%–100%, `Cosmo/uncharted_xbox`).

---

## 3. UI Micro-SFX (Never Ship Silent Console Menus)

A silent launcher feels unfinished on a living-room TV. Keep a tiny resident **XAudio2** sound bank (~50 KiB PCM WAV or procedurally synthesized tones) with 4 restrained, low-volume cues:
- **Focus move:** soft 25 ms muted tick (pitch-varied ±3% to avoid fatigue)
- **Confirm (`A`):** crisp warm two-tone chime (80 ms)
- **Back (`B`):** softer descending tone (60 ms)
- **Error / Blocked:** dull low thud (90 ms)
- Always respect a **UI Sounds On/Off** toggle and master volume.

---

## 4. Controller Disconnect Auto-Pause & UWP PLM (`Suspending` / `Resuming`)

Sourced from Microsoft Learn (`How to suspend an app (DirectX and C++)`) and `microsoft/Xbox-ATG-Samples/UWPSamples/System/SimplePLM_UWP/Main.cpp`.

### Hard UWP PLM Rules on Xbox
1. **`CoreApplication::Suspending` gives you a strict 5-second deadline:**
   - Call `auto deferral = args.SuspendingOperation().GetDeferral();` immediately.
   - Inside an async task (finishing well under 5 s):
     1. **Pause gameplay & zero gamepad vibration.**
     2. **Suspend XAudio2** (`IXAudio2::StopEngine()`).
     3. **Flush atomic saves & settings** (`FlushFileBuffers` + atomic rename) and close any exclusive file handles.
     4. **Drain D3D12 command queues** (bounded wait ≤ 1.5 s) or call `IDXGIDevice3::Trim()` on D3D11 so the OS is less likely to terminate your suspended app to reclaim RAM.
     5. Call `deferral.Complete();`.
2. **ProcessEvents requirement:** `OnSuspending` is delivered via `CoreWindow::Dispatcher::ProcessEvents` — your main loop MUST pump `ProcessEvents(CoreProcessEventsOption::ProcessAllIfPresent)` while visible and `ProcessOneAndAllPending` while hidden.
3. **`CoreApplication::Resuming`:** Restart XAudio2 (`StartEngine()`), re-query `HdmiDisplayInformation` (in case display mode changed), keep the game **paused** on the pause overlay until the player presses `A`/`Menu`, and reset frame delta timers (`StepTimer::ResetElapsedTime()`) so physics doesn't explode with a huge `dt` spike!
4. **Controller Disconnect (`Gamepad::GamepadRemoved`):** If the active player's controller disconnects mid-gameplay, immediately pause the game, zero inputs, and show a calm *"Controller disconnected — reconnect and press A to resume"* modal.
5. **XAML/UWP Controller UX (`Microsoft Learn`):**
   - Disable Xbox default mouse cursor in `App()`: `this.RequiresPointerMode = ApplicationRequiresPointerMode.WhenRequested;`.
   - Enable Reveal Focus on Xbox: `this.FocusVisualKind = FocusVisualKind.Reveal;`.
   - Set `IsFocusEngagementEnabled="True"` on `Slider` and large `ListView`/`GridView` controls so D-pad navigation never traps the user.
   - Handle `SystemNavigationManager::BackRequested` for `B` button back navigation (never show redundant on-screen Back buttons when `B` handles back).

### Verified C++/WinRT `Suspending` / `Resuming` Wiring (Exact Header & Signature)
`SuspendingEventArgs` lives in **`winrt::Windows::ApplicationModel`** (NOT `...::Core`) and requires `#include <winrt/Windows.ApplicationModel.h>`. Both delegates take **two** parameters `(IInspectable const&, ...)`, and tokens should be revoked in `Uninitialize()`:
```cpp
#include <winrt/Windows.ApplicationModel.h>
#include <winrt/Windows.ApplicationModel.Core.h>
#include <winrt/Windows.Foundation.h>

// Members on your IFrameworkView implementation:
winrt::event_token m_suspendingToken{};
winrt::event_token m_resumingToken{};

// In Initialize(CoreApplicationView const&):
m_suspendingToken = winrt::Windows::ApplicationModel::Core::CoreApplication::Suspending(
    [this](winrt::Windows::Foundation::IInspectable const&,
           winrt::Windows::ApplicationModel::SuspendingEventArgs const& args) {
        auto deferral = args.SuspendingOperation().GetDeferral();
        // 1) Pause game & zero rumble  2) Stop XAudio2  3) Flush atomic saves  4) Drain GPU / Trim()
        deferral.Complete();
    });

m_resumingToken = winrt::Windows::ApplicationModel::Core::CoreApplication::Resuming(
    [this](winrt::Windows::Foundation::IInspectable const&,
           winrt::Windows::Foundation::IInspectable const&) {
        // Restart XAudio2, re-query HDMI mode, reset frame dt timer, keep pause overlay open
    });

// In Uninitialize():
winrt::Windows::ApplicationModel::Core::CoreApplication::Suspending(m_suspendingToken);
winrt::Windows::ApplicationModel::Core::CoreApplication::Resuming(m_resumingToken);
```

