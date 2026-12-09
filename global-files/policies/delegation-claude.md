---
when: "Spawning a non-fork worker or choosing a subagent model/effort in Claude Code"
runtimes: [claude]
---

# Claude Code subagent routing

- Set explicit `model` and `effort` on every non-fork worker, using only the controls its live interface exposes. If a needed control is missing, say so; do not claim a model or effort you could not set. A fork inherits the parent's model and effort, so use one only when both already match the route for the worker's role.
- Delegate each self-contained implementation unit of a settled plan to a non-fork worker with clear acceptance checks, because a Sonnet worker implements it at lower cost than the primary session. Keep a change in the primary session when its brief would be about as long as the change itself or would have to carry context that cannot be condensed.
- Route non-fork workers by what they return, using only these models:
  - `opus` at `high` — synthesis and judgment over unfamiliar code, products, or sources (offload bulk collection and reading to `sonnet` or `haiku` when keeping raw output out of the primary context saves tokens without duplicating lookups); standalone diagnosis; planning; reviews; orchestration when nested delegation is explicitly authorized.
  - `opus` at `medium` — drafts of user-facing text; implementation when the orchestrator identifies a concrete complexity or impact reason to prefer Opus, such as a migration or performance work, or when Sonnet has demonstrated a limitation on the assigned task: it misread the requirement, or it failed twice to repair the same identified cause within scope.
  - `sonnet` at `high` — bounded search and fact extraction whose findings feed decisions; the default for other implementation from a settled plan or a clearly bounded change, including fixes, tests, refactoring, and technical documentation accompanying the change.
  - `haiku` at `medium` — locating files, reading logs, and running tests to report their results: output the parent can check cheaply, kept out of the primary session's context.
- Sonnet implementation workers may investigate, debug, and choose implementation details within the agreed scope; they return unresolved requirements and needed architecture or scope changes to the orchestrator.
- A failed acceptance check alone is not a reason to change models. Find the cause: the same worker repairs its own implementation errors, and a plan or environment problem is fixed in the plan or environment. When the cause is the model's capability, move to the next model up at a lower effort rather than raising effort past `high`.
- My explicit model, effort, or runtime choice comes first, then `~/.agents/models.json` (with any repo override) for routes it covers, then a model an applicable skill assigns to a role it defines; this routing covers every other Claude Code worker.
