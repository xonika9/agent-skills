# Whole-project health

Choose intensity from the request:

- **Quick health check (default for «что у нас плохо?» without a program request):** read-only diagnosis reported directly in chat. Do not create `docs/health/` files, run `ce-bakeoff`, or start a remediation program; finish with prioritized findings, cleared intentional patterns, coverage gaps, and an offer to start a tracked program if wanted.
- **Tracked Checkup / Deep program (when asked for a formal checkup, multi-model diagnosis, remediation program, or tracked follow-up):**
  - **Checkup:** `ce-bakeoff` (3 independent candidates + judge) on a pinned commit, then 1–2 remediation themes. If no `critical` or `high` problem remains after reality checks and no load-bearing area went uninspected, deliver a short report and stop unless the owner asks for a program.
  - **Deep** (explicit request only, costs several times more): `ce-bakeoff big` (larger configured field, or 3 candidates per available model family), then 2–4 themes (`big` only for high-impact themes).
- **Re-measure:** resume an existing `run.md` via [Re-measure](#re-measure). If the run cannot be identified, ask for it.

## Diagnosis and reality check

Applies to both Quick health checks and Tracked Checkups.

### Prepare the baseline

- Check whether `HEAD` lags upstream via `git log HEAD..@{u}` (or `origin/HEAD`; `git fetch` is allowed, never `git pull`) and warn the owner if behind. For multi-candidate runs, pin one commit so every candidate and judge inspects the same tree; if the working tree is dirty, candidates read the pinned commit and note the dirty tree rather than discarding edits.
- Check binding prior decisions, including `declined` and `accepted` rows in other skills' findings registers (such as `docs/security/findings.md`), so closed topics are not re-proposed. A closed topic whose recorded reopen condition is met becomes an owner question, not a diagnosis problem.
- If prior `docs/health/` runs exist, read the latest `run.md`, `remeasure.md`, and `diagnosis.md` coverage gaps. Verify carried-over thresholds still exist on the current tree, and pass previously fixed problems and uninspected scope as recurrence areas without prior conclusions.

### Evidence bar (no solutions during diagnosis)

- Cover code structure, tests and checks (actively check **silenced quality signals**: lowered coverage caps, blanket lint/type suppressions, disabled tests, hollow verifier scripts or checks that only print, exit `0`, or match no files), delivery/process, docs/rules, repo weight, operations, security, and cost. Orient on recent git churn, reverts, and fix chains; separate first-party code from vendored or generated trees; treat paths excluded from linters or coverage as unmeasured, not clean.
- Require a concrete consequence for users, delivery, operations, security, or cost on the project as it runs today. Reject raw counts (file length, TODO totals, dependency counts), style preferences, and concerns requiring a scale or runtime shape the project lacks. Group symptoms of one root cause into one problem.
- For each problem give: category, impact (`critical`, `high`, `medium`, `low`), verified facts with locations/numbers, root cause, consequence, and status (`PROVEN`, `PARTIALLY_PROVEN`, or `NOT_PROVEN`). Never print secret values (cite location and type; for a leaked secret, note rotation plus history/artifact exposure).
- Include a "considered and cleared" list for intentionally messy load-bearing patterns with source evidence, owner questions for ambiguous intent (evidence both ways), and an explicit coverage/uninspected-scope section. Do not propose fixes or plans during diagnosis — they anchor design before constraints are set.

### Multi-candidate diagnosis and degradation (Tracked Checkup / Deep)

- Candidates run read-only with no prior conclusions, no visibility into other candidates, and only verified read-only live routes.
- Judge under neutral labels: focus verification on interpretive claims, root causes, and reachability rather than deterministic tool exit codes; trace full cross-file call/data paths; never silently drop a `critical` or `high` finding (confirm, move to refuted/cleared with evidence, or mark `NOT_PROVEN`). Coordinator merges the union of verified findings across candidates and checks remaining disputes against source.
- **Unavailable `ce-bakeoff` or subagents:** do not interrupt the user to offer plugin installation. If `ce-bakeoff` is unavailable, run independent read-only candidates across available configured model families (`bakeoff_native_*`, `bakeoff_gpt_*`, `bakeoff_neon_*`) plus a fresh judge (`bakeoff_judge_*`) and mark the run `DEGRADED`. If independent subagents are also unavailable, run a single-context diagnosis and mark it `DEGRADED`. If the user explicitly requested an unavailable method or model, stop and report it instead of silently substituting.

### Reality check

Before presenting final findings or entering owner framing, verify live-dependent claims (server health, open features, production settings, limits, backups, versions, metrics) through verified read-only routes (use a separate read-only worker if the route lives in another repo or machine). Report live facts as numbers and booleans.

Mark each claim as confirmed live, documents only, or `NOT_PROVEN`. Scheduled jobs, backups, alerts, and telemetry count as confirmed live only with a recent run, write, or firing within their expected cadence — never from config alone. An unavailable tool or unreachable environment is a coverage gap, never a clean check. A doc contradicting live state is a stale-documentation finding, not a live bug. Check current docs/config before claiming how a runtime or tool behaves.

## Tracked run folder

Keep one folder per tracked run following repo convention or `docs/health/<YYYY-MM-DD>/` (append `-2` etc. for same-day reruns). Resume an existing `run.md` instead of replacing it. Follow the repository's document-metadata rules (e.g., OKF headers if configured) when creating Markdown files.

- Update shared `docs/health/profile.md` (tracker, merge process, decision log, verified read-only live routes, metric sources) when reusing across tracked runs; defer handoff/worktree discovery until a remediation program is actually needed.
- Coordinator maintains `run.md` with: **mode** (`checkup` | `deep`), **base commit** (+ upstream lag / dirty-tree note), **terminal status** (`in progress` | `COMPLETE` | `DEGRADED` | `NOT_PROVEN` | `BLOCKED` — reason), **dated verbatim owner decisions**, links to `diagnosis.md` / `program.md` / `remeasure.md`, **metric panel** (`Area | Metric | Source & method | Baseline (date, rev) | Right after | Target after 2 weeks | Re-measure`), **re-measure due date**, and **open items** carried forward.
- Write `diagnosis.md` in the user's language containing the base commit, method, summary, verified problem map, refuted/stale/cleared claims, `NOT_PROVEN` items, owner questions, and coverage gaps. Do not archive raw candidate dumps (`raw/`) or `judge.md` inside the repository unless the user explicitly asks for reproducibility archives (redact secrets if archived).

## Remediation program

Stage order matters: verify reality and lock owner constraints before designing solutions, and never skip or infer an owner gate from silence.

### Owner frame

Ask only the questions that change what solutions may propose: budget/hardware limits, closed topics, deletion/archiving permissions, whether past decisions may reopen, boundaries on neighbouring infrastructure, priorities, proposed themes, and unresolved diagnosis questions. Phrase in product-owner terms (user, money, time, risk — not internal file names) with consequences per option. Record answers verbatim in `run.md` as locked constraints.

### Design and anti-bloat rule

Every proposed fix or recurrence guard that adds complexity must name what it replaces and removes. Reject proposals that stack another bespoke script, framework, registry, or long rule doc onto the existing stack; place necessary additions inside existing mechanisms. Prefer mechanical recurrence guards (checks in existing gates, tightening ratchets), changed incentives, or short periodic cleanup over prose rules. Never cut trust-boundary validation, security primitives, idempotency/migration safety, resource cleanup, or the minimum runnable check locking a critical path.

- **Single-theme / straightforward program:** write `program.md` directly without intermediate `groups/` documents or re-assembly.
- **Multi-theme or competing directions:** group problems sharing a root cause or files into sections, or run separate parallel chats/subagents (with distinct working copies when writing concurrently; no product-code edits) when parallel authoring or competing design bake-offs pay off. If competing documents still conflict after one revision round, escalate to the owner instead of looping.
- For each problem give: concrete solution, net reduction (removed vs added), deliberately-not-done items (with reason and reopen condition), rollback/recovery note for live/schema/deletion changes, check `"before → right after → after 2 weeks"` (done only when both later thresholds pass), and recurrence guard. When candidates were compared, summarize chosen base, borrowed pieces, and rejected approaches.

### Seams, verification, and approval

In `program.md`, include a net-reduction table, seam table, wave order, consolidated metric panel, owner decisions, and `NOT_PROVEN` items (each becomes a Wave 1 check before dependent edits). Resolve:

- single owner and change order for shared files and hot paths;
- live dependencies of any deletion across code, deploy scripts, ops docs, and neighbouring infrastructure;
- duplicate or contradictory solutions across themes;
- base drift on `main` since the pinned commit and open PRs touching the same code.

For multi-theme or high-risk programs, run a fresh read-only completeness pass (every problem covered, every seam owned, consistent wave dependencies, disjoint concurrent write sets) when subagents are available; if unavailable, note the skipped check (`DEGRADED`). Present the consolidated program and decisions to the owner in plain language for explicit approval.

### Handoff

After owner approval:

- Record baseline numbers in `run.md` with date, revision, source, and exclusions (durations as median and p95 with sample count; missing/empty readings as `NOT_PROVEN`, never `0`). Missing baselines become the first work item.
- Update the project's decision log only if approval covers that write; otherwise keep decisions in `run.md`.
- Draft work items via `x9-cto` (**Task graph** mode) when available and implementation-ready. Program approval alone does not authorize publishing tracker items; without write authorization, hand the program and run folder to the user or delivery owner. Before creating authorized tracker items, check for duplicates or already-done work; make each item one independently checkable result (goal, closed problem, "right after" check, wave start condition, seams) and separate live-system items requiring further approval.
- Add one re-measure item dated two weeks after the planned end of the last handed-off wave and record the date in `run.md`. Do not schedule an automatic run unless asked.

## Re-measure

Start from `run.md` (compatible with existing `docs/health/` folders). Reconcile against the tracker, current `main`, and live state to confirm which items and recurrence guards actually landed, when, and in which revision — do not rely on tracker status alone.

Verify comparability before scoring: if measurement scope, exclusions, or window changed since baseline, mark the metric `NOT_PROVEN` (noting the method drift) instead of `held` or `improved`. Otherwise re-measure every panel metric with the same method, source, and comparable window.

Assign each metric one verdict: `held`, `improved but short of target`, `unchanged and short of target`, `regressed`, or `NOT_PROVEN`. For regressions, check whether the recurrence guard landed and held. Write `remeasure.md` in the run folder, update terminal status in `run.md`, and carry regressions, unchanged metrics, and unlanded items to the next run's recurrence list.

## Done

- **Quick health check:** prioritized findings with concrete consequences and source/live evidence, cleared intentional patterns, explicit coverage gaps, and zero repo writes.
- **Tracked Checkup / Deep:** `run.md` with mode, base commit, owner decisions, metric panel, and terminal status (`COMPLETE`, `DEGRADED`, `NOT_PROVEN`, or `BLOCKED` with limitation); `diagnosis.md` without solutions; plus, for a program, `program.md` with resolved seams, owner approval, handoff/tracker items, and recorded re-measure date.
- **Re-measure:** `remeasure.md` with verified landed state and comparability-checked verdicts for every metric, plus updated `run.md` status.
