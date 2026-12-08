# Xbox 10-Foot Console UI Design System (Game-Adaptive, Anti-Slop)

Distilled from **`pbakaus/impeccable`** (Craft Floor, Modes, Anti-Slop rules), **`nextlevelbuilder/ui-ux-pro-max-skill`** (Semantic Token Architecture & UX Priority Hierarchy), and real shipping Xbox Dev Mode UIs (`Cosmo/KytyPS5`, `BBCPrince/XStation-UWP`, `JYRS20/WWHD-UWP`), adapted specifically for **Xbox Series X|S 10-foot TV, controller-driven ImGui / WinUI 2 / D3D12 launchers and in-game overlays**.

---

## 1. Core Philosophy: Commit to the Game's World From Build #1

Never ship default dark-gray Dear ImGui windows, floating debug boxes, or generic "AI slop" dashboards. Even on v1, a launcher takes only ~200 lines of themed layout code to look like an official console edition.

### Two Modes (from `Impeccable`)
- **Launcher Home / Title Screen = `Experience` Mode:** Let the game's atmosphere, palette, and key art (loaded from the user's own dump `sce_sys/pic1.png` / `icon0.png` if present, or a clean procedural atmospheric backdrop in the game's palette) lead full-bleed from the first viewport. The UI recedes cleanly into a restrained left or lower-third column.
- **Settings, Shader Progress & In-Game Quick Menu = `Operate` Mode:** Fast scanability, high contrast, crisp alignment, side-panel drawer over dimmed gameplay (`KytyPS5` style), and tabular numerals for FPS / RAM / frame-time / shader counts.

---

## 2. Xbox 10-Foot TV & Controller Craft Rules (Non-Negotiable)

| Rule | Exact Console Spec (1080p baseline, scale proportionally at 4K) |
|---|---|
| **TV Overscan Safe Area** | Keep all interactive elements inside **5% margins** (`96 px` left/right, `54 px` top/bottom at 1920×1080). |
| **10-Foot Typography** | NEVER use desktop 13px ImGui default! Body: **22–26 px**, Section headings: **28–34 px**, Game title hero: **48–64 px**, Footer hint bar: **20–22 px**. Always use **tabular digits** for FPS, MiB, and percentages so numbers don't jitter. |
| **Contrast Floor** | Primary text ≥ **4.5:1** contrast; large headings ≥ **3:1**. Tint secondary/muted text from the game's palette hue — NEVER muddy gray-on-gray. |
| **Controller-First Navigation** | Every screen navigable 100% by D-pad / Left Stick + `A`/`B`/`X`/`Y`/`LB`/`RB`. Unmistakable focus highlight (crisp 2–3 px accent border + subtle fill tint + smooth ~150 ms ease-out transition). Zero mouse-only widgets. |
| **Single Bottom Hint Bar** | Anchor one clean Xbox-style button prompt bar along the bottom safe margin (e.g., `(A) Play   (X) Settings   (Y) Choose Folder   (B) Back`) using consistent drawn/vector Xbox glyphs — NEVER raw emoji or ASCII `[A]` hacks. |
| **Real States** | Design explicit, calm **Empty** (no dump found → clear 1-step folder picker / `D:\DevelopmentFiles` guidance), **Progress** (shader baking with progress bar, ETA, and live counts), and **Error** states (plain problem + exact recovery action). |

---

## 3. Hard Anti-Slop Bans (from `Impeccable` Craft Floor)

1. **NO default Dear ImGui window chrome** (no title bars, collapse arrows, resize grips, or floating draggable boxes on console).
2. **NO nested cards inside cards** and no repetitive grids of identical icon+heading+text boxes.
3. **NO kicker/eyebrow micro-labels** stacked above headings — let the heading carry its own weight.
4. **NO gradient text**, no neon zero-offset glow halos, no one-sided colored accent bars down the side of rounded boxes.
5. **NO emoji or random Unicode glyphs as UI icons** — draw crisp vector/SVG or custom font-atlas icons in one consistent stroke weight.
6. **NO scattered raw hex/RGBA literals** inside UI draw calls — define a single `ThemeTokens` struct (`bg`, `surface`, `surface_elevated`, `border`, `accent`, `accent_soft`, `text_primary`, `text_muted`, `danger`, `success`, `focus_ring`) and drive every widget from it.
7. **NO jarring 0 ms state snaps or sluggish >350 ms animations** — use one cohesive exponential ease-out (`~140–220 ms`) for focus transitions and drawer slides.
8. **NEVER block Frame 1** loading heavy fonts or cover art synchronously — present Frame 1 immediately with the themed backdrop and stream cover art asynchronously.

