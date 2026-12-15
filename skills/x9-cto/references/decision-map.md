# Decision map

Create, find, read, and update the durable decision map for a large initiative before turning it into an implementation plan.

## Durable map

Read [the map format and record rules](map-format.md) before creating, resuming, or updating a map.

If initial scoping surfaces no material fog and no multi-session unresolved forks and there is no map to hand off, explain why a durable map is unnecessary, offer `ce-plan` or execution, and stop here.

First follow the repository's local documentation convention. If repository conventions conflict (such as multiple decision directories or templates), surface the conflict and ask before introducing another scheme. Otherwise use `docs/decision-maps/<stable-slug>.md`.

Search existing maps by canonical initiative ID before searching aliases and former names. When one map matches, use it. When several candidates plausibly match, show the candidate paths and initiative IDs, ask the user to choose one, and do not create or update a map until they do. Absence of a confident match permits a new map.

Reading and reporting a map are safe. Create or update a local map only when the user requested a durable map; re-read the live artifact immediately before writing. Before writing or accepting decisions, check existing repository ADRs or specs in the same scope and record any contradiction as `E-###` or `Q-###` rather than overriding them silently. Changing a `D-###` record to `accepted` requires explicit confirmation from the named authority in the current session — never infer approval from an adjacent answer, a cleared frontier item, or a tentative preference. Do not send, publish, or change external systems without separate authority.

Keep four kinds of state distinct:

- a `decision` selects or rejects an option under a single named authority;
- a `sharp open question` has a bounded answer that can resolve a named decision;
- `fog` is material uncertainty that is not yet sharp enough to answer;
- `frontier` is the nearest evidence-gathering or decision-unblocking work (`agent-fact` or `human-decision`), not an implementation plan.

## Handoff

On a read-only resume, apply [invalidation propagation](map-format.md#invalidation-propagation) in the assessment and handoff only. Treat decisions affected by stale evidence or a met `Re-open trigger`, including indirect dependents, as `needs-review` even if recorded as `accepted`. Recommend the nearest recheck before planning if any such decision is load-bearing.

Before recommending `ce-plan` from a map or handing a substantial map to implementation planning, run a cold-reader check. Pass only the map path to a fresh read-only subagent (or perform a cold self-audit if subagents are unavailable, reporting it as not independent) to flag anywhere a new session would have to guess on direction, authority, dependencies, or the next frontier, or any `accepted` `D-###` or load-bearing term two implementers could read incompatibly. When updating the map, fold already-known facts into it and record real gaps as `Q-###` or `G-###`. On a read-only check, report them instead.

If Compound Engineering is available, recommend `ce-plan` only when no load-bearing `D-###` is `proposed`, `invalidated`, or `needs-review`, no decision-blocking `Q-###` is `open` or `G-###` blocks the current direction, and any remaining `hard to reverse` low-evidence choice or unanswered objection is explicitly accepted by authority. Otherwise recommend `ce-brainstorm` or the nearest `F-###` unblocker; invoke either only when the user asks to continue. Without Compound Engineering, provide a portable handoff brief from [map-format.md](map-format.md#portable-handoff-brief).

## Done

The inspected map is recoverable in a new session: it identifies the initiative, current decision state and typed evidence, dependencies and out-of-scope boundary, visible invalidation history, and the next decision-unblocking frontier. When updating an existing map, lead the summary with a short coherence delta (whether `Current direction` still holds or shifted, what changed or was invalidated, any unresolved dissent, and what blocks `ce-plan`). Pair each cited record ID with its short title. Report the map path, whether it was read or changed, the routing result, and any ambiguity or missing evidence that prevents completion.
