# Ratchet and campaign execution

Load Wave 0 steps 1, 2, and 4 in **Audit** mode (read-only), and the full guide in **Ratchet** or **Campaign** mode. Discover the repository's package manager, build/test commands, workspace layout, and existing linters before running any tool; do not assume a single ecosystem.

## Wave 0 — Baseline and growth ratchet

Goal: measure accurately without false positives and stop new bloat from entering before deleting old code.

1. **Measure the baseline** on a clean pinned commit:
   - Separate production code, scripts/harnesses, and tests (SLOC or UTF-8 bytes + file counts).
   - Record existing allowlists or exclusion ceilings (file-length exemptions, linter ignores, CSS/bundle budgets).
2. **Configure static graph analysis** with zero unverified false positives:
   - *TypeScript / JavaScript monorepos:* prefer `knip` on Node, in Bun repos too (`knip-bun` loads tool configs under Bun, which can fail on configs that call Node-only APIs, such as a Vitest config), with workspace detection and plugins matching the repo's actual tools (Vite, Playwright, Vitest, Biome, etc.). Verify every workspace, worker entrypoint, config file, and code generator (e.g., ORM schemas, route generators) is declared in config before trusting findings.
   - *Python / Go / other stacks:* use the ecosystem's standard dead-code and unused-import tools (`ruff`, `vulture`, `deadcode`, compiler warnings) plus explicit entrypoint reachability.
3. **Add CI ratchets (Ratchet / Campaign only — ceiling at current count):**
   - Dead code: e.g., `knip --max-issues <current>` (or per-workspace / `--production` first) so any new dead file, export, or dependency fails CI.
   - Cross-file clones (optional, recommended for agent-heavy repos): e.g., `jscpd --baseline-from-ref <default-branch> --fail-on-new-clones` with a pragmatic minimum block threshold (typically 15–20 meaningful lines) so routine boilerplate is not flagged while copy-pasted logic blocks are blocked.
   - Intra-file hygiene: confirm unused-import and unused-variable lint rules are active.
4. **Build a reachability map for `scripts/` and non-app harnesses:**
   - Seed roots from real operational entrypoints only: root/workspace `package.json`, CI workflows, deploy configs, release-check step manifests, Dockerfiles, and active skill scripts.
   - Exclude self-referential test clusters (e.g., a tooling test referencing an otherwise dead script) from roots so dead script+test islands surface cleanly.

## Campaign waves (1–3)

Run waves in order; finish and run [Closing each wave](#closing-each-wave) before starting the next.

### Wave 1 — Mechanical dead production code and test-only seams

1. Re-verify dynamic-loading blind spots: search for dynamic `import(`, `require(`, config-table string lookups, framework file conventions (routes, workers, migrations, hooks), and cron/scheduled manifests.
2. Delete top-down following the cascade invariant in `SKILL.md`:
   - Unused production files (zero live callers and zero dynamic loaders);
   - Broken or unresolved imports exposed by removed files or stale paths;
   - Unused exports and types (remove `export` if still used inside its own file; delete the symbol if unused everywhere);
   - Unused dependencies from manifests (verify indirect/CLI/peer consumers before removing);
   - Intra-file unused imports/variables via the repository linter;
   - Run one second pass to catch newly exposed dead code.
3. **Test-only production seams:** for every exported symbol referenced only by tests, apply the **Test-deletion boundary** in `SKILL.md` — un-export if live internally (removing or rewriting only tests tied exclusively to that export once public-boundary coverage is confirmed), or delete the dead symbol with the tests that solely exercise it.

### Wave 2 — Unreachable scripts, retired harnesses, and dead fixtures

1. Review the Wave 0 reachability map: separate genuinely retired/one-off scripts, lab harnesses, and dead fixtures from manual operational runbooks that humans still run by hand (check docs and runbooks before deleting manual CLI scripts).
2. Delete retired clusters together with the self-tests that solely test those retired scripts, and prune stale references in test manifests or inventories.
3. Verify remaining operational, build, and release scripts still pass their checks.

### Wave 3 — Cross-file copy-paste clones and oversized/dead assets

1. Inspect cross-file clones reported by the clone detector (prioritize duplicated business logic, validation, and data-mapping over trivial DTOs).
2. Consolidate only when the duplicates share one domain owner and one reason to change — do not invent a generic framework or cross-boundary coupling merely to remove lines.
3. For stylesheets and static assets: verify selectors against dynamic class builders (template literals, third-party libraries such as syntax highlighters or component primitives) before removing apparently unused CSS rules.
4. For oversized files above repository ceilings: reduce by removing dead branches, folding duplicates, or replacing hand-written code with the repository's accepted libraries — not by mechanical file splitting that leaves total complexity unchanged.

## Closing each wave

Run these checks before closing **every** Campaign wave (Waves 1–3):

1. **Surface-baseline diff** (invariant 4 in `SKILL.md`): diff the post-wave surface snapshot (HTTP routes, CLI entrypoints, public package exports, scheduled jobs, bundle/asset outputs) against the pre-wave baseline and explain every removed item.
2. **Fresh-context preservation review:** when a wave removes routes, public exports, schemas, or coupled tests across multiple subsystems (or > ~1 000 lines), run an independent fresh-context review of the actual diff checking for:
   - live dynamic/string-resolved callers missed by static analysis;
   - deleted tests that guarded still-live production behavior;
   - silent behavior changes introduced to make checks pass.
3. **Ratchet lock** (invariant 6 in `SKILL.md`): lower every affected CI ceiling (`--max-issues`, file-size exclusions, linter allowlists, clone baseline) to the new post-wave floor in the same wave.
