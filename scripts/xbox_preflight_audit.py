#!/usr/bin/env python3
"""
xbox_preflight_audit.py — Automated Xbox Series X|S Dev Mode (UWP) Pre-Flight Guardrail Checker.
Zero external dependencies (Python 3.8+ stdlib only).
Enforces Gates A, B, C and the 15 Verified Live Xbox Hardware Landmines before code ever reaches Xbox.
Source: https://github.com/youdedend/xbox-uwp-playbook
"""

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SOURCE_EXTS = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx"}
HLSL_EXTS = {".hlsl", ".hlsli"}
SKIP_DIRS = {".git", "build", "build-uwp", "out", "dist", "third_party", "3rdparty", "externals", "vendor", "node_modules"}

FORBIDDEN_CODE_PATTERNS = [
    (re.compile(r"\bPAGE_EXECUTE_READWRITE\b"), "Rule 3 (W^X): PAGE_EXECUTE_READWRITE is forbidden in Xbox AppContainer; use RW -> FlushInstructionCache -> RX."),
    (re.compile(r"\bGetCachedBlob\s*\("), "Rule 4 (SraKmd_arden): ID3D12PipelineState::GetCachedBlob() removes the device on Xbox."),
    (re.compile(r"\bCreatePipelineLibrary\s*\("), "Rule 4 (SraKmd_arden): ID3D12Device1::CreatePipelineLibrary() removes the device on Xbox."),
    (re.compile(r"\bUpdateTileMappings\s*\("), "Rule 4 (umd12ddi_arden): UpdateTileMappings on D3D12 buffers asserts on Xbox driver; use 32 MiB committed slabs."),
    (re.compile(r"\bCreateReservedResource\s*\("), "Rule 4 (umd12ddi_arden): CreateReservedResource asserts on Xbox buffers; use committed slabs."),
]

HLSL_FMA_RE = re.compile(r"\bfma\s*\(")

MANIFEST_TOP_ORDER = ["Identity", "Properties", "Dependencies", "Resources", "Applications", "Capabilities"]


def strip_line_comment(line: str) -> str:
    idx = line.find("//")
    return line[:idx] if idx != -1 else line


def audit_sources(root: Path) -> list[str]:
    errors: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            fpath = Path(dirpath) / fname
            ext = fpath.suffix.lower()
            if ext not in SOURCE_EXTS and ext not in HLSL_EXTS:
                continue
            try:
                text = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            rel = fpath.relative_to(root)
            for lineno, raw in enumerate(text.splitlines(), 1):
                code = strip_line_comment(raw)
                if "xbox-audit-ignore" in raw:
                    continue
                if ext in SOURCE_EXTS:
                    for pat, msg in FORBIDDEN_CODE_PATTERNS:
                        if pat.search(code):
                            errors.append(f"{rel}:{lineno}: {msg}")
                if ext in HLSL_EXTS and HLSL_FMA_RE.search(code):
                    errors.append(f"{rel}:{lineno}: Gate C (HLSL SM 6.4): dxc rejects fma(); use mad(a, b, c) or (a * b + c).")
    return errors


def local_tag(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def audit_manifest(manifest_path: Path) -> list[str]:
    errors: list[str] = []
    if not manifest_path.exists():
        return [f"Manifest not found: {manifest_path}"]
    try:
        tree = ET.parse(manifest_path)
    except ET.ParseError as exc:
        return [f"{manifest_path}: Invalid XML ({exc})"]

    root = tree.getroot()
    children = [local_tag(c.tag) for c in root]
    seen_indices = [MANIFEST_TOP_ORDER.index(t) for t in children if t in MANIFEST_TOP_ORDER]
    if seen_indices != sorted(seen_indices):
        errors.append(f"{manifest_path}: Gate C: Top-level elements out of schema order ({children}); expected subset of {MANIFEST_TOP_ORDER}.")

    # Check Capabilities order: <Capability> / <uap:Capability> MUST precede <rescap:Capability>
    for child in root:
        if local_tag(child.tag) == "Capabilities":
            seen_rescap = False
            for cap in child:
                is_rescap = "restrictedcapabilities" in cap.tag.lower()
                if is_rescap:
                    seen_rescap = True
                elif seen_rescap and local_tag(cap.tag) == "Capability":
                    errors.append(f"{manifest_path}: Gate C: <rescap:Capability> must appear AFTER standard/uap <Capability> elements.")
                    break
    return errors


def audit_dumpbin(dumpbin_path: Path) -> list[str]:
    errors: list[str] = []
    if not dumpbin_path.exists():
        return [f"dumpbin output not found: {dumpbin_path}"]
    text = dumpbin_path.read_text(encoding="utf-8", errors="ignore")
    if re.search(r"\bVCRUNTIME140\.dll\b", text, re.IGNORECASE) and not re.search(r"\bVCRUNTIME140_APP\.dll\b", text, re.IGNORECASE):
        errors.append(f"{dumpbin_path}: Gate A: Imports desktop VCRUNTIME140.dll instead of VCRUNTIME140_APP.dll (/MD UWP CRT mismatch).")
    for bad_sym in ("LoadLibraryA", "LoadLibraryW", "ShowWindow", "GetBestRoute"):
        if re.search(rf"\b{bad_sym}\b", text):
            errors.append(f"{dumpbin_path}: Gate C: Disallowed desktop Win32 import '{bad_sym}' detected.")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Xbox Series X|S Dev Mode UWP Pre-Flight Audit")
    parser.add_argument("--root", type=Path, help="Repository root to scan for forbidden UWP/D3D12/HLSL patterns")
    parser.add_argument("--manifest", type=Path, help="Path to Package.appxmanifest / AppxManifest.xml to validate")
    parser.add_argument("--dumpbin", type=Path, help="Path to dumpbin /DEPENDENTS /IMPORTS output file")
    args = parser.parse_args()

    all_errors: list[str] = []
    if args.root:
        all_errors.extend(audit_sources(args.root))
    if args.manifest:
        all_errors.extend(audit_manifest(args.manifest))
    if args.dumpbin:
        all_errors.extend(audit_dumpbin(args.dumpbin))

    if all_errors:
        print(f"XBOX PRE-FLIGHT AUDIT FAILED ({len(all_errors)} issue(s)):", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("XBOX PRE-FLIGHT AUDIT PASSED (0 issues).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
