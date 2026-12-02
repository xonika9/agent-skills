# Work-item contract

Load this reference after the input gate accepts an approved plan. It defines the draft artifact; it does not authorize saving or publishing it.

## Source ledger

Extract the plan's known requirements, accepted decisions, and implementation or work units into a source ledger before mapping them. When the approved plan enumerates named verification items or test cases (for example `E2E-1` or `IT-2`), include them in the ledger so none drop out during slicing. Retain each source identifier and its meaning. If the source lacks stable identifiers, assign draft-local labels and show the exact source heading or quotation that they represent. When the approved plan declares a constraint or verification gate that applies across items — plan-wide (for example, no new dependencies) or to a kind of slice (for example, every UI slice is browser-verified, every migration proves rollback) — record it once with its stated scope; never infer a gate the plan does not declare.

Treat a contradiction as an input-gate failure, not a mapping choice. Treat a source element already explicitly complete, deliberately out of scope, or not actionable as an exclusion only when that status is supported by the approved plan; record why it has no independent work item.

## Vertical work items

Each work item is a tracer bullet: the smallest outcome-oriented slice that can move one user-visible or operational result from start to finish within the accepted plan. It may cross layers when that is necessary for the outcome. Do not make layers, teams, or file types the primary slicing rule.

- Embed each item's verification, tests, and documentation inside the slice whose behavior they verify; do not create standalone test, review, docs, or vague activity buckets (`Setup X`, `Core`, `Polish`) unless the approved plan makes that deliverable its own user or operational outcome.
- Allow a horizontal item only for a shared contract, schema, or migration that genuinely unblocks multiple downstream vertical slices (justified in the coverage matrix). When an approved plan requires a codebase-wide mechanical refactor whose blast radius cannot land green in one slice, sequence it as `expand` (add new form alongside old) → parallel migration batches scoped by blast radius → `contract` (remove old form).
- Split any candidate item whose title joins independent outcomes with "and" or that spans independent subsystems with separate acceptance conditions already in the plan.

Give every item a stable draft ID such as `WI-01`. When revising a draft after feedback or a plan update, never renumber existing IDs — assign the next unused ID to new items and mark dropped items as removed or excluded so `Depends on`, the coverage matrix, and tracker correlation mappings stay intact. Include:

- **Title and outcome slice:** a concise result, not an activity list.
- **Sources:** requirement IDs, decision IDs, source-unit IDs, and any named verification-check, constraint, or gate IDs that this item traces.
- **Dependencies:** predecessor work-item IDs and the source reason for each edge; use `none` when there is no predecessor.
- **Frontier:** `ready` only when all dependencies are resolved and no blocker remains; otherwise state the nearest prerequisite work item or blocker.
- **Blockers:** unresolved source ambiguity, unavailable prerequisite, or external dependency; use `none known` only when the source supports that conclusion, and for each concrete blocker state what resolves it, naming an owner only when the plan names one.
- **Acceptance:** observable conditions drawn from the plan's verification and acceptance material that prove the item's specific behavioral or operational effect (they would fail if the work were not done, and still hold if internal implementation details changed within accepted decisions). Reject vague checks (`works`, `existing tests pass`, `configured properly`) and omit VCS or delivery mechanics (`commit`, `push`, `open PR`) unless the plan makes them a deliverable. Include each declared slice-scoped gate whose scope matches the item. Carry failure, boundary, and access conditions specified in the plan into `Acceptance` rather than reducing it to the happy path; when the plan verifies a slice against a stand-in (mock, stub, or fake), name the stand-in and keep the real-integration check on the item that completes that integration.
- **Risks and mitigation:** material delivery risks already present in the plan and the source-consistent response; never create a new product decision as mitigation.

