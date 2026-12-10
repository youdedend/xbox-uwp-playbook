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
from pathlib import Path

# --------------------------------------------------------------------------
# rules.json is the machine-readable source of truth for Gates + landmines.
# This script loads it; do NOT re-embed rule text here.
# --------------------------------------------------------------------------
RULES_PATH = Path(__file__).resolve().parent.parent / "rules.json"
try:
    RULES_DOC = json.load(open(RULES_PATH, encoding="utf-8"))
except FileNotFoundError:
    sys.exit(f"error: {RULES_PATH} not found — rules.json is the rule source this script loads")
except json.JSONDecodeError as exc:
    sys.exit(f"error: rules.json is not valid JSON: {exc}")

SHORT_TITLES = {r["id"]: r["title"] for r in RULES_DOC["landmines"]}
RULE_SEVERITY = {r["id"]: r["severity"] for r in RULES_DOC["landmines"]}
GROUPS = [(g["label"], list(g["rules"])) for g in RULES_DOC["groups"]]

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
    {"id": "ports", "text": "Q2f. Does this project already have ports/versions on other platforms?", "options": [
        ("none", "No other ports — original source only"),
        ("official", "Official ports on other platforms (console/mobile/PC)"),
        ("sourceport", "Community source ports / engine reimplementations (OpenLara-class)"),
        ("recomp", "Full recompilation / render-HLE port (D3D12 or similar)"),
        ("homebrew", "Homebrew console ports (Switch/Vita/3DS/Wii…)"),
        ("unknown", "Don't know yet — survey first"),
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
    lanes, stack, waivers, disq, warn, advice = [], [], [], [], [], []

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
        lanes.append("graphics: NATIVE D3D12 guard list (SraKmd_arden G-guard set + landmines)")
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
        stack.append("SDL3-UWP uwp-3.4.20 (SDL_WinRTRunApp); D3D11 or ANGLE; XAudio2 — unless the tree "
                     "already ships a UWP/Xbox target (check its platform/ folders first): build on that "
                     "existing CoreWindow/D3D11 shell instead of re-plumbing through SDL")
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

    # --- Better-base recommendations (ADVISORY ONLY — recommend, never force) ---
    ports = a.get("ports")
    survey = ("check the project's own tree first (in-tree platform/ or console targets — e.g. an existing "
              "xb1/UWP shell — are the cheapest base), then survey external bases: ports.matheusbrauna.com.br "
              "(Native Ports catalog), PCGamingWiki, GitHub topics 'recomp'/'source-port' "
              "(references/port-base-selection.md)")
    if ports == "recomp":
        advice.append("Stronger base likely exists: a full recompilation/render-HLE already proves the "
                      "graphics lane (its D3D11/D3D12 backend maps onto the Xbox G-guard list). Consider "
                      "basing the Xbox port on it instead of the original source — " + survey + ".")
    elif ports == "sourceport":
        advice.append("A community source port/reimplementation exists — often the cleanest base "
                      "(portability + build system already proven, usually SDL-based). Evaluate it before "
                      "committing to the original source — " + survey + ".")
    elif ports == "homebrew":
        advice.append("Homebrew console ports (Switch/Vita/3DS-class) already prove memory discipline and "
                      "no-JIT habits that map onto AppContainer. Worth surveying as an alternate base — "
                      + survey + ".")
    elif ports == "official":
        advice.append("Official ports on other platforms exist — compare which base carries the most "
                      "transferable work (engine version, renderer API) before committing — " + survey + ".")
    elif ports == "unknown":
        advice.append("Run the port-base survey before committing to a base — an existing port can "
                      "pre-solve whole lanes — " + survey + ".")
    for i, x in enumerate(advice):
        advice[i] = x + " (Advisory only — the choice is yours and is recorded in PORT_STATE; never forced.)"

    return lanes, stack, waivers, group_keys, disq, warn, advice


def rules_for_groups(group_keys):
    """Deduped [(label, [rule dicts])] for the selected group labels."""
    out, seen = [], set()
    for gk in group_keys:
        for label, nums in GROUPS:
            if label != gk:
                continue
            picked = []
            for n in nums:
                if n in seen:
                    continue
                seen.add(n)
                picked.append({"id": n, "title": SHORT_TITLES.get(n, ""),
                               "severity": RULE_SEVERITY.get(n, "")})
            out.append((label, picked))
    return out


def build_report(answers):
    """Machine-readable intake result (consumed by agents/CI via --json)."""
    lanes, stack, waivers, group_keys, disq, warn, advice = derive(answers)
    waived_items = []
    if answers.get("jit") == "no":
        waived_items.append("B2")
    if answers.get("memory") == "small":
        waived_items.append("B3")
    gates = []
    for g in RULES_DOC["gates"]:
        gates.append({
            "id": g["id"], "name": g["name"], "applicability": g["applicability"],
            "waived_items": [i for i in waived_items if i.startswith(g["id"])],
        })
    return {
        "tool": "xbox_port_intake.py",
        "rules_source": RULES_PATH.name,
        "answers": answers,
        "diagnosis": {"lanes": lanes, "waivers": waivers},
        "stack": stack,
        "disqualifiers": disq,
        "warnings": warn,
        "recommendations": advice,
        "gates": gates,
        "rules": [{"label": label, "rules": picked}
                  for label, picked in rules_for_groups(group_keys)],
    }


def build_checklist(a):
    lanes, stack, waivers, group_keys, disq, warn, advice = derive(a)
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
    if advice:
        w("## 2b. Better-Base Recommendations (ADVISORY — recommend, never force)")
        w("")
        for r in advice:
            w(f"- RECOMMENDATION (advisory): {r}")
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
    for label, picked in rules_for_groups(group_keys):
        w(f"### {label}")
        w("")
        for r in picked:
            w(f"- [ ] #{r['id']} — {r['title']} [{r['severity']}]")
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
    ap.add_argument("--json", dest="json_out", metavar="PATH",
                    help="also write a machine-readable JSON report (use '-' for stdout)")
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

    if args.json_out:
        payload = json.dumps(build_report(answers), indent=2, ensure_ascii=False) + "\n"
        if args.json_out == "-":
            sys.stdout.write(payload)
        else:
            Path(args.json_out).write_text(payload, encoding="utf-8")
            print(f"Wrote {args.json_out}")

    lanes, stack, waivers, group_keys, disq, warn, advice = derive(answers)
    out = sys.stderr if args.json_out == "-" else sys.stdout  # keep stdout pure JSON
    print(f"\nWrote {args.output}", file=out)
    for l in lanes:
        print(f"  lane: {l}", file=out)
    for r in advice:
        print(f"  RECOMMENDATION (advisory): {r}", file=out)
    for d in disq:
        print(f"  DISQUALIFIED: {d}", file=out)
    for x in warn:
        print(f"  warn: {x}", file=out)

    if disq and args.strict:
        sys.exit(2)


if __name__ == "__main__":
    main()
