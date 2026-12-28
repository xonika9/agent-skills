---
name: x9-test-quality
description: Write, review, or prune automated tests, and audit test architecture, flaky tests, or slow CI test stages — «проверь тесты», «почисти тесты», «у нас флакают тесты». Not for only running tests, debugging one failure, dead production code (x9-project-health), or benchmark loops (x9-optimize).
---

# Test quality

Help tests catch regressions without slowing developers down. This file governs tests written or changed during ordinary work (pair with [test design](references/test-design.md) for non-obvious failure traps); load deeper references only when needed:

- **Test audit & large-subsystem pruning:** find low-value tests and remove or repair them safely ([references/test-audit.md](references/test-audit.md)).
- **Project audit & CI/flaky diagnosis:** judge test architecture, flakiness, or slow CI stages ([references/project-audit.md](references/project-audit.md)).
- **Persistent testing notes:** read relevant existing notes when present; read-only audits report in chat without creating new files unasked ([references/notes.md](references/notes.md)).

## Authority

Safe in-scope test edits, small testability extractions (such as extracting a pure core from I/O), and normal local runs follow the task. Ask before widening scope, adding dependencies, upgrading a test framework major version, adding paid/scheduled CI runs, changing public interfaces, or touching shared/production environments.

Read-only reviews and audits change no files without consent. Quarantining tests, changing retry or timeout policy, altering branch protection or required checks, and adding blocking gates require explicit owner approval one by one unless already requested.

## Writing a test

Apply this 4-question gate silently (mention it only if it finds a problem):

1. What observable behavior or contract does it protect?
2. What credible regression would turn it red?
3. Do the nearest existing tests of the same owner already catch it? (If one nearly does, extend it or its table.)
4. Does it require a production seam (export, flag, wrapper, hook) no real caller needs? (Seams exposing a real contract, like an injected clock or pure core, are fine.)

Write at the owner's public boundary and assert behavior rather than implementation details a refactor would break. If the user asks for a specific test that matches a junk pattern, duplicates proof, or sits at a weaker boundary, write it as asked and add one sentence naming the better alternative; switch only if they agree. Do not rewrite untouched existing tests; note them as follow-ups.

Silently run a mental mutation check on touched behavior (wrong constant, flipped branch, missing side effect, default return, missing empty/zero/unauthorized/malformed check). Cover credible ones; report only material uncovered risks.

**Pre-fix regression proof:** see a bug regression test fail for the intended reason (asserted behavior, not broken setup) before the fix, then pass with it—run on pre-fix code by default, temporarily reintroduce the defect if impractical, or state why neither is possible. If it passes on pre-fix code, treat the finding as unconfirmed and drop the fix instead of twisting the test. One regression at the owner's boundary covers the bug; another layer needs its own distinct failure (such as wiring). If no boundary can reproduce it without junk or a bad seam, add no test: run the closest executable check and state why.

## Red tests

When a test turns red from your change: update the assertion (or regenerate a snapshot after reading its diff) if behavior intentionally changed and say so; rewrite against the owner's interface if it asserted implementation; otherwise fix the code. Never weaken assertions, thresholds, or gates, or skip/delete tests just to get green; raise a timeout only with a stated cause.

For a failure outside your change: preserve failure artifacts before rerunning once (a pass on rerun signals flakiness, not root cause). Never discard or stash user edits to check if a failure is pre-existing; use failure scope, CI history, or an isolated worktree only when attribution is genuinely uncertain. If a failing test guards security, money, data loss, or release smoke, flag that its owner must choose between fixing it now or a temporary replacement guard.

## Junk patterns and retention

Avoid in new tests (full catalog and exceptions in [test-audit.md](references/test-audit.md#junk-patterns-and-retention-catalog)):

- **Cannot fail:** assertion-free probes, unawaited async assertions, swallowed exceptions, conditional/empty-loop assertions, zero-case property tests, or output-branched checks.
- **Tautologies and self-computing doubles:** self-comparisons (except determinism checks on non-pure code), expected values computed by code under test, or doubles/fixtures supplying the asserted result themselves.
- **Change detectors and duplicates:** internal constants/wording read only by this code, exact source/import greps (unless the cheapest independent guard of a real contract), copied inventories, private-helper replays covered at real boundaries, or dependency tests (except narrow characterization tests pinning undocumented assumptions).
- **Weak negative controls & test-only seams:** denials from an unrelated guard, unreachable rejections, rendered/filtered absence checks without a positive sentinel, or tests existing only to keep test-only seams alive.

Keep tests protecting observable behavior, credible regressions, or external contracts (API, SDK, protocol, config, migration, storage, security, platform, exact prompt/output bytes, architecture), plus baseline-failing tests (treat as potential product bugs, never delete as stale). Coverage locates untested code; never chase a percentage target.

## Checking your work

Run touched tests and their owner's sibling tests with the repo's own commands (`bun test` runs Bun's runner, `bun run test` runs the project script). A result counts only when the command exits `0` (log summaries never override non-zero exit codes) and verified inputs and code state did not change after the run (diagnostic logs or coverage artifacts written by the run do not invalidate it; unauthorized snapshot updates do). State exact scope run, confirm non-zero matched tests, report every observed failure by name, and inspect passing output for unexpected warnings or unhandled async errors.

Repeat new or changed tests only when touching real time, concurrency, shared external state, or past flakiness—bounded by budget and the question being resolved—stating repeat count and conditions (or that the runner cannot repeat). Report any unrun check with its reason.

The [onboarding declaration](references/onboarding.json) lists optional companions.
