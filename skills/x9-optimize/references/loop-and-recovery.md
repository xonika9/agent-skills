# Loop execution, recovery, and handoff

Use this reference in Phase 1 and Phase 2 while running or resuming an approved wave.

## 1. Thin-orchestrator split and worker brief

Keep the main session lean so long waves do not rot context:

- **Orchestrator owns:** `opt_loop.py` invocations, hypothesis queue, `run.json`/`events.jsonl` inspection, `suspicious_gain` diff audits, Fork-and-Flush decisions, owner communication, and final reporting.
- **Fresh attempt worker owns:** implementing **one** hypothesis in the repository and returning a short summary (files edited, rationale, any test updates and why, and whether a blocker, environment/tool friction, or conflicting invariant appeared).
- **Worker scope fence:** workers may run fast local syntax, typecheck, or focused unit checks, must stop any background dev servers or watchers they started, and must never run the benchmark harness, invoke `opt_loop.py`, modify `--state-dir`, edit `--freeze` paths, commit/push/reset git state on their own, or weaken correctness/coverage to win the metric. Give each worker: the goal metric and invariant, the single hypothesis, relevant file pointers, the compact kept/rejected-ideas context and real remaining budget (`remaining_wall_minutes`, `attempts_used`/`max_attempts`) from `begin`/`status`, and the explicit escape hatch to stop and report if the hypothesis requires violating the invariant. Record any reported environment, tool, harness, or spec friction via `opt_loop.py friction --state-dir "<state-dir>" --category <env|tool|harness|spec|other> --summary "<note>" [--attempt-id N]` so post-wave audits have concrete evidence.
- **Inline fallback:** if the host runtime exposes no subagents, execute attempts in the main session, redirect all verbose command output to files, re-read `opt_loop.py status` between attempts instead of relying on memory, and mark the final report `DEGRADED` (context isolation unavailable).

## 2. Per-attempt cycle

Run each iteration strictly through `opt_loop.py`:

```bash
# 1. Check budgets, plateau, HEAD/branch drift, and frozen hashes; snapshot tree + untracked files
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

Auto-commit and strict pair dominance are configured once on `init` (`--isolation branch` enables `--auto-commit` by default and commits only `changed_files` via pathspec). Pass `--holdout` explicitly whenever you want `holdout_cmd` to gate promotion (both `timing` and `eval` modes keep holdout opt-in so dev iterations do not leak or burn holdout cases). Wall-clock budget (`max_wall_minutes`) starts on the first successful `begin`, so pre-loop owner approval wait never consumes loop time.

### Interpreting `evaluate` verdicts

- `keep` — cleared `effective_threshold` (scaled to `current_best_est` and anchored on calibration noise), passed pair/holdout consistency and all guards; `consecutive_non_keeps` resets to `0`. Inspect `touched_tests`, `delta_pct`, and `noisy_environment`; if the win looks unexpectedly large relative to the profile, audit the diff before moving on.
- `neutral` — positive delta below `effective_threshold`; **automatically reverted** (`"Neutral" is a revert` — complexity that does not pay for itself does not stay).
- `discard` / `inconclusive` / `guard_fail` / `scope_fail` / `crash` — automatically reverted with `rollback_verified: true` and a recoverable `recovery_sha` (`git cherry-pick -n <recovery_sha>`). Guard timeouts report `guard_timeout:<name>` separately from `guard_failed:<name>`. Record `reopen_condition` so dead ends are not repeated blindly.
- `suspicious_gain: true` — `delta_pct` exceeded `--max-plausible-gain-pct`; reverted as `inconclusive`. Inspect the diff via `git show <recovery_sha>` to verify whether work was skipped, cached unfairly, or genuinely unlocked; if legitimate, re-test with `--max-plausible-gain-pct <adjusted-bound>` on `evaluate` (recorded as `bound_override` in `events.jsonl`).
- `harness_tampered` — a `--freeze` file changed; reverted immediately. Diagnose why before continuing; never loosen `--freeze` without owner approval.
- `infra_abort` — external environment or queue interruption exhausted `--infra-retries`. The attempt is **not** counted against `attempts_used` or `consecutive_non_keeps`, and `pre_attempt.json` plus the worker's edits stay intact so you can re-run `evaluate` once the host queue clears.

## 3. Clean rollback guarantees

`opt_loop.py` snapshots the repository tree (`pre_tree_sha`) and exact pre-existing untracked file list in `pre_attempt.json` during `begin`. On any non-keep verdict it restores tracked paths to `pre_tree_sha` (preserving prior kept edits and pre-existing user untracked files), resets `HEAD` if a commit was created during the attempt, removes **only** untracked files introduced during that attempt, and verifies `rollback_verified: true`. If `rollback_verified` is ever `false`, stop the loop immediately (`BLOCKED`) and inspect `git status` before touching anything else.

## 4. Fork-and-Flush on plateau (never mid-streak)

Trigger Fork-and-Flush **only** when `begin` or `status` reports `fork_and_flush_recommended: true` (reached `--fork-flush-after` consecutive non-keeps) — never on a fixed percentage of the budget while the current line of work is still finding wins.

When triggered:

1. Read `status` and extract only: target files, current best metric, invariant, and the compact `rejected_hypotheses` list (no chat transcript or leader reasoning).
2. Run `begin --worker-mode fork_and_flush --hypothesis "<fresh-direction hypothesis>"` and dispatch a fresh worker (or 2–3 read-only ideation workers first to pick a genuinely distinct mechanism, then implement the strongest candidate).
3. Evaluate with the exact same `opt_loop.py evaluate` contract. If the fresh direction still fails to move the metric and `consecutive_non_keeps` hits `max_consecutive_non_keeps`, close cleanly as `PLATEAU`.

## 5. Resume reconciliation after compaction or interruption

Before taking any action on a resumed session:

1. Run `python3 <skill-dir>/scripts/opt_loop.py status --state-dir "<state-dir>"`.
2. Check whether `<state-dir>/pre_attempt.json` exists:
   - If it exists and an `infra_abort` just occurred (edits are complete, measurement was interrupted), run `evaluate` directly.
   - If a worker died mid-edit, inspect `git status` and either finish/re-dispatch cleanly or run `evaluate --force-rollback --rollback-reason "interrupted_worker"` to snapshot `recovery_sha`, restore `pre_tree_sha`, and clear `pre_attempt.json` without counting a failed attempt before the next `begin`.
3. Check `head_drifted` and `branch_drifted` from `status` (which `begin` also enforces mechanically via `head_drifted` / `wrong_branch`). If `HEAD` or the branch moved outside the loop, stop and reconcile with the owner before resuming.

## 6. Independent confirmation and exit handoff

Before closing the wave:

1. Run independent confirmation on the cumulative winner: `python3 <skill-dir>/scripts/opt_loop.py confirm --state-dir "<state-dir>" [--pairs N] [--holdout]` (runs fresh balanced A/B pairs against the fixed baseline and/or `holdout_cmd`, recording `confirmed: true/false` in `events.jsonl` and `report`).
2. Generate the wave report with `opt_loop.py report` and remove any tool-managed baseline worktree: `python3 <skill-dir>/scripts/opt_loop.py cleanup-baseline --state-dir "<state-dir>"` (when `baseline_cleanup_needed` is `true`).
3. Pass the final cumulative diff, the confirmed before/after measurement table (with conditions and `local ≠ prod` caveats), and the mandatory **Touched tests** block into the repository's accepted simplification and code-review pipeline (for example simplify → code review → integration/merge queue). Keep the loop skill decoupled from any single project's integration mechanics: follow whatever review and merge contract the target repository defines, and never push or merge unless authorized.
