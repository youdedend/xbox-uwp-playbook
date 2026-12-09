#!/usr/bin/env python3
"""xbox_port_intake.py — Xbox UWP Port Intake & Tailored Checklist Generator.

Zero-dependency. Walks the 12-question intake (references/port-intake.md) and
emits a tailored PORT_CHECKLIST.md that slices Gates A/B/C, guard sets, and the
docs/XBOX_LANDMINES.md rule subset down to exactly what this port needs.

Usage:
  python3 xbox_port_intake.py                        # interactive
  python3 xbox_port_intake.py --answers answers.json # non-interactive
  python3 xbox_port_intake.py --output MY_CHECKLIST.md --strict

--strict exits 2 when a disqualifier is hit (useful in CI / agent workflows).
"""

import argparse
import json
import sys

# --------------------------------------------------------------------------
# Landmine short titles (docs/XBOX_LANDMINES.md, rules 1-70)
# --------------------------------------------------------------------------
SHORT_TITLES = {
    1: "C++/WinRT CoreApplication::Run stack fastfail (winrt::make<T>())",
    2: "D3D12MA v3 pAdapter & SetResource(nullptr) bugs",
    3: "Post-seal strict W^X write fault (RW -> write -> FLUSH -> RX)",
    4: "Xbox D3D12 driver (SraKmd_arden) traps (G1-G15)",
    5: "No disk I/O under mutexes; no cross-thread GPU/copy deadlocks",
    6: "AppContainer CreateDirectories ancestor-walk trap (leaf-first)",
    7: "1 MiB UWP main-thread stack & zero-log silent boot death",
    8: "clang-cl + Store CMake traps; VCRUNTIME140_APP audit",
    9: "In-place MSIX upgrades: stable .pfx + auto-version (never wipe LocalState)",
    10: "Branch hygiene (never branch from stale main)",
    11: "Pre-clamped memory maps: equal-ceiling no-shrink guard",
    12: "Compile-time D3D12 factory wiring #error guard",
    13: "Xbox threading & audio timing (core pinning, sleep-early-yield)",
    14: "Precompile ordering & ubershader caps",
    15: "ATRAC9 16-byte padding & storage hygiene (emulator-specific)",
    16: "NEVER ALLOW_TEARING on CoreWindow swapchains (device reset)",
    17: "SDL3 WASAPI deadlocks forever — use native XAudio2 2.9",
    18: "Uncapped guest threads lock the whole console (reserve 2 cores)",
    19: "FolderPicker unreliable — built-in 10-foot USB folder browser",
    20: "Device Portal 0-byte/locked log downloads (FILE_SHARE_* + flush)",
    21: "boost::icl::interval_set::size() is byte cardinality (14 TB bad_alloc)",
    22: "DRED empty on arden + overhead — keep OFF, own submit ring",
    23: "Destroying D3D12 objects after DEVICE_REMOVED crashes in umd12ddi",
    24: "CreateCommittedResource hitches — Placed Resource pools (35x faster)",
    25: "Lazy RTV/DSV & special SRV creation (-96% view hitch)",
    26: "Sampler MaxLOD, unaligned vertex input, PSO tracking after Reset()",
    27: "Mesa spirv_to_dxil NULL-deref & ralloc OOM NULL-deref",
    28: "B button closes the app unless BackRequested is handled",
    29: "GetFinalPathNameByHandle() empty; no junction checks above LocalState",
    30: "Background shader warm-up workers starve gameplay (cap 1 x IDLE)",
    31: "LocalState (Q:) limited space — big caches on USB (E:)",
    32: "5 GB memory-pressure survival pattern (evict/split/retry/compact)",
    33: "App/Game Mode resets on reinstall — enable Dev Home game toggle",
    34: "Zero-VCLibs static CRT option & CoreTextEditContext OSK",
    35: "CoreWindow lies 1920x1080; disable 200% layout scaling",
    36: "WebView2 never receives Gamepad API input — native 60 Hz bridge",
    37: "Fastmem section aliasing double-counts against 5,120 MiB",
    38: "Tiny CreateCommittedResource wastes 64 KiB each — sub-allocate",
    39: "Crash-handler re-entrancy & RSP stack-bounds guard",
    40: "Shader precompiler threads <= 2 on Xbox",
    41: "IDXGIDevice3::Trim() + IXAudio2::StopEngine() on Suspending",
    42: "R11G11B10_FLOAT NaN/Inf bloom corruption — sanitize outputs",
    43: "No native ASTC — GPU transcode to BC3",
    44: "Never bundle >4 GB in MSIX; no 30s auto-rescan USB timers",
    45: "LoadPackagedLibrary() for bundled DLLs (never LoadLibraryEx paths)",
    46: "In-app canary heap guard (no Page Heap on Dev Mode)",
    47: "Live D3D12 object & UMA memory accountant (leak visibility)",
    48: "GetModuleHandle forbidden — walk PEB->Ldr module list",
    49: "Zero-PC on-console GitHub updater & phone QR LAN handoff",
    50: "sRGB RTV view on UNORM backbuffers; ResizeTarget(0,0) guard",
    51: "Mesa Dozen (vulkan_dzn) GPU patch checklist (4 arden quirks)",
    52: "Offline stateful D3D12 COM mock & log-signature triage",
    53: "Edge-triggered controller debounce on screen transitions",
    54: "Non-overlapping HUD zones (notifications vs telemetry)",
    55: "Explicit HLE import / NID gating (never silently ignore)",
    56: "DirectWrite 0x8007067D on packaged fonts — in-memory streams",
    57: "Never hold gpu_mutex across disk I/O; watchdog <= 3.5 s",
    58: "ImGui multi-frame VB/IB ring & per-cmd ImTextureID binding",
    59: "AddVectoredExceptionHandler returns NULL in AppContainer",
    60: "Shared stdout+stderr runtime log handle (win32=32 sharing violation)",
    61: "XAudio2 2.9 static link + CoInitializeEx on worker threads",
    62: "Never ExecuteCommandLists() per micro-upload (WDDM storm)",
    63: "Async ring-buffered USB logging & cached Gamepad list (ASTA)",
    64: "64 KiB VEH demand-commit for >4 GiB guest memory + ProtectHost traps",
    65: "D3D11On12 overlay first-frame barrier & text-free Frame 1",
    66: "Emergency crash USB mirror blindspot & per-process log rotation",
    67: "ps3recomp SPU enablement & musttail (static recomp lane)",
    68: "Vendored D3D12 GetCompletedValue()==UINT64_MAX trap",
    69: "MSIX bloat from bundled AI models / unused fonts",
    70: "Launcher tick must return a 3-state enum, not bool",
}

