# Decision map

Use a durable map to resume material choices across sessions. If no such
choices or handoff exist, explain what is ready for planning. Read or report
without writing. Save locally only when asked to create or update the map.

## Find the initiative

Follow repository conventions and document-metadata rules (e.g., OKF headers if configured), otherwise use `docs/decision-maps/<stable-slug>.md`.
Match the canonical initiative ID first, then aliases and former names. Resolve
multiple plausible matches or conflicting locations before writing. Re-read
the live file and relevant specs or ADRs before changes. Surface contradictions
without overriding settled decisions or unrelated work.

## What a new session needs

Keep stable IDs and short titles for material records. Assign fresh IDs without
renumbering survivors. Keep the initiative ID stable across renames.

- **Direction** — purpose, current choice, exclusions, aliases and any plan or
  spec that now owns the outcome.
- **Evidence** — locatable source or dated substance, revision when relevant,
  claim supported or contradicted, limits and any failed searches. Distinguish
  direct observations, supplied assertions and inferences.
- **Decisions** — options and their strongest reasons, selection, named authority,
  dependencies by ID, reversibility, drawbacks, dissent and reopening trigger.
  Use `proposed`, `accepted`, `rejected` or `needs-review`. Record acceptance
  only with explicit confirmation from the named authority in this session,
  citing its source. Keep unresolved dependencies visible. A blocking one
  prevents acceptance unless explicitly accepted as a caveat.
- **Open issues** — uncertainty, which decision it affects, nearest useful
  check or human choice, source or owner, and what result would change direction.
  Separate planning blockers from deferrable work.
- **History** — retain replaced evidence and decisions with the reason, impact
  and successor. Keep earlier caveats and original rationale intact.

## Resume and hand off

Read existing maps in place, preserving their IDs, states and links. In older
maps, use `E-` evidence, `D-` decisions, `Q-` questions, `G-` fog, `F-` frontier
and `I-` history directly. Keep invalidated records out of the active direction.
A completed frontier item by itself cannot settle a decision.

Check relevant deadlines and reopening triggers. Compare cited evidence with
current sources, using the recorded revision where possible. Inspect whether
a file change affects the claim. Follow only affected dependencies, marking
decisions needing review and explaining why. Report unverifiable history as
unknown. On read-only resume, show these effects only in the assessment.

For a large handoff, optionally ask a fresh reader with only the map to
identify where an implementer would have to guess. Return the path and changes,
whether the direction holds, dissent, blockers and the next check. Recommend
planning (e.g. `ce-plan`) only when material choices and required evidence are
settled. Include the outcome, boundaries, decisions and sources for a portable
handoff. Starting planning requires its own request.