Keep independent ready items on the same frontier, and ensure every item is independently deliverable once its declared `Depends on` predecessors are complete. An edge represents a real prerequisite, not a convenient delivery order; list order (`WI-01` above `WI-02`) never implies a dependency, and soft or shared-context links belong in prose or risks rather than `Depends on`. If the approved plan shows that two otherwise-independent items mutate the same shared contract, schema, fixture, or file, either add an explicit ordering edge citing that contention or record the collision risk in `Risks / mitigation` rather than presenting them as conflict-free parallel work.

The dependency graph must be acyclic with no self-edges or dangling IDs in `Depends on` or the coverage matrix. If slicing introduces a cycle, extract a source-consistent shared prerequisite (or merge tightly coupled slices) and document it in the coverage matrix; if the cycle comes from mutually dependent source constraints, stop as an input-gate contradiction or blocker. Keep cross-references consistent: declare each `WI-NN` once, list in each item's `Sources` the exact source IDs whose matrix rows name that item, and preserve the plan's exact name for any contract, schema, or interface introduced by an upstream item across every dependent item.

## Tracker-ready form

For every work item, present a tracker-ready draft that can be copied without reconstructing its contract:

```markdown
ID: WI-01
Title: <outcome-oriented title>
Outcome: <vertical slice>
Sources: R..., D..., U... (and named verification IDs when present)
Depends on: WI-... | none
Frontier: ready | blocked by <work item or blocker>
Blockers: <none known or concrete blocker>
Acceptance:
- <observable condition>
Risks / mitigation:
- <risk> — <source-consistent mitigation>
```

This form is a draft, not a tracker object. Preserve unknown tracker-specific fields rather than inventing owners, dates, estimates, labels, or project settings.

## Coverage matrix

Append one matrix that accounts for every entry in the source ledger. Use one row per known requirement, decision, source work unit, named verification check, and declared constraint or gate:

| Source kind | Source ID | Covered by work item IDs | Exclusion or mapping explanation |
| --- | --- | --- | --- |
| Requirement | R1 | WI-01 | Direct trace |
| Decision | D2 | WI-01, WI-03 | Split: each item carries a distinct accepted consequence |
| Work unit | U4 | WI-02 | Merged with U5 because both are one indivisible outcome slice |

Each row must name at least one work-item ID, the draft header for a plan-wide constraint, or a source-supported exclusion. Explain every split and merge in the final column. Map each enumerated verification item from the source ledger to the work item that completes the exercised flow; if one fits no item, fix the slicing rather than dropping it. Map each slice-scoped gate to every item whose `Acceptance` carries it, and map each plan-wide constraint to the draft header plus only the items whose acceptance directly checks it. Never claim rhetorical or infrastructure-only coverage (such as tracing a user-facing requirement to a config or schema item via "without this, R1–R4 would fail" or a passing mention in prose): trace infrastructure items to the constraint, decision, or work unit they satisfy, and trace user-facing requirements to items that deliver the reachable outcome. A matrix with an unaccounted source entry is incomplete even if the graph otherwise looks plausible.

## Draft layout

Return, in order:

1. Source identity, approval evidence, and plan-wide constraints.
2. Work-item graph: the items and their dependency edges. When graph depth exceeds one level, group items into topological waves derived strictly from `Depends on` (Wave 1 = items with no `Depends on` predecessors; Wave N = items whose predecessors all sit in earlier waves) and name the longest dependency chain by hop count (without inventing durations or estimates) plus any high-fan-out bottleneck item.
3. Current frontier and blockers: ready items, active blockers, and any external prerequisites (credentials, third-party accounts, infra provisioning, external approvals) or source-indicated irreversible/human-authority gates (destructive migrations, credential rotation, releases) hoisted from downstream items so they are visible up front.
4. Tracker-ready forms.
5. Coverage matrix and any explained exclusions.

The draft is complete only when a reader can trace each source ledger entry through the matrix to a work item, the draft header for a plan-wide constraint, or an explained exclusion, and inspect each item's acceptance conditions without consulting unstated assumptions. Maintain uniform specificity across the entire draft: later items must match the earliest items in source-ID precision, edge justification, and observable acceptance detail rather than degrading into summaries.
