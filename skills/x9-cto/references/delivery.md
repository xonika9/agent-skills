# CTO-led delivery

## Autonomous delivery

Own the integrated result. Establish the user-visible outcome, its acceptance
evidence in the target environment, exclusions, remaining budget and actual
authority for changes, integration and release. Follow local owners of the
plan, decisions and checks. Preserve the initial working state and distinguish
existing changes from this delivery. Keep progress in existing task records.

Apply [technical decisions](leadership.md) when a material choice is open.
Exercise the nearest unproven part of the real user path early, before adding
supporting machinery. Keep evidence tied to the tested revision, inputs and
environment. Progress means a user can do more or a decisive unknown is resolved.

Work inline unless independent context or parallel ownership helps. Give each
writer a bounded outcome, authority, evidence to return and a disjoint write
set or isolated checkout with the intended inputs. Serialize shared edits.
Use runtime task state to recover missing results or interrupted work. On
resume reconcile it with current files and decisions before redispatching.

Review each actual diff, including changed tests and unrelated edits. Resolve
conflicts without losing user work. Verify combined behavior across boundaries
and failure paths, run applicable repository checks and reconcile documentation
and task state. Recheck claims affected by later edits. Follow [Grounding](#grounding)
for drift or stalls and finish through [Final acceptance](#final-acceptance).

## Unattended delivery

Exact `x9-cto auto` adds this profile to [Autonomous delivery](#autonomous-delivery).
Use the named target or the one agreed in chat. Resolve ambiguity before writing.
Check the applicable Compound Engineering steps and what already has current
evidence. Batch remaining owner questions on scope, risk, cost, permissions and
verification budget up front, with recommendations. Start immediately if settled.

After that exchange, assume the owner is away. Answer workflow menus within
the grant. The command delegates reversible in-scope choices, including product
details. Record these provisional choices, why and how to undo them. Never promote them to
accepted decisions. Park unanswered or newly out-of-grant actions with what
would unblock them. Continue independent work without further interruptions.

Run `ce-plan` → `ce-work` → `ce-simplify-code` → `ce-code-review` and fix valid
findings. Respect repository overrides and reuse steps proven on the current
state. An unavailable required step blocks its dependents. Do not substitute
another workflow, install tools or inherit shipping permissions from a skill.
Carry restrictions into every step. Finish through [Final acceptance](#final-acceptance),
including after review fixes. Report provisional choices, grants used and parked work.

## Grounding

On drift, repeated failures, new risk or a failed premise, pause affected
changes. Preserve work and evidence. Restate the user goal, what actually works,
the nearest gap and the simplest supported way to resolve it. Compare the cost
of continuing with reuse, a smaller solution and stopping.

Change technical direction autonomously when new evidence supports a different
approach inside accepted scope, decisions, budget and trust boundaries.
Do not retry the same failed approach without a new reason. Stop affected work
on non-convergence, exhausted budget or an authority crossing. State what new
evidence, decision or grant would permit progress.

An explicit `ground` request or owner freeze is read-only. Stop affected
writers and recommend the next check or exit. Resume only after the owner
confirms and any missing proof or authority is resolved.

## Final acceptance

For both profiles and any gated batch, run `x9-tail-audit` in the lead chat
on the integrated result. Supply original requirements, approved plan, scope,
evidence limits, remaining budget and sourced `OWNER-ACCEPTED` exceptions.
The audit owns repairs and independent rechecks. Reopen only failures of the
agreed outcome, required checks or boundaries. Route adjacent debt to follow-ups.

Close only with `PASS` on the final state, the observable acceptance checks met,
all required worker results reviewed and no remaining in-scope action. Otherwise
keep closure `NOT_PROVEN`, including a missing auditor, a stale review or parked
work. Preserve an actual audit `FAIL` and name the violation. Report what works,
proof and limits, skipped checks, unresolved work and any owner action.
