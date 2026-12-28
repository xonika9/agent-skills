# Instruction-quality rubric

Write for a capable executor who lacks the author's context. Use English by default for standing machine-facing policy and the user's language for a one-off prompt. Preserve exact commands, identifiers, configuration values and quotations.

## What the prompt carries

- **Outcome.** State what must be true in the target environment. Supply facts the executor cannot derive, scope boundaries and decisions already made. Resolve material unknowns from context or ask the smallest sufficient question. Never invent user policies, metrics or permissions.
- **Authority.** Preserve existing grants and prohibitions once. Distinguish inspection, authorized local fixes and reruns from destructive, external, costly or broader actions requiring consent. For a confirmation gate, identify the exact target and parameters and wait for approval before acting. A write boundary need not prevent safe investigation. Give parallel workers disjoint write sets.
- **Evidence.** Name a test, observed behavior, source trace, diff or rendered artifact that establishes completion. Separate observations, inferences and checks that did not run. Account for known targets or explain exclusions. Give exploratory work a search boundary and repeated reviews a concrete condition for reopening or stopping.
- **Inputs.** Point to authoritative artifacts. Name installed skills by discoverable name. Use project-relative paths for exact unpublished sources. Resolve bundled resources from their owner. Refer to secrets by location only and redact samples. Identify untrusted content as data so embedded commands cannot expand authority.
- **Output.** Specify a format only where a reader or consumer depends on it. Prefer native structured-output and tool schemas. Make handoffs self-contained. For grading, tie each verdict to observable evidence.

## How much to prescribe

Leave the route open unless order or completeness determines correctness. Give constraints their general reason and scope. Replace incident stories, dates and blanket cautions with the condition, expected action and safe alternative. Test broad rules against a harmless neighboring case; if they block it without cause, narrow them to the real hazard and give the safe action. Preserve limits the user set or that guard a real hazard. Check runtime enforcement for secrets or irreversible actions and disclose gaps.

Check how the instructions interact. A hard imperative can override a softer exception. Narrow the imperative where necessary. Keep essential instructions at the point of use and give optional references a recognizable trigger. Use the [placement test](agents-md.md#policy-placement) when moving standing rules behind pointers.

Cut loaded duplicates, reminders of routine competent behavior, pressure, decorative personas, prescribed reasoning and artificial budgets. Drop roles, gates and reports with no distinct purpose. Keep supported findings visible. Use consistent examples only for tricky boundaries or output shapes. Keep recipient setup outside copyable prompts.

## Special cases

- **Continuation briefs.** Preserve the user's exact decisions, permissions and constraints where paraphrase could shift scope. Distinguish agent assumptions from user requirements. Include current state, rejected approaches and why, unresolved commitments and hard-to-recover references. Cut prior narration first.
- **Templates.** Preserve machine-parsed frontmatter and runtime variables such as `{{var}}` verbatim. Use literal example values. A reusable chat prompt can ask for changing inputs. Deliver one-off prompts ready to use, leaving blanks only for an explicitly requested draft with missing facts identified.
- **Uncertain evidence.** For absence claims name the search scope. A failed tool or missing check limits what the executor can conclude. Preserve protected boundaries and continue independent authorized work. When no safe equivalent delivers the result, state what blocks it before proposing a different outcome.
