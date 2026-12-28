# Local and staging experiments

## Decide whether to run

Use a repeatable command, an invariant, a minimum useful gain, concrete guards and bounded attempts, search time and spend. For an explicitly scoped, safe, free, reversible local loop, calibrate, disclose the baseline, threshold and budget, then proceed. Pause for owner agreement on unclear targets, invariants or budgets, risky changes and open-ended work. Obtain any missing approval for paid/shared runs, staging, branch operations or commits before the first affected command, including setup and calibration. Budget separately for confirmation and cleanup.

Use an exclusive working tree. Rollback restores the entire attempt snapshot, including removal of new untracked files, and cannot distinguish concurrent edits. Keep secrets and private artifacts out of snapshots and command output. If another writer appears, stop before evaluating or rolling back and reconcile.

## Validate the metric

Apply the [comparison checks](measurement.md#evidence-for-any-comparison). Verify resource headroom, actual runtime prerequisites (allocator/libc, restart semantics, Docker availability) and maintenance windows for long runs. If only real traffic reveals the effect, use live measurement within authorization.

- **Timing.** Profile separately to find the limiter, including I/O, locks, build graph or load generator. Overlapping stage durations can far exceed wall time. Prefer removing work, computing once, reducing or deferring it, then parallelizing or tuning hot operations. Apply Amdahl’s law to the removable critical-path fraction and check hardware limits. Removing 10% cuts latency by at most 10% or increases throughput by about 11% at a serial bottleneck. Set `--max-plausible-gain-pct` to the resulting percentage bound.
- **Eval.** Group failures and rule out tool, data and grader defects before tuning. For prompt edits use `x9-agent-instructions` when available. Test oracle and null probes (known-good scores high, empty or trivial answers fail). Ablate the target mechanism to verify the score drops. Calibrate model judges against human labels and grade a fixed sample twice. Set a gain floor at least as large as the observed flip rate in comparable units.
- Keep `dev` and `holdout` disjoint. Hide holdout cases from workers. If inspected or used to guide further tuning, demote them to `dev` and obtain fresh independent cases with a comparable baseline. Configure `--holdout-cmd` at initialization for independent eval confirmation. Development repeats alone cannot establish it.

## Initialize and calibrate

Resolve `$runner` to [opt_loop.py](../scripts/opt_loop.py) in the loaded skill. Choose a fresh, empty `$state` outside the repository or fully ignored by Git. It holds `run.json` (contract, hashes, calibration and winner), `pre_attempt.json` while open, append-only `events.jsonl` and raw `logs/`. Reuse existing state only to resume. Use `python3 "$runner" init --help` for options. Adapt this timing example to the actual harness, bound and budget.

```bash
python3 "$runner" init --state-dir "$state" --slug parser \
  --metric-name latency --direction lower --cmd 'python3 bench.py' \
  --metric-json-key median_ms --min-delta-pct 5 --max-plausible-gain-pct 30 \
  --guard-cmd 'tests=python3 -m unittest' --freeze bench.py \
  --max-attempts 5 --max-wall-minutes 30
python3 "$runner" baseline --state-dir "$state"
```

- For plain text use `--parser-regex` with one capture group. Repeat `--freeze` for fixtures, harness and holdout files (SHA-256). Use `--allow-glob` and `--forbid-glob` to constrain edits and `--test-glob` for nonstandard tests.
- Default isolation is `in_place`. With `--isolation branch`, initialization creates `x9-opt/<slug>` from detached HEAD, `main` or `master`, otherwise it uses the current branch. Both leave winners uncommitted unless `--auto-commit` is explicit. Check the saved policy and commit authorization before resuming older runs. Auto-commit refuses edits overlapping pre-existing staged, unstaged or untracked changes.
- Timing uses a detached baseline worktree built once at initialization. `--allow-dirty-init` snapshots tracked and untracked changes. `--baseline-mode dir --baseline-dir <path>` reuses an existing baseline. `none` is the eval default and requires a genuinely separate `--baseline-cmd` for timing.
- Use `--setup-cmd` for a shared build, or override either side with `--baseline-setup-cmd` and `--candidate-setup-cmd`. Candidate setup runs once before guards on `baseline`, `evaluate` and `confirm`. Keep ignored dependencies available, build outputs ignored and caches and ports separate. Commands receive `X9_OPT_TARGET_DIR`, `X9_OPT_STATE_DIR`, `X9_OPT_ATTEMPT` and `X9_OPT_SIDE` (`baseline`, `candidate`, `holdout`, `guard`, `baseline_setup` or `candidate_setup`).
- For a queue or lock use `--runner-prefix` (include `--` if the wrapper parses flags). On POSIX it wraps the whole shell command, including pipelines. Set `--infra-abort-code` or `--infra-abort-regex` for actual infrastructure failures. `--infra-retries` defaults to two. Command timeouts default to 120 seconds for measurements and 600 for setup and guards (`--timeout-sec`, `--setup-timeout-sec`). POSIX timeouts terminate the process group.

Timing calibrates identical sides in alternating pairs (`BC, CB, …`) with warmup discarded (defaults of one warmup and five pairs). `spread_abs` is the range of paired A/A differences. `unpaired_spread_abs` describes drift. Eval uses the unpaired range. The effective threshold is the maximum of the absolute minimum, percentage minimum and spread times `--noise-multiplier` (default 2). Resolve systematic `side_bias` or noise masking the target before spending the search budget. `baseline --recalibrate` works only before the first `begin`.

## Try one hypothesis

```bash
python3 "$runner" begin --state-dir "$state" --hypothesis "$hypothesis"
# Apply this change only after begin succeeds.
python3 "$runner" evaluate --state-dir "$state"
```

Only the coordinator runs the harness and runner. Give any worker the invariant, one hypothesis, scoped files, relevant history and remaining budget. Keep state, frozen files, Git operations and holdout access outside its remit. Inspect the actual diff. Use `evaluate --holdout` only for an explicitly planned promotion check.

Read the JSON verdict even on exit 0. Use `stop_reason`, `attempts_used` and `consecutive_non_keeps` to choose the next step. Change mechanism after repeated misses. Stop at target, an exhausted budget, plateau or an unresolved blocker.

- `keep` clears guards and the threshold against the current best. Timing also requires at least 80% winning pairs, unanimous for four or fewer or `--strict-dominance`. Check `noisy_environment`, `touched_tests` and `touched_test_stats`. Investigate implausible gains.
- `neutral`, `discard`, `inconclusive`, `scope_fail`, `guard_fail`, `crash` and `harness_tampered` revert the attempt. Require `rollback_verified: true` before continuing. Inspect guard output tails or frozen-file violations and fix the cause. A changed attempt's `recovery_sha` describes its diff against the pre-attempt snapshot. Inspect `git show <recovery_sha>` before reuse, especially on older runs where it can include earlier changes.
- `suspicious_gain` is reverted as inconclusive. Independently check the diff for skipped work, unfair cache use or weakened checks. Only with evidence for a revised bound, retest using `evaluate --max-plausible-gain-pct`.
- `infra_abort` leaves edits and snapshot intact without charging an attempt. Retry evaluation after clearance. If the same failure recurs, stop and name the blocker.

## Resume or recover

After compaction, interruption or a controlled stop, run `python3 "$runner" status --state-dir "$state"`. Compare the saved state, current Git status and diff. Branch or HEAD drift, unrelated edits, overlapping auto-commit paths, failed rollback or a missing legacy index snapshot require reconciliation before mutation. Preserve the snapshot and user work. Investigate `candidate_drift` before retrying.

Finish an open attempt before another `begin`. For an incomplete or expired attempt, after verifying ownership, use `evaluate --force-rollback --rollback-reason "interrupted"` with the same state directory to restore files and index separately without charging an attempt. The search clock starts at first `begin` and limits setup, guards, samples and retries during evaluation.

## Confirm and close

Run `python3 "$runner" confirm --state-dir "$state"` on the exact kept winner before any documentation or manual commits. Confirmation reruns setup, guards, fresh measurements and configured holdout even after search time expires. Per-command timeouts and owner limits still apply. Each new winner needs its own confirmation. After checkout changes the report attributes evidence only to the recorded `best_ref`.

Use `COMPLETE` for a confirmed target or a confirmed improvement at budget exhaustion. Use `PLATEAU` for exhausted viable ideas, consecutive misses or budget exhaustion without improvement. Use `BLOCKED` for unresolved prerequisites, noisy evidence, failed guards or missing independent confirmation. Qualify unproven effects with `--qualifier NOT_PROVEN` and material coverage gaps with `--qualifier DEGRADED`.

```bash
python3 "$runner" report --state-dir "$state" --terminal-status "$outcome" --out "$state/report.md"
```

Hand off the cumulative diff, confirmed before/after numbers, rejected ideas and caveats through the project's review process or directly to the owner. Include **Touched tests** from the report (path, change type, line counts, attempt IDs or none). Explain each kept test change and verify assertions and failure coverage survived. After final verification with no open attempt, run `python3 "$runner" cleanup-baseline --state-dir "$state"` when `baseline_cleanup_needed` is true. Keep raw evidence local.
