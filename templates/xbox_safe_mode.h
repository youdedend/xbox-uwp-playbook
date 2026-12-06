// xbox_safe_mode.h — Crash-loop Safe Mode guard (boot_guard.flag cleared after 15s healthy play)
// Drop-in single-header for Xbox Series X|S Dev Mode (UWP).
// Source: https://github.com/youdedend/xbox-uwp-playbook
#pragma once

#include <cstdint>
#include <cstdio>
#include <string>

#if defined(_WIN32)
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <fileapifromapp.h>

namespace xbox::recovery {

class BootGuard {
public:
    explicit BootGuard(const std::wstring& localStateDir)
        : m_flagPath(localStateDir + L"\\boot_guard.flag") {}

    // Returns true if the previous launch crashed before reaching 15s of stable frames.
    bool PreviousLaunchCrashed() const noexcept {
        WIN32_FILE_ATTRIBUTE_DATA data{};
        return GetFileAttributesExFromAppW(m_flagPath.c_str(), GetFileExInfoStandard, &data) != FALSE;
    }

    // Call right before launching guest/game code.
    void Arm(const char* stage = "game_boot") noexcept {
        m_armedTickMs = GetTickCount64();
        m_cleared = false;
        CREATEFILE2_EXTENDED_PARAMETERS params{};
        params.dwSize = sizeof(params);
        params.dwFileAttributes = FILE_ATTRIBUTE_NORMAL;
        params.dwFileFlags = FILE_FLAG_WRITE_THROUGH;
        HANDLE h = CreateFile2FromAppW(m_flagPath.c_str(), GENERIC_WRITE, 0, CREATE_ALWAYS, &params);
        if (h != INVALID_HANDLE_VALUE) {
            char buf[128];
            const int n = std::snprintf(buf, sizeof(buf), "stage=%s\n", stage ? stage : "boot");
            DWORD written = 0;
            if (n > 0) WriteFile(h, buf, static_cast<DWORD>(n), &written, nullptr);
            FlushFileBuffers(h);
            CloseHandle(h);
        }
    }

    // Call once per presented frame. Automatically disarms after healthyMs (default 15,000 ms).
    void TickHealthyFrame(uint64_t healthyMs = 15000) noexcept {
        if (m_cleared || m_armedTickMs == 0) return;
        if (GetTickCount64() - m_armedTickMs >= healthyMs) {
            Clear();
        }
    }

    void Clear() noexcept {
        DeleteFileFromAppW(m_flagPath.c_str());
        m_cleared = true;
    }

private:
    std::wstring m_flagPath;
    uint64_t     m_armedTickMs = 0;
    bool         m_cleared     = false;
};

} // namespace xbox::recovery
#endif
