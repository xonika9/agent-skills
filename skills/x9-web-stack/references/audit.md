# Auditing an existing project

The audit answers: which changes would most improve this project's correctness, safety, and maintainability, measured against the template where the project uses the same tools and against the principles where it does not?

Default to running inline in the primary session for small/medium repositories and narrow checks. Read only the sections of [library notes](library-notes.md) matching tools actually present.

## Classify each layer

Inspect manifests, lockfiles, configuration, CI, Dockerfiles, and representative code. For a narrow audit ("check our CI and Docker", "audit database layer"), scope inspection to the requested layers and their connections instead of mapping every layer. When the user does not name a target area, pick representative code from recent git-churn hotspots (`git log --name-only` over a recent window) alongside one or two older baseline modules, falling back to core/entry modules when history is shallow.

For each in-scope layer in [stack.md](stack.md#core), record the project's tool and one of:

- **Same:** uses the template's tool. Judge against the template form of each rule and the matching section of [library notes](library-notes.md).
- **Different:** another tool fills the role. Judge against the principles only; a **(convention)** rule is a finding only when the project has no consistent convention of its own, and an existing consistent one is never replaced. Recommend replacing a tool only for a concrete defect (unmaintained/archived, open security issue, or missing required capability), stating migration cost beside benefit.
- **Absent:** the role is unfilled. A finding only when the project needs it now (a core layer the product depends on, or an on-demand item whose trigger has happened).

Never recommend switching languages, frameworks, or databases for alignment with the template alone.

## Findings

Check applicable rules in [rules.md](rules.md) against evidence. Each finding needs:

- the rule ID and file:line, config value, or command output showing the gap;
- the practical consequence in this project;
- the smallest fix, noting user/data behavior impact (and effort estimate where it changes prioritization).

Targeted checks:

- **Core library usage (`D5`):** in sampled/hotspot code, check whether the project hand-rolls behavior already provided by its installed **core** libraries (UI primitives, validation, ORM, data fetching, routing) and report meaningful duplications with concrete maintenance/bug cost under `D5`, confirming the replacement API in the installed version.
- **Mechanical guard suppressions:** inspect `biome-ignore`, `eslint-disable`, weakened linter `overrides`/`includes`, dependency-cruiser exclusions, and `@ts-ignore`/`@ts-expect-error` on contract or API boundaries. Flag unexplained exclusions silencing structural, boundary, portability, or contract rules (`S1`, `S3`, `S4`, `S6`, `S7`, `K5`, `P1`) under that rule, and unexplained `useExhaustiveDependencies` / `react-hooks/exhaustive-deps` or knip `ignore*`/`entry` suppressions under `V3`; an existing exclusion is never precedent for adding another.
- **Dead-code & toolchain hygiene:** report missing dead-code checks (knip on TypeScript) under `V1` (if starting with many findings, recommend `x9-project-health` Ratchet mode to cap the count). Flag half-migrated/conflicting lint/format toolchains (e.g., Biome alongside leftover ESLint, Prettier, or a competing `.vscode/settings.json` formatter) under `V1`/`V3`. On React/Query clients, flag server data copied into `useState`/`useEffect` or URL-addressable view state kept outside router search params under `K7`.

Rank by consequence: data loss or exposure → broken releases/deploys → defects slipping past verification → maintainability. Group trivially related findings. Keep unconfirmed suspicions separate with the deciding fact.

Mention when evidence warrants a deeper specialized review: trust boundaries (`x9-appsec`), test suite/CI quality (`x9-test-quality`), or architectural direction (`x9-project-health`).

## Optional delegation

Stay inline for small/medium repos and focused checks (no `DEGRADED` label). For genuinely large or multi-app repositories where concurrent read-only scanning saves time or protects context and the runtime exposes subagents:

- **Auditor (read-only):** split disjoint tracks (e.g., manifests/CI/Docker/verify; churn hotspots & suppressions; client/router/state), returning distilled digests (stack rows, evidence-backed candidates, local check results, unchecked areas). Failed or partial tracks go into **Not checked**, never as matching.
- **Verifier (optional fresh read-only context):** use on large or contested audits to verify `Different`-layer `(convention)` discipline, installed-version `D5` replacements, and migration-cost claims.
- **Routing:** honor explicit user model requests or configured `x9_web_stack_auditor_*` and `x9_web_stack_verifier_*` keys in `.x9-models.json`, `.x9-cto.json`, and `~/.agents/models.json` in that order (keeping Verifier distinct from Auditor when two authorized models are configured); otherwise use native inherited subagents. Forbid nested delegation; never silently substitute a user-requested model. Never pass `.env` values, credentials, or plain `docker compose config` output.

## Report

Deliver the report in chat by default; read existing notes if present and write/update `docs/stack/` only per [notes.md](notes.md). When a full report is saved to `docs/stack/`, chat can give priority findings, key changes, gaps, and the saved path; when chat is the sole report, include concrete evidence and minimal fixes.

Include:

1. **Stack map** (in-scope layers, tool, `Same` / `Different` / `Absent`; open with in-scope changes if prior saved notes exist).
2. **Findings**, ranked, with stable `WS-<n>` IDs when tracked (or numbered for selection).
3. **Not checked**, and why (no deploy access, no test DB, etc.).
4. Offer to add/update the `AGENTS.md` rules block only when a concrete missing-rule gap exists or requested.

Run local, side-effect-free lint, typecheck, and tests as evidence (note: tests that drop/recreate a DB schema are not side-effect-free unless verified against a dedicated local test DB). Validate Compose files with `docker compose config --quiet` (never plain `docker compose config`, which prints interpolated `.env` secrets to stdout). Never run migrations, deploys, or commands against shared/remote services.

## Applying fixes

Apply only findings the user selects. When a fix moves or renames files or directories, update non-code references (Dockerfiles, Compose, CI workflows, linter overrides, docs) and grep for old paths alongside running verify. After edits, run the project's verify command (or closest available checks), report results per finding, and update any tracked `WS-<n>` rows in `docs/stack/findings.md` if maintained. Return to the user only when a fix materially expands scope, surfaces a new material risk, or requires an unauthorized data/deploy action.
