# Thin-orchestrator subagent pipeline

Keep the root chat lean on multi-file test audits, project testing audits, and pruning campaigns. The root session owns reading and updating the project's testing notes (per [notes.md](notes.md)), baseline capture, lane partitioning along production owner boundaries, owner approval gates (audit findings, quarantine/retry/CI policy changes), serializing shared test-harness edits, final verification runs, and final reporting.

**When to stay inline:** run ordinary **Writing a test** and **Red tests** work directly in the root chat, as well as a solo-project or narrow-question **Project audit**, a **Test audit** of one owner's few test files, and tiny 1–2 file test fixes where handoff overhead outweighs context isolation.

**When to orchestrate:** when the runtime exposes subagents, run every other **Test audit** and **Project audit**, and every **Campaign**, as a thin orchestrator — do not read whole subsystem test suites, CI history, or multiple audit lanes inline.

## Roles and model routing

| Role | Responsibility | Authority | Model route | When required |
| :--- | :--- | :--- | :--- | :--- |
| **Auditor** | Parallel read-only lane ledgers (`R`/`F`/`C`/`D`), layer plans, junk-pattern sweeps, and project-audit inventory (runner configs, CI workflows, flake history, test samples) | Read-only | `x9_test_quality_auditor_*` (unconfigured: inherited native subagent) | Broad **Test audit**, small-team+ or broad **Project audit** (2–4 disjoint tracks), and **Campaign** Steps 3–4 (one worker per lane) |
| **Editor** | Apply one coherent owner-boundary cleanup/repair batch or Campaign lane cutover, remove unlocked test-only production seams, and run focused tests | Write (assigned lane/batch only) | `x9_test_quality_editor_*` (unconfigured: inherited native subagent) | Authorized multi-file **Test audit** batches and **Campaign** Step 5 lane cutovers (optional for 1–2 file edits) |
| **Reviewer** | Fresh-context preservation review comparing removed tests against keepers and contracts to catch lost protection or vacuous assertions | Read-only (fresh context) | `x9_test_quality_reviewer_*` (unconfigured: inherited native subagent) | Mandatory for any **Test audit** batch removing or rewriting tests that could fail and for **Campaign** Step 6 (one per boundary group) |

Resolve each role's `*_provider`, `*_model`, and `*_effort` keys shallowly from highest to lowest:

1. Explicit model, effort, or runtime named in the user prompt.
2. `<repo-root>/.x9-models.json`, if present.
3. `<repo-root>/.x9-cto.json`, if present.
4. `~/.agents/models.json`, if present.
5. Native subagent on the inherited parent model when the keys are unconfigured.

Keep `Reviewer` on a model that did not author the `Editor` changes when two authorized models are configured. Launch a cross-provider route through the host's cross-provider delegation tool; when the runtime has none, treat that configured route as unavailable. If a configured or user-requested model or provider is unavailable, stop that stage (`BLOCKED`), report the unavailability, and offer an explicit native-subagent route instead of silently substituting another model family.

Only the root session orchestrates; every worker brief forbids nested subagent dispatch.

## Cross-provider data boundary

Before sending private repository source, test fixtures, or CI logs to a role routed to another provider, confirm cross-provider transfer is authorized by the user or repository instructions and keep credentials, tokens, and personal data out of briefs and reports. When cross-provider transfer is not authorized, ask the user once to either authorize the transfer or explicitly approve running that role on a fresh subagent of the active authorized provider; stop that stage (`BLOCKED`) if declined.

## Stage contracts by mode

### Test audit

1. **Discovery (`Auditor`):** split broad scopes into parallel read-only lanes along production owner boundaries plus one cross-cutting junk-pattern sweep. Return only the structured candidate digest (exact test name, `path:line`, failure detected, non-test callers, remaining owner-boundary proof, unlocked production seam, risk, validation command) — never full file dumps.
2. **Authorized batch edits (`Editor`):** apply one owner-boundary batch per change set without touching unrelated files, weakening assertions, or committing. Return changed files, unlocked seam deletions, and exact runner commands with exit codes and matched test counts.
3. **Preservation review (`Reviewer`):** whenever a batch deletes or rewrites tests that could fail, give `Reviewer` the diff, removed tests, keepers, and claimed contract homes as claims to verify (never safety assurances). Return evidence first (`path:line`) plus `VERDICT: PASS` or `VERDICT: REVISE` with specific lost contracts or vacuous assertions. Repair cap: at most one targeted repair pass and scoped re-check before escalating unresolved disputes to the owner.

### Project audit

For a small-team or larger project, or a broad question, dispatch 2–4 disjoint read-only `Auditor` tracks scoped to the project's scale from [project-audit.md](project-audit.md) (for example: test inventory and runner config; CI workflows, timings, and flake/retry history; sampled layer quality against junk patterns; isolation, fixtures, and migration data); run a solo-project or narrow-question audit inline. Only cheap local read-only commands are permitted without owner approval. The root chat synthesizes the ranked report and writes the project notes directly per [notes.md](notes.md).

### Campaign

- **Steps 1–2 (root):** capture pinned baseline counts/failures and partition all subsystem test files and QA scenarios into disjoint lanes.
- **Steps 3–4 (`Auditor`):** dispatch one read-only `Auditor` per lane to produce the `R`/`F`/`C`/`D` ledger and layer plan; root writes durable campaign files under the notes folder.
- **Step 5 (`Editor`):** dispatch lane cutovers sequentially or across strictly disjoint file sets; the root orchestrator serializes edits to shared harnesses, CI routing, and size baselines.
- **Step 6 (`Reviewer`):** dispatch one fresh-context `Reviewer` per boundary group; root tracks every reported gap through restoration and caught mutation proof per [campaign.md](campaign.md#6-preservation-review).

## Failure propagation and no-subagent fallback

- A failed or partial `Auditor` lane is never treated as clean: re-run that lane or record it as uninspected in the audit/campaign report.
- When the active runtime exposes no subagents, run lanes and audits sequentially inline while keeping raw runner output out of the report, and record the missing fresh-context `Reviewer` explicitly (not run / `DEGRADED`) for any batch or campaign that removes or rewrites tests that could fail.
