# Harness vetting and measurement

Resolve `<skill-dir>` from the loaded skill. This route requires Python 3.9+ and Git. Read the project's existing journal (often `docs/optimization/` or `docs/performance/`) before revisiting a rejected direction. Require new evidence to reopen it.

Use an exclusive working tree for attempts. Rollback restores the entire snapshot, including removal of new untracked files, and cannot distinguish concurrent user edits. If another writer appears, stop before evaluating or rolling back and reconcile the changes.

## 1. Attribute before editing

- **Timing / resource targets:** profile or trace the target path in a separate un-timed pass (see [locating](locate.md) for deep profiling) and list where time or cost actually goes. Prefer higher-leverage cuts in order: delete unused work → compute once and cache → do less work → defer work → move off the critical wait path → parallelize → micro-optimize last.
- **Eval / search / prompt targets:** inspect failing traces and group error classes first. Verify the bottleneck lives in the mutable surface rather than a broken tool, data bug, or grader defect. When editing a prompt or agent instruction, load `x9-agent-instructions` if available and disclose any missing rubric.
- **Measurability gate:** if the metric only shows up under real production traffic or baseline A/A spread exceeds half the smallest worthwhile gain, do not start an autonomous loop. Report the limit and propose [live comparison](measurement-and-rollout.md) or a [bounded fix](performance.md) within the authorized scope.
- **Pre-loop sanity (bottleneck, prerequisites, maintenance windows):** confirm the target metric is a real bottleneck rather than ample spare headroom (do not trim RAM or worker counts when free capacity is already comfortable), verify target runtime prerequisites in one quick read before tuning (such as container libc for allocator flags, reload-vs-restart semantics, or local Docker/OrbStack availability via `orb status` / `docker info` when the harness depends on Docker), and check scheduled host maintenance or auto-reboot windows before overnight loops.

## 2. Seven-question benchmark vetting gate

Verify all seven before freezing a timing or resource harness:

1. **Limiter:** know what currently limits the path (CPU, I/O, lock, network, load generator, build graph). Check whether parallel work masks the critical path (`sum(stage_times) >= 2 * wall_median` means shaving off-critical-path work will not move wall time).
2. **Production tuning:** run release/production flags, pools, and caches on both sides; never compare an untuned default against a tuned candidate.
3. **Physical and Amdahl limits:** compute the upper bound of removing a hotspot (removing 10% of the critical path yields at most ~11% speedup). Pass `--max-plausible-gain-pct` to `init` so impossible gains trigger `suspicious_gain` instead of a silent `keep`.
4. **Errors and correctness:** count non-zero exits, HTTP errors, and timeouts inside task-level denominators; attach `--guard-cmd` for correctness checks. Fast failures are fake wins.
5. **Repeatability:** run measurements **serially** on one machine in balanced alternating pairs (`BC, CB, BC, CB...`) with warmup discarded (`--warmup >= 1`), canceling thermal, cache, and order drift.
6. **End-to-end relevance:** pair microbenchmarks with an E2E user-path or full-pipeline metric and report the micro gain as a fraction of the whole.
7. **Work actually ran:** confirm the timed code executed real work (consumed iterators, awaited promises, no dead-code elimination, unique inputs if prefix/result caching would hide work).

## 3. Eval and model-judge pre-climb gates

When `--mode eval` scores quality, relevance, or prompt behavior:

- **Oracle and null probes:** confirm reference/known-good outputs score near the top and trivial/empty/"I don't know" outputs fail.
- **Mechanism ablation:** disable the target feature or retrieval step once and confirm the metric actually drops.
- **Judge stability:** if using a model judge, grade a small fixed sample twice; use the observed flip rate as a hard floor for `--min-delta-abs` / `--min-delta-pct`, and calibrate against human labels before trusting judge scores.
- **Split hygiene:** keep `dev` and `holdout` strictly disjoint (`val ∩ test == ∅`), hide holdout cases from attempt workers, and **demote holdout to `dev`** if holdout failure details ever inform another tuning round (obtain fresh confirmation cases before claiming independent validation).
- **Failure denominators:** keep timeouts, parse errors, and crashes in the task-level denominator rather than averaging only over successful cases.

## 4. Configuring `opt_loop.py init` and `baseline`

Choose `--state-dir` strictly **outside** git's rollback boundary — either a temporary directory (`$TMPDIR/x9-opt-<slug>`) or a git-ignored directory in the repo (for example `.local/evidence/opt-<slug>`). `init` refuses non-ignored paths inside the tracked tree.

### Fast alternating A/B without per-pair rebuilds

For `timing` mode, avoid switching branches or rebuilding on every pair:

