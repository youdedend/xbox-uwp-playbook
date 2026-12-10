# Verification Before Done — the claim law (§0b)

> **THE IRON LAW: NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE.**
> If you haven't run the proving command in this session, you cannot claim it passes.
> *Skip any step = a guess wearing a claim's clothes.*

## The gate function (before ANY status claim)

0. **KNOW THE BINARY** — confirm which build is actually deployed before trusting
   source analysis: unique log strings date the build (bracket the commit range by
   when each string first appeared). HEAD may contain code that console has never run.
1. **IDENTIFY** — what single command/observation proves this claim?
2. **RUN it fresh** — this session, full output, deployed context where it matters.
   The Visual Studio debugger disables memory and lifecycle limits (FAQ Q120) —
   memory/suspension claims must be proved **deployed** (Ctrl+F5 or Device Portal launch).
3. **READ it** — exit code, failure counts, log markers. "Looks right" is not reading.
4. **MATCH** — output must confirm the claim. If not: state the *actual* status
   with its evidence, never the hoped-for one.
5. **CITE** — record the evidence where the claim travels (PR text, `PORT_STATE.md`):
   `proved by: <command> → <result>, <date>`.

## Port claim → required fresh evidence

| Claim | Requires (fresh) | NOT sufficient |
|---|---|---|
| "Build passes" | Build command exit 0, full log | Lint green, previous run, "should pass" |
| "Runs on Xbox" | Boot log with `XBOX_LOG_STAGE` markers through frame 1, no `Fatal`/XLOG_HR errors (Gate A1) | It launched under the debugger |
| "Bug fixed" | Original symptom re-tested and gone (Q120 deployed!) | Code changed, assumed fixed |
| "Memory fits" | `MemoryManager` numbers **deployed** (debugger removes the limits — FAQ Q120) | Task Manager on the dev PC |
| "Deploy works" | Device Portal/WinAppDeployCmd success + app launches (Q101/Q113) | VS says "deploy succeeded" once |
| "Landmine N avoided" | The rule's own `fix` verified in the built binary (`dumpbin`, audit script, self-test) | The source says the right thing |
| "Port works" | The whole chain: build → deploy → frame 1 → soak test, all evidenced | Any single stage passing |
| "Faster now" | Before/after timings from `PORT_STATE.md` "Build timings" rows | Feeling |

The evidence belongs in the deliverable: PRs that carry their own evidence
(`SKILL_TEST_REPORT.md` is the corpus-level example of this discipline).
