# Project profile

Build the profile from evidence in the repository, its instruction files, and the environment, and ask the owner only for what remains unknown and changes the run. Save it as `profile.md` beside the run folders (for example `docs/health/profile.md`), so that the next run updates it instead of rediscovering everything.

## What to record

- **Tracker.** Where work items live: an issue tracker, a board, a task file, or none. Note how items are linked to commits, and whether the agent can read and write it through an available tool.
- **Merge process.** How changes reach the main branch: pull requests, a merge queue, or direct pushes; required checks; whether branches or worktrees are allowed. Group chats and the run documents follow it.
- **Decision log and closed topics.** Where binding owner decisions live, including `declined` and `accepted` rows in other skills' findings registers (such as `docs/security/findings.md`). Read the ones that fence scope before the diagnosis, so that the run does not design work the owner has already forbidden. A closed topic whose recorded reopen condition is met goes to the owner frame as a question, not to the diagnosis as a problem.
- **Live environments.** Servers, production settings, dashboards, neighbouring infrastructure repositories, and the read-only routes to them: status commands, monitoring APIs, linked machines, or chats in another repository. Mark each route as verified read-only or not.
- **Metric sources.** Where numbers come from: CI history, the merge queue, logs, monitoring, billing, and process-metrics skills or scripts the project already has.
- **Orchestration.** Whether `ce-bakeoff` and `ce-pov` are installed; the model-routing configuration they read; whether the host can open separate chats or threads, run subagents, and give a writer its own working copy; which domain skills are installed (architecture, tests, performance, security, stack), which candidates may use as methods.

## Previous runs

When earlier run folders exist, read the last `run.md`, its re-measure, and the coverage/uninspected-scope section of its `diagnosis.md`. Before carrying over an unresolved item or numeric threshold, verify that its governing metric or constraint still exists on the current tree so retired caps or already-fixed issues are not re-flagged as live. Pass the problems fixed last time to the diagnosis as a recurrence list, together with the previous base commit and the previous run's uninspected scope, without their conclusions, so candidates stay independent.