# --------------------------------------------------------------------------
# Rule groups -> (label, applicability, [rule numbers])
# --------------------------------------------------------------------------
GROUPS = [
    ("Universal core (ALWAYS)", [1, 6, 7, 8, 9, 10, 20, 28, 29, 33, 34, 41, 44, 45, 60, 63, 66, 69]),
    ("W^X / JIT / guest-code execution", [3, 59, 64]),
    ("Large-memory (>1 GiB / guest RAM) lane", [11, 18, 30, 31, 32, 37, 64]),
    ("Native D3D12 (SraKmd_arden) guard list", [2, 4, 12, 14, 22, 23, 24, 25, 26, 27, 38, 40, 42, 43, 47, 51, 57, 58, 62, 68]),
    ("D3D11 / DXGI simple-lane guard set", [16, 35, 50, 65]),
    ("Audio (non-XAudio2 sources -> redirect)", [17, 61, 13]),
    ("Threads & synchronization", [5, 13, 18, 30, 57, 63]),
    ("Input & 10-foot UI", [19, 35, 50, 53, 54, 58]),
    ("Filesystem & storage", [6, 20, 29, 31, 44, 46, 60, 66]),
    ("Networking / phone workflow", [49]),
    ("Fonts & text input", [34, 56]),
    ("Emulator / recomp extras", [15, 21, 37, 52, 55, 67]),
    ("WebView2 shell extras", [36]),
    ("Crash diagnostics (opt-in for test builds)", [39, 46, 47, 52]),
]

