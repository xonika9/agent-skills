# Thin-orchestrator subagent pipeline

Keep the root chat lean across performance audits, broad diagnoses, local experiment loops, and live metric campaigns. The root session owns metric/guard/budget agreement, owner approval gates (paid calls, non-local profiling/load, CI/operational changes, campaign packs), all `opt_loop.py` invocations, serialized local measurement control, verifying decisive numbers against raw data files, updating durable notes/campaign files, and final reporting.

**When to stay inline:** run narrow **Measurement only** (a single local baseline or telemetry window read), small **Audit** scopes that one pass can inspect completely without flooding context, and small single-file **Bounded fix** edits directly in the root chat, writing any verbose command output to files rather than pasting dumps.

**When to orchestrate:** when the runtime exposes subagents, run multi-area or profile/log-heavy **Audit** and **Diagnosis**, **Experiment loop**, and **Live campaign** as a thin orchestrator — do not read whole codebases across layers, pull raw profiler/trace dumps into root context, or implement iterative experiment hypotheses inline.

## Roles and model routing

| Role | Responsibility | Authority | Model route | When required |
| :--- | :--- | :--- | :--- | :--- |
| **Scout** | Parallel read-only area sweeps (server/DB, client, startup/infra, jobs/dev loop, billing), product mapping, log/trace/profile inspection, and `Pick the metric` surveys | Read-only | `x9_optimize_scout_*` (unconfigured: inherited native subagent) | **Audit** when present areas cannot be inspected completely in one pass or profiler/log output would flood root context, broad/profile-heavy **Diagnosis**, and **Live campaign** discovery/baseline inspection |
| **Worker** | Implement one hypothesis in **Experiment loop** (including `fork_and_flush`), one multi-file local fix in **Audit and fix** / **Bounded fix**, or an isolated coding fallback in **Live campaign** | Write (scoped to single hypothesis/fix) | `x9_optimize_worker_*` (unconfigured: inherited native subagent) | Every **Experiment loop** attempt; optional for multi-file **Audit and fix** / **Bounded fix**; **Live campaign** isolated-subagent execution route |
| **Verifier** | Fresh-context audit of `suspicious_gain` diffs and final cumulative diffs for test/invariant integrity, plus blind verifier in competing proposals when `ce-bakeoff` is unavailable | Read-only (fresh context) | `x9_optimize_verifier_*` (unconfigured: inherited native subagent) | `suspicious_gain` checks, non-trivial cumulative diff review, and competing-proposal fallback without `ce-bakeoff` |

Resolve each role's `*_provider`, `*_model`, and `*_effort` keys shallowly from highest to lowest:

1. Explicit model, effort, or runtime named in the user prompt.
2. `<repo-root>/.x9-models.json`, if present.
3. `<repo-root>/.x9-cto.json`, if present.
4. `~/.agents/models.json`, if present.
5. Native subagent on the inherited parent model when the keys are unconfigured.

Competing proposals in **Live campaign** and **Experiment loop** ideation continue to use `ce-bakeoff` (`bakeoff_*` keys) when installed; `x9_optimize_*` keys govern Scout, Worker, and Verifier stages (including the no-`ce-bakeoff` fallback). Keep `Verifier` on a model that did not author the `Worker` edits when two authorized models are configured. Launch a cross-provider route through the host's cross-provider delegation tool; when the runtime has none, treat that configured route as unavailable. If a configured or user-requested model or provider is unavailable, stop that stage (`BLOCKED`), report the unavailability, and offer an explicit native-subagent route instead of silently substituting another model family.

Only the root session orchestrates; every worker brief forbids nested subagent dispatch.

## Cross-provider data boundary

Before sending private repository source, profiling traces, telemetry logs, or billing exports to a role routed to another provider, confirm cross-provider transfer is authorized by the user or repository instructions and strip credentials, tokens, cookies, personal data, and request payloads from briefs and raw files. When cross-provider transfer is not authorized, ask the user once to either authorize the transfer or explicitly approve running that role on a fresh subagent of the active authorized provider; stop that stage (`BLOCKED`) if declined.

## Stage contracts by mode

### Audit and Diagnosis

- **Reading and profiling (`Scout`):** when **Audit** covers multiple areas that cannot be inspected completely in one pass or when profiler/log output would flood root context, split present product areas (server & database; client; startup & infrastructure; background jobs & dev loop; resources & money) into disjoint parallel read-only `Scout` tracks; combine areas into one inline pass when it can inspect them completely per [audit.md](audit.md). Use 1–2 `Scout` tracks in broad or profile-heavy **Diagnosis** to inspect traces, logs, and hot paths. Give each `Scout` the metric, scenario, conditions, what it must not do (no edits, no paid/non-local queries or load tests without explicit owner approval passed from root), and require raw dumps to stay in external files.
- **Output contract:** distilled findings only — evidence label (`measured`, `code`, `assumed`, `NOT_PROVEN`), `file:line`, caller trace confirming an active path and checked mitigations, decisive numbers with conditions, and paths to raw files.
- **Measurement serialization:** reading/searching `Scout` workers run in parallel, whereas measurements on the same machine run strictly one at a time because concurrent runs distort latency, CPU, and memory. The root orchestrator checks every decisive number against the raw data before reporting.

### Experiment loop

Follow [loop-and-recovery.md](loop-and-recovery.md#1-thin-orchestrator-split-and-worker-brief):

- Root owns `opt_loop.py` (`status`, `begin`, `evaluate`, `confirm`, `report`, `cleanup-baseline`), hypothesis queue, and rollback verification.
- Dispatch a fresh **Worker** (`x9_optimize_worker_*`) per attempt (including `fork_and_flush`) with only the single hypothesis, metric/invariant, file pointers, compact kept/rejected history, and real remaining budget. Workers never run `opt_loop.py` or the benchmark harness, never edit `--state-dir` or `--freeze`, and never see `holdout` cases.
- On `suspicious_gain: true` or before closing a multi-change cumulative diff, dispatch **Verifier** (`x9_optimize_verifier_*`) to confirm work was not skipped, cached unfairly, or achieved by weakening tests/guards.

### Live campaign

Root (headquarters) owns `campaign.md`, immutable `approved-spec.md`, owner gates, and wake-ups per [campaign.md](campaign.md) and [handoff-and-adapters.md](handoff-and-adapters.md):

- Use **Scout** for `Pick the metric` surveys and heavy log/telemetry reads in Stage 1 and Stage 5.
- In Stage 2 competing proposals without `ce-bakeoff`, dispatch read-only **Scout** candidates and a fresh **Verifier** blind judge.
- When Stage 4 uses the isolated coding subagent fallback, dispatch **Worker** with `approved-spec.md` as its sole contract; root verifies the real diff, checks, and live activation before starting the observation clock.

## Failure propagation and no-subagent fallback

- Any failed or blocked `Scout` track leaves its area explicitly unmeasured (`DEGRADED` or `NOT_PROVEN`); never present an uninspected area as fast or clean.
- Workers return any encountered approval need (paid call, non-local query, load test, dependency/CI edit) to the root orchestrator before acting.
- When the active runtime exposes no subagents, run work sequentially in the main context, redirect verbose logs/profiles to external files, re-read `opt_loop.py status` between attempts, and mark the final report `DEGRADED` wherever fresh-context isolation or independent judging was required.
