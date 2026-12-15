---
name: x9-hardening
description: "T3 Code only. Harden and improve any repository at scale through a multi-model overnight campaign in stress-test (read-only bug/failure hunting), optimize (worktree improvements), or variants (competing prototypes) mode — «укрепи репо», «прогони стресс-тест репо», «запусти ночную кампанию», «погоняем оптимизации на DeepSeek», \"harden this repo\". Do not use for a single-metric local keep/revert loop (x9-optimize), live production metric tuning (x9-metric-loop), one-pass audits (x9-appsec, x9-project-health, x9-performance), or 3-candidate design bakeoffs (ce-bakeoff)."
compatibility: Requires T3 Code orchestration tools (orchestrator_capabilities, delegate_task, t3_thread_launch, t3_thread_send, t3_thread_organize) and Git for worktree modes.
---

# Repository hardening campaign

Coordinate a multi-model batch campaign in any repository as a thin orchestrator in T3 Code. Do not edit repository files, push, merge, touch `main`, or run heavy probes directly in the coordinator thread.

The [machine-readable onboarding contract](references/onboarding.json) lists external prerequisites.

## Modes

Choose one mode from the user's request (or ask once if ambiguous):

| Mode | Worker workspace | What workers do | Evidence bar |
| :--- | :--- | :--- | :--- |
| `stress-test` | Project root, strictly read-only | Audit reliability, misconfigs, edge-case failures, and repo-vs-live drift | Observed file/line, command output, or live diff; `CONFIRMED` / `PARTIAL / NEEDS DECISION` / `FALSE POSITIVE` / `UNVERIFIED` |
| `optimize` | Isolated `worktree` (`hardening/<YYYY-MM-DD>-<id>`) | Implement one bounded improvement or optimization and verify with tests/measurements | Clean diff, before/after measurement or test proof; `IMPROVED` / `NEUTRAL` / `REVERTED` / `BLOCKED` |
| `variants` | Isolated `worktree` (`hardening/<YYYY-MM-DD>-<id>`) | Build one distinct prototype or approach to a shared brief | Runnable artifact or diff, tradeoffs, self-check output; `READY` / `PARTIAL` / `BLOCKED` |

## Authority and boundaries

- **Read-only coordinator and state isolation:** store all campaign artifacts (`ledger.md`, `ideas/`, `tasks/<ID>.md`, `shards/<S>.md`, `final-report.md`) under `~/.local/state/x9-hardening/<repo-slug>/YYYY-MM-DD-<mode>/` so any repository's `git status` stays clean.
- **No mutations to `main` or live targets:** neither the coordinator nor workers push, merge, commit to `main`, or mutate live servers, routers, databases, DNS, or production configs unless the user explicitly authorizes a named live change separately. In `stress-test`, workers are strictly read-only everywhere; if confirming a hypothesis requires mutation, stop at analysis and mark it `UNVERIFIED`.
- **Secrets:** keep tokens, passwords, cookies, and `.env` values out of worker briefs, task files, ledgers, and reports.
- **Models:** resolve routes from `~/.agents/models.json` (with `<repo-root>/.x9-models.json` and `.x9-cto.json` overrides) and map `*_effort` to each provider's option key per `~/.agents/models.md` (or the live `orchestrator_capabilities` schema if `models.md` is absent):
  - Phase 1 ideation triad: `x9_hardening_ideate_claude_*`, `x9_hardening_ideate_gpt_*`, `x9_hardening_ideate_neon_*`.
  - Phase 2 triage critic: `x9_hardening_triage_*`.
  - Phase 3 queue workers: `x9_hardening_worker_*`.
  - Phase 4 sharded review critics: `x9_hardening_review_*`.
  Verify every route once per thread with `orchestrator_capabilities`. If `models.json` lacks a required `x9_hardening_*` key, ask the user once for that route; if a configured provider or model is unavailable, stop the dependent launch and report it instead of silently substituting another model.

## Phase 1: Multi-model ideation

Before dispatching ideation, inspect prior ledgers in `~/.local/state/x9-hardening/<repo-slug>/` (if any) and the repository's existing backlog/decision docs so settled, plateaued, or owner-declined items are not re-proposed without new evidence.

Launch 3 parallel read-only `delegate_task` runs on the ideation triad. Each ideator inspects the repository (and safe read-only context for `stress-test`) and writes into `ideas/round-<N>-<model>.md`, excluding already-settled items and out-of-scope targets named by the user:
- For `stress-test` and `optimize`: up to ~50 concrete, testable hypotheses per ideator.
- For `variants`: 5–10 genuinely distinct approaches per ideator for the user's shared brief.

