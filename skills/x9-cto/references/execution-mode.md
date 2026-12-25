# Autonomous delivery mode

Use this mode only when the user explicitly asks the CTO chat to deliver an
outcome that still requires a CTO-level decision, high-impact risk ownership, or
cross-system integration, or explicitly asks the CTO to lead such an outcome. A
settled plan, multi-step implementation, or subagent use alone belongs to the
applicable implementation skill. The head agent remains accountable for the CTO
outcome; delegation changes who executes a bounded unit, not who owns the result.

## Contents

- [Operating contract](#operating-contract)
- [Start with a closure contract](#start-with-a-closure-contract)
- [Working-state-first evidence ladder](#working-state-first-evidence-ladder)
- [Delivery budget and strategy reassessment](#delivery-budget-and-strategy-reassessment)
- [Delegate execution](#delegate-execution)
- [Supervise actively](#supervise-actively)
- [Integrate and verify](#integrate-and-verify)
- [Tail audit](#tail-audit)
- [Completion gate](#completion-gate)

## Operating contract

- The head agent acts as delivery lead, reviewer, and integrator for the combined
  outcome. An internal subagent is a bounded executor.
- Keep load-bearing product decisions, cross-workstream integration,
  destructive or external authority, and final acceptance in the head chat.
- When the remaining work is ordinary implementation of a settled contract,
  route it through `ce-work` or the applicable implementation owner. The CTO
  retains acceptance only when that implementation remains part of the CTO
  outcome already in scope.
- Give each parallel executor that writes repository files its own worktree or
  another isolated checkout the runtime supports, unless the repository's
  workflow forbids it; ownership boundaries alone do not stop concurrent edits
  from colliding in shared files, builds, and Git state. A worktree starts from
  a commit, so uncommitted state the unit depends on must reach it first.
  Worktrees do not isolate a shared dev database, test accounts, background
  workers, or migration sequence numbers: separate accounts and worker scopes
  or serialize runs against shared data, reserve non-overlapping migration
  numbers in parallel briefs, and recheck them on integration. A single writer
  stays in the shared workspace and is told which files or subsystem it owns.
- Track internal subagents in the current turn until their required results are
  collected, verified, and either integrated or explicitly rejected.
- Autonomy does not expand authority. Production deploys, irreversible external
  mutations, or a new product direction still require the approval defined by
  the user and repository workflow.
- Missing authority for an action inside the requested outcome is not success.
  Keep the goal active and request the authority or decision; use a runtime's
  blocked status only when its own blocked-status rules are satisfied. An
  out-of-scope external action may instead be named in the final handoff.

## Start with a closure contract

Before dispatching work, establish all of the following; their internal order is
adaptive:

- the current code, docs, task state, Git branches, and runtime state
  relevant to the outcome have been inspected;
- the outcome and observable done bar name the real user path or artifact, not
  only unit tests or a commit;
- one top-level `first_user_path` records the actor, entry point, observable end
  state, authoritative product-path evidence, and the smallest owned-surface
  allowlist needed to prove it. The path is `PROVEN` only when that
  authoritative evidence passes on the integrated state; until then it is
  unproven. This checkpoint and its delivery budget are inherited by every child
  workstream; a local fix, reassessment, or replacement executor cannot reset,
  replace, or enlarge them;
- before the first implementation write or dispatch, `architecture_gate` is
  recorded as `NOT_APPLICABLE — <reason>` or points to a durable decision packet
  and its current recommendation;
- feasibility records the current state and its matching evidence or falsifiable
  assumption and authority boundary under [feasibility admission](feasibility-gate.md);
- when the path would own a commodity capability or add a language, process, or
  protocol boundary, the same admission input contains the applicable
   `reuse_decision` from [feasibility admission](feasibility-gate.md), recorded as admitted or
   explicitly not applicable;
- stable acceptance milestones identify observable product movement before
  implementation; commits, diagnostics, reviews, receipts, retries, and
  contract generations cannot create or close those milestones by themselves;
- the task-specific delivery budget of `first_user_path`, the only delivery
  budget, defines the measurable envelope that can change the strategy: elapsed
  work when observable, external or target attempts, paid cost when applicable,
  and planned source or subsystem scope; omit a dimension that cannot be
  observed instead of inventing a value;
- likely blind spots are identified where the literal task could pass while the
  outcome remains incomplete, such as configuration, environment-specific
  behavior, migrations, cleanup, documentation, task state, release wiring, and
  rollback;
- scope boundaries and actions that still need user authority are recorded;
- a compact work ledger exists, and no unit is accepted before its evidence is
  reviewed by the head agent. Record any owner-authorized skip or temporary
  bypass in the ledger as a **task-scoped owner override** (what was assumed,
  that the skipped check remains `NOT_PROVEN`, and what must ratify or reverse
  it); pass it to `Tail audit` as `OWNER-ACCEPTED`, surface it in the final
  owner brief, and never carry it into a new task or treat it as accepted canon.

Treat `first_user_path` as one active user-outcome front. Every active child
workstream either moves its nearest acceptance barrier or is demonstrably
independent preparation that does not compete for the same decision, source
surface, or integration boundary. Derive this focus from the closure contract
and current task state; it creates no tracker field or parallel status record.

`AWAITING_CRITIQUE`, `AWAITING_USER_DECISION`, and `DO_NOT_IMPLEMENT` prohibit
implementation dispatch. `EXPERIMENT_ONLY` permits only the named experiment
and only when the existing authority permits it. `IMPLEMENTATION_READY` still
does not grant authority that the user or repository workflow has not supplied.

Before `first_user_path` is `PROVEN`, keep mutations within its accepted
source surface and architecture/reuse boundary. Ordinary reversible local source
and document edits that do not mutate live resources or exercise destructive or
external effects use existing executor controls and inspection of actual changes.
Their scope discipline does not require a new dispatch-enforcement subsystem.
Independently required security, access, external-action, and irreversible-effect
controls must be effective before the dependent action; later inspection is not
a substitute. If a required control is unavailable, stop that action and report
it. Grounding and user stop conditions remain binding.

If a persistent goal was explicitly requested, keep it active across this cycle
and update it to complete only after the independent tail audit and integrated
checks pass. Nearing a token or time budget is not a completion condition; an
exhausted task-specific budget may require Grounding or reassessment below.

## Working-state-first evidence ladder

Admission and hardening are different gates. Applicable architecture,
feasibility, authority, trust-boundary, migration, and irreversible-action
decisions remain settled before broad implementation; they do not require a
general review of code that has not yet demonstrated its real path.

Unless the accepted contract makes another order part of correctness:

1. Establish the observable completion bar and the cheapest representative
   end-to-end path.
2. Implement until that path works at the closest feasible integration
   boundary. Unit tests and mocked receipts may support this proof but do not
   replace it.
3. Before a costly, destructive, or hard-to-recover target action, reproduce
   the exact state and transition locally. Use the target attempt to qualify a
   candidate, not as the primary debugging loop.
4. After working-path evidence, perform bounded review and hardening against
   the risks that can invalidate the completion bar, safety boundary, required
   repository contract, or release gate.
5. Settle source-bearing changes and required documentation, run the required
   gates, freeze the candidate, and perform expensive live or release
   qualification only against that frozen state.

Before an expensive or hard-to-reverse direction begins, preregister in the
existing closure contract or work ledger the decision question, cheapest
direction-killing result, bounded experiment budget, and condition for later
reconsideration. When the killing result is observed, stop dependent work and
do not resurrect the direction until one named new fact changes the prior
conclusion. Use an observable task-specific bound; do not invent a time estimate
when elapsed work is not measurable. This creates no hypothesis registry or
approval gate.

A review, refactor, diagnostic improvement, or cleaner harness is progress only
when it enables working-path evidence or closes an accepted risk. Do not repeat
broad review or simplification merely because the implementation changed.
Tracked changes after candidate freeze invalidate downstream evidence whose
inputs they can affect.

Inside an admitted architecture and reuse boundary, follow the selected minimal
ownership option and any simplification ceiling recorded by the decision packet.
Do not prebuild its fallback. When the observable reconsideration signal occurs,
route the expansion through the existing strategy reassessment instead of
silently widening implementation.

## Delivery budget and strategy reassessment

Optimize delivery for accepted product movement and the smallest avoidable owned
surface. Track product milestones separately from evidence or diagnosis that
changes a load-bearing decision. A supporting-tool repair is not milestone
movement unless resulting product-path evidence proves or invalidates an
accepted product milestone; calling it a blocker or promising future evidence
does not suffice. Scope such repairs under [product scope and supporting
machinery](product-scope.md). New evidence can invalidate an approach and
justify strategy reassessment without a completed milestone, but must change the
causal conclusion about the accepted outcome, not merely describe another
failure of supporting machinery. Neither milestone movement nor reassessment
resets the delivery budget; it is cumulative. Use the existing work ledger;
create no new controller, record schema, lifecycle status, approval step, or
universal retry count.

When the user requests grounding or delivery records a grounding trigger under
[grounding.md#entry](grounding.md#entry), suspend broad implementation and
follow [grounding.md](grounding.md); it owns the freeze and the user-controlled
resumption.

Suspend broad implementation and require one strategy reassessment when an
expensive target or external attempt fails in harness or transport and the next
attempt lacks a cheaper local reproduction, differential observation, or
evidence-backed reason why neither is possible.

The reassessment records the
accepted milestone state, causal evidence, budget consumed, reuse alternatives,
keep/delete boundary, cheapest falsifier, and either one `next_action` naming
the action, its allowed surface, and the evidence it must produce, or a
[decision packet](architecture-decision-gate.md#decision-packet).

The head CTO performs the reassessment and may continue autonomously only
when no grounding trigger is recorded and the chosen `next_action` remains
inside the accepted product, architecture, `first_user_path` allowlist, trust
boundary, authority, and continuing-cost envelope. A new runtime or process
boundary, architecture commitment, scope change, continuing cost, or external
authority returns through the existing user decision route. Broad mutation
remains suspended until one of those two outputs is registered; local read-only
diagnosis and preservation remain allowed.

## Delegate execution

Before dispatching a large, costly, or architecture-bearing unit, inspect only
the contract seams that have caused material false conclusions: plan against
acceptance, decision against authority, and evidence against claim. Put each
actual mismatch directly into the executor brief;
when none exists, the preflight creates no separate checklist or durable status.
Skip this preflight for routine narrow work.

Write each owned executor's task by the
[shared prompt rules](prompt-mode.md#shared-prompt-rules) and ask it to report
changed files, checks run, and unresolved risks.

For a research unit, also name the decision it is meant to unlock, one
answerable question, its evidence boundary, its effort or cost budget, and its
stop condition.

Prefer a fresh internal subagent when separate context creates a material
benefit: independent evidence, parallel work, isolated ownership, or an
adversarial review with a different error profile. Keep a compact sequential
unit in the current agent when delegation adds none of those benefits. Use
parallel executors only for genuinely independent units; keep one capacity slot
for integration and urgent continuation. Follow the repository's
subagent model policy when one exists.

Do not delegate the entire vague outcome to one agent and then repeat its conclusion.
Split by independently verifiable ownership, for example implementation,
documentation/canon, and adversarial verification.

## Supervise actively

For internal subagents:

1. Keep a registry of required executors and their expected artifacts, and record
   each dispatch in the registry before sending it. After context compaction or a
   resumed session, reload this skill and this file, then reconcile the registry
   and work ledger with live Git state and the runtime's task list before any new
   dispatch; live state wins, and an unexplained conflict pauses dispatch.
2. Check status after tool calls and at useful integration boundaries. For any
   active thread on the critical path whose elapsed time exceeds its target
   step's expected duration (or whenever the owner reports a delay), read its
   recent messages directly instead of relying on a `waiting` or `running` list
   status, and count consecutive aborted attempts of the target step. If an
   executor stops without a usable final result, inspect what exists and send a
   focused continuation or replace the unit; do not wait for the user to notice.
3. Collect every required final result. A commit, confident summary, or green
   focused test is evidence to inspect, not proof of integrated completion.
4. Review each executor's diff before accepting it. Detect overlapping edits
   and preserve unrelated user changes.
5. Give concise progress updates that name the current phase, accepted evidence,
   open items, and whether work can continue autonomously. Do not describe a
   direction as implementation-ready while required evidence, critique, or a
   user decision remains open.

When the owner asks how work is going, answer in at most five short lines, in
words they would use: what already works, what remains, when it will be ready
(or what the date depends on, if there is no basis for one), and what is in the
way. Leave out card and branch codes and raw metrics unless asked. Activity is
context, not progress: commits, tests, elapsed work, and executor count belong
in the answer only when they change that answer.
A repository-specific status integration follows its declared invocation and
authority contract; do not substitute it for collecting this delivery's own
subagent results.

Before a focused continuation, replacement, reopened unit, or audit repair,
record the concrete evidence, input, or method delta that makes the next attempt
meaningfully different. When a defect escaped an executor or repeated across
attempts, separate the **artifact finding** (what to fix in the output) from the
single smallest **harness or contract owner** (prompt clause, task acceptance
bar, canon rule, or check) that allowed it to escape. Include in-scope prompt
or task-acceptance-bar deltas directly in the continuation; record any change
to accepted canon or out-of-scope repository checks or harnesses as an owner or
follow-up recommendation (or route it to `ce-retro` / `ce-compound`) rather
than mutating it inside the continuation. A replacement
worker does not reset the accepted outcome or its task-specific budget. If the
same evidenced cause repeats without a new delta, a target run or live window
aborts three times in a row without completing one run (even if helper commits
or supporting-machinery patches keep landing), each repair introduces a new
breakage in a previously passing check without advancing `first_user_path` (a
cascading regression loop), consecutive rounds keep surfacing new defects in
the same mechanism and adding machinery without advancing `first_user_path`, or
the available budget is exhausted, stop the repair loop, mark the unproved
condition `NOT_PROVEN`, and enter [Grounding](grounding.md) (freezing mutation
until explicit user confirmation) with the last evidence and one proposed next
action: remove the mechanism, run one simplifying redesign that eliminates the
machinery, narrow the supported case (reject explicitly at the boundary and
document the limit), or request an owner decision. Use native `BLOCKED` only
when that runtime's blocked-status rules and the authority or external-state
boundary are actually satisfied.

When another executor is warranted, compile its bounded continuation from the
exact unproved gap, already accepted evidence, current source fingerprint,
allowed change surface, and required evidence, input, or method delta. The head
CTO verifies the acceptance boundary before dispatch. The owner does not relay
this technical context between chats.

## Integrate and verify

The head agent personally verifies the integrated result:

- inspect the actual diff and current working trees; when a fix also changes
  tests, assertions, thresholds, skips, or suppressions, confirm that the original
  requirement remains checked; verify fixes land where callers converge rather
  than patching only one reported call site when sibling callers share the
  defect, and adjudicate claimed behavior or status against implementations and
  `git log`;
- run focused checks, then the repository-level gate proportional to risk;
- exercise the real user or service path when feasible;
- verify local, release, and production defaults separately when configuration
  differs by environment;
- check cleanup, orphaned resources, rollback, and failure behavior;
- synchronize canonical docs, logs, and task state when they are in scope;
- confirm commits contain only intended changes and that no required executor
  is still running or uncollected.

When a false positive is materially plausible for the highest-risk acceptance
row and a disposable fixture or target makes the check safe, run one safe
disposable negative control. Breaking the required evidence binding must change
`pass` to `fail` or `NOT_PROVEN`; restore the fixture and rerun the authoritative
acceptance on the clean candidate. Do not impose this on every acceptance row or
build a universal evidence platform. From the same acceptance output, show the
owner the observable user result and name what later work may inherit and what it
must prove again.

After the first passing user path, inspect each proof-support artifact created by
this outcome. Keep it only when it is required for recurring acceptance, safety,
or diagnosis; otherwise remove it before final acceptance and rerun the affected
checks. Never delete historical evidence or unrelated user work, and do not turn
this closeout check into a repository-wide cleanup.

When a check reveals a new gap, reopen the relevant unit and continue. Do not
relabel a discovered requirement as a follow-up merely to preserve a completion
conclusion.

## Tail audit

The tail audit checks whether an accepted outcome was delivered. It does not
replace the pre-implementation challenge of the architecture premise and does
not widen the conclusion beyond the decision packet's evidence.

Before saying the outcome is done, dispatch a fresh-context subagent — from a
different strong model family than the author when multiple families are
available — whose goal is to prove it is **not** done (and do not stack a
second judge on top of the tail audit; gated batch checkpoints follow the same
cross-family rule). Point it at the real outcome, pinned
`REVIEWED INPUT` (commit SHA or file list with hashes — do not mutate those
files until the audit verdict returns), acceptance bar, and runtime state; pass
explicitly `OWNER-ACCEPTED` risks, tradeoffs, or task-scoped owner overrides
(with their owner source) separately from hard acceptance requirements so
closed owner tradeoffs do not trigger false blocks, while still withholding the
builder's reasoning. If no fresh-context subagent can run, keep the outcome
incomplete with the tail audit `NOT_PROVEN` and report the missing route;
self-review does not replace it.

The audit checks at least:

1. Does the real path behave as requested, not merely the mocked path?
2. Are environment defaults and deployed configuration aligned with the conclusion,
   and is every new environment variable, credential requirement, external
   account, or manual setup step declared where the repository lists them?
3. Are migrations, cleanup, failure recovery, and rollback complete?
4. Are docs, task state, versioning, and release wiring current?
5. Are there uncommitted changes, stopped agents, or unverified reports?
6. Do reported metrics, statuses, and labels actually measure what their names
   claim (definition check), not merely match a log string?
7. On the changed surface, are there AI-executor silent debts or omissions not
   visible from a happy-path diff — swallowed errors, `TODO` error punts,
   uncleaned listeners/timers/resources without abort, deprecated or invented
   APIs, reinvented repo helpers, a second mechanism (flag, gate, route, or
   check) for a need an existing one already serves, or missing failure paths?
8. What would the user's most likely next question expose as unfinished?

Require the audit report to close with `SWEEP COMPLETE: <items read>/<items in
scope>`, where `<items in scope>` is the non-generated changed files (or named
acceptance targets) in `REVIEWED INPUT`. Categorized exclusions (lockfiles,
binaries, generated files) may be listed without blocking completion;
unexplained skipped in-scope items return `NOT_PROVEN`.

Resolve every finding that meets the reopen bar below and rerun the affected
checks, subject to the [non-convergence rule](#supervise-actively). If a
finding needs new authority or a product decision, report it explicitly instead
of guessing or hiding it under “done”.

A finding reopens delivery only when it falsifies the observable completion
bar, an accepted safety or authority boundary, a required repository contract,
or a release gate. Improvements that preserve those properties are recorded as
follow-up work and do not invalidate the working state or start another general
review cycle.

## Completion gate

The outcome is complete only when all are true:

- the observable done bar passes on the integrated state;
- any applicable architecture decision packet supports the bounded conclusion being
  reported, and its recommendation and actual authority agree with the work
  performed;
- any applicable feasibility receipt comes from the same product-path artifact
  and load-bearing target boundary as the completed conclusion;
- every required owned-executor result has been collected and reviewed;
- repository-level checks proportional to risk pass;
- the tail audit has no unresolved finding meeting the reopen bar;
- docs and task state agree with code and runtime reality;
- any remaining action is genuinely outside the agreed outcome and is named in
  the handoff. An in-scope action waiting for authority keeps the outcome
  incomplete; it must never be converted to `complete` for a tidy handoff.

Finish with the [owner brief](owner-brief.md) and the outcome first, then
verification, commits/artifacts, any task-scoped owner overrides carried in the
work ledger (with their skipped checks marked `NOT_PROVEN`), and the small set
of remaining external actions. Never use “the executor finished” as a
completion criterion.
