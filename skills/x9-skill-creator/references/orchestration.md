# Thin-orchestrator subagent pipeline

Keep the root chat lean on multi-skill **Batch audit** runs and clean-context **Behavioral evaluation** runs. The root session owns target discovery and deduplication, report-language selection, scenario/assertion freezing, subagent dispatch, cross-report QA and consolidation (`summary.md`), failure triage, and final handoff.

**When to stay inline:** run single-skill **Create**, single-skill **Fix**, and single-skill static **Audit** (when all reachable resources fit cleanly in one context) directly in the root chat.

**When to orchestrate:** when the runtime exposes subagents, run **Batch audit** (multiple targets or when targets exceed one context) and **Behavioral evaluation** (clean-context trigger, dormancy, comparative, and micro-test scenarios) as a thin orchestrator — never contaminate behavioral eval arms with root-chat history or audit large skill catalogs inline.

## Roles and model routing

| Role | Responsibility | Authority | Model route | When required |
| :--- | :--- | :--- | :--- | :--- |
| **Auditor** | Audit a bounded group of skills against the installed `x9-skill-creator` contract and write per-target reports per [batch-audit.md](batch-audit.md) | Write (audit reports only; target skills stay read-only) | `x9_skill_creator_auditor_*` (unconfigured: inherited native subagent) | Every **Batch audit** group |
| **Eval Runner** | Execute one isolated clean-context scenario or comparative arm (with-skill vs. baseline / old vs. new, or wording micro-test rep) from a throwaway workspace without ambient project rules | Isolated workspace only | Inherited target runtime/model under test by default, or explicit `x9_skill_creator_eval_runner_*` / user-named route (kept identical across compared arms) | Every **Behavioral evaluation** scenario or arm |
| **Eval Judge** | Fresh-context verification of recorded eval artifacts, diffs, exit codes, and pre-written assertions across `routing`, `correctness`, and `presentation` | Read-only (fresh context) | `x9_skill_creator_eval_judge_*` (unconfigured: inherited native subagent) | Comparative, fragile, shared, or high-stakes **Behavioral evaluation** runs |

The single-target simplification judge keeps its own route in [audit-reporting.md](audit-reporting.md#finding-lifecycle).

Resolve each role's `*_provider`, `*_model`, and `*_effort` keys shallowly from highest to lowest:

1. Explicit model, effort, or runtime named in the user prompt.
2. `<repo-root>/.x9-models.json`, if present.
3. `<repo-root>/.x9-cto.json`, if present.
4. `~/.agents/models.json`, if present.
5. Native subagent on the inherited parent model when the keys are unconfigured.

For **Behavioral evaluation**, keep model, runtime, and effort identical across compared arms (`with-skill` vs. `without-skill`, or `old` vs. `new`); use `Eval Judge` on a fresh context (and a separate model family when configured) so the judge inspects real artifacts rather than self-reports. Launch a cross-provider route through the host's cross-provider delegation tool; when the runtime has none, treat that configured route as unavailable. If a configured or user-requested model or provider is unavailable, stop that stage (`BLOCKED`), report the unavailability, and offer an explicit native-subagent route instead of silently substituting another model family.

Only the root session orchestrates; every worker brief forbids nested subagent dispatch.

## Cross-provider data boundary

Before sending private repository skills, internal eval fixtures, or audit transcripts to a role routed to another provider, confirm cross-provider transfer is authorized by the user or repository instructions and exclude credentials, tokens, and personal data from briefs, fixtures, and reports. When cross-provider transfer is not authorized, ask the user once to either authorize the transfer or explicitly approve running that role on a fresh subagent of the active authorized provider; stop that stage (`BLOCKED`) if declined.

## Stage contracts by mode

### Batch audit

Follow [batch-audit.md](batch-audit.md):

- Root resolves and deduplicates targets, chooses the evidence tier and exact `Report language: <tag>`, splits targets into bounded groups, and dispatches one **Auditor** per group with no nested delegation.
- Each **Auditor** writes only `docs/skill-audits/<date>/<report>.md` (never mutating target skills) and returns only the compact [Worker response](batch-audit.md#worker-response) block.
- Root verifies report existence and language compliance, runs cross-report QA and simplification filtering, and writes `summary.md`.

### Behavioral evaluation

Follow [evals.md](evals.md):

1. **Freeze scenarios and assertions (root):** author the minimal matrix, comparative prompts, held-out validation split, and pre-written outcome assertions before dispatching any runner.
2. **Execute isolated arms (`Eval Runner`):** dispatch one fresh clean-context runner per scenario/arm in a throwaway working directory with ambient project instructions and competing installed copies isolated per [evals.md](evals.md#comparative-evaluation-and-micro-tests). A runner counts as isolated only when it starts as a separate process or session that loads neither the root's instruction files nor the skill under test (in the baseline arm); otherwise record the arm `NOT_RUN`. Runners return only observable outputs: whether the skill loaded (`routing`), exit codes, produced artifact/diff paths, and exact tool-failure behavior.
3. **Judge artifacts (`Eval Judge`):** give the judge the frozen assertions, real artifact paths/diffs/exit codes, and anonymized arm labels (for comparative runs) — never persuasive commentary. Judge returns evidence first, three separate axis results (`routing`, `correctness`, `presentation`), and one 4-state verdict per case (`PASS`, `FAIL`, `ERROR`, `NOT_RUN`).
4. **Triage (root):** classify failures in the 5-step order of [evals.md](evals.md#triaging-failures) before changing skill prose.

## Failure propagation and no-subagent fallback

- In **Batch audit**, retry a failed or non-compliant bounded group once with a fresh `Auditor`; if the same failure persists, stop with an explicit `degraded` or `blocked` coverage report rather than silently dropping targets.
- In **Behavioral evaluation**, when a runtime cannot execute isolated clean-context runs or a required host tool is missing, record each affected scenario as `NOT_RUN` (never `PASS`) and mark the evaluation `DEGRADED` with the missing capability.
