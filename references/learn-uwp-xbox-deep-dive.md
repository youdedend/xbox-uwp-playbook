# Deep Research: Microsoft Learn "uwp xbox" Corpus (2026-12-10)

A deep-read digest of the Microsoft Learn UWP-on-Xbox documentation set (the `learn.microsoft.com` search for "uwp xbox" and its top-ranked pages), extracted for this playbook. Every fact is attributed to its page with the page's own **last-updated** date where shown — much of this corpus is 2021–2022 vintage and must be read against our live-hardware evidence (the 70 landmines).

**Research method (search pagination note):** the Learn search UI paginates client-side — `?page=2` returns the same first page and the RSS endpoint is shallow. The productive routes are: (1) `fetch_page` deep-reads of each doc page (with chunk paging), (2) targeted phrase searches per sub-topic, (3) the docs' own GitHub sources which are fully cloneable — [`MicrosoftDocs/windows-dev-docs`](https://github.com/MicrosoftDocs/windows-dev-docs) (`uwp/apps-for-xbox/*`) and [`MicrosoftDocs/winrt-related`](https://github.com/MicrosoftDocs/winrt-related) (`uwp-limitations-on-xbox.md`) — the exhaustiveness path.

---

## 1. Page Inventory (read in this pass)

| Page | Last updated | Value |
|---|---|---|
| [UWP features not supported on Xbox](https://learn.microsoft.com/en-us/uwp/extension-sdks/uwp-limitations-on-xbox) | 2021-05-18 | ★★★ full unsupported-API table |
| [System resources for UWP apps and games on Xbox One](https://learn.microsoft.com/en-us/previous-versions/windows/uwp/launch-resume/system-resources-for-uwp-apps-and-games) | archived | ★★★ official App/Game-mode numbers (page itself 404s to fetchers; content recovered via quotations) |
| [4K video playback for UWP apps on Xbox (HEVC)](https://learn.microsoft.com/en-us/windows/uwp/audio-video-camera/hevc-xbox) | 2026-05-15 | ★★★ `hevcPlayback` capability & memory lane |
| [Xbox Media Application Architecture](https://learn.microsoft.com/en-us/windows/uwp/apps-for-xbox/application-architecture) | 2022-10-24 | ★★ app models, SUA/MUA, background audio |
| [Supported technologies on Xbox](https://learn.microsoft.com/en-us/windows/uwp/apps-for-xbox/supported-technologies) | 2022-10-24 | ★★ codecs/streaming/DRM matrix |
| [Xbox Media App Development Options](https://learn.microsoft.com/en-us/windows/uwp/apps-for-xbox/development-options) | 2022-10-24 | ★★ VS versions, CLI packaging, sideload |
| [FAQ — UWP applications (Xbox)](https://learn.microsoft.com/en-us/windows/uwp/xbox-apps/frequently-asked-questions) | 2026-01-14 | ★★ deploy errors, mode detection |
| [Game technologies for UWP apps](https://learn.microsoft.com/en-us/windows/uwp/gaming/game-development-platform-guide) | 2022-10-20 | ★ templates, input, Live/ID@Xbox |
| Microsoft Q&A — UWP deprecation/Unreal threads | 2025 | ★ Store-status confirmations |

## 2. NEW Official Facts (not previously in the corpus)

1. **Official resource split** (system-resources doc): **App Mode** = 1 GB foreground memory (**128 MB background**), share of 2–4 CPU cores, share of **45% of the GPU**. **Game Mode** = 5 GB RAM, **4 exclusive + 2 shared CPU cores**, full GPU cycles, **D3D12 at Hardware FL 11.0**. (Unity staff confirmed on the Unity forums: the full-GPU grant "only applies if you are using both Game Mode AND DirectX 12 … performance with DirectX 11 is going to be severely limited" — treat as an era-specific claim and **verify on Series hardware** before designing a D3D11 lane around it.)
2. **`hevcPlayback` capability is a third memory tier** (hevc-xbox, updated 2026): enabling 4K/HEVC playback allocates **3.25 GB** ("2 GB more than apps without 4K"), but the app **can no longer run simultaneously with games** (game launch suspends/closes it, and vice-versa) and must choose between **background music** and 4K video. Media ports should weigh this explicitly.
3. **Xbox-only memory telemetry**: `appMemory` (heap) + **`extendedMemory` (graphics partition info on Series S|X)** properties exist for HEVC-enabled apps (hevc-xbox) — a rare official UMA-visibility API (complements landmine #47's instrumentation advice).
4. **4K/HDR display plumbing** (hevc-xbox): switch modes with `HdmiDisplayInformation.GetSupportedDisplayModes` / `RequestSetCurrentDisplayModeAsync`; SDR↔HDR conversions are automatic in the pipe; **return to the default (SDR) mode after playback** or UI text colors break; automatic 3:2 pulldown means **always use 60 Hz modes for media — 120 Hz is not supported for media playback**; for custom media sources set `MF_MT_DECODER_USE_MAX_RESOLUTION=TRUE` and `MF_MT_DECODER_MAX_DPB_COUNT=3`.
5. **HEVC/4K/HDCP detection API**: `ProtectionCapabilities.IsTypeSupported(..., "com.microsoft.playready.hardware")` with feature strings (decode-res, display-res, bpc, hdr=1, hdcp=2). Queries return `NotSupported` on the original Xbox One (software decode only); `Probably` on One S and later depending on the connected display.
6. **DRM reality** (supported-technologies): **PlayReady is the only supported DRM on Xbox** — no Widevine, no FairPlay. Streaming: MPEG-DASH recommended, HLS, Smooth Streaming (inbox only); MSE via the original WebView. Codecs: H264 1080p60 High; **HEVC 4K60 Main/Main10 on all consoles except the original Xbox One**; VP9 4K60 Profile 2 on One X and Series; VC1/MPEG2/MPEG4 1080p60.
7. **User models: SUA vs MUA** (application-architecture): Single-User Apps relaunch on account switch with per-user data; Multi-User Apps run under a generic account with shared data and survive account switches. Choose deliberately for launcher-class apps.
8. **Unsupported feature areas on Xbox** (limitations page — the whole table): `broadFileSystemAccess`, **FolderPicker** (official backing for landmine #19!), **HumanInterfaceDevice APIs** (backing for the mouse caveat), Bluetooth, WiFi/WiFiDirect APIs, NFC/proximity, OCR, printing, POS, radios, SMS/VOIP/phone, **roaming settings (never sync)**, **tile/badge notifications + `SecondaryTile`**, toasts (3 lines of text + AppLogoOverride only), Share contract, Casting/**DialProtocol**, AppCapture, **Windows.Graphics.Capture**, CachedFileUpdater, DragDrop, Inking, LockScreen, NetworkUsage/connectivity-info APIs, AccountSettingsPane, DevicePicker, 3D printing, AllJoyn, Holographic, Perception, Word breaker, Chat send/receive, Cortana `VoiceCommands`, key-credential APIs, `FolderLauncherOptions`/`LauncherUIOptions`, `UserProfilePersonalizationSettings`, Photo import, Kinect skeletal tracking (IR/depth/color streams are OK). All APIs are callable and **fail gracefully**.
9. **Deploy diagnostics** (FAQ): `0x87e10008` = **no user signed in** (sign in and redeploy). VS must use **Universal (Unencrypted Protocol)** authentication in Debug → Authentication dropdown. Ping the console; wired networking recommended for deploy speed.
10. **Mouse mode is enabled by default** on Xbox UWP (cursor ships in your app unless disabled — pairs with the Xbox design guidance "turn off mouse mode, draw on edges, disable scaling") and apps auto-scale to **200%** (backing for landmine #35).
11. **Package version 4th component is rewritten by Xbox** (device-specific revision, e.g. `1.0.0.0` shows as `1.0.0.6`) — identify your build with the first three components; our `0.1.${run}.0` scheme is compatible (revision lands as 0 → rewritten).
12. **x86 UWP is dead on Xbox**: "Xbox no longer supports x86 app development or x86 app submissions to the store" (FAQ) — x64 only.
13. **WindowsDevicePortalWrapper** (GitHub): the official-ish library for automating Device Portal tasks (deploy/launch) with `XboxWdpDriver.exe` sample — a prebuilt alternative to `scripts/xbox_deploy.py` for .NET shops.
14. **VS version guidance** (development-options): VS2017 is the only version with full JS debugging for the **original WebView**; XAML/MF/DX apps can use any VS 2017+. CLI packaging via the MSIX manual-packaging docs; Azure Pipelines auto-build via `auto-build-package-uwp-apps`; manual sideload via the **Device Portal Home tab**.
15. **Background audio pattern** (application-architecture): play via C# `MediaPlayer` bridged through `WebView.AddWebAllowedObject` — the WebView's memory can then be disposed when backgrounded (the WebView itself cannot); integrate SMTC for Guide/media-remote control.
16. **TVHelpers / TVJS** (supported-technologies/FAQ): Microsoft's JS/XAML samples for TV UX (controller auto-navigation, media playback, search) — still a useful 10-foot reference even for native UIs.

## 3. Docs-vs-Reality Conflicts (read BOTH sides before acting)

| # | Official doc says | Live evidence says | Resolution |
|---|---|---|---|
| C1 | `broadFileSystemAccess` **is not supported on Xbox** (limitations page) | Shipping Dev Mode ports read `E:\`/`D:\DevelopmentFiles` daily via `...FromApp` APIs + `removableStorage` (filesystem.md, landmines #31) | **RemovableStorage + `...FromApp` is the demonstrated path.** Do not rely on `broadFileSystemAccess` for Xbox access; its desktop semantics don't apply. Keep declaring `removableStorage`; treat any `broadFileSystemAccess` mention in this playbook as desktop-parity only. |
| C2 | "WebView2 is **not yet** supported on Xbox" (application-architecture, 2022) | WebView2 UWP shells ship (`Cartridge`), with the gamepad caveat (landmine #36, `WebView2Feedback#4366`) | The doc is stale; **WebView2 works** with the native gamepad bridge. The original WebView(1) still exists and is the documented media-app path. |
| C3 | `DialProtocol`/Casting **unsupported** (limitations page) vs "DIAL allows secondary devices to launch content" (application-architecture) | — | The two official pages contradict each other; treat DIAL as **verify on hardware** and prefer LAN/QR handoff (`phone-to-xbox-workflow.md`). |
| C4 | Full GPU cycles with Game Mode + **D3D12**; "DX11 severely limited" (Unity staff, 2022, Xbox One S context) | Series-era engine-managed D3D11 ports run fine in practice | Era- and model-specific; **verify GPU budget for the D3D11 lane on Series S** before finalizing the backend decision tree for GPU-heavy ports. |
| C5 | HumanInterfaceDevice APIs unsupported (limitations page) | `DesktopMode_uwp` drives native USB mouse with Microsoft's CN cert (SKILL §2) | HID is unsupported for normal certs; the MS-CN path exists but is partner-locked. Gamepad-first remains the rule. |

## 4. What Changed in the Playbook From This Pass

- `SKILL.md` §3 + `references/filesystem.md`: `broadFileSystemAccess` re-scoped to desktop-parity (C1).
- `references/faq.md`: new Q98–Q106 (resource split & 128 MB background tier, `hevcPlayback` 3.25 GB lane, unsupported-API table pointer, `0x87e10008`, PlayReady-only DRM, SUA/MUA, revision-digit, x86-only, mouse-mode default).
- `references/port-class-matrix.md` §5.7 media lane: `hevcPlayback` trade-offs, display-mode switching, codec/DRM matrix, 120 Hz media ban.
- `references/community-resources.md`: Learn-corpus entry (this digest + the limitations page).
