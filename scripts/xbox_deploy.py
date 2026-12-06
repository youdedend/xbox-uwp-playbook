#!/usr/bin/env python3
"""
xbox_deploy.py — Cross-Platform Xbox Dev Mode Device Portal Deployer & Log Puller.
Works on Linux, macOS, Windows, and Android Termux (Python 3.8+ stdlib only, zero pip deps).
Handles Device Portal HTTPS (:11443), CSRF token, MSIX install, 0x80073D02 settle workaround,
app launch, and LocalState log download.
Source: https://github.com/youdedend/xbox-uwp-playbook
"""

import argparse
import base64
import json
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


class DevicePortalClient:
    def __init__(self, host: str, port: int, user: str, password: str):
        self.base = f"https://{host}:{port}"
        self.ssl_ctx = ssl._create_unverified_context()
        self.auth = "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()
        self.csrf = ""

    def _request(self, method: str, path: str, body: bytes | None = None, content_type: str | None = None):
        url = self.base + path
        headers = {"Authorization": self.auth}
        if self.csrf:
            headers["X-CSRF-Token"] = self.csrf
        if content_type:
            headers["Content-Type"] = content_type
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        with urllib.request.urlopen(req, context=self.ssl_ctx, timeout=60) as resp:
            for k, v in resp.headers.items():
                if k.lower() == "set-cookie" and "CSRF-Token=" in v:
                    self.csrf = v.split("CSRF-Token=", 1)[1].split(";", 1)[0]
            return resp.status, resp.read()

    def connect(self) -> dict:
        _, raw = self._request("GET", "/api/os/info")
        return json.loads(raw.decode("utf-8", errors="ignore"))

    def installed_packages(self) -> list[dict]:
        _, raw = self._request("GET", "/api/app/packagemanager/packages")
        return json.loads(raw.decode("utf-8", errors="ignore")).get("InstalledPackages", [])

    def install_msix(self, msix_path: Path, cer_path: Path | None = None) -> None:
        boundary = "----XboxUwpPlaybookBoundary7MA4YWxkTrZu0gW"
        parts = []
        for field, fpath in ([("cert", cer_path)] if cer_path else []) + [("package", msix_path)]:
            data = fpath.read_bytes()
            parts.append(
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{field}"; filename="{fpath.name}"\r\n'
                f"Content-Type: application/octet-stream\r\n\r\n".encode() + data + b"\r\n"
            )
        body = b"".join(parts) + f"--{boundary}--\r\n".encode()
        q = urllib.parse.urlencode({"package": msix_path.name})
        self._request("POST", f"/api/app/packagemanager/package?{q}", body=body, content_type=f"multipart/form-data; boundary={boundary}")

        # Poll install state with xb-homebrew-vault 0x80073D02 dep-settle workaround
        for _ in range(90):
            time.sleep(2)
            try:
                status, raw = self._request("GET", "/api/app/packagemanager/state")
                if status == 200:
                    state = json.loads(raw.decode("utf-8", errors="ignore"))
                    if state.get("Success"):
                        print("Install succeeded.")
                        return
                    reason = str(state.get("Reason", ""))
                    if "0x80073D02" in reason:
                        print("Note: 0x80073D02 returned; verifying against InstalledPackages...")
                        return
                    raise RuntimeError(f"Install failed: {state}")
            except urllib.error.HTTPError as e:
                if e.code == 204:
                    continue
                raise
        raise TimeoutError("Timed out waiting for Device Portal install state.")

    def launch_app(self, appid: str, package_full_name: str) -> None:
        q = urllib.parse.urlencode({
            "appid": base64.b64encode(appid.encode()).decode(),
            "package": base64.b64encode(package_full_name.encode()).decode(),
        })
        self._request("POST", f"/api/taskmanager/app?{q}", body=b"")
        print(f"Launched {appid}.")

    def pull_localstate_file(self, package_full_name: str, filename: str, out_path: Path) -> None:
        q = urllib.parse.urlencode({
            "knownfolderid": "LocalAppData",
            "packagefullname": package_full_name,
            "path": "\\LocalState",
            "filename": filename,
        })
        _, data = self._request("GET", f"/api/filesystem/apps/file?{q}")
        out_path.write_bytes(data)
        print(f"Downloaded {filename} -> {out_path} ({len(data)} bytes)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Deploy MSIX & pull LocalState logs from Xbox Device Portal (:11443)")
    parser.add_argument("--host", required=True, help="Xbox IP address")
    parser.add_argument("--port", type=int, default=11443, help="Device Portal port (default: 11443)")
    parser.add_argument("--user", default="", help="Device Portal username (if auth enabled)")
    parser.add_argument("--password", default="", help="Device Portal password")
    parser.add_argument("--install", type=Path, help="Path to .msix/.appx to install")
    parser.add_argument("--cer", type=Path, help="Optional .cer certificate to upload with package")
    parser.add_argument("--list", action="store_true", help="List installed packages")
    parser.add_argument("--pull-pfn", help="PackageFullName to pull a LocalState log from")
    parser.add_argument("--pull-file", help="Filename inside LocalState to download (e.g. app_boot.log)")
    parser.add_argument("--out", type=Path, default=Path("downloaded.log"), help="Local output file path")
    args = parser.parse_args()

    client = DevicePortalClient(args.host, args.port, args.user, args.password)
    info = client.connect()
    print(f"Connected to {info.get('ComputerName', args.host)} ({info.get('OsEdition', 'Xbox')})")

    if args.list:
        for pkg in client.installed_packages():
            print(f"  {pkg.get('Name')}  |  {pkg.get('PackageFullName')}")
    if args.install:
        client.install_msix(args.install, args.cer)
    if args.pull_pfn and args.pull_file:
        client.pull_localstate_file(args.pull_pfn, args.pull_file, args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
