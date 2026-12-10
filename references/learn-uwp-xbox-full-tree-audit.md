# Full-Tree Audit: MicrosoftDocs Windows Docs Sources (2026-12-10)

> The **exhaustiveness pass** behind `learn-uwp-xbox-deep-dive.md`: instead of
> search-ranked pages, the ENTIRE official doc source trees were cloned and swept —
> `MicrosoftDocs/windows-dev-docs` (1.3 GB, `uwp/` tree) and `MicrosoftDocs/winrt-related`
> — plus **git archaeology** for the `xbox-apps` doc family Microsoft archived in
> commit `4dd15e0d` ("DocsArchive-1.0.24287.2 Auto archive content", 2024-10-16;
> content recovered at parent `233c4a1d`). Facts here supersede quotation-recovered
> versions in the deep-dive.

## 1. Coverage map

| Tree area | Files | Audit status |
|---|---|---|
| `uwp/apps-for-xbox/` (architecture, dev options, supported-tech, partner-center) | 4 | ✅ all covered in corpus |
| `uwp/xbox-apps/` (FAQ yml + archived family) | 1 live + 8 archived | ⭐ FAQ source + 3 archived docs recovered (§2) |
| `uwp/extension-sdks/uwp-limitations-on-xbox` (winrt-related) | 1 | ✅ covered (deep-dive §2.8) |
| `uwp/debug-test-perf/` (Device Portal ×3, deploy/debug, LOFS) | 5 | ⭐ NEW: §3 deploy/tooling facts |
| `uwp/launch-resume/` (reduce-memory, extended-execution, tiles, DLNA/remote) | 66 | ⭐ NEW: §3 lifecycle facts |
| `uwp/audio-video-camera/` (hevc, background-audio, playready) | 24 | ⭐ hevc covered; background-audio NEW |
| `uwp/gaming/` (input family, capture, UI-nav, e2e, platform-guide) | 113 | ⭐ capture + input NEW (§3) |
| `uwp/packaging/` (capabilities, WinAppDeployCmd, self-install) | 3 | ⭐ NEW: §3 packaging facts |
| `uwp/monetize/` (Store analytics API) | ~25 | ⬜ Store-lane only — out of Dev-Mode scope |
| `uwp/whats-new/` build diffs | 5 | ⬜ historical API deltas — low value |

## 2. ⭐ Recovered archived docs (deleted from tree, read at `233c4a1d`)

- **`system-resource-allocation.md`** (ms.date 02/08/2017, covers Xbox One **and Series X|S**) — the OFFICIAL source of the resource split (was quotation-recovered only):
  - Apps: 1 GB fg / **128 MB bg** / share of 2–4 cores / share of **45% GPU**; Games: 5 GB / 4 exclusive + 2 shared cores / full GPU.
  - **"Background mode only applies to concurrent applications, like background music players. Games will be suspended and terminated in the background."**
  - **"When running your app or game from the Visual Studio debugger, these memory constraints do not apply."** (testing trap!)
  - **DirectX matrix:** Xbox One — apps D3D11 FL **10.1**; games D3D12 FL 11.0 + D3D11 FL 10.1. **Series X|S — apps AND games: D3D11 and D3D12, FL 11.0** (apps get D3D12 on Series — refines conflict C4).
  - Over-limit ⇒ **memory allocation failures**; monitor via **`Windows.System.MemoryManager`**.
  - x64 required to develop **or** submit. Game-identity resource grant ties to ID@Xbox / Xbox Live Creators Program.
- **`known-issues.md`** (ms.date 03/29/2017) — four trap-grade facts (now FAQ Q121–Q123):
  - **Blocked ports [57344–65535]**: binding *appears to succeed* but traffic is **silently dropped**. Use port 0 or [1025–49151] (IANA-checked).
  - **Parental Controls ON ⇒ VS deploy/launch fails** (7-step sticky-permission workaround).
  - **`StorageFile.CopyAsync` encrypted→unencrypted = `0x80070005`**: package contents are encrypted on RETAIL Xbox, not in Dev Mode ⇒ "works in Dev Mode, fails after publish".
  - DLNA `KnownFolders.MediaServerDevices`: first query always empty on Xbox — subscribe `ContentsChanged`; servers trickle in ≈3 s.
