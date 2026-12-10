# Build Iteration Protocol — never pay 10 minutes twice

> **The rule:** a failed build leaves the most valuable cache you will ever have.
> Fix → re-run the **same** command (incremental) → expect a small fraction of the
> first build's time. Never `clean` / `/t:Rebuild` / `rm -rf build` after a failure
> unless §5 says so.

## 1. Why agents get this wrong (the 10-minutes-twice failure)

1. **Stateless mental model** — "build" is treated as a command to re-run, not a
   stateful process whose expensive output (.obj files, linked libs, packed deps)
   already sits on disk, paid for by attempt #1.
2. **Clean-rebuild bias** — after a failure, "start clean to be safe" is the path of
   least reasoning. Training data models clean builds (CI starts from a fresh
   checkout), so "full build" looks like the unit of work.
3. **Monolithic pipelines** — one command does compile → link → pack → sign; when the
   *last* stage fails (pack/sign/audit — the common ones), everything gets re-run even
   though only that cheap stage needed re-running.
4. **No timing feedback** — nothing measures wall-time per stage, so the waste stays
   invisible and the agent never notices attempt #2 should have taken 30 seconds.
5. **Ephemeral workspaces** — sandboxed agents can lose the build dir between turns,
   reinforcing statelessness unless caches are externalized (§4).

CMake, MSBuild and ninja are **incremental by default**: the second run compiles only
changed translation units and their dependents, then links. The saving is mostly
achieved by *not cleaning*.

## 2. The loop

1. **First build** = full (deps + all TUs). Expected and expensive. **Log stage times**
   (configure / compile / link / pack / sign) into `PORT_STATE.md`.
2. **Failure** → read the log and name the **failing stage** before touching code.
3. **Fix → re-run the same build command.** `cmake --build .`, `msbuild <sln> /m
   /t:Build`, `ninja` — all incremental. Do NOT configure from scratch, do NOT clean.
4. **Stage-aware retry:** if the failure was at link/pack/sign, re-run ONLY that stage
   (`msbuild /t:<project>`, `makeappx`, `signtool`, the audit script) — seconds, not minutes.
5. **Expect** incremental ≈ **5–20%** of full; link-only < 30 s. If an incremental run
   costs ≈ a full run, the cache is broken — go to §5, don't accept the slowness.

## 3. Stage map (the UWP pipeline)

`configure → compile TUs → link → makeappx pack → signtool → deploy/audit`
Most "10-minute build failures" land at pack, sign, or the import audit — every one of
those is cheap to redo alone against an already-built tree.

**Inner-loop shortcut — skip pack/sign entirely (FAQ Q124):** **loose file registration
(LOFS)**, officially supported on Xbox — register the unpacked layout from a network
share (Device Portal Apps Manager → "Register from Network Share", or
`WinAppDeployCmd registerfiles`). Static assets hot-swap; only code changes need a
compile. Pair with **Ctrl+F5** (deploy without the debugger — the debugger disables
memory/lifecycle limits and lies to you, FAQ Q120). Final validation still uses a
signed package.

## 4. Cache layers — keep ALL of them warm

| Layer | What it saves | Notes |
|---|---|---|
| **`build/` tree itself** | all compiled `.obj`s | the primary cache; never wipe casually |
| **sccache / ccache** (`SCCACHE_DIR`) | cross-attempt, cross-branch TU reuse | MSVC: pass **`/Z7`**, NEVER `/Zi` — `/Zi` makes sccache miss every TU (CI playbook rule 23) |
| **vcpkg binary cache** (`VCPKG_DEFAULT_BINARY_CACHE`) | dependency rebuilds — often the biggest single cost | point it at a persisted path |
| **MSBuild** | worker warm-up | `/m` parallel; don't disable node reuse locally |
| **ninja lanes** | precise re-scope | `ninja` (incremental); avoid re-running `cmake` configure unless inputs changed |

**Ephemeral workspaces:** if your sandbox resets between turns, externalize the caches
— persisted `SCCACHE_DIR` / `VCPKG_DEFAULT_BINARY_CACHE` paths, `actions/cache@v4` in
CI, or a prebuilt-deps release repo (CI playbook rule 22). Record cache locations in
`PORT_STATE.md` so the next session restores warm.

## 5. When a CLEAN build is actually correct (rare)

Toolchain/SDK/CRT change · PCH/ILK corruption symptoms · `.rc`/manifest regeneration
loops · "compiles after reconfigure" mysteries · linker errors that make no sense.
**Even then:** clean only the build tree — keep sccache/vcpkg caches warm.

## 6. Timing discipline

`PORT_STATE.md` keeps: full first build · typical incremental · link-only. A sudden
incremental ≈ full is a **cache regression** — investigate (§4) instead of accepting
10-minute iterations as normal.