# --------------------------------------------------------------------------
# Questions
# --------------------------------------------------------------------------
QUESTIONS = [
    {"id": "project", "text": "Q1. Project name (and upstream repo/URL if any)", "free": True},
    {"id": "cls", "text": "Q2. Port class", "options": [
        ("emu", "Emulator / static recompilation"),
        ("sdl", "Native SDL / engine-less game"),
        ("engine", "Engine port (Unity / Godot / GameMaker / Unreal)"),
        ("dotnet", ".NET / C# (MonoGame / FNA / UWP XAML)"),
        ("qt", "Qt app (5.15 winrt)"),
        ("web", "Web-tech shell (WebView2 / Electron)"),
        ("media", "Media player (libmpv / ffmpeg class)"),
        ("cli", "CLI tool / utility"),
        ("other", "Other / not sure"),
    ]},
    {"id": "engine", "text": "Q2b. Which engine?", "when": ("cls", "engine"), "options": [
        ("unity", "Unity (IL2CPP UWP export)"),
        ("godot3", "Godot 3.x"),
        ("godot4", "Godot 4.x"),
        ("gamemaker", "GameMaker (GMS2 UWP export)"),
        ("unreal5", "Unreal Engine 5"),
        ("other", "Other engine"),
    ]},
    {"id": "dotnetflavor", "text": "Q2c. Which .NET flavor is the source?", "when": ("cls", "dotnet"), "options": [
        ("monogame", "MonoGame"),
        ("fna", "FNA"),
        ("uwpxaml", "UWP XAML / Win2D / C#/WinRT"),
        ("desktop", "Desktop .NET 5+ (console/winforms/wpf)"),
    ]},
    {"id": "qtver", "text": "Q2d. Which Qt version?", "when": ("cls", "qt"), "options": [
        ("qt515", "Qt 5.15 (winrt backend available)"),
        ("qt6", "Qt 6.x (UWP backend removed)"),
    ]},
    {"id": "webflavor", "text": "Q2e. Which web-tech?", "when": ("cls", "web"), "options": [
        ("webview2", "WebView2 (UWP package)"),
        ("electron", "Electron / Node"),
    ]},
    {"id": "jit", "text": "Q3. Any dynamic code generation? (JIT / dynarec / self-modifying code / LuaJIT / mmap+EXEC)", "options": [
        ("no", "No — AOT or pure interpretation"),
        ("yes", "Yes — JIT/dynarec/self-modifying"),
        ("luajit", "LuaJIT or similar (can run interpreter-only)"),
    ]},
    {"id": "build", "text": "Q4. Build system", "options": [
        ("cmake", "CMake"),
        ("msbuild", "MSBuild / Visual Studio solution"),
        ("meson", "Meson"),
        ("exporter", "Engine exporter (generated VS solution)"),
        ("other", "Other / mixed"),
    ]},
    {"id": "renderer", "text": "Q5. Renderer API", "options": [
        ("d3d11", "Direct3D 11"),
        ("d3d12", "Direct3D 12"),
        ("opengl", "OpenGL / OpenGL ES"),
        ("vulkan", "Vulkan"),
        ("webgpu", "WebGPU"),
        ("software", "Software / GDI"),
        ("engine", "Engine-managed"),
        ("none", "No rendering (headless)"),
    ]},
    {"id": "audio", "text": "Q6. Audio API", "options": [
        ("xaudio2", "XAudio2"),
        ("wasapi", "WASAPI"),
        ("dsound", "DirectSound"),
        ("openal", "OpenAL"),
        ("sdl", "SDL audio"),
        ("engine", "Engine default"),
        ("none", "No audio"),
    ]},
    {"id": "ui", "text": "Q7. UI layer", "options": [
        ("imgui", "Dear ImGui"),
        ("xaml", "UWP XAML"),
        ("engine", "Engine UI"),
        ("qt", "Qt Quick / Widgets"),
        ("webview2", "WebView2"),
        ("custom", "Custom / immediate mode"),
        ("headless", "Headless / no UI"),
    ]},
    {"id": "textinput", "text": "Q7b. Does the app need on-screen text entry?", "options": [
        ("no", "No"),
        ("yes", "Yes (search / names / chat)"),
    ]},
    {"id": "mouse", "text": "Q8. Mouse / keyboard HID required?", "options": [
        ("no", "No — gamepad-first"),
        ("yes", "Yes (needs Microsoft CN on cert)"),
    ]},
    {"id": "memory", "text": "Q9. Peak memory footprint", "options": [
        ("small", "< 1 GiB (App Mode fine)"),
        ("medium", "< 5,120 MiB (Game Mode + expandedResources)"),
        ("large", "> 5,120 MiB (swap lane)"),
    ]},
    {"id": "assets", "text": "Q10. Asset / content model", "options": [
        ("small", "< 1 GB packaged assets"),
        ("pkgbig", "Multi-GB packaged (watch the 4 GB MSIX cap)"),
        ("external", "User-supplied content on USB / D:\\DevelopmentFiles"),
        ("wifi", "Wi-Fi upload from phone/PC"),
    ]},
    {"id": "network", "text": "Q11. Networking needs", "options": [
        ("none", "None"),
        ("client", "Internet client"),
        ("lanserver", "LAN server (phone workflow)"),
        ("lanmulti", "LAN multiplayer"),
        ("loopback", "Loopback for dev tooling"),
    ]},
    {"id": "store", "text": "Q12. Distribution target", "options": [
        ("devmode", "Dev Mode sideload only"),
        ("store", "Xbox Store publication (note: UWP games no longer accepted)"),
    ]},
]

