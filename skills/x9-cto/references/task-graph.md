# Task graph

Read the full approved plan, including `ce-unified-plan/v1` when supplied.
Confirm approval from the artifact or current user and identify its goal,
requirements, decisions, work units and verification. A readiness label alone
is insufficient. Stop for missing approval, unreadable input or gaps and
contradictions that change the plan's meaning. Put a local minor `TBD` in the
affected item's `Blockers` and continue with independent items. Never invent
the answer or replan the product.

## Cards are the graph

Start with the source revision, approval evidence and plan-wide constraints.
Keep existing IDs stable on revision, mark removals and assign new IDs without
reuse. Use one card per independently checkable outcome.

```markdown
ID: WI-01
Title: <result>
Outcome: <what changes and for whom>
Sources: <plan IDs or precise section references>
Depends on: <prerequisite IDs and reasons, or none>
Blockers: <unresolved input or external prerequisite and how to resolve it>
Acceptance: <observable checks that would fail without the outcome>
Risks / mitigation: <material conflicts, shared surfaces and responses>
```

Slice vertically through the layers needed for the result, including its
tests and docs. Isolate a shared prerequisite only when it genuinely unblocks
multiple slices. Include required failure, access and rollback cases and each
applicable slice gate. Identify stand-ins and assign the real integration
check to the card that delivers the reachable outcome.

Derive ready items from satisfied dependencies and cleared blockers. List
external prerequisites and human decisions up front. Order actual conflicts
or flag shared writes. Check for missing references and cycles. Merge coupled
slices or extract a justified prerequisite when slicing introduced a cycle.
Report contradictions inherent in the source. For deep graphs derive waves
and the longest chain from dependencies.

For an approved `x9-project-health` program preserve the diagnosis link,
immediate check, wave start condition and seams. Separate live changes and
identify any missing owner authority.

## Coverage and output

Map every requirement, decision, work unit, named check and gate to card IDs,
a plan-wide constraint in the header or a source-backed exclusion. Use a compact
matrix for split or merged coverage and explain those mappings. Infrastructure
alone cannot cover a user flow. Check both directions against card sources.

Save the full Markdown draft locally by default. Prefer the user's path,
then the project's planning location, then `docs/task-graphs/<stable-slug>.md`.
Resolve conflicting conventions and preserve unrelated content on update.
For chat-only, read-only or write-unavailable runs give the full draft in chat
and say no file was written. Summarize location, count, readiness, blockers,
coverage and exclusions. Only load [publication](publication-boundary.md)
when asked to publish. Drafting grants no tracker writes or implementation.
