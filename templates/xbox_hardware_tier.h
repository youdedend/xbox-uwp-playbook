// xbox_hardware_tier.h — Series S vs Series X detection + Performance/Balanced/Quality preset defaults
// Requires OneCore.Lib on Windows/UWP. Source: https://github.com/youdedend/xbox-uwp-playbook
#pragma once

#include <cstdint>

#if defined(_WIN32)
#include <gamingdeviceinformation.h>
#endif

namespace xbox::hw {

enum class ConsoleTier {
    DesktopOrUnknown,
    XboxOne,
    SeriesS,
    SeriesX
};

enum class QualityPreset {
    Performance,
    Balanced,
    Quality
};

struct RenderPresetConfig {
    uint32_t internalWidth  = 1280;
    uint32_t internalHeight = 720;
    uint32_t targetFps      = 30;
    bool     enableFsr1     = true;
    bool     lighterTextures = false; // Recommended on Series S for heavy PS4 titles under 5,120 MiB
};

inline ConsoleTier DetectConsoleTier() noexcept {
#if defined(_WIN32)
    GAMING_DEVICE_MODEL_INFORMATION info{};
    if (FAILED(GetGamingDeviceModelInformation(&info)) ||
        info.vendorId != GAMING_DEVICE_VENDOR_ID_MICROSOFT) {
        return ConsoleTier::DesktopOrUnknown;
    }
    switch (info.deviceId) {
    case GAMING_DEVICE_DEVICE_ID_XBOX_SERIES_S:
    case GAMING_DEVICE_DEVICE_ID_XBOX_SERIES_S_DEVKIT:
        return ConsoleTier::SeriesS;
    case GAMING_DEVICE_DEVICE_ID_XBOX_SERIES_X:
    case GAMING_DEVICE_DEVICE_ID_XBOX_SERIES_X_DEVKIT:
        return ConsoleTier::SeriesX;
    default:
        return ConsoleTier::XboxOne;
    }
#else
    return ConsoleTier::DesktopOrUnknown;
#endif
}

inline RenderPresetConfig GetDefaultPreset(ConsoleTier tier, QualityPreset preset) noexcept {
    if (tier == ConsoleTier::SeriesX) {
        switch (preset) {
        case QualityPreset::Performance: return {1920, 1080, 60, true,  false};
        case QualityPreset::Quality:     return {2560, 1440, 30, true,  false};
        case QualityPreset::Balanced:
        default:                         return {1920, 1080, 30, true,  false};
        }
    }
    // Xbox Series S (4 TFLOPS, 5,120 MiB UWP ceiling) & fallback
    switch (preset) {
    case QualityPreset::Performance: return {1280, 720,  60, true,  true};
    case QualityPreset::Quality:     return {1920, 1080, 30, false, false};
    case QualityPreset::Balanced:
    default:                         return {1280, 720,  30, true,  false};
    }
}

} // namespace xbox::hw
