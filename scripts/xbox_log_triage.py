#!/usr/bin/env python3
"""
xbox_log_triage.py — Automated Xbox Series X|S Dev Mode (UWP) Crash & Boot Log Decoder.
Zero external dependencies (Python 3.8+ stdlib only).
Maps Xbox HRESULTs, NTSTATUS codes, and known log signatures to exact XBOX_LANDMINES.md rules & fixes.
Source: https://github.com/youdedend/xbox-uwp-playbook
"""

import argparse
import re
import sys
from pathlib import Path

SIGNATURES = [
    (
        re.compile(r"0x80070057|E_INVALIDARG", re.IGNORECASE),
        "Rule 2 / Rule 4",
        "E_INVALIDARG (0x80070057)",
        "Check D3D12MA::CreateAllocator has non-null pAdapter (IDXGIAdapter*), or remove constant-alpha blend factors (Guard G4).",
    ),
    (
        re.compile(r"0x887A0005|DXGI_ERROR_DEVICE_REMOVED", re.IGNORECASE),
        "Rule 4",
        "DXGI_ERROR_DEVICE_REMOVED (0x887A0005)",
        "Check GetDeviceRemovedReason(). Common Xbox causes: GetCachedBlob(), CreatePipelineLibrary(), 96-bit RGB32 texture (G1), swapchain > 3840x2160 (G8), or GPU hang.",
    ),
    (
        re.compile(r"0x887A0006|DXGI_ERROR_DEVICE_HUNG", re.IGNORECASE),
        "Rule 4",
        "DXGI_ERROR_DEVICE_HUNG (0x887A0006)",
        "GPU hung on a draw/dispatch. Check SM 6.4 64-lane WQM helper-lane waterfall loops, unbounded fence waits, or invalid resource barrier states.",
    ),
    (
        re.compile(r"0x80070005|E_ACCESSDENIED|Access is denied", re.IGNORECASE),
        "Rule 6",
        "ERROR_ACCESS_DENIED (0x80070005)",
        "AppContainer ancestor-walk trap (Q:\\Users\\...) or Linux-copied NTFS USB ACLs. CreateDirectories must create leaf first and recurse ONLY on ERROR_PATH_NOT_FOUND.",
    ),
    (
        re.compile(r"0x800705AF|ERROR_COMMITMENT_LIMIT|Out of memory|E_OUTOFMEMORY|0x8007000E", re.IGNORECASE),
        "Rule 4 / Pillar 2",
        "5,120 MiB UWP Game Mode Memory Ceiling Hit",
        "Verify expandedResources capability (Game Mode = 5,120 MiB), use 32 MiB committed slabs, free replaced GPU arenas, or enable lighter textures / 64 KiB LZ4 swap paging.",
    ),
    (
        re.compile(r"0xC0000005|STATUS_ACCESS_VIOLATION", re.IGNORECASE),
        "Rule 3 / Rule 2",
        "Access Violation (0xC0000005)",
        "If writing to guest .text after sealing: wrap in VirtualProtectFromApp(RW) -> write -> FlushInstructionCache -> VirtualProtectFromApp(RX). Also check D3D12MA SetResource(nullptr) dangling pointer.",
    ),
    (
        re.compile(r"0xC0000409|0xC0000374|STATUS_HEAP_CORRUPTION|STATUS_STACK_BUFFER_OVERRUN", re.IGNORECASE),
        "Rule 1 / Rule 7",
        "WinRT Stack Fastfail / Heap Corruption (0xC0000409 / 0xC0000374)",
        "Never pass a stack-allocated winrt::implements to CoreApplication::Run — always use winrt::make<T>(). Also heap-allocate large App structs (1 MiB UWP stack).",
    ),
    (
        re.compile(r"0xC00000FD|STATUS_STACK_OVERFLOW", re.IGNORECASE),
        "Rule 7",
        "UWP 1 MiB Main-Thread Stack Overflow (0xC00000FD)",
        "Move large App/emulator structs off the stack via std::make_unique<App>().",
    ),
    (
        re.compile(r"no create_d3d12 factory|cannot make its device", re.IGNORECASE),
        "Rule 12",
        "Silent #ifdef Compile-Out of D3D12 Factory",
        "UWP target linked D3D12 backend without defining its enable macro (e.g. PT_D3D12_GAME=1). Add compile-time #if defined(UWP) && !defined(D3D12_MACRO) #error.",
    ),
    (
        re.compile(r"Unable to shrink dmem map", re.IGNORECASE),
        "Rule 11",
        "Pre-Clamped Memory Map Equal-Ceiling Assert",
        "Guard SetupMemoryRegions shrink logic with if (new_size < old_size) and check it != map.end() before dereferencing.",
    ),
    (
        re.compile(r"skipped: gpu hung|WAS_STILL_DRAWING|compositor still holds every buffer", re.IGNORECASE),
        "Rule 4",
        "DXGI_PRESENT_DO_NOT_WAIT / WAS_STILL_DRAWING Log Spam",
        "DXGI_ERROR_WAS_STILL_DRAWING with sync_interval=1 is normal Xbox flip-model vsync pacing — never log it as gpu hung.",
    ),
    (
        re.compile(r"no valid shader cache found", re.IGNORECASE),
        "Rule 10",
        "USB Shader Cache Rejected / Not Found",
        "Check branch hygiene (ensure translator stamp matches) and log the exact candidate paths checked by sync-cache-from-usb.",
    ),
    (
        re.compile(r"0x80073CFB|0x80073CF3|0x80073D02", re.IGNORECASE),
        "Rule 9 / Deploy",
        "MSIX In-Place Upgrade or Dependency Conflict",
        "Use a stable committed Dev Mode .pfx (never random New-SelfSignedCertificate per CI run) + strictly increasing Version=0.1.<run_number>.0. For 0x80073D02, verify against InstalledPackages.",
    ),
]


def triage_log(path: Path) -> int:
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        return 2

    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    hits = {}
    for lineno, line in enumerate(lines, 1):
        for pat, rule, title, fix in SIGNATURES:
            if pat.search(line):
                if title not in hits:
                    hits[title] = {"rule": rule, "fix": fix, "count": 0, "first_line": lineno, "sample": line.strip()[:160]}
                hits[title]["count"] += 1

    print(f"=== XBOX LOG TRIAGE: {path.name} ({len(lines)} lines) ===")
    if not hits:
        print("No known Xbox landmine signatures matched. Inspect the final 30 lines manually:")
        for l in lines[-10:]:
            print("  " + l[:160])
        return 0

    for idx, (title, info) in enumerate(hits.items(), 1):
        print(f"\n[{idx}] {title}  ({info['rule']}, {info['count']} hit(s), first @ line {info['first_line']})")
        print(f"    Sample : {info['sample']}")
        print(f"    Fix    : {info['fix']}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Decode Xbox Series X|S Dev Mode boot/crash logs.")
    parser.add_argument("logs", nargs="+", type=Path, help="Log file(s) to triage")
    args = parser.parse_args()
    rc = 0
    for p in args.logs:
        rc = max(rc, triage_log(p))
    return rc


if __name__ == "__main__":
    sys.exit(main())
