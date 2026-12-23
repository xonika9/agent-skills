# Handoff and re-measure

## Handoff

After the owner approves, record the baseline numbers of the metric panel in `run.md` with date, revision, source, and exclusions; give durations as median and p95 with the sample count, and record a missing or empty reading as `NOT_PROVEN`, never as zero. If some numbers are missing, the first work item is to measure them.

Update the decision log named in the profile only if the owner's approval covers that write. Use its format for approved decisions and closed topics, each with its one-line reason and any reopen condition. Otherwise keep them in `run.md`.

Use the delivery route in the profile. When the approved program is an implementation-ready plan and `x9-cto` is available, use its **Task graph** mode to draft work items. Program approval alone does not authorize publishing them. Without tracker authorization, give the program and run folder to the designated delivery owner or the user. Before creating any authorized tracker items, compare the program with existing items for duplicates and for work already done or cancelled. Each item is one independently checkable result, with its goal, the diagnosis problem it closes, its "right after" check, its start condition from the wave order, and its seams. Changes to live systems get separate items, marked as needing an owner decision when the approval did not cover them.

Include one re-measure item in the handoff dated two weeks after the planned end of the last handed-off wave, and write the same date in `run.md`. Do not schedule an automatic run unless the owner asks for one.

## Re-measure

Start from `run.md`. Reconcile it with the tracker, the current main branch, and live state: confirm which items and recurrence guards actually landed, when, and in which revision, rather than relying on tracker status alone. Verify comparability before scoring: if the measurement scope, tool exclusions, or window changed since baseline, mark the metric `NOT_PROVEN` (noting the method drift) instead of `held` or `improved`. Otherwise measure every number in the metric panel again with the same method and source, over a comparable window.

For each metric, give one verdict: held, improved but short of target, unchanged and short of target, regressed, or `NOT_PROVEN`. For a regression, check whether its recurrence guard landed and whether it held. Write `remeasure.md` in the run folder, update the terminal status in `run.md`, and pass regressions, unchanged metrics, and unlanded items to the next run's recurrence list.
