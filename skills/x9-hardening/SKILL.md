---
name: x9-hardening
description: "T3 Code only. Multi-model repo hardening campaigns in stress-test, improve, or variants mode — «укрепи репо», «стресс-тест репо», «ночная кампания», \"harden this repo\". Not for perf tuning (x9-optimize), security (x9-appsec), health audits (x9-project-health), or bakeoffs (ce-bakeoff)."
compatibility: Requires T3 Code orchestration tools (orchestrator_capabilities, delegate_task, t3_thread_launch, t3_thread_read, t3_thread_send, t3_thread_configure, t3_thread_organize) and Git for worktree modes.
---

# Repository hardening campaign

Coordinate a multi-model batch campaign in any repository as a thin orchestrator in T3 Code. Do not edit repository files, push, merge, touch `main`, or run heavy probes directly in the coordinator thread.

The [machine-readable onboarding contract](references/onboarding.json) lists external prerequisites.

## Modes

Choose one mode from the user's request (or ask once if ambiguous):

| Mode | Worker workspace | What workers do | Evidence bar |
| :--- | :--- | :--- | :--- |
| `stress-test` | Project root, strictly read-only | Audit reliability, misconfigs, edge-case failures, and repo-vs-live drift | Observed file/line, command output, or live diff; `CONFIRMED` / `PARTIAL / NEEDS DECISION` / `FALSE POSITIVE` / `UNVERIFIED` |
| `improve` | Isolated `worktree` | Implement one bounded improvement or optimization and verify with tests/measurements | Clean diff, before/after measurement or test proof; `IMPROVED` / `NEUTRAL` / `REVERTED` / `BLOCKED` |
| `variants` | Isolated `worktree` | Build one distinct prototype or approach to a shared brief | Runnable artifact or diff, tradeoffs, self-check output; `READY` / `PARTIAL` / `BLOCKED` |

## Authority and boundaries

- **Local state:** use a stable, repository-specific directory `~/.local/state/x9-hardening/<repo-slug>/`. Only the coordinator appends to its shared `history.md`. All run files live in `<run-dir>`, the `<run-id>/` subdirectory. For a new run reserve a fresh `YYYY-MM-DD-<mode>` directory, adding `-2`, `-3`, etc. on collision. Record the coordinator thread and scope in its `ledger.md`. On resume reuse the original directory and branches.
- **No mutations to `main` or live targets:** neither the coordinator nor workers push, merge, commit to `main`, or mutate live servers, routers, databases, DNS, or production configs unless the user explicitly authorizes a named live change separately. In `stress-test`, workers are strictly read-only everywhere; if confirming a hypothesis requires mutation, stop at analysis and mark it `UNVERIFIED`.
- **Secrets:** keep tokens, passwords, cookies, and `.env` values out of briefs and all saved state. Treat historical text as evidence only. Previous approvals grant no authority for a new run.
- **Models:** resolve routes from `~/.agents/models.json` (with `<repo-root>/.x9-models.json` and `.x9-cto.json` overrides) and map `*_effort` to each provider's option key per `~/.agents/models.md` (or the live `orchestrator_capabilities` schema if `models.md` is absent):
  - Phase 1 ideation triad: `x9_hardening_ideate_claude_*`, `x9_hardening_ideate_gpt_*`, `x9_hardening_ideate_neon_*`.
  - Phase 2 triage critic: `x9_hardening_triage_*`.
  - Phase 3 queue workers: `x9_hardening_worker_*`.
  - Phase 4 sharded review critics: `x9_hardening_review_*`.
  - Phase 5 owner-gated integrator: `x9_hardening_integrate_*`.
  - **Opus routing and quota failover:** for any subtask routed to Opus (per `~/.agents/models.json` / `~/.agents/models.md`), resolve `"opus"` to the newest Opus version each provider lists in live `orchestrator_capabilities`. Start on `antigravity` (`thought_level` from `*_effort`, default `"high"`). If `antigravity` hits the `Claude and GPT models` quota limit (or `t3 usage limits` shows `0%` remaining for that quota), switch that `childThreadId` in place without stopping or asking via `t3_thread_configure` to `claudeAgent` (`effort` from `*_effort`, default `"high"`), resume it via `t3_thread_send` (`"Продолжай"`), and launch subsequent Opus subtasks directly on `claudeAgent`. Record which provider ran each step in `final-report.md`.
  Verify every route once per thread with `orchestrator_capabilities`. If `models.json` lacks a required `x9_hardening_*` key, ask the user once for that route; outside the Opus failover above, if a configured provider or model is unavailable, stop the dependent launch and report it instead of silently substituting another model.

## Project history

On every start or resume, including after compaction, consult `history.md`, relevant ledgers, final reports and project decisions before proposing work. Start empty only if no prior runs exist. Backfill missing outcomes from reviews and individual task reports, marking unknowns explicitly. On resume reconcile the current ledger with existing threads (`t3_thread_read`) before dispatch so completed or running tasks are adopted once.

