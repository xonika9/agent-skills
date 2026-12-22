# Task graph

Turn an approved implementation plan into a complete, reviewable draft of connected vertical work items.

## Accept only a settled plan

Read the supplied artifact completely before deriving work. Approval means an explicit marker in the artifact or the user's confirmation in the current thread. Accept a plan, including `ce-unified-plan/v1`, only when it is approved and has a goal, requirements, decisions, implementation or work units, and verification; a legacy `artifact_readiness` label does not establish that.

Stop before decomposition when the input is unreadable, contradictory, partial, draft, or unapproved. Identify the exact missing, conflicting, or unapproved part and ask for the accepted version. Treat an unresolved placeholder (`TBD`, `TODO`, `???`, or an unfilled template slot) in a requirement, decision, work unit, or verification item as missing content under these rules; never fill it in or copy it into a work item as settled. For a raw idea or unsettled product direction, recommend planning before decomposition.

Do not redesign the product, reopen accepted decisions, add requirements, invent implementation work, or implement the resulting items. Trace the approved source; an ambiguity that changes its meaning is a blocker rather than an invitation to replan.

## Derive the draft

Read [the work-item contract](work-item-contract.md) before deriving the graph. It owns work-item shape, vertical slicing, dependency/frontier semantics, tracker-ready representation, and the complete coverage matrix.

Write the full draft to a local Markdown file by default, then return a concise chat summary (written path, item count, topological waves, current frontier and blockers, coverage check, and exclusions). Resolve the path in order:

1. an explicit path named by the user;
2. the repository's documented location for local planning drafts or ephemeral artifacts (such as an ignored artifact directory declared in repository instructions or tool config);
3. `docs/task-graphs/<stable-slug>.md`.

If repository conventions conflict, ask before choosing. Re-read an existing target immediately before updating it and preserve unrelated user-owned content. On an explicit chat-only or strictly read-only request, or when local file writes are unavailable, return the full draft in chat and state that no file was written.

Writing the local draft authorizes no tracker mutations. Read [the publication boundary](publication-boundary.md) only when the user asks to publish to an external tracker; it owns external-mutation gates, matching, preview, retry, and reconciliation rules.

## Done

For a valid source, completion is a local Markdown draft (or a chat draft on a chat-only, read-only, or write-unavailable run) that satisfies the work-item contract and whose coverage matrix accounts for every known requirement, decision, source work unit, named verification check, and declared constraint or gate, paired with a concise chat summary naming the written path when saved. For refused input or gated publication, completion is the named status (`BLOCKED` or `DEGRADED`) and the exact missing authority, source evidence, or interface capability.
