---
name: x9-metric-loop
description: Run a multi-iteration optimization loop on one live system metric across deploys and real observation windows — queues, release pipelines, production latency, cloud or LLM spend, reliability, or product funnels — or pick one live bottleneck metric to start such a campaign — «улучши живую метрику между выкатками», «штаб оптимизации», «выбери главную метрику на месяц и улучши по окнам», «продолжи кампанию оптимизации», "run a live metric optimization loop", "pick one live bottleneck metric to tune over observation windows". Not for whole-project technical health audits (x9-project-health), one-pass locating or fixing of a named speed, load, or cost problem (x9-performance), test or CI stage setup (x9-test-quality), automated local keep/revert loops (ce-optimize), one-off option comparisons without delivery (ce-bakeoff), or single-bug diagnosis (ce-debug).
---

# Metric loop

Act as the optimization headquarters for one live metric across multiple iterations. Ground each cycle in primary telemetry and code, test competing interventions with independent judging before changing anything, hand implementation out so headquarters stays focused on state and measurement, and verify every shipped pack on comparable real load until the target is met or further gains stop paying off.

The [onboarding declaration](references/onboarding.json) lists optional companion skills and runtime features.

## Entry modes

Choose the entry route before reading deeply:

- **Targeted campaign:** the user names a problem or live metric. Settle the exact target metric (what is measured, from which event to which, and from which source), guard metrics that must not degrade, minimum worthwhile gain, hard constraints, wait/iteration budget, and spend cap. Ask once only for load-bearing ambiguities that context cannot settle.
- **Periodic metric sweep:** the user wants a recurring review to pick one live operational or product metric to tune over observation windows (for whole-project technical health checkups, route to `x9-project-health`). Survey live telemetry, incident or delivery logs, and existing project notes — delegating deep domain audits to `x9-performance` or `x9-test-quality` when needed — rank the top 2–3 metric bottlenecks by measurable impact and evidence, and ask the owner to select one metric before starting Iteration 1.
- **Resume:** a campaign folder already exists or a scheduled wake-up fired. Follow [campaign state](references/campaign-state.md#resume-reconciliation) first: reconcile durable files against live git, deploy, and tracker state before acting.

## Authority and headquarters boundary

- **Read-only discovery runs without asking:** inspect code, logs, metrics, traces, and prior notes, and run non-mutating queries that add no material load or cost to shared or production systems. Profilers, load tests, heavy analytical queries, or paid calls against shared or production systems need owner approval naming the target and budget.
- **No silent mutations:** never alter production settings, shared queues, CI or verification harnesses, live databases, or ship an optimization pack without explicit owner approval.
- **Protected invariants:** never buy metric gains by weakening tests, checks, timeout policies, isolation, safety guardrails, or data freshness, or by hiding work outside the measured window.
- **Headquarters never edits product code or live config directly:** every approved change (including config or flag flips) goes through an external execution handoff or owner execution. This keeps long-lived campaign context clean across days and prevents self-certification.
- **Single writer:** headquarters is the sole writer of campaign files and any linked tracker card; executors and judges return results to it.
- **Secrets:** keep tokens, credentials, cookies, and personal data out of campaign notes, specs, and reports.

## Iteration loop

Run stages in order. Stage 5's verified after-window may serve as the next baseline; Iteration N+1 then enters at Stage 2.

1. **Baseline and diagnosis.** Measure the current window from primary sources and read the campaign's rejected-ideas registry plus any project notes so settled dead ends are not repeated without new evidence. Label every finding `measured`, `code`, `assumed`, or `NOT_PROVEN` in campaign artifacts. Prefer a cheaper locating measurement over guessing when the main cost driver is still unclear.
2. **Competing solution design (every iteration).** Write one shared evidence brief (baseline numbers, primary source pointers, active constraints, and unknowns) and run competing proposals with independent judging against real code and logs via [handoff and adapters](references/handoff-and-adapters.md#competing-proposals). Headquarters never skips this stage on its own — a single context cannot see its own blind spots — and skips competition only when the owner explicitly waives it for that iteration.
   - Run a second tightening round only when Round 1 picks a broad direction whose implementation still leaves high-risk edge cases unresolved.
   - Apply any external constraint that arrived mid-flight (code freeze, parallel-track ownership, policy limit) as a hard filter before finalizing the pack: route valid out-of-scope findings to their owning track, or surface a high-value exception to the owner separately with measured numbers rather than bundling it in.
   - Pair unproven or shared-system levers with safe rollout controls from [measurement and rollout](references/measurement-and-rollout.md#safe-rollout-controls).
3. **Owner gate.** Present one recommended pack in outcome terms — expected visible effect (range or upper bound, explicit when unmeasured), cost or load impact, regression risk, rollout protection, rollback path, and any trade-off (such as cutting an earlier observation window). List rejected or deferred alternatives briefly with reasons; do not ask the owner to choose between low-level mechanisms. Wait for explicit approval before dispatch.
4. **Execution handoff and wake-up.** Write the immutable `approved-spec.md` with a stable `pack_id`, update `campaign.md`, hand implementation off, and set the control-measurement wake-up per [handoff and adapters](references/handoff-and-adapters.md).
5. **Control measurement and next edge.** At wake-up, reconcile delivery (commit/release, diff, and verification evidence) and current constraints, then compare comparable before/after windows per [measurement and rollout](references/measurement-and-rollout.md):
   - check micro-signals (did each individual fix eliminate its targeted cause?),
   - check the macro target metric,
   - check every guard metric (recommend rollback first if a guard regressed),
   - identify where the bottleneck moved next.
   - Route explicitly: start Iteration N+1, extend observation once if volume is below the sample floor within the agreed wait budget, roll back, or close with a terminal status.

## Durable state

Store campaign artifacts in the repository's documentation tree — following local conventions first, otherwise `docs/metric-loops/<campaign-slug>/` — while keeping bulky raw logs and dumps in a git-ignored local directory. See [campaign state](references/campaign-state.md) for layout, resume reconciliation, and rejected-ideas tracking.

## Stopping, budgets, and statuses

Close a campaign with one terminal status:

- `COMPLETE` — the target metric reached its goal on comparable live load, all guard metrics hold, and no temporary diagnostic hacks remain active.
- `PLATEAU` — two consecutive verified iterations move their micro-signals without moving the macro metric by at least the minimum worthwhile gain, or the upper bound of all remaining feasible levers within active constraints falls below that gain or risk bar.
- `BLOCKED` — an active freeze, missing telemetry access, or unresolved prerequisite blocks every worthwhile lever; name the exact unblocking condition.

Qualify an iteration — or a terminal close — with an evidence verdict whenever applicable:

- `DEGRADED` — independent proposal judging did not run (without an explicit owner waiver), or a guard metric stayed unmeasured; name the exact gap.
- `NOT_PROVEN` — the observation window was too small, noisy, or confounded to confirm an effect.

Bound retries and waits explicitly:

- When the campaign's agreed budget (iterations, spend, or calendar limit) is exhausted, close with the terminal status supported by current evidence (qualified with `NOT_PROVEN` or `DEGRADED` if needed) and name the exhausted budget.
- When an observation window fails to reach the sample floor within the agreed wait window or budget, stop extending automatically: ask the owner whether to extend once more or close qualified as `NOT_PROVEN`.

## Done

An iteration turn is done when:

- `campaign.md` and the current `iter-<N>/` files in the campaign folder match observed repository and telemetry state, with exact windows, commits, and raw-evidence pointers;
- any dispatched pack has an immutable `approved-spec.md` with a stable `pack_id` and a recorded wake-up condition;
- the reply to the owner states conclusions in plain language (translating internal labels into ordinary words), cites decisive numbers and caveats, and names either the approval needed, the scheduled wake-up, or the terminal status.
