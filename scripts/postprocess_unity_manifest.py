#!/usr/bin/env python3
"""postprocess_unity_manifest.py — Unity UWP Export Manifest Post-Processor.

Unity's UWP export generates a `Package.appxmanifest` that is missing the Xbox
Dev Mode pieces this playbook requires (Gate A #7 / Gate C / landmines #9, #33):
`rescap` capabilities (`expandedResources`, optional `codeGeneration`),
`MinVersion="10.0.17763.0"`, a stable version scheme, and strict schema element
order. This script fixes all of that, idempotently, and can run in CI as a gate.

Zero external dependencies (Python 3.8+ stdlib only).

Usage:
  postprocess_unity_manifest.py <Package.appxmanifest> [--build-number N]
      [--version A.B.C.D] [--capabilities a,b,c] [--min-version 10.0.17763.0]
      [--publisher "CN=..."] [--output PATH] [--check]

  --build-number N     set Version to 0.1.N.0   (matches 0.1.${{ run_number }}.0)
  --version A.B.C.D    set Version explicitly
  --capabilities       comma list; default: expandedResources
                       (rescap: expandedResources, codeGeneration,
                        broadFileSystemAccess, runFullTrust, customInstallActions;
                        uap: removableStorage, documentsLibrary, picturesLibrary,
                        videosLibrary, musicLibrary, enterpriseAuthentication,
                        sharedUserCertificates;
                        plain: internetClient, internetClientServer,
                        privateNetworkClientServer)
  --check              make NO changes; exit 1 if any change would be needed (CI)
"""

import argparse
import copy
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {
    "": "http://schemas.microsoft.com/appx/manifest/foundation/windows10",
    "mp": "http://schemas.microsoft.com/appx/2013/phone/manifest",
    "uap": "http://schemas.microsoft.com/appx/manifest/uap/windows10",
    "uap3": "http://schemas.microsoft.com/appx/manifest/uap/windows10/3",
    "rescap": "http://schemas.microsoft.com/appx/manifest/foundation/windows10/restricted",
    "build": "http://schemas.microsoft.com/developer/appx/2015/build",
    "desktop": "http://schemas.microsoft.com/appx/manifest/desktop/windows10",
}
F = "{%s}" % NS[""]

CAP_NS = {
    "expandedResources": "rescap",
    "codeGeneration": "rescap",
    "broadFileSystemAccess": "rescap",
    "runFullTrust": "rescap",
    "customInstallActions": "rescap",
    "removableStorage": "uap",
    "documentsLibrary": "uap",
    "picturesLibrary": "uap",
    "videosLibrary": "uap",
    "musicLibrary": "uap",
    "enterpriseAuthentication": "uap",
    "sharedUserCertificates": "uap",
    "internetClient": "",
    "internetClientServer": "",
    "privateNetworkClientServer": "",
}
# Order inside <Capabilities>: plain first, then uap:, rescap: strictly last.
CAP_ORDER = {"": 0, "uap": 1, "rescap": 2}

# Canonical top-level schema order (AppxManifest.xsd sequence).
TOP_ORDER = ["Identity", "PhoneIdentity", "Properties", "Dependencies",
             "Resources", "Applications", "Capabilities"]


def q(prefix, tag):
    return "{%s}%s" % (NS[prefix], tag)


def register_namespaces():
    for prefix, uri in NS.items():
        ET.register_namespace(prefix, uri)


def top_index(elem):
    tag = elem.tag.split("}")[-1]
    # mp:PhoneIdentity serializes as {mp-ns}PhoneIdentity
    if tag == "PhoneIdentity":
        tag = "PhoneIdentity"
    if tag in TOP_ORDER:
        return TOP_ORDER.index(tag)
    return 99


def cap_key(elem):
    """Sort key for capability elements: (ns_order, original_position)."""
    uri = elem.tag.split("}")[0].strip("{") if "}" in elem.tag else ""
    order = 1
    for pfx, u in NS.items():
        if u == uri:
            order = CAP_ORDER.get(pfx, 1)
            break
    return order


def find_child(parent, name):
    for c in parent:
        if c.tag.split("}")[-1] == name:
            return c
    return None


def ensure_capabilities(root):
    caps = find_child(root, "Capabilities")
    if caps is None:
        caps = ET.SubElement(root, F + "Capabilities")
    return caps


def add_capability(caps, name):
    pfx = CAP_NS.get(name)
    if pfx is None:
        sys.exit(f"error: unknown capability '{name}' — extend CAP_NS or fix the name")
    if pfx == "":
        tag = F + "Capability"
    else:
        tag = q(pfx, "Capability")
    for c in caps:
        if c.tag == tag and c.get("Name") == name:
            return False
    ET.SubElement(caps, tag, {"Name": name})
    return True


def set_version(root, version):
    ident = find_child(root, "Identity")
    if ident is None:
        sys.exit("error: manifest has no <Identity>")
    if not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", version):
        sys.exit(f"error: version '{version}' is not 4-part (A.B.C.D)")
    if ident.get("Version") == version:
        return False
    ident.set("Version", version)
    return True