# --------------------------------------------------------------------------
# Derivation
# --------------------------------------------------------------------------
def derive(a):
    """Return (lanes, stack, waivers, group_keys, disqualifiers, warnings)."""
    lanes, stack, waivers, disq, warn = [], [], [], [], []

    cls = a.get("cls", "other")
    renderer = a.get("renderer", "none")
    jit = a.get("jit", "no")
    audio = a.get("audio", "none")
    memory = a.get("memory", "small")

    # --- Disqualifiers ---
    if cls == "engine" and a.get("engine") in ("unreal5",):
        disq.append("Unreal Engine 5 has NO UWP platform target (the old Microsoft UE4 UWP fork is unpublished). "
                    "Port is not viable without a custom engine shell rewrite (port-class-matrix.md §7.1).")
    if cls == "engine" and a.get("engine") in ("godot4",):
        disq.append("Godot 4 has no UWP export. Port only viable as a heavy custom-shell project (port-class-matrix.md §7.1).")
    if cls == "dotnet" and a.get("dotnetflavor") == "desktop":
        disq.append("Desktop .NET 5+ does not run in UWP AppContainer. Port to UWP .NET / MonoGame or rewrite the runtime layer (port-class-matrix.md §7.2).")
    if cls == "qt" and a.get("qtver") == "qt6":
        disq.append("Qt 6 removed the UWP/winrt backend (Qt 5.15 is the last release with native Qt UWP). "
                    "Stay on 5.15, maintain a community fork, or disqualify (port-class-matrix.md §7.3).")
    if cls == "web" and a.get("webflavor") == "electron":
        disq.append("Electron/Node cannot run in AppContainer. Use WebView2 UWP + native shell (port-class-matrix.md §7.2).")
    if renderer == "software":
        warn.append("GDI/software rendering has no UWP path: blit CPU pixels into a D3D11 dynamic texture or use D3D11On12+D2D (port-class-matrix.md §3.6).")
    if a.get("store") == "store":
        warn.append("Microsoft no longer accepts UWP games in the Xbox Store; this playbook targets Dev Mode sideloading (port-class-matrix.md §7.6).")
    if a.get("mouse") == "yes":
        warn.append("Mouse/keyboard HID requires Microsoft's CN on the signing cert (DesktopMode_uwp) — or design gamepad-first.")
    if a.get("assets") == "pkgbig":
        warn.append("Keep the MSIX body <= 4 GB (landmine #44) and audit packed size (landmine #69).")

    # --- Lanes ---
    if renderer in ("d3d12", "vulkan", "webgpu"):
        lanes.append("graphics: NATIVE D3D12 guard list (SraKmd_arden G1-G15 + landmines)")
        if renderer == "vulkan":
            warn.append("Vulkan = Mesa Dozen (vulkan_dzn) — apply the Dozen patch checklist (landmine #51).")
    elif renderer in ("d3d11", "engine", "opengl", "webgpu"):
        lanes.append("graphics: D3D11 / ANGLE simple-lane guard set")
    elif renderer == "none":
        lanes.append("graphics: none (headless)")
    else:
        lanes.append("graphics: rework required (see warnings)")

    if jit == "yes":
        lanes.append("code: FULL W^X gate set (central helper, no PAGE_EXECUTE_READWRITE)")
    elif jit == "luajit":
        lanes.append("code: interpreter-only scripting (e.g. -DLUAJIT_DISABLE_JIT) or W^X helper")
    else:
        waivers.append("W^X / Gate B #2-3 waived (no dynamic codegen) — landmines #3/#59/#64 N/A")

    if memory == "large":
        lanes.append("memory: SWAP lane (xbox-swap + LZ4 cache + demand-commit)")
    elif memory == "medium":
        lanes.append("memory: Game Mode + expandedResources (5,120 MiB clamp)")
    else:
        waivers.append("5,120 MiB clamp mostly N/A — still respect App/Game Mode (landmine #33)")

    if audio not in ("xaudio2", "none"):
        lanes.append("audio: REDIRECT to XAudio2 2.9 (landmines #17/#61)")
    elif audio == "xaudio2":
        lanes.append("audio: XAudio2 2.9 (static link, CoInitializeEx on workers)")

    if a.get("assets") in ("external", "wifi"):
        lanes.append("storage: USB/D:\\DevelopmentFiles auto-discovery + ACL probe (+ Wi-Fi receiver)")
    if a.get("network") in ("lanserver", "lanmulti", "loopback"):
        lanes.append("network: LAN/loopback lane (CheckNetIsolation exemption / phone workflow)")

    # --- Stack recommendation ---
    stack.append("Entry: 5-step wrap-don't-fork recipe (references/port-recipe.md)")
    if cls == "emu":
        stack.append("Renderer: D3D12 (full guard list) or Vulkan via Mesa Dozen; XAudio2; ImGui/custom 10-foot UI")
    elif cls == "sdl":
        stack.append("SDL3-UWP uwp-3.4.20 (SDL_WinRTRunApp); D3D11 or ANGLE; XAudio2")
    elif cls == "engine" and a.get("engine") == "unity":
        stack.append("Unity UWP IL2CPP export (D3D11) + manifest post-processing (rescap capabilities, stable .pfx)")
    elif cls == "engine" and a.get("engine") == "godot3":
        stack.append("Godot 3.x UWP shell; GLES2 via ANGLE (see devmode-limitations.md Godot lessons)")
    elif cls == "engine" and a.get("engine") == "gamemaker":
        stack.append("GameMaker UWP export (VS C++/CX package); consider static CRT (landmine #34)")
    elif cls == "dotnet":
        stack.append("UWP .NET (Microsoft.NETCore.UniversalWindowsPlatform + .NET Native) or MonoGame WindowsUniversal")
    elif cls == "qt":
        stack.append("Qt 5.15 winrt platform plugin (ANGLE/D3D11)")
    elif cls == "web":
        stack.append("WebView2 UWP + native C++ shell (native gamepad -> JS bridge, landmine #36)")
    elif cls == "media":
        stack.append("ffmpeg winrt build + Media Foundation / ID3D11VideoDevice decode; libmpv D3D11 render; XAudio2")
    elif cls == "cli":
        stack.append("Minimal 10-foot text UI + Wi-Fi log server (templates/xbox_wifi_log_server.h); protocol activation")
    stack.append("Audio: XAudio2 2.9 xaudio2.lib unless already XAudio2")
    stack.append("Deploy: Device Portal :11443 (scripts/xbox_deploy.py) + scripts/xbox_preflight_audit.py in CI")

    # --- Rule groups ---
    group_keys = ["Universal core (ALWAYS)"]
    if jit == "yes":
        group_keys.append("W^X / JIT / guest-code execution")
    if jit == "luajit":
        group_keys.append("W^X / JIT / guest-code execution")
    if memory in ("large", "medium") or cls == "emu":
        group_keys.append("Large-memory (>1 GiB / guest RAM) lane")
    if renderer in ("d3d12", "vulkan", "webgpu"):
        group_keys.append("Native D3D12 (SraKmd_arden) guard list")
    if renderer in ("d3d11", "engine", "opengl"):
        group_keys.append("D3D11 / DXGI simple-lane guard set")
    if audio not in ("none",):
        group_keys.append("Audio (non-XAudio2 sources -> redirect)")
    group_keys.append("Threads & synchronization")
    if a.get("ui") != "headless":
        group_keys.append("Input & 10-foot UI")
    group_keys.append("Filesystem & storage")
    if a.get("network") != "none":
        group_keys.append("Networking / phone workflow")
    if a.get("textinput") == "yes" or cls in ("qt", "engine", "web"):
        group_keys.append("Fonts & text input")
    if cls == "emu":
        group_keys.append("Emulator / recomp extras")
    if cls == "web":
        group_keys.append("WebView2 shell extras")

    return lanes, stack, waivers, group_keys, disq, warn


