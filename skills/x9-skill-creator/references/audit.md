# Read-only skill audits

Inspect the actual target and reachable resources against the [skill rubric](quality-rubric.md). Compare the advertised intent with script behavior. For untrusted targets, inspect combinations of network, file, credential and shell access, mutable remote instructions, tool shadowing, persistence, self-modification and reads of unrelated skills or memory. Treat scanner warnings as leads to verify.

## Cuts and guarantees

Walk one typical request and one credible failure or boundary case through the skill. For each stage, role, report, gate and restriction, ask what goes worse without it; if nothing, propose the exact text to delete or narrow. Prefer deletions or narrowings; any addition names the failure it prevents.

For each cut or move behind a link, state what it protected and where that guarantee survives. Check history for restrictions of unclear origin; if still unclear, leave them and ask the owner. Keep these four elements intact and available where needed:

- Safety, data-loss, irreversible-action and explicit user-authority guards.
- Trigger boundaries in `description`.
- Requirements for a standalone installation.
- Machine-readable contracts, including runtime policy, onboarding and validator interfaces.

## Depth and lenses

Keep compact single-skill audits in one fast inline pass. For packages, batches, deep revisions or large multi-route skills, run one pass covering three lenses; lenses alone do not justify three workers (delegate only under [delegation rules](../SKILL.md#evidence-and-delegation) when context size or fresh context pays off):

- **Practitioner.** Trace realistic requests end to end for wasted loading, questions, steps, output and over-broad restrictions.
- **Architect.** Check ownership, stages, contracts, failure handling and the shortest equivalent path.
- **Systemic.** Compare siblings or packages for contradictions, trigger overlap, repeated rules and broken handoffs.

Merge findings into one list; drop a cut if another lens shows a lost guarantee.

## Multiple targets

Resolve paths and symlinks within the authorized scope, deduplicate aliases and track coverage per target. Inspect bounded groups sequentially or delegate isolated groups under the [delegation rules](../SKILL.md#evidence-and-delegation). Verify findings against sources and merge duplicates.

Check the catalog as a whole. Sum `name` and `description` characters, estimate menu tokens with the method stated, and flag likely truncation against the target runtime's budget. Compare sibling triggers pairwise for overlap and uncovered intents.

## Findings

Use the requested language or the conversation language across reports. Keep exact paths, commands and diagnostics intact.
Report in chat by default. Keep scratch files outside the target repository. Only save reports in the repository on request, using `docs/skill-audits/<date>/` unless directed elsewhere. Preserve existing reports.

Give a prioritized list or table with severity, location, evidence, impact and proposed fix. Report each supported issue once and group minor repeats into one line. Lead with safety risks and broken contracts, then likely routing or output failures and needless work on ordinary runs (showing the shorter path and preserved protection), then maintenance issues. Separate decisions requiring the owner.

State targets covered, static or behavioral evidence, failed checks and gaps. A completed audit may find defects. Claim a clean result only with no findings and all required evidence, including the prose rubric where applicable.
