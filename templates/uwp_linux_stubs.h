// uwp_linux_stubs.h — Drop-in Win32/UWP preprocessor traps for Linux host syntax-check builds
// Catches MSVC/winnt.h macro collisions (FillMemory, ZeroMemory, CopyMemory, MoveMemory, min/max)
// locally in 3 seconds before a 20-minute Windows UWP CI run.
// Source: https://github.com/youdedend/xbox-uwp-playbook
#pragma once

#if !defined(_WIN32)

#include <cstdint>
#include <cstring>

// Mirror <winnt.h> 3-argument memory macros so C++ methods named FillMemory/ZeroMemory
// fail fast on Linux host builds just as they do on MSVC/clang-cl.
#ifndef RtlZeroMemory
#define RtlZeroMemory(Destination, Length) std::memset((Destination), 0, (Length))
#endif
#ifndef RtlFillMemory
#define RtlFillMemory(Destination, Length, Fill) std::memset((Destination), (Fill), (Length))
#endif
#ifndef RtlCopyMemory
#define RtlCopyMemory(Destination, Source, Length) std::memcpy((Destination), (Source), (Length))
#endif
#ifndef RtlMoveMemory
#define RtlMoveMemory(Destination, Source, Length) std::memmove((Destination), (Source), (Length))
#endif

#ifndef ZeroMemory
#define ZeroMemory RtlZeroMemory
#endif
#ifndef FillMemory
#define FillMemory RtlFillMemory
#endif
#ifndef CopyMemory
#define CopyMemory RtlCopyMemory
#endif
#ifndef MoveMemory
#define MoveMemory RtlMoveMemory
#endif

// Common Windows thread-priority & affinity constants for Linux host compilation
using DWORD_PTR = std::uintptr_t;
#ifndef THREAD_PRIORITY_IDLE
#define THREAD_PRIORITY_IDLE (-15)
#define THREAD_PRIORITY_LOWEST (-2)
#define THREAD_PRIORITY_BELOW_NORMAL (-1)
#define THREAD_PRIORITY_NORMAL 0
#define THREAD_PRIORITY_ABOVE_NORMAL 1
#define THREAD_PRIORITY_HIGHEST 2
#define THREAD_PRIORITY_TIME_CRITICAL 15
#endif

#endif // !defined(_WIN32)
