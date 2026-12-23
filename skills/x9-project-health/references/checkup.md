# Whole-project checkup

Every proposed fix or recurrence guard that adds complexity must name what it replaces and removes.

- **Checkup** (default; small projects): diagnosis by a regular `ce-bakeoff` (three candidates and a judge), then one or two groups. If no problem is `critical` or `high` after the reality check and no load-bearing area went uninspected, deliver a short report (naming any coverage gaps) and stop unless the owner asks for a program.
- **Deep** (large projects): diagnosis by `ce-bakeoff big` (the larger candidate field from the model-routing configuration; without one, ask `ce-bakeoff` for three candidates per available model family), then two to four groups; give `big` only to groups whose problems are high-impact. Run deep only when the owner asks for it, because it costs several times more.

## Stages and gates

Keep one folder per run. Follow the repository's research convention or use `docs/health/<YYYY-MM-DD>/`. For another run on the same day, append a free suffix such as `-2`. Resume an existing run from its `run.md` instead of replacing it. Only the coordinator writes `run.md`, starting from [the template](../assets/run-template.md) and recording dated owner decisions verbatim.

0. **Profile.** Detect the project's tracker, merge process, decision log, live environments with read-only access, metric sources, and available models and orchestration ([discovery.md](discovery.md)). Reuse and update the profile from the previous run, and pass the problems fixed in that run to the diagnosis as areas to recheck.
1. **Diagnosis without solutions.** Independent candidates on a pinned commit find problems only; an independent judge verifies disputed claims against the source ([diagnosis.md](diagnosis.md)).
2. **Reality check.** Read-only checks of live state, so that stale documents are not reported as live bugs ([diagnosis.md](diagnosis.md#reality-check)).
3. **Gate — owner frame.** Before any solution design, ask the owner the questions that bound it: budget and hardware, closed topics, whether deletion or archiving is allowed, priorities ([program.md](program.md#owner-frame)).
4. **Groups.** Split the verified problems into thematic groups. For parallel multi-group work or groups with genuinely competing design directions, each group designs solutions in its own chat with its own bake-off and returns one document in a fixed shape; a single straightforward Checkup group without competing directions may design inline ([program.md](program.md#groups)).
5. **Seams and gate — owner approval.** The coordinator merges the groups and resolves ownership conflicts, change order on shared files, and live dependencies before deletions. A separate read-only completeness pass then checks the merge. The owner approves the consolidated program in plain language ([program.md](program.md#seams)).
6. **Handoff and re-measure.** Record the baseline numbers, hand the approved program to the project's tracker or delivery owner, and record the re-measure date ([handoff-and-remeasure.md](handoff-and-remeasure.md)).

Stage order is load-bearing: solutions designed before the owner frame or before the reality check get rebuilt. An owner gate is never skipped or inferred from silence.

## Degradation and stopping

- If `ce-bakeoff` is unavailable, offer to install Compound Engineering. If the owner declines, run independent read-only candidates from different model families where available, plus a fresh-context judge, on the routes in [orchestration.md](orchestration.md#roles-and-model-routing), and mark the run `DEGRADED`. If independent subagents are unavailable, ask the owner whether to continue a single-context diagnosis, also `DEGRADED`.
- Groups whose documents still conflict after one revision round go to the owner as a decision; they do not loop.

## Done

- `run.md` records the mode, base commit, owner decisions, stage statuses, and terminal status.
- The diagnosis lists every problem with a status, refuted, stale, or cleared claims separately, and any coverage gaps; it contains no solutions.
- For a program: one document per group, a consolidated program with resolved seams and a metric panel, the owner's approval, created tracker items or a handoff, and a recorded re-measure date.
