// xbox_gamepad_feel.h — Scaled radial (circular) thumbstick deadzones, curves & 4-motor Impulse Triggers
// Sourced from microsoft/DirectXTK12 (Src/GamePad.cpp) & https://github.com/youdedend/xbox-uwp-playbook
#pragma once

#include <algorithm>
#include <cmath>

namespace xbox::input {

struct Stick2D {
    float x = 0.0f;
    float y = 0.0f;
};

// Scaled circular deadzone + exponential curve. Eliminates "+" axial snapping and deadzone jump.
// Recommended defaults for Xbox Series X|S controllers: inner=0.14f, outer=0.96f, exponent=1.6f.
inline Stick2D ApplyRadialDeadZone(
    float rawX,
    float rawY,
    float innerDeadZone = 0.14f,
    float outerDeadZone = 0.96f,
    float curveExponent = 1.6f) noexcept
{
    const float mag = std::sqrt(rawX * rawX + rawY * rawY);
    if (mag <= innerDeadZone || outerDeadZone <= innerDeadZone) {
        return {0.0f, 0.0f};
    }
    const float clamped = std::min(mag, outerDeadZone);
    const float normalized = (clamped - innerDeadZone) / (outerDeadZone - innerDeadZone);
    const float curved = std::pow(normalized, curveExponent);
    const float scale = curved / mag;
    return {
        std::clamp(rawX * scale, -1.0f, 1.0f),
        std::clamp(rawY * scale, -1.0f, 1.0f)
    };
}

struct HapticMotors {
    float leftMotor    = 0.0f; // Heavy low-frequency rumble [0..1]
    float rightMotor   = 0.0f; // High-frequency detail rumble [0..1]
    float leftTrigger  = 0.0f; // Left Xbox Impulse Trigger [0..1]
    float rightTrigger = 0.0f; // Right Xbox Impulse Trigger [0..1]

    HapticMotors Scaled(float masterStrength) const noexcept {
        const float s = std::clamp(masterStrength, 0.0f, 1.0f);
        return {
            std::clamp(leftMotor * s, 0.0f, 1.0f),
            std::clamp(rightMotor * s, 0.0f, 1.0f),
            std::clamp(leftTrigger * s, 0.0f, 1.0f),
            std::clamp(rightTrigger * s, 0.0f, 1.0f)
        };
    }
};

} // namespace xbox::input
