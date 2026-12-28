# Repository cleanup

Skip health checkups, live checks, run folders, and architecture reports for cleanup requests. If the user's request leaves the action unclear, run **Audit** and stop.

## Shared baseline (read-only)

Use installed tools with no writes to the repository or shared services. Keep temporary analyzer configs outside the project and skip commands that auto-install packages, run untrusted setup, mutate caches in-tree, or update snapshots.

- Pin the base revision, requested scope, and existing working-tree edits (never discard edits to get a clean baseline).
- Discover workspaces, package manager, build/test commands, lint exclusions, size exemptions, current CI limits, and available analyzers. Verify the entrypoints and exclusions each analyzer actually sees.
- For TypeScript/JavaScript, prefer Knip on Node even in Bun projects with Node-specific tool configs, matching workspace plugins to real build/test/codegen tools. For other ecosystems use available analyzers (Ruff, Vulture, compiler diagnostics, dead-code tools) plus source tracing.
- For **Ratchet**, go straight from this baseline to [Ratchet](#ratchet) — do not run a full dead-code caller audit or file/line inventories.

## Ratchet

In Ratchet mode, edit only the required local analyzer and CI configuration within the authorized scope; leave existing code intact. Use the repository's existing verification path, confirm supported flags on the installed tool version, and keep workspaces, entrypoints, and exclusions identical between local and CI runs.

- **Dead code:** set an issue ceiling at the measured count (per workspace or production scope where appropriate; check Knip `--max-issues`). Preserve stricter existing limits; never silence findings by widening exclusions. A count ceiling prevents net growth — if every new finding must fail, diff finding identities against the base revision.
- **Cross-file clones:** compare against a trusted base revision with a supported detector (such as `jscpd`), confirming CI fetches that base and tuning minimum block length to ignore boilerplate without hiding real duplication.
- **Lint:** verify lint rules cover unused imports and variables.
- **Observable proof:** verify the check passes on the baseline AND fails when exceeded (using a temporary fixture or tighter threshold outside tracked configuration). Report any tool, base, or check that could not be verified. Ask before adding dependencies or blocking checks outside authorized scope; never commit, push, or merge without authority.

Report: mode, scope, status (`COMPLETE`, `DEGRADED`, `NOT_PROVEN`, or `BLOCKED`), old and new limits, exclusions, commands with exit codes, and skipped checks with reasons.

## Audit

Inspect confirmed removal candidates without modifying files. Record area file/line counts only when helpful for repo-wide scoping.

- **Dynamic callers:** trace dynamic imports, config strings, plugin registries, generated routes, peer dependencies, workers, migrations, scheduled jobs, and framework conventions across workspaces. Absence from a short traffic sample proves little; never infer dead code from a search miss alone.
- **Scripts and fixtures:** trace package commands, CI, release checks, deployment manifests, Dockerfiles, active skills, and manual runbooks. Spot closed retired-tool + self-test clusters.
- **Test-only exports:** flag separately; check internal and external package consumers before proposing to un-export or delete.
- **Clones, oversized files, and assets:** consolidate only duplicated logic with a shared owner and reason to change; check dynamic CSS selectors and external consumers. Size alone does not justify removal.
- Report any missing or non-parsing tool as a coverage gap (verify covered items only).

Report: scope, confirmed candidates by category with paths and evidence, uncertain/dynamic items to keep, proposed small waves with risk, status (`COMPLETE`/`DEGRADED`/`NOT_PROVEN`/`BLOCKED`), limitations, and broader test work for `x9-test-quality`. Save a note only on request.

## Campaign

Start from the verified baseline and apply [CI limits](#ratchet) before cleanup (unless the user excluded CI changes, in which case verify locally and report the missing CI guard). Keep wave order and final verification with the coordinator; stay strictly within requested scope.

### Before each wave

- Scope each wave to one category or subsystem. Record existing working-tree edits and snapshot the affected public surface (routes, CLI commands, package exports, schemas, jobs, asset outputs).
- Recheck dynamic and rare callers against current files immediately before deletion. Leave ambiguous items intact. Ask before removing a public API, user-visible feature, or applied migration.
- **Test preservation:** remove a test only when its sole subject is dead code or a retired harness being deleted, or when it only asserts a removed export of an internally live symbol already covered by public-boundary tests. Never weaken tests or change production behavior to make checks pass.

### Wave risk order

Use these categories as risk guidance and re-analyze changed dependents until no new justified candidates remain or progress stops within scope:

1. **Production code:** verify graph config, remove unused files, resolve stale imports, remove/un-export unused exports and types, remove verified unused deps (checking CLI, indirect, and peer consumers), then unused locals/imports.
2. **Scripts and fixtures:** retire verified closed clusters with their exclusive tests and stale manifest refs; preserve manually invoked tools; verify remaining build/release/ops commands without triggering live actions.
3. **Duplication and assets:** consolidate clones sharing an owner and reason to change; preserve dynamically used selectors/assets; reduce oversized files via dead-branch removal or deduplication (never split files solely to satisfy a line cap).

### Close each wave

- Diff the public surface against the pre-wave snapshot and account for every removal. Run relevant type, lint, build, and test checks while preserving unrelated edits.
- **Fresh-context review:** for waves over ~1,000 lines or removing routes, public exports, schemas, or coupled cross-subsystem tests, run a fresh-context read-only diff review for missed callers, lost coverage, and behavior changes when subagents are available. If subagents are unavailable, explicitly mark the unreviewed wave scope and `DEGRADED` status rather than claiming full verification, and pause for owner sign-off before stacking additional high-risk waves.
- Tighten affected CI limits to verified post-wave counts (when CI edits are authorized) and rerun checks.
- **Stop boundary:** if a failure recurs or repair stops narrowing it, stop. Undo only your own wave edits when safe (never touch overlapping user edits — preserve them and report the conflict), then split more narrowly or report `BLOCKED` with evidence.

Report: mode, scope, status, before/after diff summary, old and new CI limits, surface diff, linked test changes, fresh-context review result (or unreviewed scope), dynamic exclusions, commands with exit codes, and remaining waves. Never claim completion for an unverified wave.
