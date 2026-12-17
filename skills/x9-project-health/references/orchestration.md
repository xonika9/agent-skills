# Thin-orchestrator subagent pipeline

Keep the root chat lean across repository-wide architecture audits, health checkups, and cleanup campaigns. The root session owns `profile.md`, `run.md`, pinned-commit and baseline tracking, owner gates (owner frame, program approval, public-API/migration deletion approval), seam resolution, final synthesis, and terminal status (`COMPLETE`, `DEGRADED`, `NOT_PROVEN`, `BLOCKED`).

**When to stay inline:** run a focused **Ratchet** (adding CI limits without editing product code), a narrow **Re-measure** (a few local metrics on an existing `run.md`), and small single-context cleanup or subsystem audits directly in the root chat.

**When to orchestrate:** when the runtime exposes subagents and the scope splits into disjoint tracks or will not fit cleanly in one context, run **Architecture audit**, **Repository cleanup** (`Audit` and `Campaign`), and **Whole-project health** (`Checkup` / `Deep`) as a thin orchestrator — do not scan large repositories, run dead-code/clone sweeps across workspaces, or author and visually render HTML architecture reports inline.

## Roles and model routing

| Role | Responsibility | Authority | Model route | When required |
| :--- | :--- | :--- | :--- | :--- |
| **Scanner** | Read-only codebase, boundary, hotspot, dead-code/clone (`knip`, `jscpd`, callers), and external-repo/live reality checks | Read-only | `x9_project_health_scanner_*` (unconfigured: inherited native subagent) | Multi-track or large **Architecture audit** (1–3 tracks), **Cleanup Audit/Campaign** baseline (disjoint workspaces/categories), and **Checkup** reality checks |
| **Writer** | HTML architecture report build with `x9-diagrams`, `validate_report.py`, and browser render check (`1280px` and `390px`) | Write (target HTML report only) | `x9_project_health_writer_*` (unconfigured: inherited native subagent) | **Architecture audit** only |
| **Worker** | Execute one bounded dead-code/duplication cleanup wave inside an explicit scope without touching unrelated edits | Write (assigned wave scope only) | `x9_project_health_worker_*` (unconfigured: inherited native subagent) | **Cleanup Campaign** waves (optional for tiny single-file waves) |
| **Verifier** | Fresh-context completeness pass on `program.md` and preservation review of high-risk/large cleanup waves | Read-only (fresh context) | `x9_project_health_verifier_*` (unconfigured: inherited native subagent) | **Checkup** Stage 5 completeness pass; **Cleanup Campaign** waves > ~1,000 lines or removing routes/public exports/schemas/coupled tests |

Resolve each role's `*_provider`, `*_model`, and `*_effort` keys shallowly from highest to lowest:

1. Explicit model, effort, or runtime named in the user prompt.
2. `<repo-root>/.x9-models.json`, if present.
3. `<repo-root>/.x9-cto.json`, if present.
4. `~/.agents/models.json`, if present.
5. Native subagent on the inherited parent model when the keys are unconfigured.

`Checkup` and `Deep` use `ce-bakeoff` and its own `bakeoff_*` routing when installed; on fallback without `ce-bakeoff`, keep multi-family independence by routing candidates through `bakeoff_native_*`, `bakeoff_gpt_*`, and `bakeoff_neon_*` and the judge through `bakeoff_judge_*` (marking `DEGRADED` when fewer than two model families are available). `x9_project_health_*` keys govern the non-bakeoff stages. Keep `Verifier` on a model that did not author the work under review when two authorized models are configured. Launch a cross-provider route through the host's cross-provider delegation tool; when the runtime has none, treat that configured route as unavailable. If a configured or user-requested model or provider is unavailable, stop that stage (`BLOCKED`), report the unavailability, and offer an explicit native-subagent route instead of silently substituting another model family.

Only the root session orchestrates; every worker brief forbids nested subagent dispatch.

## Cross-provider data boundary