def build_checklist(a):
    lanes, stack, waivers, group_keys, disq, warn = derive(a)
    p = a.get("project", "Untitled UWP Port")
    out = []
    w = out.append
    w(f"# PORT_CHECKLIST — {p}")
    w("")
    w("Generated by `scripts/xbox_port_intake.py` from the intake answers. "
      "Rules reference `docs/XBOX_LANDMINES.md`; gates reference `SKILL.md` §0; "
      "class recipes reference `references/port-class-matrix.md`.")
    w("")
    w("## 1. Diagnosis")
    w("")
    for l in lanes:
        w(f"- {l}")
    for x in waivers:
        w(f"- WAIVED: {x}")
    w("")
    w("## 2. Stack recommendation")
    w("")
    for s in stack:
        w(f"- {s}")
    w("")
    sec = 3
    if disq:
        w(f"## {sec}. DISQUALIFIERS (resolve or stop)")
        w("")
        for d in disq:
            w(f"- **DISQUALIFIED:** {d}")
        w("")
        sec += 1
    if warn:
        w(f"## {sec}. Warnings")
        w("")
        for x in warn:
            w(f"- ⚠ {x}")
        w("")
        sec += 1
    w(f"## {sec}. Tailored gates")
    w("")
    w("- [ ] **Gate A (Startup Survival)** — ALL 7 items (never waived)")
    w("- [ ] **Gate B (First-Content-Launch)** — dirs/IO/storage items always; W^X + memory-clamp items per waiver list above")
    w("- [ ] **Gate C (First-Try-Green CI)** — ALL items (never waived)")
    w("")
    sec += 1
    w(f"## {sec}. Applicable landmines (checkbox subset of the 70)")
    w("")
    seen = set()
    for gk in group_keys:
        for label, nums in GROUPS:
            if label != gk:
                continue
            w(f"### {label}")
            w("")
            for n in nums:
                if n in seen:
                    continue
                seen.add(n)
                w(f"- [ ] #{n} — {SHORT_TITLES.get(n, '')}")
            w("")
    sec += 1
    w(f"## {sec}. Spike plan")
    w("")
    w("- [ ] Spike 0: resolve every 'unknown' intake answer on real hardware first")
    w("- [ ] Spike 1: toolchain spike (`references/spikes-sdl3.md` or `references/spikes-rust.md`)")
    w("- [ ] Spike 2: package + Device Portal deploy + boot log pulled back (`scripts/xbox_deploy.py`)")
    w("- [ ] Spike 3: first content launch (game/video/document) with Frame-1-first ordering")
    w("- [ ] Gate audit: `python3 scripts/xbox_preflight_audit.py --scorecard`")
    w("")
    return "\n".join(out)