- `--baseline-mode worktree` *(default for `timing`)* creates one detached baseline worktree at `<state-dir>/baseline-worktree` (snapshotting dirty working trees when `--allow-dirty-init` is used; cleaned up via `cleanup-baseline`) and runs `--baseline-setup-cmd` once (for example a production build or symlinking/installing git-ignored dependencies such as `node_modules`, `.venv`, or `.env`).
- `--baseline-mode dir --baseline-dir <path>` reuses an existing read-only baseline directory or prebuilt `dist/` folder.
- `--baseline-mode none` *(default for `eval`)* runs without a separate baseline copy (rejected in `timing` mode unless `--baseline-cmd` is explicitly provided).
- `--candidate-setup-cmd` runs once per `evaluate` before guards and measurements (for example the project's clean build command), so compiled/bundled repositories never measure stale build artifacts left behind by a rolled-back attempt. `baseline` does not run it: build the working tree with the same command first, or A/A calibration measures a missing or stale build. Use `--setup-timeout-sec` (default `600`) when builds or test suites exceed the per-measurement `--timeout-sec` (default `120`).

`opt_loop.py` exports `X9_OPT_TARGET_DIR`, `X9_OPT_SIDE` (`baseline|candidate|holdout|guard|baseline_setup|candidate_setup`), `X9_OPT_STATE_DIR`, and `X9_OPT_ATTEMPT` to every command so one harness script can measure either side cleanly. When baseline and candidate dev servers run concurrently (such as `next dev`), isolate each side's build/cache directory (for example a separate `distDir` or cache directory) and port so lock files do not collide.

### External queue / lock wrapper (`--runner-prefix`) and `INFRA_ABORT`

When the environment serializes heavy commands through a host queue or lock wrapper, pass `--runner-prefix "<wrapper>"` along with `--infra-abort-code <int>` and/or `--infra-abort-regex "<pattern>"` (plus `--infra-retries <n>`, default `2`). On POSIX, `opt_loop.py` wraps commands as `<runner_prefix> sh -c <quoted_cmd>` so compound commands (`build && bench`, `ENV=1 cmd`, pipes) stay inside the wrapper and preserve exit codes — include `--` in `--runner-prefix` (for example `--runner-prefix "bun run machine --"`) when the wrapper parses its own CLI flags. Setup, guard, and measurement commands all run through the wrapper; timeouts kill the entire process group so background servers or browsers cannot poison later runs. Interruptions retry automatically and, if retries exhaust, log `infra_abort` without counting a failed hypothesis or reverting edits.

### Freezing the harness and setting the threshold

Freeze the harness script, benchmark fixtures, and holdout files via repeatable `--freeze <path>` flags. `init` records their SHA-256 digests in `run.json`, and `begin` / `evaluate` fail closed (`harness_tampered`) if any digest changes.

```bash
python3 <skill-dir>/scripts/opt_loop.py init \
  --state-dir "<gitignored-or-tmp-dir>" \
  --repo . \
  --slug "<short-slug>" \
  --mode timing \
  --metric-name "<metric>" \
  --unit ms \
  --direction lower \
  --cmd '<harness command using $X9_OPT_TARGET_DIR>' \
  --metric-json-key "median_ms" \
  --baseline-mode worktree \
  --baseline-setup-cmd "<optional one-time build>" \
  --candidate-setup-cmd "<optional per-attempt build>" \
  --setup-timeout-sec 600 \
  --pairs 5 --warmup 1 \
  --min-delta-pct 5 --noise-multiplier 2.0 \
  --max-plausible-gain-pct 80 \
  --runner-prefix "<optional queue wrapper, include -- if flag-parsing>" \
  --infra-abort-code 75 \
  --guard-cmd "tests=<test command>" \
  --freeze "<path/to/harness>" \
  --isolation in_place \
  --max-attempts 15 --max-wall-minutes 90 --fork-flush-after 3 --max-consecutive-non-keeps 5

python3 <skill-dir>/scripts/opt_loop.py baseline --state-dir "<gitignored-or-tmp-dir>"
```

Inspect CLI flags with `python3 <skill-dir>/scripts/opt_loop.py <subcommand> --help` instead of reading `opt_loop.py` source; re-running `baseline` on an already-calibrated state requires `--recalibrate`. Use `--parser-regex '<regex-with-1-group>'` instead of `--metric-json-key` for plain text and `--strict-dominance` for unanimous pair wins. Choose isolation before `init`. With `--isolation branch`, `init` creates `x9-opt/<slug>` from detached HEAD, `main` or `master`, otherwise it uses the current branch. This mode enables auto-commit by default. Obtain authorization for branch changes before `init` and pass `--no-auto-commit` unless commits are authorized.

`baseline` runs `--guard-cmd` once as a preflight check and, in `timing` mode, executes paired A/A calibration (`baseline` vs identical working tree) failing fast with `side_bias` if the two sides diverge systematically. Only safe, free local harnesses may run `init` and `baseline` without prior authorization. Include setup and guard commands in the requested budget for paid or shared runs. Review the `baseline` JSON output (`median`, `spread_abs`, `spread_pct`, `effective_threshold`) before presenting the pre-loop owner gate.

## 5. Pre-loop owner gate contents

If the direction is unclear, an optional read-only comparison via `ce-bakeoff` or three fresh workers can inform the shortlist. Present one plan and wait for approval before `begin`. Within the agreed bounds proceed without per-attempt approval.

1. Target metric and optional target value, current baseline median, observed A/A spread, and noise-scaled minimum gain (`effective_threshold`).
2. Guard commands and user-visible invariant (one line stating what must stay true).
3. Harness command, frozen files, baseline mode, any `runner_prefix`, and the independent check passed to `init` as `--holdout-cmd`. In `eval` mode a wave without one cannot close as `COMPLETE`.
4. Isolation mode (`in_place` vs dedicated `branch`) with commit policy and [artifact destination](notes-and-artifacts.md) (existing project journal vs new `docs/optimization/`).
5. Budgets (`max_attempts`, `max_wall_minutes`, `max_consecutive_non_keeps`, spend cap if any) and the initial 2–3 ranked directions (or competing-ideas result).