def set_min_version(root, min_version):
    changed = False
    for tdf in root.iter(F + "TargetDeviceFamily"):
        if tdf.get("MinVersion") != min_version:
            tdf.set("MinVersion", min_version)
            changed = True
    return changed


def fix_order(root):
    """Stable-sort top-level children into canonical schema order."""
    kids = list(root)
    ordered = sorted(range(len(kids)), key=lambda i: (top_index(kids[i]), i))
    new_kids = [kids[i] for i in ordered]
    if new_kids == kids:
        return False
    for c in kids:
        root.remove(c)
    for c in new_kids:
        root.append(c)
    return True


def fix_cap_order(caps):
    kids = list(caps)
    ordered = sorted(range(len(kids)), key=lambda i: (cap_key(kids[i]), i))
    new_kids = [kids[i] for i in ordered]
    if new_kids == kids:
        return False
    for c in kids:
        caps.remove(c)
    for c in new_kids:
        caps.append(c)
    return True


def serialize(root):
    body = ET.tostring(root, encoding="unicode")
    # ET declares namespaces at first use; hoist xmlns:rescap etc. to <Package>.
    decls = {}
    def strip_decl(m):
        decls[m.group(1)] = m.group(2)
        return ""
    body = re.sub(r'\sxmlns:([A-Za-z0-9]+)="([^"]+)"', strip_decl, body)
    m = re.search(r"<Package\b[^>]*>", body)
    if m:
        root_tag = m.group(0)
        add = ""
        for pfx, uri in decls.items():
            if f'xmlns:{pfx}=' not in root_tag:
                add += f' xmlns:{pfx}="{uri}"'
        if add:
            body = body.replace(root_tag, root_tag[:-1] + add + ">", 1)
    return '<?xml version="1.0" encoding="utf-8"?>\n' + body + "\n"


def main():
    ap = argparse.ArgumentParser(description="Post-process a Unity-generated UWP Package.appxmanifest for Xbox Dev Mode")
    ap.add_argument("manifest", type=Path)
    ap.add_argument("--build-number", type=int, help="set Version to 0.1.N.0")
    ap.add_argument("--version", help="set Version explicitly (A.B.C.D)")
    ap.add_argument("--capabilities", default="expandedResources",
                    help="comma-separated capabilities to ensure (default: expandedResources)")
    ap.add_argument("--min-version", default="10.0.17763.0")
    ap.add_argument("--publisher", help="set Identity/@Publisher (must match the signing cert subject)")
    ap.add_argument("--output", type=Path, help="write result here instead of in place")
    ap.add_argument("--check", action="store_true", help="CI mode: change nothing, exit 1 if changes are needed")
    args = ap.parse_args()

    register_namespaces()
    src = args.manifest if args.output is None else args.manifest
    tree = ET.parse(src)
    root = tree.getroot()
    if root.tag != F + "Package":
        if root.tag == "Package":
            sys.exit("error: <Package> lacks the foundation namespace "
                     "(xmlns=\"http://schemas.microsoft.com/appx/manifest/foundation/windows10\") — "
                     "is this really a Unity UWP manifest?")
        sys.exit(f"error: root element is {root.tag}, expected Package")

    before = serialize(root)
    changes = []

    if fix_order(root):
        changes.append("top-level element order -> canonical schema order")

    caps = ensure_capabilities(root)
    for name in [c.strip() for c in args.capabilities.split(",") if c.strip()]:
        if add_capability(caps, name):
            changes.append(f"added capability '{name}'")
    if fix_cap_order(caps):
        changes.append("capabilities reordered (plain -> uap -> rescap last)")

    # Microsoft convention: rescap must appear in IgnorableNamespaces.
    if any(c.tag == q("rescap", "Capability") for c in caps):
        ign = root.get("IgnorableNamespaces", "")
        toks = ign.split()
        if "rescap" not in toks:
            toks.append("rescap")
            root.set("IgnorableNamespaces", " ".join(toks))
            changes.append("IgnorableNamespaces += rescap")

    if args.version:
        if set_version(root, args.version):
            changes.append(f"Version -> {args.version}")
    elif args.build_number is not None:
        v = f"0.1.{args.build_number}.0"
        if set_version(root, v):
            changes.append(f"Version -> {v}")

    if set_min_version(root, args.min_version):
        changes.append(f"MinVersion -> {args.min_version}")

    if args.publisher:
        ident = find_child(root, "Identity")
        if ident.get("Publisher") != args.publisher:
            ident.set("Publisher", args.publisher)
            changes.append("Publisher set")

    after = serialize(root)
    changed = before != after

    if args.check:
        if changed:
            print(f"FAIL {args.manifest}: post-processing needed —")
            for c in changes:
                print(f"  - {c}")
            sys.exit(1)
        print(f"OK   {args.manifest}: Xbox-ready")
        return 0

    out = args.output or args.manifest
    if changed:
        if args.output is None:
            shutil.copy2(src, src.with_suffix(src.suffix + ".orig"))
        out.write_text(after, encoding="utf-8")
        print(f"updated {out} ({len(changes)} change(s)):")
        for c in changes:
            print(f"  - {c}")
    else:
        print(f"unchanged {src}: already Xbox-ready")
    return 0


if __name__ == "__main__":
    sys.exit(main())
