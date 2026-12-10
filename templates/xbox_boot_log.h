// xbox_boot_log.h — Line-1 write-through LocalState boot log + leaf-first CreateDirectories + SEH catcher
// Drop-in single-header for Xbox Series X|S Dev Mode (UWP). Zero external dependencies.
// Source: https://github.com/youdedend/xbox-uwp-playbook
#pragma once

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <exception>
#include <new>
#include <string>

#if defined(_WIN32)
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <fileapifromapp.h>

namespace xbox::boot {

// Leaf-first AppContainer directory creation: NEVER walks from drive root (Q:\Users\... returns ACCESS_DENIED).
// Creates leaf first; recurses to parent ONLY on ERROR_PATH_NOT_FOUND.
inline bool CreateDirectoriesLeafFirst(const std::wstring& dir) noexcept {
    if (dir.empty()) return false;
    if (CreateDirectoryFromAppW(dir.c_str(), nullptr)) return true;
    const DWORD err = GetLastError();
    if (err == ERROR_ALREADY_EXISTS) return true;
    if (err != ERROR_PATH_NOT_FOUND) return false;

    const size_t sep = dir.find_last_of(L"\\/");
    if (sep == std::wstring::npos || sep == 0) return false;
    if (!CreateDirectoriesLeafFirst(dir.substr(0, sep))) return false;
    return CreateDirectoryFromAppW(dir.c_str(), nullptr) || GetLastError() == ERROR_ALREADY_EXISTS;
}

class BootLog {
public:
    static BootLog& Get() noexcept {
        static BootLog instance;
        return instance;
    }

    // Call on LINE 1 of WinMain / wWinMain BEFORE SDL, WinRT, or D3D12 init.
    // localStateDir example: ApplicationData::Current().LocalFolder().Path()
    void Open(const std::wstring& localStateDir, const wchar_t* filename = L"app_boot.log") noexcept {
        if (m_file != INVALID_HANDLE_VALUE) return;
        CreateDirectoriesLeafFirst(localStateDir);
        std::wstring path = localStateDir;
        if (!path.empty() && path.back() != L'\\' && path.back() != L'/') path += L'\\';
        path += filename;

        CREATEFILE2_EXTENDED_PARAMETERS params{};
        params.dwSize = sizeof(params);
        params.dwFileAttributes = FILE_ATTRIBUTE_NORMAL;
        params.dwFileFlags = FILE_FLAG_WRITE_THROUGH;
        m_file = CreateFile2FromAppW(
            path.c_str(),
            FILE_APPEND_DATA | FILE_GENERIC_WRITE,
            FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
            OPEN_ALWAYS,
            &params);
        if (m_file != INVALID_HANDLE_VALUE) {
            LARGE_INTEGER zero{};
            SetFilePointerEx(m_file, zero, nullptr, FILE_END);
            WriteLine("=== BOOT SESSION START ===");
        }
    }

    void WriteLine(const char* msg) noexcept {
        if (m_file == INVALID_HANDLE_VALUE || !msg) return;
        char buf[1024];
        const ULONGLONG ms = GetTickCount64();
        const int n = std::snprintf(buf, sizeof(buf), "[%llu ms] %s\r\n",
                                    static_cast<unsigned long long>(ms), msg);
        if (n <= 0) return;
        LARGE_INTEGER zero{};
        SetFilePointerEx(m_file, zero, nullptr, FILE_END);
        DWORD written = 0;
        WriteFile(m_file, buf, static_cast<DWORD>(n), &written, nullptr);
        FlushFileBuffers(m_file);
    }

    void WriteException(const char* stage, DWORD code, void* addr) noexcept {
        char buf[256];
        std::snprintf(buf, sizeof(buf), "FATAL SEH in %s: code=0x%08lX addr=%p",
                      stage ? stage : "unknown", static_cast<unsigned long>(code), addr);
        WriteLine(buf);
    }

    // ---- Diagnostics contract (references/logging-and-diagnostics.md) ----
    // Mark progress so every fatal line says WHERE it died: XBOX_LOG_STAGE("d3d12-device");
    void SetStage(const char* stage) noexcept { m_stage = stage ? stage : "unknown"; }
    const char* Stage() const noexcept { return m_stage ? m_stage : "unknown"; }

    // Silent-failure ban: log EVERY failing HRESULT before returning/ignoring it.
    void LogHr(const char* fn, int line, long hr) noexcept {
        if (hr >= 0) return;
        char buf[256];
        std::snprintf(buf, sizeof(buf), "HR %s:%d hr=0x%08lX stage=%s",
                      fn ? fn : "?", line, static_cast<unsigned long>(hr), Stage());
        WriteLine(buf);
    }

    void Fatal(const char* what, unsigned long code) noexcept {
        char buf[256];
        std::snprintf(buf, sizeof(buf), "FATAL %s: code=0x%08lX stage=%s",
                      what ? what : "unknown", code, Stage());
        WriteLine(buf);
        Close();
    }

    // One call after BootLog::Open(): terminate / invalid-parameter / purecall /
    // allocation-failure handlers. dbghelp/minidumps are NOT loadable in AppContainer —
    // enable Device Portal crash-dump collection as the post-mortem backstop.
    void InstallCrashHandlers() noexcept {
        std::set_terminate([]() { BootLog::Get().Fatal("std::terminate (uncaught exception)", 0); std::abort(); });
        std::set_new_handler([]() { BootLog::Get().Fatal("operator new failed (out of memory)", 0); throw std::bad_alloc(); });
#if defined(_MSC_VER)
        _set_purecall_handler([]() { BootLog::Get().Fatal("purecall", 0); std::abort(); });
        _set_invalid_parameter_handler([](const wchar_t*, const wchar_t*, const wchar_t*, unsigned int, uintptr_t) {
            BootLog::Get().Fatal("invalid_parameter (CRT)", 0); std::abort();
        });
#endif
        // If the UWP API partition rejects this at link time, drop it — the handlers
        // above + the SEH catcher + Device Portal crash dumps remain the backstop.
        SetUnhandledExceptionFilter([](EXCEPTION_POINTERS* ep) -> LONG {
            BootLog::Get().WriteException(
                BootLog::Get().Stage(),
                ep && ep->ExceptionRecord ? ep->ExceptionRecord->ExceptionCode : 0,
                ep && ep->ExceptionRecord ? ep->ExceptionRecord->ExceptionAddress : nullptr);
            return EXCEPTION_CONTINUE_SEARCH;
        });
    }

    void Close() noexcept {
        if (m_file != INVALID_HANDLE_VALUE) {
            FlushFileBuffers(m_file);
            CloseHandle(m_file);
            m_file = INVALID_HANDLE_VALUE;
        }
    }

private:
    HANDLE m_file = INVALID_HANDLE_VALUE;
    const char* m_stage = "pre-main";
};

} // namespace xbox::boot

// Convenience macros — use these everywhere; they make "forgot to log" impossible.
#define XBOX_LOG_STAGE(name) ::xbox::boot::BootLog::Get().SetStage(name)
#define XLOG(msg)            ::xbox::boot::BootLog::Get().WriteLine(msg)
#define XLOG_HR(expr)        do { const long _xlog_hr_ = (long)(expr); \
                                  ::xbox::boot::BootLog::Get().LogHr(__FUNCTION__, __LINE__, _xlog_hr_); } while (0)
#endif
