# GitHub Actions UWP CI First-Try-Green Playbook

Distilled from **50+ real failed `windows-latest` GitHub Actions UWP runs** across `BloodborneXbox`, `GR2TOXBOX`, `P.T.Xbox`, and `DemonSoulsXbox`. Every item below caused real CI failures and wasted runs — apply all 15 before your very first CI push so builds go green on Attempt #1.

---

## 1. Packaging, Manifest & Signing Traps (`makeappx` / `signtool` / PowerShell)

1. **Stage manifest as `AppxManifest.xml` (NEVER `Package.appxmanifest`):**
   - `makeappx pack /d <stage> /p out.msix` requires the file inside `<stage>` to be named **`AppxManifest.xml`**. Keeping the source file as `Package.appxmanifest` is fine, but copy it to `<stage>\AppxManifest.xml`.
2. **Strict `AppxManifest.xml` XML element ordering:**
   - Top-level order: `<Identity>`, `<Properties>`, `<Dependencies>`, `<Resources>`, `<Applications>`, `<Capabilities>`.
   - Inside `<Capabilities>`: `<Capability>` first, then `<uap:Capability>`, then `<rescap:Capability>` last. Wrong order fails `makeappx` schema validation.
3. **Explicitly select `\x64\` SDK tools (NEVER blind `-Recurse`):**
   - `Get-ChildItem "$sdkRoot\bin" -Recurse -Filter makeappx.exe` frequently picks `arm64` or `x86` binaries!
   - Always resolve `"$sdkRoot\bin\$sdkVersion\x64\makeappx.exe"` and `"...\x64\signtool.exe"`.
4. **Never let PowerShell pipes swallow `$LASTEXITCODE`:**
   - `& makeappx ... | Tee-Object` can mask `makeappx`'s real exit code or truncate its error output.
   - Run with `Start-Process -Wait -PassThru -RedirectStandardOutput ... -RedirectStandardError ...` (or redirect `*>&1` to a log file, check `$LASTEXITCODE`, and print the last 100 lines on failure).
5. **`signtool` `/td` trap & Publisher match:**
   - NEVER pass `/td sha256` without `/tr <timestamp-url>` — `signtool` fails with exit code 1 when `/td` is given without a timestamp server!
   - For self-signed Dev Mode packages: `signtool sign /v /fd SHA256 /f <pfx> /p <pw> <msix>`.
   - The `.pfx` Subject (`CN=...`) MUST match `AppxManifest.xml` `<Identity Publisher="CN=...">` **byte-for-byte**.
6. **Verify certificates via DER, NOT `openssl x509 -text` grep:**
   - OpenSSL 3 text formatting differs across Linux/Windows runners. Parse DER directly (PowerShell `X509Certificate2` or Python `cryptography`) when auditing a committed `.pfx`/`.cer`.
7. **Locate `dumpbin.exe` via `vswhere.exe`:**
   - Never hardcode Visual Studio paths on `windows-latest`. Use `vswhere.exe -latest -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`.

---

## 2. Compiler, Linker & Third-Party UWP Import Traps (`MSVC` / `clang-cl` / `/ZW`)

8. **Compile `/ZW` (C++/CX) files as C++17, NEVER C++20:**
   - MSVC `/ZW` (`SDL3-uwp` WinRT sources, C++/CX `uwp_main.cpp`) fails under `/std:c++20`. Set per-file or per-target `/std:c++17` on `/ZW` translation units while keeping the rest of the project C++20.
9. **Audit known third-party `WINAPI_FAMILY_APP` / `LoadLibraryA` leaks upfront:**
   - **Dear ImGui (`imgui_impl_sdl3.cpp`):** Calls desktop `ShowWindow` (`LNK2019: __imp_ShowWindow`) unless guarded with `#if !defined(WINAPI_FAMILY) || WINAPI_FAMILY == WINAPI_FAMILY_DESKTOP_APP`.
   - **Lua 5.1:** Imports `LoadLibraryA` unless compiled with **`-DLUA_ANSI`** on UWP.
   - **SDL3 HIDAPI:** Disable desktop HIDAPI (`LoadLibraryA`) on UWP builds.
   - **Networking:** Guard out `GetBestRoute` and other desktop-only `iphlpapi` calls on UWP.
10. **Always define `NOMINMAX` and `_CRT_SECURE_NO_WARNINGS` globally on Windows/UWP:**
    - Prevents `std::min`/`std::max` macro collisions and `C4996` (`getenv`, `fopen`) fatal warnings under `/WX`.
11. **C vs C++ linkage & C-stub hygiene:**
    - Put `extern "C"` on any entry point or POSIX shim symbol shared between `.c` and `.cpp` (`ds_boot_main`, `uwp_fs.c`, `vm_base`).
    - Never use `nullptr` in `.c` files (`NULL` instead); always `#include <stdint.h>` in C shims.
    - Never leave unused static helpers when `-Werror,-Wunused-function` is enabled, and verify every new test target links all required include dirs (e.g., Boost).
12. **Do NOT export `DllGetActivationFactory` / `WINRT_GetActivationFactory` from an `.exe`:**
    - Passing a `.def` file with `DllGetActivationFactory` to an `.exe` UWP app causes `lld-link: undefined symbol`. `.exe` UWP apps activate via `CoreApplication::Run(winrt::make<ViewSource>())`.
13. **Wide-string `...FromAppW` APIs:**
    - `CreateFile2FromAppW` and friends take `const wchar_t*` — keep wide helpers (`AccessModeToWStr`) distinct from narrow POSIX helpers (`AccessModeToStr`).

---

## 3. Shaders, Ninja & Local Pre-Check Traps

14. **HLSL SM 6.4 (`dxc`) has `mad()`, NOT `fma()`:**
    - `dxc -T *_6_4 -HV 2021 -WX` rejects `fma(a, b, c)` (`error: no matching function for call to 'fma'`). Use `mad(a, b, c)` or explicit `a * b + c`.
    - Pre-compile all HLSL shaders with Linux `dxc` locally BEFORE pushing to `windows-latest`.
15. **Maximize CI signal per run (`-k 0`, `sccache`, local precheck):**
    - Always run Ninja with **`-k 0`** in CI so a single run reports **EVERY** compile error at once instead of stopping at file #1 and wasting 5+ CI rounds.
    - Set `SCCACHE_DIR` in step `env:` (not broken workflow-level expressions) and cache dependencies.
    - Run a fast local precheck (`syntax_check.sh` / `local_precheck.sh` with `-Werror` + host unit tests + Linux `dxc` + grep checks) BEFORE pushing to GitHub Actions.
