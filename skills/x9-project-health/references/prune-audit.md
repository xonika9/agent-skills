# Dead code and duplication

This inspection is read-only in all three cleanup modes. Use installed tools with no writes to the repository or shared services. Keep any temporary analysis settings outside the project. Skip commands that auto-install packages, run untrusted setup, modify caches in the tree or update snapshots. In Audit, stop after reporting unless the user requested a saved note.

## Establish the baseline

Pin the revision, scope, exclusions and method. Record local differences separately and check the actual working files before proposing removal. Never discard edits to get a clean baseline. Count files and lines or UTF-8 bytes separately for production, scripts and harnesses, and tests. Record lint exclusions, size exemptions and current CI limits.

Discover workspaces, package manager, build and test commands, and existing analyzers. Verify the entrypoints and exclusions the analyzer actually sees. For TypeScript or JavaScript prefer Knip on Node even in Bun projects with Node-specific tool configs. Match workspace plugins to the actual build, test and code-generation tools. For other ecosystems use available analyzers such as Ruff, Vulture, compiler diagnostics or dead-code tools plus source tracing.

Keep measurements and final verification with the coordinator. When the runtime exposes subagents and the scope splits into disjoint tracks or exceeds one context, delegate disjoint read-only scopes to **Scanner** workers per [orchestration.md](orchestration.md) (without nested delegation).

## Verify candidates

- Trace real callers and loaders across workspaces. Include dynamic imports, config strings, plugin registries, generated routes, peer dependencies, workers, migrations, scheduled jobs and framework conventions. Absence from a short traffic sample proves little.
- For scripts and fixtures, trace package commands, CI, release checks, deployment manifests, Dockerfiles, active skills and manual runbooks. A retired tool and its own self-tests can form a closed cluster.
- Flag exports used only by tests separately. Check internal uses and external package consumers before proposing to un-export a symbol or delete its implementation.
- Inspect cross-file clones, oversized files and assets. Look for duplicated logic with a shared owner. Check dynamic CSS classes and third-party consumers. Size alone does not justify removal.

If a tool is missing or cannot parse a workspace, report the gap. Use independently verified evidence for covered items only. Never infer dead code from a search miss alone.

## Audit result

Give the scope, baseline counts, confirmed findings by category with paths and evidence, uncertain cases and dynamic entrypoints that must stay. Propose small waves with estimated lines saved and risk per wave. Report COMPLETE for verified coverage, DEGRADED for a weaker method, NOT_PROVEN for unresolved claims or BLOCKED for a missing prerequisite. Name the limitation and any broader test work for `x9-test-quality`.
