# Xbox Series X|S Dev Mode (UWP) Engineering Playbook & AI Skill

A living, hardware-verified engineering reference and AI coding-agent skill for porting **C/C++ and Rust software** (especially PS4/PS5/PS3/PC emulators, static recompilations, and D3D12/SDL3 graphical apps) to **Xbox Series X|S Developer Mode (UWP)**.

Built on top of [`marcelofrau/xbox-uwp-lab`](https://github.com/marcelofrau/xbox-uwp-lab), enriched with patterns mined from **22 shipping 2025–2026 Xbox UWP repositories**, and battle-tested on real **Xbox Series S** hardware across active ports (`BloodborneXbox`, `GR2TOXBOX`, `P.T.Xbox`, `DemonSoulsXbox`).

---

## What's Inside

| File | Purpose |
|---|---|
| [`SKILL.md`](SKILL.md) | Full AI agent skill (`xbox-uwp-lab`) — **Section 0: Zero-Crash v1 & First-Launch Pre-Flight Gate**, 5-step port recipe, hard platform limits, and **15 verified live Xbox hardware landmines**. |
| [`docs/XBOX_LANDMINES.md`](docs/XBOX_LANDMINES.md) | Standalone drop-in checklist (Gates A/B/C + 15 Rules) you can copy straight into any Xbox UWP repo's `docs/` and link from `AGENTS.md` / `CLAUDE.md`. |
| [`references/ci-uwp-failure-playbook.md`](references/ci-uwp-failure-playbook.md) | **First-Try-Green GitHub Actions UWP CI Playbook** — 15 recurring `makeappx`/`signtool`/`/ZW`/`WINAPI_FAMILY_APP`/DXC failures mined from 50+ real failed CI runs and their exact fixes. |
| [`references/xbox-console-ui-design.md`](references/xbox-console-ui-design.md) | **Game-Adaptive 10-Foot Console UI System** — Distilled from `pbakaus/impeccable` + `nextlevelbuilder/ui-ux-pro-max-skill` + shipping Xbox UWP frontends (`ThemeTokens`, TV safe margins, anti-slop bans, and per-game presets for Bloodborne, GR2, P.T., Demon's Souls, and dynamic key-art adaptation). |
| [`references/ps4-ps5-recomp-ports.md`](references/ps4-ps5-recomp-ports.md) | Real-hardware D3D12 (`SraKmd_arden` Guards G1–G15), LZ4-compressed RAM swap paging, dedicated GPU core pinning, and Mesa Dozen fixes from `KytyPS5`, `gow3_xbox`, `uncharted_xbox`, `WWHD-UWP`, and `XStation-UWP`. |
| [`references/xbox-memory-swap-and-io.md`](references/xbox-memory-swap-and-io.md) | Allocating >5,120 MiB via `xbox-swap` (`o1heap` + VEH + `FILE_FLAG_NO_BUFFERING`), native USB mouse cert quirk (`DesktopMode_uwp`), Wi-Fi folder receiver (`UWP-Spider-Launcher`), `xb-homebrew-vault`, `devmodewiki`, and `libuwp`. |
| [`references/uwp-graphics-and-middleware.md`](references/uwp-graphics-and-middleware.md) | UWP patches & build recipes for `SDL3-UWP` (`uwp-3.4.20`), `mesa-uwp` (`uwp-26.2.2`), `dawn-uwp`, `angle`, `uwp-dep`, and `xbsx2-windows-dependencies`. |
| [`references/mature-emulator-patterns.md`](references/mature-emulator-patterns.md) | Production patterns from `XBSX2`, `dolphin`, `RetroArch`, `dusklight-uwp`, and `xenia-uwp-netplay`. |
| [`references/port-recipe.md`](references/port-recipe.md) | The 5-step wrap-don't-fork UWP porting recipe. |
| [`references/devmode-limitations.md`](references/devmode-limitations.md) | Hard AppContainer, W^X JIT, memory, and API limitations on Xbox Dev Mode. |
| [`references/filesystem.md`](references/filesystem.md) | `...FromApp` APIs, `D:\DevelopmentFiles`, USB drives, and why not to use `StorageFolder`. |
| [`references/deploy.md`](references/deploy.md) | Signing & Xbox Device Portal REST API (`:11443`) deployment. |
| [`references/rust-uwp.md`](references/rust-uwp.md) | Rust-on-Xbox-UWP architecture (C++/WinRT shell + Tier 3 `staticlib`). |
| [`references/stack-inventory.md`](references/stack-inventory.md) | Reusable Xbox UWP libraries and dependency stack. |
| [`references/install-guide.md`](references/install-guide.md) | CLI Visual Studio Build Tools provisioning for UWP. |
| [`references/spikes-sdl3.md`](references/spikes-sdl3.md) & [`references/spikes-rust.md`](references/spikes-rust.md) | Minimal verification spikes to prove the toolchain before porting. |
| [`scripts/provision-uwp.cmd`](scripts/provision-uwp.cmd) | Automated Windows UWP Build Tools provisioning script. |

---

## Using This Repo With Any AI Coding Agent

1. **Direct reference:** Point any AI agent to `https://github.com/youdedend/xbox-uwp-playbook` and tell it to read `SKILL.md` and `docs/XBOX_LANDMINES.md` before writing code.
2. **Drop-in repo guardrail:** Copy `docs/XBOX_LANDMINES.md` into your project's `docs/` folder and add at the top of `AGENTS.md`:
   > **MANDATORY:** Read `docs/XBOX_LANDMINES.md` before editing any code and ensure both Zero-Crash Pre-Flight Gates and all 15 rules pass.
3. **As an Antigravity / Agent Skill:** Import this repository directory directly as the `xbox-uwp-lab` skill (`SKILL.md` + `references/` + `scripts/`).

---

## Credits & Upstream Sources

This playbook synthesizes public documentation and open-source engineering from:
[`marcelofrau/xbox-uwp-lab`](https://github.com/marcelofrau/xbox-uwp-lab), `Cosmo/KytyPS5`, `Cosmo/gow3_xbox`, `Cosmo/uncharted_xbox`, `Cosmo/xb-homebrew-vault`, `JYRS20/WWHD-UWP`, `BBCPrince/XStation-UWP`, `BBCPrince/UWP-Spider-Launcher`, `BBCPrince/xenia-uwp-netplay`, `Pedro1234-code/DesktopMode_uwp`, `XboxEmulationHub/xbox-swap`, `XboxEmulationHub/SDL3-UWP`, `XboxEmulationHub/mesa-uwp`, `XboxEmulationHub/dawn-uwp`, `XboxEmulationHub/angle`, `XboxEmulationHub/libuwp`, `XboxEmulationHub/uwp-dep`, `XboxEmulationHub/xbsx2-windows-dependencies`, `XboxEmulationHub/devmodewiki`, `XboxEmulationHub/XBSX2`, `XboxEmulationHub/dolphin`, `XboxEmulationHub/RetroArch`, and `XboxEmulationHub/dusklight-uwp`.
