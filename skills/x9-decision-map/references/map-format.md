# Decision map format

A decision map is a durable Markdown document. It captures pre-plan choices and uncertainty; it is not an implementation plan, task list, or workflow topology.

## Contents

- [Document structure](#document-structure)
- [Record rules](#record-rules)
- [Portable handoff brief](#portable-handoff-brief)

## Document structure

Use a repository's established document metadata and section conventions when they exist. Otherwise use the structure below. Keep IDs stable for the lifetime of the map. New records receive the next unused identifier; never renumber surviving records.

The canonical initiative ID is a durable, lowercase stable slug such as `checkout-reliability`; it is not a display title. Rename the title by adding the old and new names to aliases, while leaving the canonical ID unchanged.

```markdown
# Decision map: <initiative title>

## Initiative

- Canonical ID: `<initiative-id>`
- Aliases and former names: `<alias>`; `<former name>`
- Map status: `active` | `handed-off` | `superseded`
- Settled in: <plan, spec, or ADR paths, or `none`>
- Purpose: <observable outcome the initiative must achieve, and for whom>
- Scope boundary: <what this map decides>
- Out of scope: <explicit exclusions; cite retired record IDs when applicable>
- Current direction: <one current, qualified statement>

## Evidence

### E-001 — <short claim or source title>

- Source: <exact path/line, URL/section, command output, or dated inline substance from conversation/meeting>
- Retrieved or observed: <absolute date/time when material; short commit SHA for local repo paths>
- Claim: <what this evidence supports, qualifies, contradicts, or failed to find>
- Reliability or limitation: <why it may be incomplete, stale, unverified, or an inference>
- Status: `current` | `needs-review` | `superseded` | `withdrawn`

## Decisions

### D-001 — <decision to make>

- Status: `proposed` | `accepted` | `rejected` | `invalidated` | `needs-review`
- Authority: <one person, role, or explicit tie-breaking rule>
- Source: <where and when (absolute date) the decision or authority was established>
- Reversibility: `reversible` | `partially reversible` | `hard to reverse`
- Options:
  - `<option A>` — <strongest argument for; consequence or trade-off>
  - `<option B>` — <strongest argument for; consequence or trade-off>
- Current selection: <selected option, or `none`>
- Rationale and evidence: `E-001` (`supports`); `E-002` (`qualifies` | `contradicts`); <brief reasoning>
- Accepted downsides and unanswered objections: <what the chosen option does not solve; any unanswered objection verbatim with named owner, or `none`>
- Re-open trigger: <concrete new evidence or condition that would reopen this choice>
- Depends on: `E-001`; `Q-001`; `D-002`
- Affects: `D-003`; `F-001`

## Sharp open questions

### Q-001 — <answerable question>

- Status: `open` | `answered` | `invalidated` | `needs-review`
- Why it matters: <decision or boundary it can resolve>
- Answer owner or source: <who can decide or where evidence should come from>
- Depends on: <record IDs>
- Affects: <record IDs>
- Answer: <answer, or `unknown`>

## Fog

### G-001 — <material uncertainty not yet reducible to one answerable question>

- Status: `present` | `reframed` | `resolved` | `invalidated` | `needs-review`
- Why it matters: <scope, direction, or evidence risk>
- What would sharpen it: <smallest observation, source, or decision needed>
- Depends on: <record IDs>
- Affects: <record IDs>

## Frontier

### F-001 — <nearest unblocker>

- Status: `ready` | `blocked` | `complete` | `invalidated` | `needs-review`
- Mode: `agent-fact` | `human-decision`
- Gate: `before-plan` | `deferrable`
- Unblocks: `Q-001`; `D-001`
- Owner or source: <who can provide it, or where to look>
- Decision trigger: <observable result that confirms vs. flips or stops the linked decision>
- Bound: <timebox, sample cap, or decision deadline, when material>
- Depends on: <record IDs>

## Invalidation history

### I-001 — <date> — <changed evidence or assumption>

- Trigger: `E-001` changed from `current` to `superseded` because <reason>
- Impact: `D-001`, `Q-001`, and `F-001` marked `needs-review`
- Superseded state retained at: <record IDs or section anchor>
- Resolution: <new evidence, replacement decision, or `pending`>
```

## Record rules

### Initiative and lifecycle

- When decisions graduate into a plan (`ce-plan`), spec, or ADR, update `Map status` to `handed-off` or `superseded` and record the canonical artifact paths in `Settled in` so future sessions treat the map as rationale history rather than live truth.
- `Out of scope` is a map-level boundary. Put excluded alternatives there rather than representing them as silently abandoned decisions. When an already-created record falls outside scope, retire it off the frontier (`rejected` for `D-###`; `invalidated` for `Q-###`, `G-###`, or `F-###`, with reason `out-of-scope`) and add one line to `Out of scope` citing its ID and why.
- When editing or condensing existing map prose, preserve caveats, limits, numbers, and uncertainty qualifiers; never polish tentative direction into stronger guarantees.
- Before finalizing an initial map, run one brief blindspot check for non-obvious operational constraints — ownership/capacity, migration/ops limits, cost/quotas, legal/privacy, or unstated team standards — and record only initiative-specific material gaps as `Q-###` or `G-###`.

### Evidence (`E-###`)

- Point every `E-###` record to a locatable source or observation. When `Source` is a conversation or meeting, record the dated substance directly in the map (quoting the decider where wording matters and converting relative dates such as "yesterday" to absolute dates) rather than leaving a bare chat pointer.
- Separate primary records from agent inferences: label any inference or unverified supplied claim explicitly in `Reliability or limitation` (or place it in `Q-###`/`G-###`), state what an inspected source does *not* answer, and never invent confidence percentages.
- Record material negative or empty searches (for example, disproved hypotheses or checked sources with no record) as `E-###` entries so later sessions do not repeat dead ends. Never backfill hindsight into earlier `E-###` or `D-###` rationale; append new outcomes as a new `E-###` record.
- When resuming an existing map, check `git` history for local repository paths cited in `current` `E-###` records (comparing against the recorded commit SHA when present) instead of trusting the label. If a cited file changed since then, report it as stale on a read-only resume, or mark the evidence `needs-review` and propagate to reachable dependents when updating the map; if git history is shallow, unordered, or unavailable, or the recorded SHA is unreachable, report `"can't tell"` rather than `"current"`. Also report any passed `Bound` deadline on an active `F-###` or dated `Re-open trigger` on an `accepted` `D-###` (on update, mark the record `needs-review` and propagate if a decision is affected).

### Decisions (`D-###`)

- Create a `D-###` only for a choice with a real trade-off where capable implementers could diverge materially, or for a deliberate deviation from the default path; leave uncontested defaults and cheap-to-reverse details out. Keep one decision per record.
- Do not re-propose a `rejected` decision or non-selected option, or reopen an `accepted` one or an accepted repo ADR in scope, unless its `Re-open trigger` is met, new `E-###` contradicts its rationale, or the authority asks; otherwise cite the record. Log any reopening in `Invalidation history` with its trigger.
- Name exactly one `Authority` per decision — one person, role, or explicit tie-breaking rule, never a vague group without a tie-breaker. If authority is missing or contested, keep `D-###` at `proposed` or `needs-review` and log the ownership gap in `Q-###` or `G-###`. For contested cross-functional decisions, optional `Must consult` and `Escalation` lines may be added.
- A source identifies where authority or a decision was established; evidence supports the choice but does not replace authority.
- An `accepted` decision must not silently depend on an `open` `Q-###`, `present` `G-###`, or `proposed` `D-###`; either keep the decision `proposed` until blockers resolve, or explicitly record the unresolved dependency as an accepted caveat.
- Avoid strawman options and false dichotomies: each rejected option states its strongest argument *for*, and before locking a binary `A vs B` choice, check whether `status quo`, `defer` (with a review trigger), or a `hybrid`/`sequenced` option is viable.
- Tag every `E-###` link in `Rationale and evidence` as `supports`, `contradicts`, or `qualifies`, and retain `contradicts`/`qualifies` links after acceptance. Every substantive `accepted` decision records at least one real downside (what it does not solve), and any unanswered stakeholder objection is recorded verbatim at full strength with its named owner without the agent inventing a rebuttal.
- For `hard to reverse` decisions, add an optional `Fallback` line naming what survives if supporting evidence fails, and explicitly flag `hard to reverse` choices backed by weak or incomplete evidence before recommending `ce-plan`.

### Questions (`Q-###`), Fog (`G-###`), and Frontier (`F-###`)

- A sharp open question has a bounded answer and an explicit decision consequence. Reframe it as fog when its answer, owner, or decision consequence cannot yet be named.
- Fog describes uncertainty without pretending that it is already an answerable question. Do not pre-slice `G-###` into premature `Q-###` items. When a `G-###` sharpens, mark it `reframed` and link the newly created `Q-###`/`D-###` IDs so the same uncertainty does not stay active in both sections.
- A frontier entry is immediate discovery or decision-unblocking work — never an implementation task, broad plan, or speculative follow-on. Every frontier item unblocking a `D-###` or `Q-###` must state a falsifiable `Decision trigger` showing what outcome would change or stop the linked decision (drop items whose outcomes cannot change any decision; early `G-###` sharpening may use lighter criteria).
- Keep `agent-fact` and `human-decision` frontier items distinct: check repository-verifiable facts directly without putting them to the user, let an unresolved `agent-fact` block only its dependents, and never answer a `human-decision` on the authority's behalf.
- Order `ready` frontier items by highest decision blast radius × weakest current evidence first, separating `before-plan` blockers from `deferrable` items.

### Invalidation propagation

- Dependencies and effects use record IDs. When evidence changes or an `accepted` decision is reopened, retain the prior evidence and decision history; replace none silently. A changed or withdrawn evidence record, or a reopened `accepted` decision, marks every reachable dependent decision, question, fog item, and frontier entry visibly invalidated or needing review, using a status allowed by that record type. Record that propagation (and its trigger) in `Invalidation history`, then refresh the frontier from still-current dependencies.

## Portable handoff brief

When no Compound Engineering handoff is available, provide:

```markdown
Initiative: <canonical ID, map status, and map path>
Coherence delta: <on updates: whether Current direction held or shifted; unresolved dissent>
Current direction: <qualified statement>
Accepted decisions: <ID — title, selection, and any hard-to-reverse caveats>
Invalidated or review-needed decisions: <ID — title and reason>
Sharp open questions: <ID — title>
Material fog: <ID — title>
Next frontier: <ID — title (`before-plan` first), mode, and decision trigger>
```
