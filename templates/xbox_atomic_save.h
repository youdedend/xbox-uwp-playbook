// xbox_atomic_save.h — Crash-safe 6-step UWP atomic save writer with .bak rotation, CRC32 & 2s USB retry
// Drop-in single-header for Xbox Series X|S Dev Mode (UWP). Zero external dependencies.
// Source: https://github.com/youdedend/xbox-uwp-playbook
#pragma once

#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

namespace xbox::save {

inline uint32_t Crc32(const void* data, size_t len) noexcept {
    const auto* p = static_cast<const uint8_t*>(data);
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= p[i];
        for (int b = 0; b < 8; ++b) {
            crc = (crc >> 1) ^ (0xEDB88320u & (0u - (crc & 1u)));
        }
    }
    return ~crc;
}

#if defined(_WIN32)
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <fileapifromapp.h>

// Writes [data, size) atomically to dstPath on the SAME volume:
// 1. Write to dstPath + ".tmp"
// 2. FlushFileBuffers() before CloseHandle()
// 3. Copy previous valid dstPath -> dstPath + ".bak" (best-effort)
// 4. Atomic MoveFileExW(tmp, dst, REPLACE_EXISTING | WRITE_THROUGH) with up to 2000 ms USB retry
inline bool WriteFileAtomicUwp(const std::wstring& dstPath, const void* data, size_t size) noexcept {
    const std::wstring tmpPath = dstPath + L".tmp";
    const std::wstring bakPath = dstPath + L".bak";

    CREATEFILE2_EXTENDED_PARAMETERS params{};
    params.dwSize = sizeof(params);
    params.dwFileAttributes = FILE_ATTRIBUTE_NORMAL;
    params.dwFileFlags = FILE_FLAG_WRITE_THROUGH;

    HANDLE h = CreateFile2FromAppW(tmpPath.c_str(), GENERIC_WRITE, 0, CREATE_ALWAYS, &params);
    if (h == INVALID_HANDLE_VALUE) return false;

    const auto* bytes = static_cast<const uint8_t*>(data);
    size_t remaining = size;
    while (remaining > 0) {
        const DWORD chunk = static_cast<DWORD>(remaining > 0x40000000u ? 0x40000000u : remaining);
        DWORD written = 0;
        if (!WriteFile(h, bytes, chunk, &written, nullptr) || written == 0) {
            CloseHandle(h);
            DeleteFileFromAppW(tmpPath.c_str());
            return false;
        }
        bytes += written;
        remaining -= written;
    }
    const BOOL flushed = FlushFileBuffers(h);
    CloseHandle(h);
    if (!flushed) {
        DeleteFileFromAppW(tmpPath.c_str());
        return false;
    }

    // Preserve previous good save as .bak before replacing
    CopyFileFromAppW(dstPath.c_str(), bakPath.c_str(), FALSE);

    // Retry atomic replace up to 2000 ms for transient Xbox USB sharing/access hiccups (KytyPS5 pattern)
    const ULONGLONG deadline = GetTickCount64() + 2000;
    for (;;) {
        if (MoveFileExW(tmpPath.c_str(), dstPath.c_str(),
                        MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) {
            return true;
        }
        const DWORD err = GetLastError();
        if ((err != ERROR_SHARING_VIOLATION && err != ERROR_ACCESS_DENIED) ||
            GetTickCount64() >= deadline) {
            return false;
        }
        Sleep(25);
    }
}
#endif

} // namespace xbox::save
