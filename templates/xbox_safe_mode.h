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

#include <cstdlib>
#include <cstring>

namespace xbox::recovery {

class BootGuard {
public:
    explicit BootGuard(const std::wstring& localStateDir)
        : m_flagPath(localStateDir + L"\\boot_guard.flag") {
        LoadPreviousFlag();
    }

    // Returns true if the previous launch crashed before reaching healthy play.
    bool PreviousLaunchCrashed() const noexcept { return m_prevCrashCount > 0; }

    // Consecutive crash count persisted across process restarts in boot_guard.flag.
    uint32_t PreviousCrashCount() const noexcept { return m_prevCrashCount; }

    // True when consecutive crashes reach threshold (default: 2 -> enter Safe Mode on 3rd launch).
    bool ShouldEnterSafeMode(uint32_t threshold = 2) const noexcept {
        return m_prevCrashCount >= threshold;
    }

    const std::string& LastCrashedStage() const noexcept { return m_lastStage; }

    // Call right before launching guest/game code. Increments persisted count on disk.
    void Arm(const char* stage = "game_boot") noexcept {
        m_armedTickMs = GetTickCount64();
        m_cleared = false;
        const uint32_t nextCount = m_prevCrashCount + 1;
        CREATEFILE2_EXTENDED_PARAMETERS params{};
        params.dwSize = sizeof(params);
        params.dwFileAttributes = FILE_ATTRIBUTE_NORMAL;
        params.dwFileFlags = FILE_FLAG_WRITE_THROUGH;
        HANDLE h = CreateFile2FromAppW(m_flagPath.c_str(), GENERIC_WRITE, 0, CREATE_ALWAYS, &params);
        if (h != INVALID_HANDLE_VALUE) {
            char buf[192];
            const int n = std::snprintf(
                buf, sizeof(buf), "count=%u\nstage=%s\n",
                static_cast<unsigned>(nextCount), stage ? stage : "boot");
            DWORD written = 0;
            if (n > 0) WriteFile(h, buf, static_cast<DWORD>(n), &written, nullptr);
            FlushFileBuffers(h);
            CloseHandle(h);
        }
    }

    // Call once per presented frame (or UI pump tick). Disarms after healthyMs (default 15,000 ms).
    void TickHealthyFrame(uint64_t healthyMs = 15000) noexcept {
        if (m_cleared || m_armedTickMs == 0) return;
        if (GetTickCount64() - m_armedTickMs >= healthyMs) {
            Clear();
        }
    }

    void Clear() noexcept {
        DeleteFileFromAppW(m_flagPath.c_str());
        m_prevCrashCount = 0;
        m_cleared = true;
    }

private:
    void LoadPreviousFlag() noexcept {
        CREATEFILE2_EXTENDED_PARAMETERS params{};
        params.dwSize = sizeof(params);
        HANDLE h = CreateFile2FromAppW(m_flagPath.c_str(), GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING, &params);
        if (h == INVALID_HANDLE_VALUE) return;
        char buf[256]{};
        DWORD read = 0;
        if (ReadFile(h, buf, sizeof(buf) - 1, &read, nullptr) && read > 0) {
            buf[read] = '\0';
            m_prevCrashCount = 1; // At least 1 if flag exists
            if (const char* p = std::strstr(buf, "count=")) {
                const int parsed = std::atoi(p + 6);
                if (parsed > 0) m_prevCrashCount = static_cast<uint32_t>(parsed);
            }
            if (const char* s = std::strstr(buf, "stage=")) {
                s += 6;
                const char* e = std::strpbrk(s, "\r\n");
                m_lastStage.assign(s, e ? static_cast<size_t>(e - s) : std::strlen(s));
            }
        } else {
            m_prevCrashCount = 1;
        }
        CloseHandle(h);
    }

    std::wstring m_flagPath;
    std::string  m_lastStage;
    uint32_t     m_prevCrashCount = 0;
    uint64_t     m_armedTickMs    = 0;
    bool         m_cleared        = false;
};

} // namespace xbox::recovery
#endif