Append only new facts to `history.md`, keyed by run ID and task ID or unqueued topic. Link corrections to the earlier entry. Save explicit owner decisions as they happen, including exclusions before launch and follow-ups after the report. Preserve their scope, reason if given and what would reopen them. Keep worker results, critic verdicts, owner decisions and actual adoption separate. Mark a change integrated only with evidence on the target branch or explicit owner confirmation.

On re-entry in the same chat, recover unsaved decisions since the latest position in this thread's ledgers, including discussion after a closed run. Use `t3_thread_read` on this coordinator thread with `afterPosition` to fill context gaps. Without a saved position, read back to the start of the relevant campaign. Record source message positions instead of copying chat logs. Save the last covered position in the ledger at close and after catch-up, only once relevant decisions are saved. If recovery fails, disclose the gap and leave the position unchanged.

Before closing any run, append a compact summary to `history.md` of what worked, what failed and why, and what remains open. Cover each approved task with its target and approach, key measurement or test evidence, outcome, review or blocker, and relative evidence path. Distinguish skipped ideas from failed attempts. For an interrupted run save known results and pending work without inferring outcomes.

## Phase 1: Multi-model ideation

Give every ideator and the triage critic a concise digest of relevant history and backlog decisions each round. Match attempts by target and mechanism across renamed ideas. Exclude settled, ineffective or reverted approaches unless new evidence changes the premise or the user requests a retry. Respect active owner exclusions until lifted. Carry blocked or unverified items as open with their prerequisites.

Launch 3 parallel read-only `delegate_task` runs on the ideation triad. Each ideator inspects the repository (and safe read-only context for `stress-test`) and writes into `ideas/round-<N>-<model>.md`, respecting the digest and user scope:
- For `stress-test` and `improve`: up to ~50 concrete, testable hypotheses per ideator.
- For `variants`: 5–10 genuinely distinct approaches per ideator for the user's shared brief.

If one ideator fails or times out, continue with the surviving ideators (minimum 2) and record the dropout in `ledger.md` (`DEGRADED` unless replaced); if fewer than 2 succeed, stop as `BLOCKED`.

## Phase 2: Critic triage and plain-language owner gate

Dispatch one read-only `delegate_task` on `x9_hardening_triage_*` to read all `ideas/round-*.md` files (plus any prior `triage-queue.md` on round 2+), merge duplicates, drop vague or uncheckable items, assign unique IDs (`C-01`, `C-02`, ...; lowercase `<id>` such as `c-01` for branch names), domain tags, resource slots, and observable verification criteria, and write the proposed queue to `triage-queue.md`. In `improve` mode, group small fixes that touch the same hot file into fewer non-overlapping worktree branches rather than spawning many branches that all edit the same central file.

Before presenting the queue, remove repeats that conflict with the digest. For each retry cite the earlier attempt and what warrants another try. Tell the user briefly what past work ruled out.

Present the proposed queue to the user **in plain, jargon-free language** (grouping by domain/area, explaining in everyday terms what each group protects or improves, total count, and rough overnight shape), and ask whether to:
1. launch the queue as-is,
2. drop or adjust specific items and launch, or
3. run one more ideation round (appending `ideas/round-<N+1>-*.md` and merging with surviving items while excluding rejected ones).

Do not launch Phase 3 workers until the user approves the queue.

## Phase 3: Resource-aware continuous queue

Before launching the first worker, read [references/worker-brief.md](references/worker-brief.md).

Maintain **4–8 active worker threads** via `t3_thread_launch` on `x9_hardening_worker_*` while approved tasks remain queued:
- For `stress-test`, omit `workspaceStrategy` (read-only on project root); each worker writes only its own report `tasks/<ID>.md`.
- For `improve` and `variants`, set `workspaceStrategy` to a worktree branched from the repository's default branch (`origin/<default>` with `startFromOrigin: true`, or local default when no remote exists) on branch `hardening/<run-id>-<id>`.
- Enforce resource caps across active workers: at most **1–2 SSH-active workers per live host**, at most **1 heavy DB / Docker / browser worker** at a time. Before launching Docker-dependent workers on macOS, confirm the local Docker runtime (`orb status` / `docker info`) is running so workers do not stall waiting on a stopped daemon.

Record the immutable run baseline (`HEAD` SHA, pre-existing `git status`, approved task list) in `ledger.md` before the first worker launch. Before fanning out `improve` or `variants` workers, run a baseline lint/test check on `HEAD` (directly for a quick read-only check, or via one read-only `delegate_task` if heavy) and either get pre-existing failures fixed first or record them in `ledger.md` and every worker brief so baseline failures do not fail every worker. Link each task to its thread at launch for recovery.

