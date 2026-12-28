# Repository context files

Use [agent-file guidance](agents-md.md) for project instructions and [README guidance](readme.md) for human onboarding. Apply the [instruction-quality rubric](instruction-rubric.md) to agent-facing prose. Use [rule blocks](rule-blocks.md) for requested templates, new agent files or maintenance of existing blocks.

## Match scope to the request

- **Targeted change.** Trace the affected claim to current code, manifests, CI or project decisions. Check related text, incoming links and consumers. Edit the generator or source of generated sections where authorized.
- **Diff review.** Compare the requested range with the documented rules, commands and paths it affects. Include new durable constraints that change future work.
- **Full audit or bare invocation.** Inspect root and nested instructions, runtime overrides, policy pointers and human onboarding. Look for drift in entry points, scripts, CI and environment examples. Check referenced paths, commands, stale markers, hidden overrides and procedures unreachable from the relevant task. Consult other harness files for conflicts without expanding write scope. Apply [the cut test](../SKILL.md#what-earns-a-change) to standing rules; personal files do not make a shared rule redundant because teammates may not load them.

Before reporting an omission, check linked docs, profiles, sample configuration and manifests. For conflicts between a documented invariant and code, cite both and leave the intended behavior to the owner. Use the implementation for factual command syntax and paths.

## Preservation and verification

Audits are read-only. Use checks that leave the target untouched, keeping scratch work outside the tree. For changes, run affected checks and inspect the result. Report unverified commands and reasons. Never run deployments, production migrations, paid or account-changing examples without authorization.

Keep personal paths and secrets out of committed files, including examples. Keep secrets out of local context files too. Redact findings and diffs, cite the location and type, and recommend secure storage and rotation for exposed credentials.

Before moving policy, check [placement](agents-md.md#policy-placement) and capture the original obligations. Afterward compare the diff, trigger, destinations and loading paths. Preserve qualifiers, negations, thresholds, decisions and local exceptions. For a large multi-section move, a single fresh-context diff review can help. Keep raw local diagnostics private.
