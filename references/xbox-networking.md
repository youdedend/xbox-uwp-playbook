# Networking on Xbox Dev Mode (UWP / AppContainer)

Everything the playbook knows about networking, consolidated. Sources: `references/devmode-limitations.md`, `references/phone-to-xbox-workflow.md`, `references/deploy.md`, landmines #36/#49, and the shipping precedents (`UWP-Spider-Launcher`, `XStation-UWP`, `xb-homebrew-vault`, `xenia-uwp-netplay`, `Tiramisu`).

---

## 1. Manifest Capabilities — Pick the Right Ones

| Direction | Capability | Notes |
|---|---|---|
| Outbound client (HTTP/WS/TCP/UDP to internet or LAN) | `<Capability Name="internetClient" />` | The default for most ports (game updates, GitHub updater, telemetry) |
| Inbound server on the LAN | `<Capability Name="internetClientServer" />` **and/or** `<Capability Name="privateNetworkClientServer" />` | Required for the Wi-Fi log server, browser upload receiver, and any phone-to-Xbox workflow |
| LAN peer-to-peer / LAN multiplayer | `privateNetworkClientServer` (+ `internetClient` if peers can be off-LAN) | Direct sockets work in AppContainer |
| Loopback (`127.0.0.1` / `localhost`) | **Blocked by default** — see §2 | Only needed by dev tooling (e.g. debugger bridges) |

All of these are plain `<Capability>` elements (no `rescap` needed). The intake (`scripts/xbox_port_intake.py`) flags the networking lane automatically (`port-intake.md` Q11). Authoritative capability list: Microsoft's [app capability declarations](https://github.com/MicrosoftDocs/windows-dev-docs/blob/main/uwp/packaging/app-capability-declarations.md) (`references/community-resources.md` §1).

> **BLOCKED PORT RANGE (official known-issues, FAQ Q121):** UWP apps on Xbox cannot bind
> ports **[57344–65535]** — the bind *appears to succeed* but traffic is **silently
> dropped**. Bind **port 0** (let the system choose) or use **[1025–49151]** while
> checking the IANA registry for conflicts.

## 2. Loopback Is Blocked in AppContainer

`127.0.0.1`/`localhost` traffic is filtered for UWP packages on Xbox. The proven exemption (from `xb-homebrew-vault`, `references/devmode-limitations.md`):

```
CheckNetIsolation.exe LoopbackExempt -a -n="<Package Family Name>"
```

Run it from the Xbox SSH shell (`DevToolsUser` + your Visual Studio PIN — see `references/phone-to-xbox-workflow.md` "phone SSH"). Get the PFN from `GetPackageFamilyName()` in-app (log it at boot) or from `Get-AppxPackage` output. The exemption does not persist across OS updates — re-apply after console updates.

## 3. LAN Patterns That Work (Shipping Precedents)

| Pattern | Port(s) | Precedent |
|---|---|---|
| Device Portal REST deploy | `11443` (HTTPS — **not** `10343`) | `scripts/xbox_deploy.py`, `references/deploy.md` |
| Wi-Fi log server (phone-readable `http://<xbox-ip>:8080/logs`) | `8080` | `templates/xbox_wifi_log_server.h`, `references/phone-to-xbox-workflow.md` |
| Out-of-band TCP log sidecar (XRay) | `9000–9009` | `xb-homebrew-vault` |
| Browser folder/dump upload receiver (WebSocket + HTTP) | any free LAN port | `UWP-Spider-Launcher`, `XStation-UWP` — the "zero-USB" transfer lane |
| On-console GitHub updater + phone QR handoff | LAN port + GitHub HTTPS | `Tiramisu` (landmine #49) |

Inbound LAN servers **do work** in AppContainer with `internetClientServer`/`privateNetworkClientServer` — the phone-upload receivers above are all shipping proof. No router configuration is needed as long as phone and Xbox are on the same LAN.

## 4. Peer-to-Peer & LAN Multiplayer

- **Direct TCP/UDP sockets** between the Xbox and other LAN devices work with `privateNetworkClientServer` (`xenia-uwp-netplay` ships LAN netplay this way).
- **Xbox Live multiplayer services** are not available to Dev Mode sideloaded UWP — design LAN/direct-socket multiplayer, not Live-session multiplayer.
- **NAT:** the Xbox sits behind home NAT like any console; for off-LAN play, use relay/STUN-style traversal in your own netcode and expect symmetric-NAT users to need a relay.
- **UDP broadcast/discovery:** works on the LAN in the shipping precedents' environments, but treat broadcast reliability on Xbox as **verify-on-hardware** per title; a fallback of "enter the Xbox IP shown on screen" is the robust pattern.

## 5. Internet Client Notes

- Outbound HTTPS from C/C++: WinSock works; for TLS use a packaged library (e.g. `schannel`-backed curl from `uwp-dep`/`xbsx2-windows-dependencies`) — do not assume desktop OpenSSL loads unmodified (AppContainer: landmines #45, #48).
- **Device Portal's cert is self-signed** — pin/trust accordingly when automating deploys (`xbox_deploy.py` handles it).
- GitHub updater pattern: download `.msix` + `.cer` to `LocalState\update\`, never auto-install silently — show the phone QR handoff (landmine #49).
- `WebView2` shells: network stack is Chromium's, but **gamepad input never reaches JS** (landmine #36) and there is no Node API — bridge to native code via `postMessage`.

## 6. When NOT to Use the Network

- **Saves/caches:** local-first (atomic saves, `LocalState` + USB — landmines #15/#31/#63); the network is a transfer lane, not a storage lane.
- **Startup:** nothing network-related before Frame 1 (Gate A #3) — resolve/log connectivity after the activation watchdog is satisfied.
- **Logging in the hot path:** ship logs to the LAN asynchronously (the Wi-Fi log server reads files; it never blocks the game — landmines #63/#66).
