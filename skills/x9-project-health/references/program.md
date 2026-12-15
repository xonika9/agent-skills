# Owner frame, groups, and seams

## Owner frame

Ask only the questions whose answers change what the groups may propose: hardware and budget limits, topics closed by earlier decisions, whether deleting or archiving code, scripts, documents, and media is allowed, whether old decisions may be revised, how far the groups may go into neighbouring infrastructure, priorities, the proposed group split with the mode for each group, and the diagnosis's owner questions.

Write for a product owner: what changes for users, money, time, and risk, not file names or internal identifiers. Give each option its consequence, and give pros, cons, pitfalls, and examples when the owner asks for detail. Record the answers verbatim in `run.md`. They become the locked constraints of every group brief.

## Groups

Group problems that share a cause or the same files, so that one design covers each cluster. For parallel multi-group work or groups with genuinely competing design directions, run each group in its own chat when the host can open one, otherwise in a subagent; a single straightforward Checkup group without competing directions may design inline in the coordinator chat. When groups write concurrently, give each its own working copy. Groups do not edit product code.

Group brief, beyond what `ce-bakeoff` supplies:

- The group's problems from `diagnosis.md` with their facts, the pinned commit, and the profile.
- Locked constraints: the owner's answers, verbatim.
- The anti-bloat rule: every proposed solution and recurrence guard reduces net complexity and tooling mass. Reject proposals that add another bespoke script, framework, registry, or long rule text on top of the existing stack. A necessary addition lives inside an existing mechanism and names what it replaces. Removal never cuts trust-boundary validation, security primitives, idempotency or migration safety, resource cleanup, or the minimum runnable check that locks a critical path.
- A recurrence guard is mechanical (a check inside an existing gate, a ratchet that only tightens), a changed incentive, or a short periodic cleanup, not a new prose rule.
- Write the group document in the user's language. Only if the group compared candidates, summarize the chosen base, what was taken from other candidates, rejected approaches and why. For each problem, give the concrete solution, the net reduction, what is deliberately not done (with a one-line reason and, when one exists, the measurable condition that would reopen it), a rollback or recovery note for changes touching live systems, schemas, or deletions, a check of the form "before → right after → after 2 weeks", and the recurrence guard. Include affected decisions, seams with other groups, a proposed order, residual risks and `NOT_PROVEN` items.

"Before → right after → after 2 weeks": the current baseline number with its source, the immediate check on merge, and the follow-up number after two weeks of normal work. A solution counts as done only when both later thresholds pass.

## Seams

The coordinator merges the group documents and resolves:

- shared files and concepts that no group owns, or that two groups both change: assign one owner;
- change order on shared files and hot code paths;
- live dependencies of anything slated for deletion: search code, deploy scripts, operations documents, and the neighbouring infrastructure before keeping a deletion in the program;
- duplicate or contradictory solutions across groups;
- base drift: numbers, identifiers, and versions that changed on the main branch since the pinned commit, and open pull requests that already change a problem's code.

Write `program.md`: a net-reduction table (what is removed against what is added and where), the seam table with owners and order, the implementation order in waves, the consolidated metric panel, the decisions that need the owner, and the `NOT_PROVEN` list. Each `NOT_PROVEN` item becomes a first-wave check before the code changes that depend on it.

Then give the merged program to a separate read-only worker for a completeness pass: every problem covered, every seam owned, wave dependencies consistent, concurrent work items touching disjoint files. Fix what it confirms, then ask the owner to approve the decisions and the program in plain language.
