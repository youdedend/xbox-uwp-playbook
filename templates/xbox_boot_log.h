// xbox_boot_log.h — Line-1 write-through LocalState boot log + leaf-first CreateDirectories + SEH catcher
// Drop-in single-header for Xbox Series X|S Dev Mode (UWP). Zero external dependencies.
// Source: https://github.com/youdedend/xbox-uwp-playbook
#pragma once

#include <cstdint>
#include <cstdio>
#include <cstring>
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

    void Close() noexcept {
        if (m_file != INVALID_HANDLE_VALUE) {
            FlushFileBuffers(m_file);
            CloseHandle(m_file);
            m_file = INVALID_HANDLE_VALUE;
        }
    }

private:
    HANDLE m_file = INVALID_HANDLE_VALUE;
};

} // namespace xbox::boot
#endif