---

## 4. Game-Adaptive Theme Tokens (Define `DESIGN.md` + `ThemeTokens` Per Game)

Every port should commit a short `DESIGN.md` (palette, font pairing, layout, states) and map it directly to a `ThemeTokens` struct matching the game's exact identity:

| Game / Genre | Background / Surface | Primary Text / Muted | Signature Accent | Typography & Vibe |
|---|---|---|---|---|
| **Bloodborne** *(Victorian Gothic)* | `#0B0A0D` / `#16131A` | `#E8DFCE` / `#9E9386` | Blood Crimson `#D43A46` + Tarnished Brass `#B69156` | Classic serif display (Cinzel / Cormorant) + clean sans body; hairline metallic dividers, cathedral stillness. |
| **Gravity Rush 2** *(Art-Nouveau / Cel)* | `#111428` / `#1B203D` | `#F5F2EB` / `#A7B0D0` | Sunlit Amber `#F2B63D` + Gravity Violet `#7C6CF6` | Bold geometric sans (Manrope / Space Grotesk); crisp high-contrast panels, warm daylight-sky accents. |
| **P.T.** *(Analog Psychological Horror)* | `#050506` / `#101113` | `#DCE0DA` / `#7C827B` | Clinical Red `#C93B3B` + Pale Tungsten `#C7C2B4` | Stark minimal sans/mono hybrid; extreme negative space, zero decorative borders, unsettling restraint. |
| **Demon's Souls** *(Boletarian Fog & Iron)* | `#101318` / `#1A2028` | `#EAE6DC` / `#8C97A4` | Soul-Mist Blue `#7DA9CF` + Forged Iron `#748294` | Solemn serif display + crisp sans body; cool mist gradients, stone-carved hierarchy. |
| **Dynamic Adaptation (Any New Game)** | Sample dominant dark tone from game's `pic1.png` / key art (clamped to L ≤ 12% for TV contrast) | Warm or cool off-white tinted to match backdrop hue | Sample vibrant accent from game's logo/key art (verified ≥ 3:1 contrast) | Pick display font matching the game's era/genre (serif for fantasy/gothic, geometric sans for sci-fi/action, condensed for arcade/racing). |

---

## 5. Implementation Checklist for Xbox UWP Agents