Before sending private repository source, internal run folders, or live-environment telemetry to a role routed to another provider, confirm cross-provider transfer is authorized by the user or repository instructions and keep credentials, tokens, and personal data out of briefs and reports. When cross-provider transfer is not authorized, ask the user once to either authorize the transfer or explicitly approve running that role on a fresh subagent of the active authorized provider; stop that stage (`BLOCKED`) if declined.

## Stage contracts by mode

### Architecture audit

1. **Scanner (1–3 parallel read-only tracks):** inspect component boundaries, dependency direction, data/behavior ownership, coupling, duplication, and change hotspots. Return a distilled evidence packet (`path:line`, dependency edges, candidate comparison facts, counter-evidence) — never full file dumps.
2. **Writer (single writer for the HTML report):** root resolves live `codebase-design` availability from the current-runtime catalog per [report-contract.md](report-contract.md#method) and passes it to `Writer` alongside the decision question, target report path, and verified evidence packet. `Writer` loads [report-contract.md](report-contract.md) and `x9-diagrams`, writes the single HTML report, runs `validate_report.py`, and inspects real browser renders at `1280px` and `390px` (via `x9-browser-session` when needed). Returns the report path, `Method`/`Structure`/`Render` statuses, exact `validate_report.py` exit status, and wide/narrow screenshot paths.
3. **Root acceptance:** inspects the screenshot paths and statuses (cold-reader legibility check) and sends at most one targeted repair pass to `Writer` if layout or diagram clarity fails before reporting the final result.

### Repository cleanup (Audit and Campaign)

- **Audit & baseline:** coordinator pins the revision and records existing working-tree edits; dispatches read-only **Scanner** tracks along disjoint workspaces or categories (production dead code, scripts/fixtures, cross-file clones/assets) per [prune-audit.md](prune-audit.md). Scanners return confirmed candidates with caller traces, uncertain/dynamic items, and tool gaps. Coordinator owns aggregate counts, wave plan, and final verification.
- **Campaign waves:** coordinator snapshots the affected public surface before each wave and dispatches one **Worker** per wave with an explicit file/category fence and prohibition on weakening tests, changing production behavior, or running git commits/resets. After the Worker returns, coordinator diffs the public surface, runs type/lint/build/test checks, and dispatches **Verifier** (fresh read-only context) whenever the wave exceeds ~1,000 lines or removes routes, public exports, schemas, or coupled tests per [prune-campaign.md](prune-campaign.md#close-each-wave). Coordinator tightens CI limits only after verification passes.

### Whole-project health (Checkup / Deep)

- **Profile & Diagnosis:** coordinator owns `profile.md`, pinned commit, and `run.md`; uses `ce-bakeoff` (or, on fallback, candidates routed by `bakeoff_native_*`, `bakeoff_gpt_*`, and `bakeoff_neon_*` with a judge on `bakeoff_judge_*`, marked `DEGRADED` when fewer than two model families are available) per [checkup.md](checkup.md) and [diagnosis.md](diagnosis.md).
- **Reality check:** delegate read-only **Scanner** workers for live status routes, especially when they live in another repository or linked machine.
- **Groups & Seams:** multi-group or competing solution design runs in separate chats/subagents per [program.md](program.md#groups); coordinator merges seams into `program.md` and dispatches **Verifier** for the Stage 5 completeness pass before presenting the program for owner approval.

## Failure propagation and no-subagent fallback

- A failed or partial `Scanner` track becomes an explicit coverage gap (`DEGRADED` or `NOT_PROVEN`); never treat an uninspected workspace or failed analyzer as clean.
- If a required `Verifier` preservation review cannot run in a Cleanup Campaign, leave the wave unapproved and stop before the next wave per [prune-campaign.md](prune-campaign.md#close-each-wave).
- When the active runtime exposes no subagents, run the active mode inline while preserving every baseline, validation, and status rule, and mark the run `DEGRADED` wherever independent fresh-context verification or candidate separation was required.
