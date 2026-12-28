# Test design

Non-obvious traps that make automated suites lie, flake, or miss real regressions when applying the [gate in SKILL.md](../SKILL.md#writing-a-test).

## Layer and boundaries

- **Real persistence engine:** medium tests of persistence code must use the production database engine and major version (in a disposable container if needed). SQLite or H2 standing in for PostgreSQL passes while production queries fail. Small tests of pure logic may fake the repository interface.
- **Simulated DOM blind spots:** `jsdom` and `happy-dom` verify component logic, state, events, and markup—not computed CSS, layout, stylesheet visibility, real focus/keyboard order, drag, viewport rules, or browser-only APIs. Test those in a real browser, not by asserting class names.
- **Pure logic vs. wiring:** extracting an access, validation, or policy check into a pure function proves the decision logic in unit tests, not that the real route or handler invokes and enforces it.
- **Browser and E2E setup:** seed state and authenticate via API/DB rather than the UI (except login tests); locate elements by accessible role, label, or visible text before dedicated test attributes (avoid CSS classes or `nth-child`). An E2E test drives the project's own backend and blocks non-functional third-party scripts; a browser test stubbing the project's own API is a component test and belongs there.
- **Fit the neighborhood:** reuse fixtures, factories, and style from the nearest tests found in gate question 3, passing only relevant field overrides. Do not invent a page-object layer or DSL for a few tests.

## Determinism and isolation

- **Wait before trigger:** register listeners or waits for events, messages, or network responses *before* triggering the action that emits them; registering afterwards races fast responses and hangs or flakes. Use retrying assertions/deadlines rather than fixed sleeps or one-shot reads.
- **Clean server startup:** start the server under test from the current build, wait on a readiness probe with a timeout, fail if the port is already occupied (never reuse an existing process), and set every config value an assertion depends on explicitly so local `.env` values cannot leak in.
- **Reset before, not only after:** reset required state *before* each test runs so an interrupted run cannot poison the next; teardown cleanup is only a complement.
- **Shard-safe parallelism:** include the CI shard identity alongside worker IDs when generating unique test data (worker numbers repeat on every shard). Avoid shared "god" accounts—give each role its own account.
- **Contained state and subtest context:** isolate files, env vars, globals, mocks, and in-process caches (HTTP/query caches, module memoization) in auto-restoring sandboxes or fresh per-test instances. In subtests and concurrent tests, bind assertions, helpers, and cleanup to the innermost test's own context—a leaked parent handle misattributes failures and can let a failing subtest report pass.
- **Fail on background leaks:** fail on unexpected browser console/page errors (narrow allowlist only for known external noise) and leaked tasks, goroutines, timers, or open handles. Guard destructive/money/messaging tests against production by environment, load secrets from env only, and never commit stored login state.

## Test doubles

- **Owner fakes with contract parity:** prefer real fast implementations, then an existing fake owned beside the real code; once several test files share a fake, run the real implementation's contract tests against it so it cannot drift.
- **Faithful, branch-specific doubles:** doubles must honor every field and side effect the code under test reads or relies on. Give success, error, and malformed-response branches distinct doubles, and configure network/boundary interceptors to fail on unhandled requests. Give third-party doubles a drift guard (contract test or scheduled recorded response). If mock wiring dominates the test, widen the unit or move to a medium test.
- **Concrete outgoing assertions:** when an outgoing boundary call (payment payload, stored row) is the behavior under test, assert concrete expected values—never rely solely on `ANY` / `expect.anything()` / `any()` or a bare "was called" check, which still pass when wrong data is sent.
- **Real failure modes:** inject errors, timeouts, and **lost responses after an external create** (asserting retries yield one resource, not duplicates). Never prove crash recovery, transaction rollback, or atomicity with a mock—an injected exception is not process termination, and asserting a mocked `rollback()` call is not a database rollback. Exercise the real boundary in a medium test.

## Assertions and properties

- **Strongest property & independent literals:** prefer round trip / oracle > idempotence > invariant > type > no crash. Derive expected values independently as literals (no conditionals or computed expectations in test bodies outside property tests). On error paths, assert error type, code, or wrapped error chain rather than message substrings unless exact wording is the contract.
- **Boundary neighbors and compound-condition flips:** test thresholds at the boundary and immediate neighbor (`>= 10` → `9`, `10`). For compound conditions (`a && b`, `a || b`), include for each condition a pair of rows where *only* that condition flips and changes the outcome—all-true plus all-false still passes if `&&` turns into `||`.
- **Complete parsed-structure comparison:** for deterministic structured output (generated code, JSON, CLI output, reports, protocol records), parse and compare the complete expected structure or sequence instead of scattered substrings or counts (which miss duplicates, extras, and misassociated fields). Normalize only documented variable fields (timestamps, absolute paths, durations), validate their shape separately, and never sort away contractual ordering or strip stable lines just to pass.
- **Snapshots:** keep snapshot/golden files small and focused, never written by CI, and update only after reading the diff.
- **Properties and counterexamples:** for algebraic shapes (round trip, idempotence, invariants, metamorphic relations, oracles), constrain generators rather than filtering inputs, keep explicit edge-case examples, and print/preserve failing seeds. Classify any shrunk counterexample against the documented contract before editing: violated guarantee = code bug; input outside documented preconditions = generator/property too broad; undecided edge case = surface ambiguous spec to the owner rather than silently suppressing it. Run doc code examples as tests checking output, not just compilation.

## Code without tests

Before refactoring or making risky edits to untested code (within task authority), add **characterization tests** at the boundary recording current behavior (observed expected values are the one exception to independent literals; name them as characterization tests) using only seams passing gate question 4. Fix any discovered bug as a separate, stated change.

Keep structural edits (seams, refactoring) separate from behavioral edits, confirming characterization tests stay green between steps. When replacing an implementation outright, run differential tests comparing old and new on the same inputs with an explicit list of approved differences. If a tangled host cannot be characterized cheaply without invasive surgery, sprout new logic as a fresh tested module called from one line (or wrap the legacy entry point) and note the untested host as follow-up debt.