1. **Create `DESIGN.md`** in the repo defining the game's palette tokens, display/body font pair (bundled OFL `.ttf` in `Assets/Fonts/`), safe margins, and screen flow (`Home`, `Choose Dump`, `Shader Prep`, `Settings`, `In-Game Side Drawer`).
2. **Centralize `ThemeTokens`** in one header (`ui_theme.h`) — zero hardcoded colors in widget code.
3. **Load bundled OFL fonts** (`Manrope` / `Cinzel` / `Inter` / etc.) cleanly into the ImGui/WinUI atlas at real 10-foot sizes (scaled by `display_height / 1080.0f`).
4. **Render full-bleed atmospheric backdrop** (user's `pic1.png` with dark scrim gradient if found, otherwise a subtle themed atmospheric gradient — NEVER a flat black void or gray box).
5. **Audit against the Craft Floor** before shipping: 4.5:1 text contrast, 5% TV safe area, 100% controller navigation, single bottom Xbox hint bar, tabular numbers on all telemetry, zero default ImGui chrome.

---

## 6. Crisp High-DPI Xbox Dashboard Tiles & Splash Art (Zero Stretching / Zero Placeholders)

Never ship 100-byte placeholder PNGs, generic emulator icons, or stretched 16:9 images squashed into 1:1 tiles on the Xbox Home Dashboard. Every port MUST include sharp, game-specific artwork properly cropped to each tile's exact aspect ratio:

| Manifest Asset | Aspect Ratio | Crisp Target Size (`scale-200` / HD) | Composition Rule |
|---|---|---|---|
| `Square44x44Logo` | `1:1` | `88×88` (or `176×176` `scale-400`) | Clean monogram / crest centered with 15% padding |
| `Square71x71Logo` | `1:1` | `142×142` | Same crisp square key-art crop |
| `Square150x150Logo` | `1:1` | **`300×300`** (`scale-200`, or `600×600` `scale-400`) | Primary Xbox Dashboard tile — **center-crop (`cover`), NEVER stretch!** |
| `Wide310x150Logo` | `2.07:1` | **`620×300`** (`scale-200`, or `1240×600`) | Wide landscape key art + clean title wordmark |
| `Square310x310Logo` | `1:1` | **`620×620`** (`scale-200`) | Large Xbox tile — crisp high-res square key art |
| `StoreLogo` | `1:1` | `100×100` (`scale-200`) | Clean icon/logo mark |
| `SplashScreen` | `2.07:1` | **`1240×600`** (`scale-200`, or `2480×1200` `scale-400`) | **Transparent PNG** with centered game logo/wordmark ONLY (no hard rectangular box!) over `<uap:SplashScreen BackgroundColor="..."/>` matched to `ThemeTokens.bg` |

- **Never stretch across aspect ratios:** Always resize using **center-crop (`cover`) + Lanczos resampling** (never naive `resize(w, h)` that distorts faces/logos).
- **Use game-specific art only:** Either use user-supplied high-res artwork for the specific game (or clean custom-rendered game-themed key art matching `DESIGN.md` if no art is bundled) — never unrelated stock icons or tiny solid-color squares.
- **Zero ugly boxed splash screen / zero black flash:** Xbox UWP **always** centers `SplashScreen.png` inside the TV over `<uap:SplashScreen BackgroundColor="..."/>` (it does NOT stretch it full-screen). Putting a rectangular photo in `SplashScreen.png` creates an ugly floating box. Instead, use a **transparent PNG** with only the crisp game logo/emblem, set `BackgroundColor` to `ThemeTokens.bg`, and present Frame 1 immediately with that exact same `ThemeTokens.bg` clear color so Dashboard → Splash → Launcher transitions seamlessly with zero black screen.

---

## 7. Field-Proven AAA Console UI Polish & Universal Built-In USB Browser

1. **Real CC0 Xbox Series X|S Button Icon PNG Sprites (NEVER hand-drawn text circles!):**
   - Bundle high-resolution **Kenney Input Prompts — Xbox Series (`Double` @2x, `128×128`)** CC0 PNGs (`A`, `B`, `X`, `Y`, `LB`, `RB`, `D-Pad`, `View`, `Menu`, `LS`, `RS` — reachable via GitHub mirror `shorepine/kenney` under `Input Prompts/Xbox Series/Double/` with `LICENSE.txt`) into `Assets/icons/`.
   - Give wide word/pill icons (`Menu`, `View`, `LB`, `RB`) **`~1.45×` width** so they are never squished into circles.
   - Always use **`LS / RS`** (NEVER PlayStation `L3 / R3`), default controller button prompts to **`Xbox`**, and render **EXACTLY ONE** unified bottom hint bar (never duplicate hints inside a card + bottom bar).
2. **Authentic Game-Matched OFL Typography & Generous Padding:**
   - Never use generic/Linux-looking DejaVu Sans or raw monospace for UI prose. Pair a game-appropriate OFL display font (e.g., **Cinzel** / **Cormorant Garamond** for dark-fantasy titles like Demon's Souls & Bloodborne, or clean editorial sans/serif) with **Source Sans 3** / **Inter** / **Segoe UI** for body/options, reserving monospace strictly for log viewers and file paths.
   - Enforce generous inner padding (`>= 24–28px` on cards, `>= 20–24px` inside buttons/rows/code boxes, and `>= 15px` gap between slider thumbs at `100%` and right-aligned `%` labels).
   - Never leak internal C++ struct/variable names into user-facing strings.
3. **Universal Built-In 10-Foot USB / Storage Folder Browser (No `FolderPicker`, No Mandatory Folder Names):**
   - Enumerate `E:\`, `D:\`, and `LocalState` directly via `FindFirstFileExFromAppW` with live game-validation badges and free-space readouts. Accept **ANY** user-selected folder, persist it atomically in `LocalState`, and keep auto-discovery as a fallback only.
4. **Safe Mode Auto-Unlatch:**
   - Console users quit via Xbox Guide / PLM rather than desktop Exit. Automatically clear the crash-loop / Safe Mode marker after **30–60 seconds of healthy presented gameplay** so one past crash never latches Safe Mode permanently.
5. **Painter's Order & Real Host-Rendered 1080p Preview Gates:**
   - Always draw key-art backdrops (`pic1.png` / `pic0.png` / official wallpaper) **FIRST** under a dark contrast scrim — never paint an opaque gradient over them.
   - Render real 1920×1080 preview screenshots (Gate 1 tiles/splash + Gate 2 every UI screen) and visually verify them before shipping.


