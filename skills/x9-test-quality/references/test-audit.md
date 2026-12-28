# Test audit and subsystem pruning

Find existing tests that re-assert source, duplicate stronger proof, couple to implementation, or keep test-only production seams alive—and remove or repair them without losing protection. Optimize for confidence, not deletion count.

## Junk patterns and retention catalog

Use this full classification alongside the summary in [SKILL.md](../SKILL.md#junk-patterns-and-retention):

**Low-value patterns to flag:**
- Assertion-free coverage probes or tests added only to raise coverage percentages.
- Self-comparisons, identity copiers, or expected values produced by the helper/renderer under test.
- Copied fixtures, inventories, manifests, or export lists; exact source, import, or string greps.
- Change detectors pinning constants, wording, or private structure read only by this code.
- Private predicate/call-shape tests already covered at real boundaries, or per-integration replays of a shared helper's tests.
- Verification through a side channel (e.g., reading the DB) when a public read path exists.
- Framework or dependency tests rather than tests of the project's own usage.
- Duplicate invocations of the same contract, or tests whose only purpose is preserving test-only exports, globals, or wrappers.
- Doubles computing the asserted result themselves (or one identical mock standing in for different APIs), fixtures handing the owner a result it should produce (receipt, ack, callback order), persistence asserted against a store the path never writes, or capability tests restating flags instead of exercising the promised behavior.
- Negative controls passing for an unrelated reason (different guard, unreachable path, or rendered/filtered absence check lacking a positive sentinel proving the surface loaded and shows present state).
- Tests that cannot fail on wrong paths: swallowed exceptions, unawaited async assertions, assertions inside possibly-false conditions or empty loops, output-branched assertions (`if ok assert 200 else assert 404`), unreasoned skips, or zero-case property tests.
- Names or fixtures promising more than the input exercises.

**Retention exceptions (keep when present):**
- Public API, plugin/SDK, protocol, config, migration, storage, security, platform, default, exact prompt/output bytes, cross-language, package, release, or architecture contracts; observable call ordering; regressions with a credible failure mode.
- Source inspection when it is the cheapest independent guard (fails when the user-facing key/byte/path changes or the guarded condition is disabled, and survives identifier-only refactors).
- Self-comparisons checking determinism of non-obviously-pure code (hashing, serialization, clock readers).
- Explicit pinning tests guarding adjacent unchanged behavior (when labeled as such).
- Narrow characterization tests pinning surprising/undocumented framework or dependency behavior this code relies on (when naming the assumption).
- Baseline-failing tests (treat as potential product bugs, never delete as stale).
- Static or slow alone is not a deletion reason.

## Evidence and safety bar

Keep discovery read-only; stop for approval on an audit request, or proceed directly when the user authorized cleanup. Outside large-subsystem pruning, prefer a few high-confidence candidates over a speculative inventory.

- **Cannot-fail tests** (assertion-free, unawaited async, pure self-comparison, swallowed exception, zero-case property): state location, why no assertion can fail it, and the validation command.
- **Weak-assertion bar:** before flagging a presence- or shape-only check (`not null`, `defined`, `typeof`), name one realistic defective value or behavior that satisfies that exact matcher against the contract. Do not flag valid absence contracts (except rendered/filtered lists missing a positive sentinel), exception-only tests unless a realistic wrong exception also passes, or shape checks on unpredictable generated values (IDs, timestamps). State exception semantics accurately: an assertion-free test still fails on uncaught throws or rejected awaited promises—its flaw is accepting a wrong return value, not ignoring thrown errors (unless swallowed/unawaited).
- **Tests that can fail (core safety bar):** before deleting or rewriting any test that can fail, confirm and briefly state where its contract is already proven (remaining owner-boundary keeper) or why no real contract exists. Read the test and its production owner; inspect git history, non-test callers, sibling implementations, CI routing, or dependency source/types whenever ownership, purpose, or risk is non-obvious. A test resembling implementation may still be the only independent proof of a contract—prove otherwise first.
- **Baseline failures:** separate pre-existing baseline failures from new regressions so they never deadlock cleanup. Never delete a baseline-failing test as "stale"; if it blocks proving a replacement keeper, keep the original test and pause only the dependent cutover. Fix product bugs only when authorized.

## Edit shape and validation

Group changes into coherent owner-boundary batches matching the granted authority (continue through already-authorized batches without pausing after one; stop at the end of a narrow grant).

- Remove unlocked test-only production seams (exports, globals, wrappers, injection hooks with no non-test callers) alongside the tests that required them, rather than preserving dead aliases. Do not expand routine test review into general dead-product-code removal (that belongs to `x9-project-health`).
- Move retained regressions to canonical owners and consolidate repeated dependency checks into one contract. Never replace junk with new tests that restate the same implementation.
- Validate beyond [SKILL.md](../SKILL.md#checking-your-work): confirm executable scripts/builds/dry-runs pass for any removed source-grep guard; verify changed test configs or CI selection rules actually take effect; check formatting and `git diff --check`; run the repo's pre-merge or changed-files gate.
- On large or high-risk edits deleting or rewriting passing tests, run an independent fresh-context preservation review of the final diff (see [Optional delegation](#optional-delegation)).

## Large-subsystem pruning

Use this scaled workflow when pruning a whole subsystem's test surface (plugin, integration, or core area):

1. **Baseline:** record in-scope test/support line counts and each file's pass/fail status before editing. Keep baseline failures in a separate list from regressions.
2. **Owner-boundary partitioning:** partition every in-scope test file and QA/live scenario along production owner boundaries (not file prefixes). Serialize edits to shared test harnesses, CI routing, and size baselines through one owner.
3. **Unified contract map:** build one compact contract map covering every in-scope file/scenario (replacing separate ledger and layer-plan passes). Group homogeneous retained cases under a shared rationale; split individual rows/cases only when dispositions differ (`retain`, `repair`, `consolidate`, `delete`). For every deletion, rewrite, or retired layer, name the retired file/test, the keeper proving the contract (preferring real boundaries over mocked collaborators), assertions carried over, unlocked test-only seams, and current status. Persist progress under `docs/testing/campaigns/<subsystem>/` only when multi-session resumption is needed or requested (still read existing campaign folders when resuming).
4. **Cutover and baseline handling:** apply changes by owner boundary, lowering shrink-only size baselines and updating CI routing as suites move. Verify transferred assertions pass in keepers before deleting retired tests. If a retained baseline failure survives into a keeper, report it as a product bug (or fix it as a separate, control-verified change if authorized) without blocking unrelated lanes.
5. **Preservation review and targeted mutation:** before finalizing a large or high-risk wave, have an independent fresh-context reviewer compare deleted **and rewritten** passing tests in the final diff against keepers and contracts to find lost proof or vacuous assertions. For restored high-risk contracts, confirm the keeper fails on one targeted distinguishing mutation of the production owner and restore the source byte-for-byte (never touching unrelated edits). If a mutation passes because it is equivalent (types/reachability make both identical) or inconclusive (timeout/crash), pick another; if no distinguishing mutation exists, stop replacing that test, keep the protection, and report what remains unproven rather than looping.
6. **Reconcile:** on long-lived branches, re-check any deleted files modified upstream before integrating and rerun the subsystem suite on the integrated head.

## Optional delegation

Stay inline for everyday test work, single-module pruning, solo/small audits, and narrow questions—no `DEGRADED` status is needed for focused inline work.

When a multi-subsystem test audit, large project audit, or subsystem pruning wave would crowd one context and the runtime supports subagents:

- **Auditor (read-only):** split disjoint read-only lanes by production owner (or project-audit tracks such as config/CI/flakes/samples) with no fixed track quota; return distilled digests, never raw log dumps. Failed or partial lanes are recorded as uninspected, never clean.
- **Editor (optional, bounded write):** prefer editing inline; use separate Editors only for large, strictly disjoint cutover sets (root serializes shared harnesses).
- **Reviewer (fresh read-only context):** run on large or high-risk waves that delete or rewrite passing tests, supplying the diff, removed/rewritten tests, keepers, and claimed contract homes as claims to verify (never safety assurances).
- **Routing:** honor explicit user model requests or configured `x9_test_quality_auditor_*`, `x9_test_quality_editor_*`, and `x9_test_quality_reviewer_*` keys in `.x9-models.json`, `.x9-cto.json`, and `~/.agents/models.json` in that order (keeping Reviewer distinct from Editor when two authorized models are configured); otherwise use native inherited subagents. Forbid nested delegation; never silently substitute a user-requested model. Keep secrets and tokens out of briefs. If a warranted fresh-context review could not run, report it factually as not run.

## Handoff

Deliver a concise summary (saving to `docs/testing/` only per [notes.md](notes.md)):

- removed low-value categories and root causes (plus baseline vs. final test/support line counts on large-subsystem pruning);
- unlocked test-only seam deletions;
- notable retained false positives and why they stay;
- preservation review gaps/mutations and baseline failures (when applicable);
- exact checks run and checks not run;
- named follow-ups.
