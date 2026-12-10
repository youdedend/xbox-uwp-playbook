# Community & External Resources — Curated Map

The canonical external references behind this playbook, curated from the Xbox UWP homebrew community's `#uwp-resources` and `#getting-started` channels (thanks **SternXD** and **DanPi42**) plus our own source list. Each entry says what it's good for and where it plugs into this playbook. Links outside `github.com` were transcribed from the community channels on 2026-12-10; GitHub-hosted ones were verified live that day.

---

## 0. Microsoft Learn Corpus — Deep-Research Digest

- **`references/learn-uwp-xbox-deep-dive.md`** — 2026-12-10 deep pass over the `learn.microsoft.com` "uwp xbox" corpus (walked via `?skip=N` pagination + phrase searches): official resource budgets (App 1 GB/128 MB bg/45% GPU vs Game 5 GB/4+2 cores/full GPU), the `hevcPlayback` 3.25 GB media tier, the full unsupported-API table (incl. official `broadFileSystemAccess`/FolderPicker/HID statements), `0x87e10008` deploy fix, PlayReady-only DRM, SUA/MUA user models, the official WebView2-on-Xbox DevTools recipe, vcpkg UWP triplets, and 5 documented **docs-vs-reality conflicts** (C1–C5) resolved against our hardware landmines. Start here before quoting any Learn page.
- **[Remote debugging XBOX WebView2 WinUI 2 (UWP) apps](https://learn.microsoft.com/en-us/microsoft-edge/webview2/how-to/remote-debugging-xbox)** (`MicrosoftDocs/edge-developer`) — the only way to get DevTools into a store-signed WebView2 UWP app on Xbox: Device Portal root cert + `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--enable-features=msEdgeDevToolsWdpRemoteDebugging` + `edge://inspect`.
- **[vcpkg — UWP platform](https://learn.microsoft.com/en-us/vcpkg/users/platforms/uwp)** (`MicrosoftDocs/vcpkg-docs`) — official `x64-uwp` triplets, `WINAPI_FAMILY_APP`/`_WIN32_WINNT=0x0A00` defines, `cppwinrt` port guidance (how-to in FAQ Q114).
- **[South Ridge / UWP Experiences samples](https://aka.ms/UWPapps)** — Microsoft's media-playback sample app for desktop/mobile/Xbox (from the App Dev on Xbox series) — starting point for the media lane.
- **[Port from DirectX 9 to UWP](https://learn.microsoft.com/en-us/windows/uwp/gaming/porting-your-directx-9-game-to-windows-store)** — Microsoft's DX9→DX11/UWP porting walkthroughs for legacy game sources.

## 0b. Port-Base Survey Catalogs (find every version of a game before choosing a base)

- **[Native Ports — console games running natively on PC](https://ports.matheusbrauna.com.br/)** — 642 unofficial source-level/recompilation ports with declared project status, filterable by source console (Xbox 360: 217 · Xbox: 66 · PS2: 60 · PS3: 42 · N64: 48 · Switch: 41…) and game. The primary survey for "does a better base exist?" (advisory framework: `references/port-base-selection.md`).
- **[PCGamingWiki](https://www.pcgamingwiki.com/)** — per-game engine, renderer API, and version landscape.
- **GitHub topics** — [`recomp`](https://github.com/topics/recomp), [`source-port`](https://github.com/topics/source-port), [`decompilation`](https://github.com/topics/decompilation) — community ports/reimplementations.
- **Homebrew databases** — Switch homebrew app stores/DBs, [VitaDB](https://vitadb.rinnegatamante.it/), [GameBrew](https://www.gamebrew.org/) — weak-hardware ports prove memory/no-JIT discipline.

## 1. Official Microsoft Documentation (windows-dev-docs)

The Xbox UWP conceptual docs live in [`MicrosoftDocs/windows-dev-docs`](https://github.com/MicrosoftDocs/windows-dev-docs) under `uwp/` (the older `uwp`-branch link `.../directx-and-uwp-on-xbox-one-/index.md` circulated in the community has been merged/moved — use the tree below):

| Doc | Path in repo | What it's good for |
|---|---|---|
| Application architecture for Xbox | [`uwp/apps-for-xbox/application-architecture.md`](https://github.com/MicrosoftDocs/windows-dev-docs/blob/main/uwp/apps-for-xbox/application-architecture.md) | Conceptual UWP-on-Xbox overview (successor of the classic *DirectX and UWP on Xbox One* page) |
| Development options | [`uwp/apps-for-xbox/development-options.md`](https://github.com/MicrosoftDocs/windows-dev-docs/blob/main/uwp/apps-for-xbox/development-options.md) | Dev Mode vs managed partner options |
| Partner Center / Xbox | [`uwp/apps-for-xbox/partner-center-xbox.md`](https://github.com/MicrosoftDocs/windows-dev-docs/blob/main/uwp/apps-for-xbox/partner-center-xbox.md) | Registration & publishing reality (see FAQ Q3/Q7) |
| Supported technologies | [`uwp/apps-for-xbox/supported-technologies.md`](https://github.com/MicrosoftDocs/windows-dev-docs/blob/main/uwp/apps-for-xbox/supported-technologies.md) | Which UWP APIs/features are available on Xbox |
| Xbox apps FAQ | [`uwp/xbox-apps/frequently-asked-questions.yml`](https://github.com/MicrosoftDocs/windows-dev-docs/blob/main/uwp/xbox-apps/frequently-asked-questions.yml) | Official answers to recurring Xbox UWP questions |
| **System resources for UWP apps and games on Xbox One** | [learn.microsoft.com (previous-versions)](https://learn.microsoft.com/en-us/previous-versions/windows/uwp/launch-resume/system-resources-for-uwp-apps-and-games) | **The** official App Mode vs Game Mode resource split (memory/CPU/GPU shares) — pairs with landmine #33 and FAQ Q5/Q13 |
| App capability declarations | [`uwp/packaging/app-capability-declarations.md`](https://github.com/MicrosoftDocs/windows-dev-docs/blob/main/uwp/packaging/app-capability-declarations.md) ([learn](https://learn.microsoft.com/en-us/windows/uwp/packaging/app-capability-declarations)) | Authoritative capability list for manifests — pairs with `references/xbox-networking.md` §1 |
| Handle URI activation | [`hub/apps/develop/launch/handle-uri-activation.md`](https://github.com/MicrosoftDocs/windows-dev-docs/blob/main/hub/apps/develop/launch/handle-uri-activation.md) ([learn](https://learn.microsoft.com/en-us/windows/apps/develop/launch/handle-uri-activation)) | Protocol activation for CLI-tool argument passing (`port-class-matrix.md` §5.8) |

## 2. Blogs

- **walbourn — [DirectX and UWP on Xbox One](https://walbourn.github.io/directx-and-uwp-on-xbox-one/)** (Chuck Walbourn, MSFT DirectX team; updated through Nov 2025 with Series X|S specifics). Covers the Direct3D-on-UWP Xbox story end-to-end, including the Fall Creators Update (2017) change that lets Dev Mode UWP apps run full-screen exclusive. The single best "how does DirectX actually work on Xbox UWP" narrative.
- **DirectX and UWP on Xbox Series X|S** (same blog, newer companion post referenced above) — Series-specific deltas.

## 3. Samples & Libraries

- **[`microsoft/Xbox-ATG-Samples`](https://github.com/microsoft/Xbox-ATG-Samples)** *(verified)* — Xbox Advanced Technology Group samples for both the GDK and **UWP for Xbox One/Windows 10**. The authoritative source for PLM deferral, input, and display patterns (`references/xbox-input-haptics-plm.md` cites the Suspending 5-second deferral pattern from here).
- **[`microsoft/DirectXTK12`](https://github.com/microsoft/DirectXTK12)** *(verified)* + its **[DeviceResources wiki](https://github.com/microsoft/DirectXTK12/wiki/DeviceResources)** — helper classes for DirectX 12 in C++; `DeviceResources` is the reference swapchain/`CoreWindow`/HDR setup pattern (`references/xbox-hdr-vrr-framepacing.md`), and the kit's gamepad helpers back the radial-deadzone pattern (`references/xbox-input-haptics-plm.md`).

## 4. Community Knowledge Bases (wiki.sternx.dev)

- **[UWP for DirectX 12 game developers (wiki)](https://wiki.sternx.dev/uwp-for-directx12-game-developers-(wiki))** — community-maintained resource hub for UWP/DX12 development (SternXD / nexustools).
- **[Installing Visual Studio 2022: UWP Development (Xbox)](https://wiki.sternx.dev/docs/helpful-links/visual-studio-2022-uwp-setup-(xedit))** — complete VS2022 Community install/config guide for Xbox UWP; pairs with `references/install-guide.md` (CLI provisioning) for the GUI-side setup.

## 5. Concrete Build Recipes (verified against the repo)

### Xenia Canary UWP (SirMangler) — emulator-lane worked example
Community recipe from `#getting-started` (SternXD, 2025-08-03), repo structure verified 2026-12-10:

1. `git clone -b canary_experimental --recursive https://github.com/SirMangler/xenia` *(branch exists; root has `xb`, `premake5.lua`, `xenia-canary-uwp/`)*
2. `./xb devenv` then `./xb premake`
3. Add the **`xenia-canary-uwp`** project to the generated `.sln`, set it as startup project
4. Remove `file_table_win.cc` from the build, compile the **whole** solution (not per-project)
5. VS2022 fixups from the original post: retarget the `third_party/zstd/build/VS2019/zstd.vcxproj` project to the installed VS toolset and fix the zstd/zarchive reference lists (exact file edits are in the pinned `#getting-started` post)
6. Select **Release | x64** and build via *Create App Packages*

The `xenia-canary-uwp/` shell (`App.cpp`, `Package.appxmanifest`, `WinRTKeyboard.cpp`, `surface_uwp.cpp`) is a textbook **wrap-don't-fork** UWP shell (`references/port-recipe.md`) — worth reading as a reference implementation. Related lane precedents: `xenia-uwp-netplay`, `mature-emulator-patterns.md`.

## 6. Human Skill Tracks (recommended by the community)

The `#getting-started` channel pins two fundamentals tracks with explicit advice: *learn the craft rather than delegating everything to an AI* — which makes the human a better reviewer of AI port work:

- **CppCon 2023 — Back To Basics** (YouTube playlist) — modern C++ fundamentals "the correct way".
- **Learn Assembly for Beginners [x86-64]** (YouTube playlist) — the machine-level grounding that pays off in JIT/dynarec and recomp ports (the `w^x` lane, `rules.json` group `wx`).

*(Playlist URLs are long; search YouTube by title, or grab the pinned links from `#getting-started`.)*

---

## Where each resource plugs into the playbook

| Resource | Playbook hook |
|---|---|
| System resources doc | FAQ Q5/Q13, landmine #33, `SKILL.md` §2 memory split |
| Capability declarations | `references/xbox-networking.md` §1, manifest work in `postprocess_unity_manifest.py` |
| URI activation | `port-class-matrix.md` §5.8 (CLI tools), FAQ Q12 |
| walbourn DirectX/UWP posts | `SKILL.md` §2/§4 graphics reality, FAQ §5 |
| Xbox-ATG-Samples | `xbox-input-haptics-plm.md`, `xbox-hdr-vrr-framepacing.md` |
| DirectXTK12 DeviceResources | `xbox-hdr-vrr-framepacing.md`, `xbox-console-ui-design.md` |
| wiki.sternx.dev VS2022 setup | `references/install-guide.md` |
| SirMangler Xenia recipe | this doc §5, `mature-emulator-patterns.md` |
