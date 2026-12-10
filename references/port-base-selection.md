# Port-Base Selection — Better-Base Recommendations (ADVISORY, NEVER FORCED)

> **You may recommend a better base. You may never force one.** When a game exists in
> several versions/ports, one candidate may already prove out the hardest Xbox lanes
> (e.g. a full D3D12 recompilation means the graphics lane is *done*). Surface it,
> quantify the effort delta, and let the team decide. Their choice is final: record it
> in `PORT_STATE.md` and proceed with full support — zero nagging.

**Step 0 — look inside the project's own tree first.** In-tree platform ports (an
`xb1/`, `xbox/`, `wp8/`, or similar console target under `src/platform/`) are the
cheapest possible base: the console-shell work is already done and lives where you
can fix it. Only after that survey external bases (below).

Intake `Q2f` feeds this framework and emits **RECOMMENDATION (advisory)** lines in
`PORT_CHECKLIST.md` / `--json` `recommendations[]`. Recommendations are never
disqualifiers, never warnings that block, never gates.

---

## 1. When to run the survey

1. **At port start**, whenever the project exists in more than one version/port (intake Q2f ≠ `none`).
2. **When the current base fails its PC proof** — a lane spike stays red on PC. That is the
   trigger to re-survey: don't sink weeks into a base that cannot prove out where it is
   *easier* to prove.
3. When **two or more hard lanes** (graphics, memory, JIT) would be pre-solved by another base.

## 2. Where to look (the survey, in order)

1. **Native Ports catalog — <https://ports.matheusbrauna.com.br/>** — 642 unofficial
   *console games running natively on PC* (source-level/recompilation ports running the
   game's own code, each with its declared project status). Filter by source console
   (Xbox 360: 217 · Xbox: 66 · PS2: 60 · PS3: 42 · N64: 48 · Switch: 41 · …) and by game.
   These are prime Xbox base candidates: their backend already targets PC D3D.
2. **PCGamingWiki** — per-game engine, renderer API, and version landscape.
3. **GitHub topics** — `recomp`, `source-port`, `decompilation`, `remake`, `"<game> port"`.
4. **Homebrew databases** — Switch homebrew / VitaDB / gamebrew.org: weak-hardware ports
   prove memory + no-JIT discipline that maps directly onto AppContainer.

## 3. Candidate ranking — proven transferable work → Xbox lanes

| Candidate base | What it pre-proves | Remaining Xbox work |
|---|---|---|
| **Full recompilation / render-HLE (D3D11/D3D12 backend)** | Graphics lane (backend exists → maps onto G1–G15 guard list), often input/audio abstraction | G-guard adoption, UWP shell, memory clamp, gates |
| **Source port / engine reimplementation (SDL-class)** | Portability, build system, hot paths on modern compilers | SDL3-UWP lane, manifest, audio redirect, gates |
| **Weak-hardware homebrew (Switch/Vita/3DS/Wii)** | Memory discipline, no-JIT/W^X habits, small-footprint tuning | Renderer port (GL→ANGLE/Dozen), input remap |
| **Official PC port** | PC-proven codebase, threading, driver behavior | UWP API-partition fixes (`...FromApp`), AppContainer hardening |
| **Original source (baseline)** | Nothing | Everything — the full 5-step recipe |

## 4. How to phrase it (effort-delta language)

- **Name lanes pre-solved vs remaining gate surface** (A/B/C): "base B solves the graphics
  lane and half of Gate B; remaining ≈ UWP shell + memory clamp + audio redirect."
- **Check the license FIRST** — many recompilations are clean-room, but some community
  ports carry non-commercial or share-alike licenses. A legal blocker beats a technical one.
- **State the risks of the alternative base**: project status (the catalog tracks it),
  upstream activity, documentation quality, distance from the code you know.
- One recommendation, honest and quantified. If the harder base is chosen anyway → proceed.

## 5. The non-forced protocol (binding on the recommending side)

1. Emit **RECOMMENDATION (advisory)** — never a disqualifier, never a gate, never a blocker.
2. Record the survey + decision in `PORT_STATE.md` ("Port base decision").
3. Team picks the harder base → full support, no repetition, no side-remarks in later reports.
4. **Re-open only once**: if the chosen base fails its PC proof twice, re-survey a single time,
   present the delta again, and then respect the final choice permanently.
