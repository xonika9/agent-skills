# Test design

Practices for writing or rewriting a test that passes the [gate in SKILL.md](../SKILL.md#writing-a-test). Each one closes a known way for a suite to lie, flake, or cost more than it protects. Runner-specific mechanics live in [tooling.md](tooling.md).

## Layer

Choose the cheapest test that gives confidence the behavior works. Logic belongs in small tests; persistence, transport, and framework wiring in medium tests against real local dependencies; end-to-end tests cover only critical user journeys. Edge cases, validation rules, and API contracts do not need an end-to-end run.

A real dependency in a medium test means the same engine and major version as production, started in a disposable container when needed. An in-memory substitute with another dialect, such as SQLite or H2 standing in for PostgreSQL, passes while production queries fail. This applies to tests of the persistence code itself; small tests of logic that uses it may take a fake at the repository interface.

A simulated DOM (`jsdom`, `happy-dom`) proves component logic, state, events, and markup, but not computed CSS, layout, stylesheet visibility, real focus and keyboard order, drag, viewport rules, or browser-only APIs; test those in a real browser (browser-mode component tests or end-to-end), not by asserting class names.

Each layer asserts what only it can verify, as the [gate](../SKILL.md#writing-a-test) requires. When an access, validation, or policy decision is extracted into a pure function, its small tests prove the decision logic, not that the real handler or route invokes and enforces it. Between services, prefer a contract test over a cross-service end-to-end run (see [project-audit.md](project-audit.md#service-seams)).

End-to-end tests prepare state through an API or direct seeding, not through the UI, and log in through an API or a stored session, except tests of the login flow itself. UI and end-to-end tests locate elements by user-facing semantics first (accessible role, label, or visible text), falling back to a dedicated test attribute only when no semantic handle exists, and avoid CSS classes, styling hooks, or DOM structure (`nth-child`). An end-to-end test drives the project's own backend; stub only third-party services and block non-functional third-party scripts such as analytics. A browser test that stubs the project's own API is a component test and is named and placed as one.

Reuse the fixtures and factories of the nearest tests found by [gate](../SKILL.md#writing-a-test) question 3, giving each test only the fields it cares about as overrides. Follow the nearest tests' framework, assertion and mocking style, and helpers; do not introduce a new page-object layer, DSL, or fixture abstraction for a handful of tests.

## Determinism

- Never wait a fixed duration, and do not read asynchronous or UI state once into a local variable for an immediate assertion. Use retrying assertions or wait for an observable condition with a deadline, failing with a message naming what did not happen. A sleep that "fixes" a flake only makes it rarer.
- Register the wait for an event, message, or network response before triggering the action that produces it; registered afterwards it can miss a fast response and hang or flake.
- Start tests against a server only after a readiness probe (port or health endpoint) succeeds within a timeout. Start the server under test from the current build and fail when the port is already taken rather than reusing a running process; set every optional configuration value an assertion depends on explicitly so local `.env` values do not leak into the run.
- Control time, timezone, locale, default text encoding, randomness, and generated IDs: inject a clock, freeze time, seed random data and print the seed so a failure can be replayed.
- A test passes in any order and in parallel. Shared mutable state between tests is a defect, not a convenience.

## Isolation

- Reset the state a test depends on before it runs, not only after: an interrupted run must not poison the next one. Teardown cleanup is a complement, not the guarantee.
- Parallel workers and CI shards get unique data; include the shard identity, since worker numbers repeat on every shard. No shared "god" account: each role is its own account.
- Files, environment variables, globals, mocks, and in-process caches (such as HTTP or query client caches and module-level memoization) go through sandboxes or fresh per-test instances that restore automatically (temporary directories, environment stubs, automatic mock reset).
- In subtests and concurrent tests, bind assertions, helpers, and cleanup to the innermost test's own context rather than a parent or global handle; a leaked parent handle misattributes failures and can leave the failing subtest reporting pass.
- Fail on unexpected background errors and leaked work: uncaught browser console or page errors (with a narrow allowlist only for known external noise) and leaked tasks, goroutines, timers, or open handles after a test finishes.
- Tests that move money, send messages, or delete data cannot run against production; guard them by environment. Secrets come only from the environment, and stored login state is never committed.

## Test doubles

- Prefer, in order: the real implementation when it is fast, deterministic, and simple to set up; a fake, meaning a working lightweight implementation such as an in-memory store; a stub returning canned values; and only then a mock that verifies interactions.
- Replace only boundaries that are slow, nondeterministic, or outside your control: third-party services, time, randomness, sometimes the network, filesystem, or storage behind a repository interface. Prefer not to mock your own modules; when you do, say why the real one is unsuitable.
- Prefer the existing fake from the real implementation's owner. A new fake lives beside the real implementation instead of being rewritten by each caller; once several test files share it, it passes the same contract tests as the real implementation so it cannot drift.
- A double is faithful in every field and side effect the code under test uses; a mock that omits a field the code reads passes while integration breaks. Learn the real method's side effects before replacing it, so the double does not swallow a write the test relies on.
- Give each branch (success, error, malformed response) its own specific double; a fake that accepts anything verifies nothing.
- Configure network and boundary interceptors to fail the test on any unhandled request rather than warning or passing through; keep shared happy-path handlers as the baseline and override per test with automatic reset.
- When mock wiring dominates a test, widen the unit or move the case to a medium test, and say which.
- A double of a third-party service needs a drift guard: a contract test, or a recorded real response refreshed on a schedule.
- Assert call counts or call order only when they are the contract, such as "a failing call is retried three times and the fourth never happens".
- When an outgoing boundary call is the behavior under test (such as the payload sent to a payment API or the row written to storage), assert the concrete expected values; do not use match-anything matchers (`ANY`, `expect.anything()`, `any()`) or a bare "was called" check as the sole assertion on that call, because both pass when the code sends wrong data.
- Use the boundary double to test failure paths: inject errors, timeouts, and latency, and assert the retry, fallback, or error the caller actually sees. For non-idempotent external create calls, inject a lost response after the provider accepted the write and assert that retries produce one created resource rather than duplicates.
- Do not prove crash recovery, transaction rollback, or atomicity with a mock: an injected exception is not process termination, and asserting a mocked `rollback()` call is not a database rollback. Exercise the real boundary in a medium test.

## Assertions

- Assert the strongest property the code supports: no crash < type preserved < invariant < idempotence < round trip or independent oracle. A sort test checking only length leaves order unprotected.
- Expected values are literals derived independently of the code under test; a table-driven test with literal expectations is the preferred shape. A missing exception is an assertion only when not throwing is the contract.
- On an error path, assert the error's type, code, or wrapped identity (walking the error chain where the language wraps errors), not only that something failed; match message text only when the wording is the contract.
- Pick table rows where behavior changes rather than mid-range values: for thresholds or limits, include the boundary and its immediate neighbor (`>= 10` → `9` and `10`); for compound conditions (`a && b`, `a || b`), include for each condition a pair of rows where only that condition flips and changes the outcome (all-true plus all-false still passes if `&&` becomes `||`).
- For deterministic structured output (generated code, JSON, CLI output, reports, protocol records), parse and compare the complete expected structure or sequence instead of scattered substring checks or count-only totals, which miss duplicates, extra entries, and misassociated records. Normalize only documented variable fields (timestamps, absolute paths, durations), validate their shape separately, and never sort away contractual ordering or strip stable lines just to make equality pass.
- One behavior per test; several assertions are fine when they describe that one behavior. Split a test whose failure would not say which behavior broke.
- Snapshot and golden files stay small and focused, are never written by CI, are reviewed as diffs, and are updated only after reading why the output changed.

## Readability

A test is read most often when it fails, by someone who did not write it.

- The name states the behavior (or failure mode) and condition—never a ticket key, pull-request number, or delivery phase—so a failure report alone says what broke.
- Everything the assertion depends on is visible in the test body. Share setup that is incidental to the assertion, but keep the values the assertion depends on in the test even at the cost of some duplication; a helper asserts one fact.
- No conditionals or computed expectations in the test body outside property tests; straight-line code is its own proof. A table-driven loop over literal cases is the exception.
- A failure message names the expected value, the actual value, and the relevant input.
- Test code is reviewed to the same standard as production code.

## Properties and executable examples

- When code has an algebraic shape (round trip, idempotence, invariant such as an aggregate equal to what its records imply, metamorphic relation such as adding a filter never growing the result, oracle), a property-based test covers more than added examples. Put constraints into the generator rather than filtering inputs, keep known edge cases (empty, single, duplicates, zero, maximum) as explicit examples, and keep the failing seed reproducible.
- When a property test shrinks a counterexample, classify it against the documented contract (spec, types, docstrings, existing tests) before changing code or tightening generators: a violation of a documented guarantee is a code bug, an input outside documented preconditions means the generator is too broad or the property is wrong, and an undecided edge case is an ambiguous spec to surface to the owner rather than silently suppress.
- Code examples in documentation run as tests that check their output; an example that only compiles drifts silently.

## Code without tests

Before refactoring code that has no tests, or making a risky change to it, write characterization tests at the boundary you are about to change within the task's existing [authority](../SKILL.md#authority): they record what the code does now, including behavior that looks wrong, so the change shows exactly what moved. Their expected values are observed from the current code, the one exception to independently derived literals, and their names say they characterize current behavior. Introduce only the seams that pass [gate](../SKILL.md#writing-a-test) question 4. When a recorded behavior turns out to be a bug, fix it as a separate, stated change and update its test there.

Keep structural edits (breaking dependencies, adding seams, refactoring) separate from behavioral edits, confirming characterization tests stay green between steps so any failure is unambiguously attributable. When replacing an implementation outright, run old and new on the same generated or corpus inputs (normalizing only documented variable fields) with an explicit list of approved differences. When a tangled host module cannot be instantiated or characterized cheaply without invasive surgery, sprout the new logic as a fresh, tested function or module called from one line in the host—or wrap the legacy entry point for before/after behavior—and record the untested host as follow-up debt.