If one ideator fails or times out, continue with the surviving ideators (minimum 2) and record the dropout in `ledger.md` (`DEGRADED` unless replaced); if fewer than 2 succeed, stop as `BLOCKED`.

## Phase 2: Critic triage and plain-language owner gate

Dispatch one read-only `delegate_task` on `x9_hardening_triage_*` to read all `ideas/round-*.md` files (plus any prior `triage-queue.md` on round 2+), merge duplicates, drop vague or uncheckable items, assign unique IDs (`C-01`, `C-02`, ...; lowercase `<id>` such as `c-01` for branch names), domain tags, resource slots, and observable verification criteria, and write the proposed queue to `triage-queue.md`.

Present the proposed queue to the user **in plain, jargon-free language** (grouping by domain/area, explaining in everyday terms what each group protects or improves, total count, and rough overnight shape), and ask whether to:
1. launch the queue as-is,
2. drop or adjust specific items and launch, or
3. run one more ideation round (appending `ideas/round-<N+1>-*.md` and merging with surviving items while excluding rejected ones).

Do not launch Phase 3 workers until the user approves the queue.

## Phase 3: Resource-aware continuous queue

Before launching the first worker, read [references/worker-brief.md](references/worker-brief.md).

Maintain **4–8 active worker threads** via `t3_thread_launch` on `x9_hardening_worker_*` while approved tasks remain queued:
- For `stress-test`, omit `workspaceStrategy` (read-only on project root); each worker writes only its own report `tasks/<ID>.md`.
- For `optimize` and `variants`, set `workspaceStrategy` to a worktree branched from the repository's default branch (`origin/<default>` with `startFromOrigin: true`, or local default when no remote exists) on branch `hardening/<YYYY-MM-DD>-<id>`.
- Enforce resource caps across active workers: at most **1–2 SSH-active workers per live host**, at most **1 heavy DB / Docker / browser worker** at a time.

Record the immutable run baseline (`HEAD` SHA, pre-existing `git status`, approved task list) in `ledger.md` before the first launch. On resume after restart or compaction, reconcile `ledger.md` and existing threads (`t3_thread_read`) before launching new work; adopt completed work instead of redispatching it.

When a worker reports completion via `t3_thread_send`:
1. Settle the finished thread with `t3_thread_organize(action="settle", threadId=...)` (retry on the next wakeup if still running).
2. Update `ledger.md` with task ID, thread link, status, branch/SHA (if worktree), and report path.
3. Launch the next eligible queued task for the freed resource slot.
4. Reply with a 2–3 line status update (done / running / queued) and end the turn to wait reactively — never poll with `sleep` or loops.

If a worker is silent for >2 hours without progress, inspect it once read-only (`t3_thread_read`) to distinguish normal queue wait from a stuck run; if stuck, settle or note it as `BLOCKED` and continue the queue.

## Phase 4: Sharded critic verification and morning report

Start Phase 4 only after every approved task has finished (or been marked `BLOCKED`) and its thread is settled. Never send more than **10 tasks** to a single critic context.

Read [references/review-and-report.md](references/review-and-report.md), partition completed tasks into independent shards of **6–10 items** (grouped by domain/host/subsystem, splitting domains >10 evenly so every shard has ≤10 items), and launch one fresh read-only `delegate_task` on `x9_hardening_review_*` per shard.

After all shard critics return, aggregate their compact verdicts in the coordinator into one standalone plain-language morning report written to `final-report.md` and shown in chat.

## Done

Close the campaign with one explicit terminal status:
- `COMPLETE` — every launched worker thread is settled via `t3_thread_organize`, every approved task ID is accounted for in `~/.local/state/x9-hardening/<repo-slug>/YYYY-MM-DD-<mode>/ledger.md`, the primary repository checkout has no new untracked or modified files compared to the recorded run baseline (worktree branches stay intact for owner inspection), all Phase 4 review shards finished, and the standalone plain-language report is saved to `final-report.md` and delivered to the user.
- `DEGRADED` — the morning report was delivered, but an ideator dropped out (with >=2 surviving), one or more queued tasks ended `BLOCKED`/`UNVERIFIED`, or a Phase 4 review shard failed (affected items remain explicitly marked unverified, never promoted as verified).
- `BLOCKED` — a required T3 orchestration tool or configured model route was unavailable, fewer than 2 ideators succeeded, or Phase 2 triage failed to produce a usable queue.
