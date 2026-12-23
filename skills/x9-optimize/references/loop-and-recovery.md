# Loop execution, recovery, and handoff

Run an approved wave with `python3 <skill-dir>/scripts/opt_loop.py` from the loaded skill. On resume, start with [reconciliation](#5-resume-reconciliation-after-compaction-or-interruption).

## 1. Thin-orchestrator split and worker brief

Keep the main session lean so long waves do not rot context, using the role routing (`x9_optimize_worker_*`, `x9_optimize_verifier_*`) and cross-provider boundary in [orchestration.md](orchestration.md):

- **Orchestrator owns:** `opt_loop.py` invocations, hypothesis queue, `run.json`/`events.jsonl` inspection, dispatching the **Verifier** for `suspicious_gain` diff audits ([orchestration.md](orchestration.md)), Fork-and-Flush decisions, owner communication, and final reporting.
- **Fresh attempt worker owns:** implementing **one** hypothesis in the repository and returning a short summary (files edited, rationale, any test updates and why, and whether a blocker, environment/tool friction, or conflicting invariant appeared).
- **Worker scope fence:** workers may adapt tests for legitimate interface or behavior refactors and run fast local syntax, typecheck, or focused unit checks, must stop any background dev servers or watchers they started, and must never run the benchmark harness, invoke `opt_loop.py`, modify `--state-dir`, edit `--freeze` paths, commit/push/reset git state on their own, or weaken correctness/coverage to win the metric. Give each worker: the goal metric and invariant, the single hypothesis, relevant file pointers, the compact kept/rejected-ideas context and real remaining budget (`remaining_wall_minutes`, `attempts_used`/`max_attempts`) from `begin`/`status`, and the explicit escape hatch to stop and report if the hypothesis requires violating the invariant. Record any reported environment, tool, harness, or spec friction via `opt_loop.py friction --state-dir "<state-dir>" --category <env|tool|harness|spec|other> --summary "<note>" [--attempt-id N]` so post-wave audits have concrete evidence.
- **Inline fallback:** if subagents are unavailable or unauthorized, execute attempts in the main session, redirect all verbose command output to files, re-read `opt_loop.py status` between attempts instead of relying on memory, and mark the final report `DEGRADED` (context isolation unavailable).

## 2. Per-attempt cycle

Run each iteration strictly through `opt_loop.py`:

```bash
# 1. Choose the worker mode from status before opening exactly one attempt (section 4).
python3 <skill-dir>/scripts/opt_loop.py status --state-dir "<state-dir>"
python3 <skill-dir>/scripts/opt_loop.py begin \
  --state-dir "<state-dir>" \
  --hypothesis "<one-sentence hypothesis>"

# 2. Dispatch fresh worker to implement ONLY this hypothesis (fast syntax/unit checks ok; no benchmark runs)

# 3. Verify hashes/scope, run candidate setup + guards + A/B pairs (or eval/holdout), keep or cleanly roll back
python3 <skill-dir>/scripts/opt_loop.py evaluate \
  --state-dir "<state-dir>" \
  --next-action-hint "<what to try or avoid next>" \
  --reopen-condition "<evidence that would justify retrying if rejected>"
```

Auto-commit and strict pair dominance are configured once on `init` (`--isolation branch` enables `--auto-commit` by default and commits only `changed_files` via pathspec). Pass `--holdout` explicitly whenever you want `holdout_cmd` to gate promotion (both `timing` and `eval` modes keep holdout opt-in so dev iterations do not leak or burn holdout cases). The wall budget starts at the first successful `begin`. Reserve time for confirmation. Each setup, guard, sample and retry runs within the remaining time. On `budget_wall_time`, stop measurements. Inspect the open attempt and use [reconciliation](#5-resume-reconciliation-after-compaction-or-interruption) to roll back only your changes. Reporting and rollback remain available.

If `candidate_drift` or `staged_overlap` blocks promotion, inspect the reported paths before retrying or forcing rollback. Keep build outputs outside the candidate snapshot, for example in an ignored build directory. Never bypass a changed frozen input.

### Interpreting `evaluate` verdicts

- `keep` — cleared `effective_threshold` (scaled to `current_best_est` and anchored on calibration noise), passed pair/holdout consistency and all guards; `consecutive_non_keeps` resets to `0`. Inspect `touched_tests`, `delta_pct`, and `noisy_environment`; if the win looks unexpectedly large relative to the profile, audit the diff before moving on.
- `neutral` — positive delta below `effective_threshold`; **automatically reverted** (`"Neutral" is a revert` — complexity that does not pay for itself does not stay).
- `discard` / `inconclusive` / `guard_fail` / `scope_fail` / `crash` — automatically reverted with `rollback_verified: true` and a recoverable `recovery_sha` (`git cherry-pick -n <recovery_sha>`). Guard timeouts report `guard_timeout:<name>` separately from `guard_failed:<name>`. Record `reopen_condition` so dead ends are not repeated blindly.
- `suspicious_gain: true` — `delta_pct` exceeded `--max-plausible-gain-pct`; reverted as `inconclusive`. Have the **Verifier** inspect the diff via `git show <recovery_sha>` ([orchestration.md](orchestration.md)) to verify whether work was skipped, cached unfairly, or genuinely unlocked; if legitimate, re-test with `--max-plausible-gain-pct <adjusted-bound>` on `evaluate` (recorded as `bound_override` in `events.jsonl`).
- `harness_tampered` — a `--freeze` file changed; reverted immediately. Diagnose why before continuing; never loosen `--freeze` without owner approval.
- `infra_abort` — external environment or queue interruption exhausted `--infra-retries`. The attempt is **not** counted against `attempts_used` or `consecutive_non_keeps`, and `pre_attempt.json` plus the worker's edits stay intact so you can re-run `evaluate` once the host queue clears. If the same interruption recurs after clearance, stop as `BLOCKED` with the exact infrastructure condition.

## 3. Clean rollback guarantees

`begin` snapshots the Git index separately from working files and pre-existing untracked files. On rollback verify `rollback_verified: true` before continuing. If the check fails or a legacy attempt lacks a required index snapshot, stop as `BLOCKED`, preserve the recovery evidence and reconcile the index and files with the owner.

## 4. Fork-and-Flush on plateau (never mid-streak)

Check `status` before `begin`. When `fork_and_flush_recommended: true` and the budget permits another attempt, give a fresh worker only the target files, best metric, invariant and compact rejected hypotheses. Select a different mechanism and open that attempt once with `begin --worker-mode fork_and_flush --hypothesis "<fresh direction>"`. If `begin` already succeeded, finish or reconcile that attempt first. A recommendation returned with it never opens a second attempt. Use the usual evaluation and stopping rules.

## 5. Resume reconciliation after compaction or interruption

Before taking any action on a resumed session:

1. Run `python3 <skill-dir>/scripts/opt_loop.py status --state-dir "<state-dir>"`.
2. Compare `git status` and the current diff with the saved state. If `head_drifted`, `branch_drifted` or unrelated edits indicate a different writer, stop and reconcile with the owner before evaluating or rolling back.
3. Check whether `<state-dir>/pre_attempt.json` exists:
   - If it exists and an `infra_abort` just occurred (edits are complete, measurement was interrupted), run `evaluate` directly.
   - If a worker died mid-edit, inspect `git status` and either finish/re-dispatch cleanly or run `evaluate --force-rollback --rollback-reason "interrupted_worker"` to snapshot `recovery_sha`, restore `pre_tree_sha`, and clear `pre_attempt.json` without counting a failed attempt before the next `begin`.

## 6. Independent confirmation and exit handoff

If holdout results informed tuning, demote those cases to `dev` and use fresh confirmation cases with a comparable baseline. Before closing the wave:

1. When there is a kept winner and time remains, confirm that exact snapshot: `python3 <skill-dir>/scripts/opt_loop.py confirm --state-dir "<state-dir>" [--pairs N] [--holdout]`. Timing uses fresh A/B pairs. Confirmation runs any configured holdout. In `eval`, repeating development examples alone leaves independent gain `NOT_PROVEN`. A new winner needs its own confirmation.
2. Generate the [wave report and journal entry](notes-and-artifacts.md) with the terminal status and applicable qualifiers, then remove any tool-managed baseline worktree: `python3 <skill-dir>/scripts/opt_loop.py cleanup-baseline --state-dir "<state-dir>"` (when `baseline_cleanup_needed` is `true`).
3. Pass the final cumulative diff, the before/after table with its confirmation status (with conditions and `local ≠ prod` caveats), and the mandatory **Touched tests** block into the repository's accepted simplification and code-review pipeline (for example simplify → code review → integration/merge queue). Keep the loop skill decoupled from any single project's integration mechanics: follow whatever review and merge contract the target repository defines, and never push or merge unless authorized. With no review pipeline, return the same materials to the owner.

## Stopping and statuses

Close every wave with one terminal status:

- `COMPLETE` — the agreed target was met, or the approved budget (`budget_attempts`/`budget_wall_time`) ran out with a confirmed improvement; all guards and independent confirmation passed, and no temporary diagnostic hacks remain.
- `PLATEAU` — consecutive non-keeps hit the plateau limit or remaining plausible levers fall below the noise-scaled threshold, or the budget ran out without a confirmed improvement. Mechanically, only `infra_abort` and forced rollbacks (`aborted`) are uncounted; if repeated high-variance `inconclusive` attempts stall progress before a real plateau, close as `BLOCKED` qualified `NOT_PROVEN` rather than `PLATEAU`.
- `BLOCKED` — a broken/unmeasurable harness, harness tampering, conflicting invariant, exhausted prerequisite or unresolved measurement variance prevents valid progress, or a reached target cannot be independently confirmed (add `NOT_PROVEN`); name the exact unblocking condition.

Attach qualifiers whenever applicable:

- `DEGRADED` — ran without fresh per-attempt workers (inline fallback), skipped optional competing ideation when needed, or left a secondary guard unmeasured; name the exact gap.
- `NOT_PROVEN` — variance stayed too high, independent confirmation could not run, or production behavior remains unverified.

## Done

A wave is done when:

- `run.json` and `events.jsonl` in `--state-dir` match repository `HEAD` and working-tree state, with zero uncleaned discarded edits;
- `opt_loop.py report` generated the wave report including before/after numbers, reverted hypotheses, and the **Touched tests** section;
- any tool-managed baseline worktree was removed via `cleanup-baseline`;
- project notes/journal were updated per the agreed destination (never editing `AGENTS.md` without authorization);
- the reply to the owner states the outcome in plain language, gives decisive numbers and caveats (`local ≠ prod`), surfaces every kept test change, and names the review/integration handoff or exact next step.
