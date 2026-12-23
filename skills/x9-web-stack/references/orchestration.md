# Thin-orchestrator subagent pipeline

Keep the root chat lean when auditing an existing repository's stack, structure, configuration, and development rules. The root session owns reading and updating the project's stack notes per [notes.md](notes.md), settling audit scope, dispatching subagents, assembling the ranked report and stack map, obtaining the user's selection of fixes and `AGENTS.md` rules-block edits unless the request already authorizes them, and running final verification.

**When to stay inline:** run **Bootstrap** (creating a new scaffold in an empty directory), **Rules block** (writing or refreshing the `AGENTS.md` block), and small 1–2 file fixes after an audit directly in the root chat.

**When to orchestrate:** when the runtime exposes subagents, run **Audit** as a thin orchestrator — do not read manifests, CI workflows, Dockerfiles, linter configs, and churn-hotspot source modules across the whole repository inline.

## Roles and model routing

| Role | Responsibility | Authority | Model route | When required |
| :--- | :--- | :--- | :--- | :--- |
| **Auditor** | Parallel read-only inspection of manifests/lockfiles/CI/Dockerfiles/Compose (`docker compose config --quiet`), git-churn hotspots vs. [rules.md](rules.md), `D5` hand-written equivalents, suppressions, and local side-effect-free lint/typecheck/test runs | Read-only, plus local side-effect-free checks per [audit.md](audit.md#report) | `x9_web_stack_auditor_*` (unconfigured: inherited native subagent) | Every **Audit** (1–3 disjoint tracks) |
| **Verifier** | Optional fresh-context check of disputed or high-impact audit findings (verifying `Different`-layer `(convention)` discipline, installed-version `D5` replacements, and migration-cost claims) | Read-only (fresh context) | `x9_web_stack_verifier_*` (unconfigured: inherited native subagent) | Optional on large or contested **Audit** reports |

Resolve each role's `*_provider`, `*_model`, and `*_effort` keys shallowly from highest to lowest:

1. Explicit model, effort, or runtime named in the user prompt.
2. `<repo-root>/.x9-models.json`, if present.
3. `<repo-root>/.x9-cto.json`, if present.
4. `~/.agents/models.json`, if present.
5. Native subagent on the inherited parent model when the keys are unconfigured.

Keep `Verifier` on a model that did not author the `Auditor` findings when two authorized models are configured. Launch a cross-provider route through the host's cross-provider delegation tool; when the runtime has none, treat that configured route as unavailable. If a configured or user-requested model or provider is unavailable, stop that stage (`BLOCKED`), report the unavailability, and offer an explicit native-subagent route instead of silently substituting another model family.

Only the root session orchestrates; every worker brief forbids nested subagent dispatch.

## Cross-provider data boundary

Before sending private repository source, manifests, or configuration to a role routed to another provider, confirm cross-provider transfer is authorized by the user or repository instructions. Never pass `.env` values, credentials, or plain `docker compose config` output in briefs or reports (always validate Compose with `docker compose config --quiet`). When cross-provider transfer is not authorized, ask the user once to either authorize the transfer or explicitly approve running that role on a fresh subagent of the active authorized provider; stop that stage (`BLOCKED`) if declined.

## Stage contracts

### Stage 1 — Auditor (1–3 parallel read-only tracks)

- **Track split:** for a small repository, dispatch 1 `Auditor`; for a full project, split into 2–3 non-overlapping read-only tracks (for example: manifests, lockfiles, CI, Docker/Compose, and verify/dead-code tooling; git-churn hotspots + baseline modules against [rules.md](rules.md), `D5` library usage, and linter/type suppressions; client/router/state checks and local side-effect-free verification commands).
- **Brief contents:** audit scope, prior rows of the notes' `findings.md` to recheck (as history, without pre-judging), pointers to [stack.md](stack.md), [rules.md](rules.md), [library-notes.md](library-notes.md), and [audit.md](audit.md), prohibition on edits, migrations, deploys, remote commands, plain `docker compose config`, and nested delegation. Before running any local lint, typecheck, or test command, verify it neither writes tracked files nor reaches shared services; otherwise skip it and record it under **Not checked**.
- **Output contract:** distilled audit digest only (never full file pastes or raw command logs): stack-map rows (`Same` / `Different` / `Absent`), candidate findings (rule ID, `path:line` or config/command evidence, practical consequence, smallest fix, effort, behavior/data impact), unconfirmed suspicions with the deciding fact, local check results, and unchecked areas.

### Stage 2 — Optional Verifier & Root synthesis

- For large or contested audits, dispatch `Verifier` with the candidate findings and stack map to confirm that `Different` layers are judged against principles rather than template preferences and that every `D5` replacement API exists in the installed version.
- The root chat ranks confirmed findings by consequence, notes any warrant for `x9-appsec`, `x9-test-quality`, or `x9-project-health`, updates the project's stack notes directly per [notes.md](notes.md), and waits for user selection before applying fixes unless the request already asked to fix them. Multi-file approved fixes follow [audit.md](audit.md#applying-fixes) with final verification owned by the root session.

## Failure propagation and no-subagent fallback

- Any failed or partial `Auditor` track becomes an explicit entry in the report's **Not checked** section; never report uninspected layers as matching.
- When the active runtime exposes no subagents, run the audit inline while preserving every read-only, secret-redaction, and verification rule, and report any unrun checks explicitly.
