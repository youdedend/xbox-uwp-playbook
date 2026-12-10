# PORT_STATE — Living Ledger for This Xbox UWP Port

> Keep this file at the repo root (or `docs/`). Every agent/human session that touches the port
> READS this first and UPDATES it last. It is the continuity contract between sessions
> (see `references/port-state-and-resume.md` in the `xbox-uwp-playbook` skill).

## 1. Identity

- **Project / upstream:** <!-- name, repo URL, upstream commit -->
- **Port class:** <!-- emulator/recomp | sdl/native | engine (Unity/Godot3/GameMaker) | dotnet | qt | webview2 | media | cli -->
- **Target consoles:** <!-- Series S floor? Series X? -->
- **Intake answers:** <!-- paste or link the PORT_CHECKLIST.md from scripts/xbox_port_intake.py -->

## 2. Stack Decisions (decided once; change only with a note here)

- **Renderer lane:** <!-- D3D11 | D3D12 (full guard list) | ANGLE | Dozen | dawn | software -->
- **Audio:** <!-- XAudio2 2.9 | redirected from WASAPI/... -->
- **UI:** <!-- ImGui | XAML | engine | Qt | WebView2 | custom -->
- **Entry point:** <!-- SDL_WinRTRunApp | IFrameworkView | XAML App | engine export -->
- **Signing:** <!-- where the ONE stable .pfx lives (repo path / CI secret) -->
- **Big storage:** <!-- LocalState | USB E:\ | D:\DevelopmentFiles | Wi-Fi upload -->
- **Port base decision:** <!-- original source | community port / recomp / homebrew URL — base survey done (Y/N), why this base; recommendations are advisory only (references/port-base-selection.md) -->
- **Build timings + caches:** <!-- full first build: __ · typical incremental: __ · link-only: __ · caches live at (build tree / SCCACHE_DIR / VCPKG_DEFAULT_BINARY_CACHE): __ — see references/build-iteration-protocol.md -->

## 3. Gate Status (tick when implemented AND verified — not when "coded")

| Gate | Status | Evidence (CI run / hardware test / commit) |
|---|---|---|
| A1 boot log line-1 + logging-contract smoke test (`references/logging-and-diagnostics.md` §5) | ☐ | |
| A2 safe WinRT entry / heap App | ☐ | |
| A3 Frame 1 before heavy init | ☐ | |
| A4 compile-time D3D12 #error | ☐ | |
| A5 startup D3D12 self-test | ☐ | |
| A6 CI import audit | ☐ | |
| A7 stable .pfx + auto-version | ☐ | |
| B1 leaf-first CreateDirectories | ☐ | |
| B2 W^X helper (or WAIVED: no JIT) | ☐ | |
| B3 5,120 MiB clamp (or WAIVED) | ☐ | |
| B4 renderer guard set (D3D12 list or D3D11 set) | ☐ | |
| B5 zero I/O under mutexes | ☐ | |
| B6 D:\DevelopmentFiles + USB scan | ☐ | |
| C1–C4 CI first-try-green items | ☐ | |

## 4. Landmine Mitigations Applied

<!-- One line per rule from docs/XBOX_LANDMINES.md that this port has handled:
     "#28 BackRequested registered in App.cpp (commit abc123)" -->

## 5. Open Problems

<!-- Newest first. Include the EXACT HRESULT/NTSTATUS/log line, reproduction, and suspected rule. -->

## 6. Hardware Test Log

<!-- Date · console (S/X) · build version · what was tested · result -->

## 7. Next Steps

<!-- Ordered, small, verifiable. The next session starts here. -->