def ask(q, saved):
    when = q.get("when")
    if when and saved.get(when[0]) != when[1]:
        return None
    try:
        if q.get("free"):
            val = input(f"{q['text']}: ").strip()
            return val or "Untitled UWP Port"
        print(f"\n{q['text']}")
        opts = q["options"]
        for i, (key, label) in enumerate(opts, 1):
            print(f"  {i}. {key:<12} {label}")
        while True:
            raw = input("> ").strip().lower()
            if raw.isdigit() and 1 <= int(raw) <= len(opts):
                return opts[int(raw) - 1][0]
            for key, _ in opts:
                if raw == key:
                    return key
            print(f"  Enter 1-{len(opts)} or one of: {', '.join(k for k, _ in opts)}")
    except EOFError:
        sys.exit("intake: input ended before all questions were answered — "
                 "use --answers answers.json for non-interactive runs")


def main():
    ap = argparse.ArgumentParser(description="Xbox UWP port intake -> tailored PORT_CHECKLIST.md")
    ap.add_argument("--answers", help="JSON file with intake answers (non-interactive)")
    ap.add_argument("--output", default="PORT_CHECKLIST.md", help="output markdown path")
    ap.add_argument("--strict", action="store_true", help="exit 2 when a disqualifier is hit")
    args = ap.parse_args()

    if args.answers:
        with open(args.answers, "r", encoding="utf-8") as f:
            answers = json.load(f)
    else:
        answers = {}
        print("Xbox UWP Port Intake — answer the questions (number or key). Ctrl-C to abort.")
        for q in QUESTIONS:
            v = ask(q, answers)
            if v is not None:
                answers[q["id"]] = v

    text = build_checklist(answers)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(text)

    lanes, stack, waivers, group_keys, disq, warn = derive(answers)
    print(f"\nWrote {args.output}")
    for l in lanes:
        print(f"  lane: {l}")
    for d in disq:
        print(f"  DISQUALIFIED: {d}")
    for x in warn:
        print(f"  warn: {x}")

    if disq and args.strict:
        sys.exit(2)


if __name__ == "__main__":
    main()
