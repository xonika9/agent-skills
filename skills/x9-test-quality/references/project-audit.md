# Project audit

Judge how a project organizes testing and recommend the smallest changes that improve signal, risk coverage, or feedback speed at a cost the project can carry. A missing mechanism is not a finding by itself—every finding names an observed loss of signal, time, or required protection.

Check exact CLI flags against the project's installed runner version and current docs before recommending them. For large multi-track audits, optional read-only delegation follows [test-audit.md](test-audit.md#optional-delegation).

## Scope and applicability

First settle the question to answer:

- **Narrow operational question** ("why is CI slow?", "fix these flaky tests", "audit our DB migration tests"): inspect only what bears on the question and answer directly in chat—skip full-audit report boilerplate and persistent notes unless requested.
- **Full project audit:** apply checks based on system topology, run frequency, and risk rather than team headcount:
  - *Split fast/slow tiers or scheduled runs:* only when mixed test speeds push change-request feedback past the team's budget (~10 min is a practical threshold; speed up CI before moving checks out of blocking gates).
  - *Affected-only runs:* only when full runs exceed the feedback budget; full suites still run post-merge or on schedule because dependency graphs miss config, generated code, and dynamic imports.
  - *Service contract checks:* whenever independently deployed services or external APIs communicate, regardless of contributor count.
  - *Quarantine process (owner/issue/expiry):* when multiple contributors or frequent runs need tracked isolation; solo repos can simply fix or delete with evidence.
  - *Real DB engine & migration-over-data checks:* whenever persistence code uses engine-specific features, has production-only query bugs, or runs production schema migrations.

Omit inapplicable sections instead of listing them as N/A.

## Inventory

Inspect locally with cheap read-only commands (long suites need permission), limited to scope:

- test layout, runner config (tags/markers, timeouts, retries, parallelism, ordering, snapshots, coverage);
- CI workflows (triggers, blocking vs. advisory jobs, scheduled runs, caching, sharding, artifacts) and branch/merge checks;
- skipped, quarantined, focused (`only`), and expected-failure tests with stated reasons;
- DB migration setup and test-data generation;
- sampled tests per layer checked against [SKILL.md](../SKILL.md#junk-patterns-and-retention) and [test-design.md](test-design.md) (deep cleanup belongs to [test-audit.md](test-audit.md)), plus recent refactors where assertions changed for behavior-preserving edits;
- recent CI history when accessible (reruns, pass-after-retry, slowest jobs, non-blocking red checks);
- existing testing policy docs (`TESTING.md`) and [testing notes](notes.md) when present.

## Flaky tests

Flaky tests train developers to ignore red builds—treat them as gate defects, not noise.

- **Detect:** keep retries off locally and capped in CI (at most 2 per test). Record pass-after-retry as *flaky*, not passed; never rerun a job until green.
- **Diagnose before fixing:** classify as timing/UI waiting, environment, data/parallelism, or order dependence. Compare 1 worker vs. many, isolated vs. after neighbors, and CI-like conditions; preserve original failure artifacts.
- **Quarantine vs. skip:** quarantine moves a flaky test out of the blocking gate while keeping it running and reporting, with an owner, linked issue, and expiry (e.g., 14 days or a quarantine cap). At expiry, fix it or delete it with [candidate evidence](test-audit.md#evidence-and-safety-bar). A plain `skip` is not quarantine—it stops reporting and rots.
- **Critical checks stay blocking:** tests guarding security, money, data loss, or release smoke never silently leave the gate. When one flakes, the owner chooses between fixing it now or a temporary replacement guard.

## Gate hygiene

Flag when present:

- required tests that do not block merge, or jobs disabled just to turn CI green (advisory jobs are fine when clearly labelled);
- focused tests (`only`) allowed to pass CI;
- test commands configured to pass when matching zero tests (e.g., `--passWithNoTests`) outside an intentional affected-only job;
- unreasoned skips without linked issues, growing skip counts, or `xfail` markers that do not fail when the test unexpectedly passes;
- CI writing/updating snapshots instead of failing on mismatch;
- observed order dependence without randomized ordering and reproducible seeds;
- concurrency/leak issues where the language or runner offers a race/leak detector CI does not run;
- cached test passes for tests depending on external services invisible to the cache;
- test files excluded from typecheck or lint while the runner transpiles without checking.

## Environment, data, and service seams

- **Real database:** persistence tests must use the production DB engine and major version (high finding if engine-specific features—JSON, upserts, locking, raw SQL—or past prod-only failures exist; medium otherwise).
- **Migrations and config:** CI should apply migrations from an empty DB *and* over representative synthetic or masked data (real data breaks migrations that pass on empty schemas), and boot the service with each environment's real config (secrets replaced) so broken configs fail before deploy. Down-migration testing is an owner decision.
- **Automated isolation & safety:** check that harness/CI enforces per-test reset, per-worker/per-shard data isolation, auto-restored env/mocks, masked prod data, CI secret injection, and guards blocking destructive tests from production.
- **Service seams:**
  - *Owned, actively developed services with known consumers:* consumer-driven contracts (e.g., Pact) verified against the real provider with explicit state setup (not mocks), checking deployed consumer versions when services deploy independently and gating deploy rather than warning only. Keep contracts thin (status, field presence, types/formats—not provider business logic).
  - *Public APIs / unknown consumers / spec-first services:* schema-first conformance checks (e.g., OpenAPI validation) rather than pacts; message contracts for queues/topics.
  - *Third-party APIs:* doubles with a drift guard ([test-design.md](test-design.md#test-doubles)).

## Coverage and gaps

Treat coverage as a gap finder, never a target—recommend against global percentage thresholds that incentivize assertion-free probes. Review uncovered lines in changed code, include unexecuted files, and exclude generated code.

Hunt for gaps in risk order: **security & access control → money & persistent state → business rules → observability**. A behavior is uncovered when no realistic mutation turns any test red, or when every test reaching it fakes the same boundary (auth/session, browser, external service).

## CI speed and suite health

Apply CI speed remedies in payoff order:

1. Cache dependencies and builds; run independent jobs in parallel.
2. Skip unaffected work (path filters, affected-only runs).
3. Shard suites exceeding ~5 minutes at full local parallelism—without cancelling sibling shards on first failure—and merge shard reports.
4. Move genuinely heavy suites (full E2E, cross-browser, high-iteration properties) to a scheduled run so they keep executing without decaying before release.
5. Only then buy larger runners.

Retain traces, screenshots, and logs only for failed tests with a retention cap; restrict access to artifacts that may contain tokens, cookies, or personal data (especially in public repos) and use dedicated test accounts. Keep decay visible with simple metrics proportional to need (slowest tests, flakiest tests, feedback time vs. budget, skip/quarantine age).

## Runner gotchas

Verify exact flags against the installed runner version; account for these non-obvious mechanics:

- **Go `-timeout` and `-short`:** act per package binary (not per test case) and by convention; per-size limits require separate packages, build tags, or per-test deadlines.
- **Go test caching:** caches passing package results; medium tests using external services need `-count=1` so cached passes cannot hide external failures.
- **pytest `faulthandler_timeout`:** only prints stack traces and does not fail the test; real failing timeouts require `pytest-timeout`.
- **pytest `--session-timeout`:** cooperative (checked between tests, cannot interrupt a hanging test alone); pair with per-test `--timeout` or an external process deadline.
- **Affected-graph blind spots:** `nx affected`, `turbo run --affected`, `vitest --changed`, and Playwright `--only-changed` miss config files, generated artifacts, and HTTP/dynamic boundaries—keep full runs post-merge or scheduled.
- **Quarantine mechanics:** keeping a quarantined test running and reporting without blocking requires a separate non-blocking CI job or non-fatal reporter; a plain `skip` does neither.

## Report and fixes

For a **full project audit**, rank findings by risk:

1. **Critical:** broken necessary protection (non-blocking required tests, disabled/silently skipped gates, retry-until-green, destructive tests able to hit prod, untested security/money/data-loss paths).
2. **High:** unmanaged flaky tests, observed nondeterminism/order dependence, uncontracted independent service seams, decaying heavy suites that never run, untested CI migrations, unpinned/non-reproducible CI installs.
3. **Medium:** cost structure (slow feedback, E2E doing small-test work, invisible suite health).
4. **Low:** hygiene, readability, and reporting gaps.

Deliver:
- a 1-paragraph verdict (opening with in-scope changes if prior saved notes exist);
- up to 5 findings in full: `evidence → failure allowed → smallest fix → cost` (marking owner decisions);
- remaining findings as 1-liners;
- a short ordered plan (each step landable as one change set);
- one line naming what was not inspected.

When a project has few tests or no CI, deliver a minimal target setup instead (classes, first tests in risk order, minimal CI). Separate observed facts from inferences. Save to `docs/testing/` only per [notes.md](notes.md).

When applying approved fixes, land one step at a time and prove each configuration change by its observable effect (category filter selects intended tests, focused test fails CI, quarantined test runs non-blocking).

## Testing policy file

Only when requested, record adopted rules and verified commands in `TESTING.md` (or update the repo's existing policy doc): test classes, run commands, local/PR/post-merge/scheduled/release tiers, flaky/quarantine policy and never-non-blocking checks, env/migration/isolation rules, coverage usage, and where new tests go. Mark unconfigured rules as *planned*, verify every listed command (or mark not run), and keep a one-line pointer in `AGENTS.md` rather than copying rules there.
