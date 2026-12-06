# Zero-PC Phone-to-Xbox Diagnostic & Transfer Workflow

For developers and testers who deploy and test on **Xbox Series X|S Dev Mode without a Windows PC** (using only a phone browser + Xbox).

---

## 1. Built-In Local Wi-Fi Log Server (`http://<xbox-ip>:8080/logs`)

Instead of unplugging a USB drive after every test run, embed a ~100-line WinSock2 HTTP listener inside the Launcher and **Safe Recovery Screen**:

- **Manifest capability required:** `<Capability Name="privateNetworkClientServer" />` (and `<Capability Name="internetClient" />` if needed).
- **Zero external dependencies:** Use standard WinSock2 (`ws2_32.lib`, UWP-legal!) listening on `0.0.0.0:8080` on a background thread.
- **Endpoints:**
  - `GET /` — Tiny mobile-friendly HTML page listing every log in `LocalState\` (`*_boot.log`, `crash.log`, `threads.txt`, `loader.log`) with 1-tap **Download** buttons and live tail preview.
  - `GET /file/<name>` — Streams the exact file from `LocalState\` with `Content-Disposition: attachment` (strictly sanitize `<name>` to forbid `..`, `/`, `\`).
- **On-Screen Display:** Show the console's LAN IP (`http://192.168.x.x:8080`) + an optional rendered QR code right inside the **Launcher → Diagnostics** and **Safe Recovery** screens so the tester simply scans with their phone camera and downloads `boot.log` in 2 seconds!

---

## 2. Zero-PC Game Dump & Shader Backup Upload (Browser Receiver)

Inspired by **`BBCPrince/UWP-Spider-Launcher`** (`WifiReceiver.cs`):
- Add a `POST /upload?path=<relpath>` endpoint to the same local HTTP receiver that writes directly into `LocalState\dumps\` or `LocalState\cache\` via `CreateFile2FromAppW`.
- Lets phone-only users transfer game dumps, patches, or shader cache backups over LAN Wi-Fi without ever formatting an NTFS USB drive or running `icacls` on a PC.

---

## 3. Zero-PC Loopback Exemption via Phone SSH

Sourced from **`Pedro1234-code/DesktopMode_uwp`**:
- If an app needs `localhost` loopback on Xbox Dev Mode, open any phone SSH client (Termius / JuiceSSH / Blink):
  - **Host:** `<xbox-ip>`
  - **User:** `DevToolsUser`
  - **Password:** Visual Studio PIN shown on Xbox Dev Home
  - **Command:** `CheckNetIsolation.exe LoopbackExempt -a -n="<PackageFamilyName>"`

---

## 4. Zero-PC In-Place MSIX Updates (Never Wipe `LocalState`)

- Every repo commits ONE stable Dev Mode temporary signing `.pfx` (generated via `openssl` in CI/Linux, never random per run) + auto-increments `AppxManifest.xml` `Version` via `0.1.${{ github.run_number }}.0`.
- From a phone browser, open Xbox Device Portal (`https://<xbox-ip>:11443`), trust the `.cer` **once**, and upload every new `.msix` right on top of the old install — zero uninstalls, zero lost saves or shader caches.