- **`development-environment-setup.md`** (02/08/2017): **PIN-pair flow** = Dev Home → Home tab → Quick actions → **"Show Visual Studio pin"** (first F5); "C++ UWP tools" workload checkbox is NOT default in VS setup; auth = Universal (Unencrypted Protocol); x86 dead. (VS-version/SDK guidance is 2017-era stale — use FAQ Q113's SDK 10.0.22621+ instead.)
- Also archived (recovered on demand at `233c4a1d`): `devkit-activation.md`, `devkit-deactivation.md` (incl. **Partner Center remote deactivation of a sold console**), `getting-started.md`, `introduction-to-xbox-tools.md`, `index.md`, `multi-user-applications.md`.

## 3. NEW facts from the live tree

### Deploy & tooling
- **LOFS — loose file registration skips packaging entirely** (`loose-file-registration.md`, 07/14/2025): register an unpacked layout from a network share — Device Portal Apps Manager → **"Register from Network Share"**, or `WinAppDeployCmd registerfiles -remotedeploydir <share> -ip <IP> -pin <PIN>`, or local `Add-AppxPackage -Register <manifest>`. **Supported on Desktop and Xbox only** (SMB). Static assets hot-swap (relaunch to refresh); code changes still compile. Mapped drives unsupported — use UNC. Final validation must still use a signed package. → inner loop = seconds, no makeappx/signtool (see `build-iteration-protocol.md`).
- **`WinAppDeployCmd addcreds`** — add network-share credentials to the Xbox for LOFS registration (no VS needed for any deploy).
- **Ctrl+F5** = deploy without debugging (F5 drags the debugger into the session — which changes memory/lifecycle behavior, §below!).
- **Device Portal REST automation** (`device-portal.md`, 07/14/2025): CSRF blocks non-GET from scripts → use an **`auto-` prefixed username** (`curl -u auto-admin:pw`) to bypass CSRF, or implement cookie→X-CSRF-Token; WebSockets need `Origin == Host`. Xbox portal = HTTPS **11443** (HTTP disabled).
- **Device Portal sinks** (logging contract enrichment): **File explorer** (retrieve `LocalState` logs), **Performance** page (CPU/mem/IO/net/GPU live), **ETW logging page** (live providers by GUID, 5 trace levels, event table + CSV export), **Performance tracing** (WPR `.ETL` → WPA). Uninstall rule: **close the app before Remove** or reinstall breaks.

### Memory & lifecycle
- **2-second background deadline** (`reduce-memory-usage.md`): on Xbox, failing to drop under the new bg limit within **2 s** of `MemoryManager.AppMemoryUsageLimitChanging` ⇒ suspended/terminated. Handle `AppMemoryUsageIncreased/Decreased`; `AppMemoryUsageLevel` Low/Medium/High/OverLimit; shed XAML by nulling `Window.Content` + `GC.Collect`.
- **Lifecycle limits are DISABLED under the VS debugger** (`run-minimized-with-extended-execution.md`) — same trap class as the memory exception: always test suspension/extended-execution behavior deployed (or VS Lifecycle Events), never under F5.
- **Extended execution**: one `ExtendedExecutionSession` at a time (second ⇒ `0x8007139F`); reasons Unspecified/LocationTracking/SavingData; `ExtendedExecutionForegroundSession` = restricted caps, not Store-usable; **Xbox enters Connected Standby after 1 hour** by default (long bg jobs beware).
- **Background audio** (`background-audio.md`): `backgroundMediaPlayback` = **`uap3:Capability`** (single-process model since 1607); non-`MediaPlayer` engines (AudioGraph…) must integrate SMTC manually; stay under bg memory limits.

### Capture & input
- **Game capture IS possible** (`capture-game-…md`): system GameDVR via `AppCapture.SetAllowedAsync` + `CapturingChanged`; app-initiated recording + **historical (retroactive) capture** via `Windows.Media.AppRecording.AppRecordingManager` → file output. Requires **Windows Desktop Extensions for the UWP** reference + `AppRecordingContract 1.0` check (1709+); `appCaptureSettings` is a **rescap** capability. (Windows.Graphics.Capture stays unsupported — deep-dive C-adjacent.)
- **`Windows.Gaming.Input.UINavigationController`**: logical UI-nav abstraction over gamepads/arcade-sticks with required/optional command vocabulary — 10-foot UI navigation without per-device code. JS/web apps: **TVHelpers/TVJS** (`github.com/Microsoft/TVHelpers`) provides controller navigation for hosted/packaged web UWP.
- **Capabilities** (`app-capability-declarations.md`): `makeappx` validates and reports exactly when `runFullTrust` is missing (schema error with line/column) — let the tool tell you; `enterpriseAuthentication` needs the `uap` namespace.

## 4. Notable corrections to earlier corpus text
1. Q98 nuance: bg 128 MB applies to *concurrent* apps (bg-music class); games are suspended/terminated instead.
2. C4 refinement: on **Series X|S**, apps also get D3D12 FL 11.0 (the "D3D12-only full GPU" era claim is Xbox-One-scoped; the 45%-vs-full GPU split is the mode difference).
3. The debugger is not a valid test bed for memory limits OR lifecycle timing (two official sources).