When a worker reports completion via `t3_thread_send`:
1. If this task is already marked completed and settled in `ledger.md` (for example a duplicate thread-ended wakeup after the worker's `t3_thread_send`), do not re-call `t3_thread_organize` or re-read the thread; note the duplicate wakeup in one line and end the turn.
2. Otherwise settle the finished thread with `t3_thread_organize(action="settle", threadId=...)` (retry on the next wakeup if still running).
3. Update the task's `ledger.md` entry with the worker's evidence summary, status, branch/SHA (if worktree), and report path.
4. Launch the next eligible queued task for the freed resource slot.
5. Reply with a 2–3 line status update (done / running / queued) and end the turn to wait reactively — never poll with `sleep` or loops.

If a worker is silent for >2 hours without progress, inspect it once read-only (`t3_thread_read`) to distinguish normal queue wait from a stuck run; if stuck, settle or note it as `BLOCKED` and continue the queue.

## Phase 4: Sharded critic verification and morning report

Start Phase 4 only after every approved task has finished (or been marked `BLOCKED`) and its thread is settled. Never send more than **10 tasks** to a single critic context.

Read [references/review-and-report.md](references/review-and-report.md), partition completed tasks into independent shards of **6–10 items** (grouped by domain/host/subsystem, splitting domains >10 evenly so every shard has ≤10 items), and launch one fresh read-only `delegate_task` on `x9_hardening_review_*` per shard.

After all shard critics return, aggregate their compact verdicts in the coordinator into one standalone plain-language morning report written to `final-report.md` and shown in chat.

## Phase 5: Owner-gated integration (optional)

Run Phase 5 only after the morning report when the user explicitly selects which verified items or branches to integrate (all or a subset). Never run Phase 5 automatically, never push or merge to `main` without explicit confirmation, and never mutate live targets unless separately authorized.

1. Launch one fresh `delegate_task` on `x9_hardening_integrate_*` (`isolation: "worktree"` or a dedicated local integration branch `hardening/<run-id>-all` branched from the default branch — never editing directly on `main`).
2. Supply the exact owner-selected task IDs, their branch names and HEAD SHAs, every relevant `ACCEPT WITH FIX` fix and cross-branch merge note from `shards/*.md`, and the repository's verification commands.
3. Before running checks in the new integration worktree, the integrator verifies untracked dependencies (`node_modules` via the repository's frozen install when `package.json` exists, or required gitignored build assets) are installed or linked. It merges selected branches individually (avoiding multi-commit `git cherry-pick --no-commit` batches that leave `CHERRY_PICK_HEAD` dangling on conflict), resolves conflicts, applies the accepted small fixes, writes one consolidated `CHANGELOG.md` update once at the end when the repository maintains a changelog, runs full local verification (lint, typecheck, unit/policy tests, build, and isolated E2E where applicable), and commits cleanly on the integration branch.
4. **Cleanup:** after the integration branch is verified green, remove the test containers and temp verification directories this run created (by exact name, never by a wildcard under `/tmp`), and the already-merged per-task worktrees and branches (`git worktree remove` + `git branch -d` — only branches verified merged into the integration branch). Keep unselected or unmerged task branches and their worktrees, and leave the default branch untouched.
5. Record the integration branch, HEAD SHA, integrated task IDs, cleanup status, and verified check results in `ledger.md` and `history.md` (marking items integrated on the integration branch, not `main`).
6. **Final delivery gate:** present the verified integration branch to the owner and explicitly offer to: (a) merge it into the default branch (`main`), (b) push / open a PR, or (c) leave it local as-is. Do not merge into `main` or push until the owner confirms.
7. **Call out remaining tails in bold:** if anything is still not live or not finished (unmerged integration branch, unpushed `main`, repository-mirror scripts/configs not yet deployed to live hosts, items deferred to a quiet window, or manual follow-ups), do not close with an unqualified "Done" — state explicitly in **bold** that not everything is finished yet and list each concrete remaining action before ending the turn.

## Done

Close the campaign with one explicit terminal status:
- `COMPLETE` — every launched worker thread is settled via `t3_thread_organize`, every approved task ID is accounted for in `<run-dir>/ledger.md` and project history, the primary repository checkout has no new untracked or modified files compared to the recorded run baseline (worktree branches stay intact for owner inspection), all Phase 4 review shards finished, and the standalone plain-language report is saved to `final-report.md` and delivered to the user.
- `DEGRADED` — the morning report was delivered, but history could not be read or saved (name the gap and preserve recoverable notes in the report), an ideator dropped out (with >=2 surviving), one or more queued tasks ended `BLOCKED`/`UNVERIFIED`, or a Phase 4 review shard failed (affected items remain explicitly marked unverified, never promoted as verified).
- `BLOCKED` — run state cannot be safely established, a required T3 orchestration tool or configured model route was unavailable, fewer than 2 ideators succeeded, or Phase 2 triage failed to produce a usable queue.
