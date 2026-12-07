# Harness vetting and measurement

Use this reference in Phase 0 before freezing the harness and running `baseline`.

## 1. Attribute before editing

Do not guess blindly. Before writing hypotheses:

- **Timing / resource targets:** profile or trace the target path in a separate un-timed pass (use `x9-performance` for deep upfront profiling and `x9-browser-session` when measuring authenticated browser loads) and list where time or cost actually goes. Prefer higher-leverage cuts in order: delete unused work → compute once and cache → do less work → defer work → move off the critical wait path → parallelize → micro-optimize last.
- **Eval / search / prompt targets:** inspect failing traces and group error classes first. Verify the bottleneck lives in the mutable surface rather than a broken tool, data bug, or grader defect. When the mutable target itself is a prompt or agent instruction, load `x9-agent-instructions` before editing it.
- **Measurability gate:** if the metric only shows up under real production traffic or baseline A/A spread exceeds half the smallest worthwhile gain, do not start an autonomous loop. Route live post-deploy work to `x9-metric-loop`, or treat the fix as a bounded single change with post-deploy verification.

## 2. Seven-question benchmark vetting gate

Verify all seven before freezing a timing or resource harness:

1. **Limiter:** know what currently limits the path (CPU, I/O, lock, network, load generator, build graph). Check whether parallel work masks the critical path (`sum(stage_times) >= 2 * wall_median` means shaving off-critical-path work will not move wall time).
2. **Production tuning:** run release/production flags, pools, and caches on both sides; never compare an untuned default against a tuned candidate.
3. **Physical and Amdahl limits:** compute the upper bound of removing a hotspot (removing 10% of the critical path yields at most ~11% speedup). Pass `--max-plausible-gain-pct` to `init` so impossible gains trigger `suspicious_gain` instead of a silent `keep`.
4. **Errors and correctness:** count non-zero exits, HTTP errors, and timeouts inside task-level denominators; attach `--guard-cmd` for correctness checks. Fast failures are fake wins.
5. **Repeatability:** run measurements **serially** on one machine in balanced alternating pairs (`BC, CB, BC, CB...`, the default `--order balanced`) with warmup discarded (`--warmup >= 1`), canceling thermal, cache, and order drift.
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

- `--baseline-mode worktree` *(default for `timing`)* creates one detached baseline worktree at `<state-dir>/baseline-worktree` (cleaned up via `cleanup-baseline`) and runs `--baseline-setup-cmd` once (for example a production build).
- `--baseline-mode dir --baseline-dir <path>` reuses an existing read-only baseline directory or prebuilt `dist/` folder.
- `--baseline-mode none` *(default for `eval`)* runs without a separate baseline copy.

`opt_loop.py` exports `X9_OPT_TARGET_DIR`, `X9_OPT_SIDE` (`baseline|candidate|holdout|guard|baseline_setup`), `X9_OPT_STATE_DIR`, and `X9_OPT_ATTEMPT` to every command so one harness script can measure either side cleanly.

### External queue / lock wrapper (`--runner-prefix`) and `INFRA_ABORT`

When the environment serializes heavy commands through a host queue or lock wrapper (such as `bun run machine --`), pass `--runner-prefix "<wrapper>"` along with `--infra-abort-code <int>` and/or `--infra-abort-regex "<pattern>"` (plus `--infra-retries <n>`, default `2`). Every guard and measurement command runs through the wrapper; interruptions retry automatically and, if retries exhaust, log `infra_abort` without counting a failed hypothesis or reverting edits.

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
  --cmd "<harness command using $X9_OPT_TARGET_DIR>" \
  --metric-json-key "median_ms" \
  --baseline-mode worktree \
  --baseline-setup-cmd "<optional one-time build>" \
  --pairs 5 --warmup 1 --order balanced \
  --min-delta-pct 5 --noise-multiplier 2.0 \
  --max-plausible-gain-pct 80 \
  --runner-prefix "<optional queue wrapper>" \
  --infra-abort-code 75 \
  --guard-cmd "tests=<test command>" \
  --freeze "<path/to/harness>" \
  --isolation in_place \
  --max-attempts 15 --fork-flush-after 3 --max-consecutive-non-keeps 5

python3 <skill-dir>/scripts/opt_loop.py baseline --state-dir "<gitignored-or-tmp-dir>"
```

Use `--parser-regex '<regex-with-1-group>'` instead of `--metric-json-key` when the harness prints plain text. Run `init` and `baseline` before the pre-loop gate only for free, safe local harnesses; ask the owner first before running `baseline` against paid APIs or shared/staging systems. Review the `baseline` JSON output (`median`, `spread_abs`, `spread_pct`, `effective_threshold`) before presenting the pre-loop owner gate.

## 5. Pre-loop owner gate contents

Present one compact screen before running `begin`:

1. Target metric, current baseline median, observed A/A spread, and noise-scaled minimum gain (`effective_threshold`).
2. Guard commands and user-visible invariant (one line stating what must stay true).
3. Harness command, frozen files, baseline mode, and any `runner_prefix`.
4. Isolation mode (`in_place` vs dedicated `branch`) and artifact destination (existing project journal vs new `docs/optimization/`).
5. Budgets (`max_attempts`, `max_wall_minutes`, `max_consecutive_non_keeps`, spend cap if any) and the initial 2–3 ranked directions (or competing-ideas result).
