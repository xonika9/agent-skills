# Remove verified dead code

Start from the [inspection baseline](prune-audit.md) and [CI limits](prune-ci.md). Keep the coordinator responsible for wave order and final verification. Stay within the requested scope, skipping unrelated waves. If the owner rules out CI edits, verify locally and report the missing protection.

## Before each wave

Limit the wave to one category or subsystem. Record the working-tree changes already present and the affected public surface (routes, CLI commands, package exports, schemas, jobs and asset outputs). Recheck dynamic and rare callers against the current files immediately before removal. Leave ambiguous items intact. Obtain separate approval for a public API, user-visible feature or applied migration.

Preserve live behavior and its tests. A test may be removed only when its sole subject is dead code or a retired harness being deleted, or when it only asserts a removed export of an internally live symbol and public-boundary tests already cover that behavior. Never weaken tests or change production behavior to make checks pass. Leave broader suite cleanup to `x9-test-quality`.

## Waves

1. **Production code.** After verifying graph configuration, remove unused files, resolve stale imports, then remove unused exports and types. Un-export symbols still used internally. Check CLI, indirect and peer consumers before removing unused dependencies. Finish with unused local symbols and imports. Repeat the scan once to catch newly unreachable code.
2. **Scripts and fixtures.** Retire verified clusters with their exclusive tests and stale manifest references. Preserve manually invoked tools. Check the remaining build, release and operational commands without triggering live actions.
3. **Duplication and assets.** Consolidate clones only when they share an owner and a reason to change. Preserve dynamically used selectors and assets. Reduce oversized files by removing dead branches or consolidating duplicates. Splitting files solely to meet a size cap does not reduce complexity.

## Close each wave

- Compare the public surface against the pre-wave snapshot and account for every removal. Run the relevant type, lint, build and test checks. Preserve unrelated edits.
- For removals of routes, public exports, schemas or coupled tests spanning subsystems, or a wave over roughly 1,000 lines, require an independent fresh-context review of the diff for missed callers, lost coverage and behavior changes. If unavailable, leave the wave unapproved and stop before the next one.
- Where authorized, tighten affected [CI limits](prune-ci.md) to the verified post-wave counts and rerun the checks. If a failure recurs or a repair stops narrowing it, stop. Undo only your own wave when safe, then split it more narrowly or report BLOCKED with the evidence. If edits overlap, preserve them and report the conflict.

Return the [CI and measurement results](prune-ci.md) plus the surface diff, linked test changes, independent review result when required, dynamic exclusions, anomalies and remaining waves. Never claim completion for an unverified wave.
