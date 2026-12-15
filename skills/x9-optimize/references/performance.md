# Performance diagnosis, audit, and bounded fixes

Read [performance notes](notes.md#reading-and-closing-a-run) before starting. Apply [locating](locate.md) to a named symptom, [audit](audit.md) to a broad search, and [measurement](measurement.md) only to a requested fix.

## Name the metric

People describe symptoms, not metrics. Find what the person notices from code, logs, or a quick measurement; when that is not enough, ask what they do and what they see then. Settle the metric in plain words — what is measured, from which event to which, in which scenario and conditions — who pays for it (a person waiting, the system at its load, or a budget), the smallest gain worth keeping, the guard metrics that must not get worse, and the budget. Correctness is always a guard; add what a change could shift, such as memory spent by a cache or money spent by idle capacity. A diagnosis alone proceeds on the available values and names them in its answer.

When the owner cannot give a value, propose one with its reason and label it `assumed`: the minimum gain is the larger of 10% and the spread of at least three baseline runs taken before any change, where spread is (max − min) / median; expected load is the observed peak times two, or `NOT_PROVEN` without data; the budget is 30 minutes of local runs per metric and no paid runs. Keep the work inside the agreed scenario and budget.

## Delegation

The orchestrator talks to the person, agrees on the metric, holds permissions and decisions, and keeps the journal. Use fresh workers when parallel area reads or isolating heavy profiler/log output genuinely helps; otherwise work in the main context and keep raw data in external files. When delegating, give each worker the metric, scenario, conditions, what it must not do, and the reply format: findings with evidence labels, file and line, numbers with their conditions, and the path to raw data instead of the data itself.

- Reading and searching workers may run in parallel; measurements run one worker at a time, because parallel runs on one machine distort each other.
- Workers return any approval request to the orchestrator before taking the dependent action.
- Before reporting a verdict or a decisive number, the orchestrator checks it against the raw data.

Worker model and effort follow the runtime and the user's own policy. Without subagents, do the work in the main context and keep raw data in external files.

## Scope

Audit and diagnosis may use temporary timing marks, profiling, and local load tests. Remove marks and leave no product changes. [Notes](notes.md#when-to-write) are part of an audit or fix, optional with approval for a diagnosis alone. A fix request covers local edits and reversible local trials, including pre-started instances. For changes to cost, isolation, or operations, draft a decision under the project rules and ask before adoption. Deployment is outside this mode.

## Stop

Missing data limits the conclusion: name what stayed unmeasured and mark the report `DEGRADED`. When a load-bearing hypothesis is blocked on a capture, profile, or query only the owner can run (missing credentials, on-device profiler, or restricted environment), provide a self-contained command, query, or short capture checklist with known project parameters filled in (build mode, exact action, and what output to return), without pointing to internal skill paths. A comparison the budget cannot afford is not started; report what it would need.

## Reply

Wait only for missing authorization or a decision or fact without a safe default. State what is known, number the unresolved questions, and propose an answer with its reason where possible. Otherwise proceed within scope and disclose assumptions. Link the notes for thresholds, raw evidence pointers, and rejected candidates.

- Audit: [audit](audit.md#reply-to-the-owner).
- Question: what takes the time and where, how sure, what is still a guess, then the next step to choose — fix it, measure further, or leave it — and whether to record the finding in the notes.
- Fix, including fixes after an audit: what improved, for whom, and by how much in the agreed scenario; what changed, and what was tried and reverted; what was not verified and the person should check; any item left open and why; and after a substantial kept win, an optional lightweight regression guard on the same metric for the owner to approve rather than adding CI or monitoring changes unasked.

## Done

- Audit: the report in [audit](audit.md#report) and the reply in [audit](audit.md#reply-to-the-owner); after fixes, every item closed as [audit and fix](audit.md#audit-and-fix) describes.
- Named problem: [locate](locate.md#done) for a question and [measurement](measurement.md#done) for a fix, each with its result as [Reply](#reply) describes.
- When [notes](notes.md#when-to-write) requires it, the notes record this run, and temporary timing marks are gone from the diff.
