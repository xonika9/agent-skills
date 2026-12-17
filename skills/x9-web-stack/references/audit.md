# Auditing an existing project

The audit answers: which changes would most improve this project's correctness, safety, and maintainability, measured against the template where the project uses the same tools and against the principles where it does not? When the runtime exposes subagents, delegate read-only inspection to **Auditor** tracks per [orchestration.md](orchestration.md) instead of reading the whole repository inline.

## Classify each layer

Inspect manifests, lockfiles, configuration, CI, Dockerfiles, and representative code. When the user does not name a target area, pick representative code from recent git-churn hotspots (`git log --name-only` over a recent window) alongside one or two older baseline modules, falling back to core and entry modules when history is shallow or unavailable. For each layer in the [stack table](stack.md#core) record the project's tool and one of:

- **Same:** the project uses the template's tool. Judge it against the template form of each rule and the [library notes](library-notes.md).
- **Different:** another tool fills the role. Judge it against the principles only; a **(convention)** rule is a finding only when the project has no consistent convention of its own, and an existing consistent one is never replaced. Recommend replacing the tool only for a concrete defect: unmaintained or archived, an open security problem, or a capability the project needs and the tool cannot provide. State the migration cost beside the benefit.
- **Absent:** the role is unfilled. A finding only when the project needs it now: a core layer that the product depends on, or an on-demand item whose trigger has happened.

When most layers are Same, the audit converges on the template. When most are Different, it improves the project in its own terms. Never recommend switching languages, frameworks, or databases for alignment with the template alone.

## Findings

Check each applicable rule in [rules.md](rules.md) against evidence. A finding needs:

- the rule ID and the file and line, configuration value, or command output that shows the gap;
- the practical consequence in this project;
- the smallest fix, with effort (minutes, hours, days) and whether it changes behaviour for users or data.

For every accepted library and installed dependency, check that the code uses it where it applies: search for hand-written equivalents — keyboard and focus handling, ad-hoc validation, raw queries beside an ORM, hand-made fetch caches, argument parsers — and report each under D5 with the replacement API confirmed in the installed version.

Inspect exclusions and inline suppressions on mechanical guards — `biome-ignore`, `eslint-disable`, weakened `overrides`/`includes` in linter configs, dependency-cruiser exclusions, and `@ts-ignore`/`@ts-expect-error` on contract or API boundaries. Flag any unexplained exclusion that silences a structural, boundary, portability, or contract rule (`S1`, `S3`, `S4`, `S6`, `S7`, `K5`, `P1`) as a finding against that rule, and flag unexplained suppressions of `useExhaustiveDependencies` / `react-hooks/exhaustive-deps` and unexplained knip `ignore*` or `entry` additions under `V3`; an existing exclusion is never precedent for adding another.

When the verify command runs no dead-code check (knip on TypeScript), report it under `V1`; if the check would start with many existing findings, recommend the `x9-project-health` Ratchet mode to cap findings at the current count.

Also check for half-migrated or conflicting lint/format toolchains (for example Biome coexisting with leftover ESLint, Prettier, or a competing `.vscode/settings.json` formatter) under `V1`/`V3`, and on React/Query clients check for server data copied into `useState`/`useEffect` or URL-addressable view state kept outside router search params under `K7`.

Rank by consequence: data loss or exposure, then broken releases or deploys, then defects that slip past verification, then maintainability. Group trivially related findings. Keep unconfirmed suspicions in a separate list with the fact that would decide them.

Security and testing are checked at the level of the rules here. A deeper review of trust boundaries belongs to `x9-appsec`; a review of the tests themselves and of how testing is organized (flaky tests, low-value tests, run tiers, CI test stages) belongs to `x9-test-quality`; a comparison of architectural directions belongs to `x9-project-health`. Mention when the evidence suggests any of them is warranted.

## Report

Save the report with the header and the comparison with the previous report that [notes](notes.md#reports) describes; the chat reply carries the same content and opens, after an earlier audit, with what was fixed, what is new, and what came back.

1. Stack map: each layer, the project's tool, Same / Different / Absent.
2. Findings, ranked, each with its register ID for selection.
3. What already matches, in one short paragraph.
4. Not checked, and why (no access to deployment, no database to run tests, and so on).
5. Whether to write or update the `AGENTS.md` rules block, including the line naming the notes when it is missing.

Run the project's own lint, typecheck, and tests when they are local and side-effect-free; report their results as evidence. Validate Compose files with `docker compose config --quiet` (never plain `docker compose config`, which prints interpolated `.env` secrets to stdout). Do not run migrations, deploys, or anything against shared or remote services.

## Applying fixes

Apply only the findings the user selects. When a fix moves or renames files or directories, update non-code references (Dockerfiles, Compose, CI workflows, linter overrides, docs) and run a grep for the old paths alongside the verify command. After the change, run the project's verify command or the closest available checks, report the result per finding, and set each finding's status in the register. A fix goes back to the user only when it materially expands the selected scope, reveals a new material risk, or would perform a data or deployment action that the user has not already authorized.
