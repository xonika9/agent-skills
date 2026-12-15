# Batch audit orchestration

Use this reference when several project-owned skills must be audited against one installed `x9-skill-creator` contract. It changes only how audits are discovered, delegated, persisted, and summarized. It does not define a second audit contract.

Each worker applies the Audit action, selected evidence tier, [quality rubric](quality-rubric.md), the subordinate `x9-agent-instructions` rubric for agent-facing prose, validator, and verdict rules from the installed skill. The orchestrator then applies [audit reporting](audit-reporting.md) to quality-check and consolidate the raw findings. Proposed fixes remain report-only until the user explicitly approves all or selected recommendations.

## Contents

- [Target resolution](#target-resolution)
- [Orchestrator contract](#orchestrator-contract)
- [Worker contract](#worker-contract)
- [Report contract](#report-contract)
- [Worker response](#worker-response)
- [Orchestrator QA and consolidated report](#orchestrator-qa-and-consolidated-report)

## Target resolution

Resolve targets before creating workers:

1. Find the repository root from the current working directory.
2. If the user supplied paths or glob patterns, resolve them against that root. A resolved directory containing `SKILL.md` is one target; otherwise discover descendant directories containing `SKILL.md`.
3. If no paths were supplied, discover project-owned directories containing `SKILL.md` within the repository.
4. Exclude dependencies, caches, generated output, runtime installation directories, and targets whose resolved path is outside the repository. Explicitly supplied project paths may include hidden source directories such as `.claude/skills` or `.agents/skills`.
5. Deduplicate targets by resolved directory. Ask one short question only when multiple plausible source roots make ownership or intended scope materially ambiguous.

The installed `x9-skill-creator` is the audit contract; the resolved source directories are the audit subjects. Resolve every candidate through symlinks first: a path under a runtime installation directory that resolves into a source repository is that source, not a copy. Exclude only a path that resolves to a genuinely separate installed duplicate.

## Orchestrator contract

The orchestrator does not repeat each target's full rubric audit from scratch, but it owns cross-report QA and the final judgment. It must:

- select `Audit` and one evidence tier for the whole batch;
- select one report language by the precedence in [audit reporting](audit-reporting.md) and pass its exact `Report language: <tag>` to every worker;
- split the resolved targets into bounded groups sized so each worker can read every relevant reachable resource;
- assign every group to a fresh worker: in Claude Code on `opus` at `medium` effort, elsewhere on the parent agent's current model, unless the user explicitly selected another model or effort;
- keep chat context lean by requiring only the report path, finding counts, instruction-rubric result, and one [Worker response](#worker-response) block per target from each worker;
- wait for every group, verify that every expected report exists, and verify that every returned response contains the report path, the assigned report-language tag, severity counts, instruction-rubric result, and every field of the [Worker response](#worker-response) block;
- retry a failed or non-compliant bounded group with a fresh worker rather than silently omitting a target;
- after every worker report exists, follow [Orchestrator QA and consolidated report](#orchestrator-qa-and-consolidated-report);
- stop with an explicit degraded or blocked result when the same underlying failure prevents complete coverage after a reasonable retry.

Full evidence belongs in report files, not worker chat. Workers may write only the authorized audit reports; they must not modify target skills or their resources.

## Worker contract

For every assigned target, the worker must:

1. Load the installed `x9-skill-creator/SKILL.md` and resolve its installation directory from the loaded resource. Do not assume a home-directory location or resolve its scripts relative to the caller's working directory.
2. Use the exact assigned `Report language: <tag>` for all report prose and localized labels. Do not infer another language from the target, repository, or worker context.
3. Run the `Audit` action from the installed `SKILL.md` at the assigned evidence tier without modifying the audited skill or any of its resources; put irreversible or load-bearing choices under `Needs your decision`.
4. Write the full report per [Report contract](#report-contract) and return only the [Worker response](#worker-response) block in chat.

## Report contract

Write one report per target to:

```text
docs/skill-audits/<local-date-yyyy-mm-dd>/<skill-name>.md
```

If two targets have the same skill name, add the shortest project-relative parent segment needed to make their report filenames unique. If a destination already exists, preserve it and choose a non-colliding filename unless the user explicitly authorized updating that report.

Write the report using the assigned language and the [findings table](audit-reporting.md#required-findings-table) and closing fields of [audit reporting](audit-reporting.md#report-language). Preserve exact commands, paths, source quotations, validator output, status tokens, and severity tokens.

Each report must record `Report language: <tag>`, identify the project-relative target and selected evidence tier in that language, and contain:

- the validator command, exit status, and relevant output;
- one section for each rubric dimension, including Ownership boundary, containing a localized no-finding statement or concrete findings;
- severity, evidence, impact, and a concrete proposed fix for every finding;
- a localized `Why these changes help` section, with the concise explanation required by [audit reporting](audit-reporting.md) for every retained non-simplification finding (omit when none exist);
- the localized `What can be simplified` section required by [audit reporting](audit-reporting.md#what-can-be-simplified);
- the complete judge checklist from [quality-rubric.md](quality-rubric.md), with localized answers and explanations under its answer rules, and concrete fixes for retained findings;
- the localized findings table, with one accounting row when there are no findings, and the four closing fields defined in [audit reporting](audit-reporting.md#report-language).

Use the status meanings defined by [audit reporting](audit-reporting.md). Failed required structural validation is a blocker, and a target cannot be `clean` when required evidence or the required instruction rubric could not be collected.

## Worker response

Return only this block for each assigned target:

```text
Target: <project-relative-target>
Report: docs/skill-audits/<date>/<report-name>.md
Report language: <tag>
Status:
Findings: Blocker <n> | Important <n> | Minor <n>
Instruction rubric: applied|not applicable|degraded
Decided here:
Needs your decision:
Remaining/deferred:
```

Do not return analysis, summaries, validator logs, or report contents in worker chat.

## Orchestrator QA and consolidated report

Apply the canonical [batch QA and handoff](audit-reporting.md#batch-handoff) after every worker report exists, applying the [simplification judge block criteria](audit-reporting.md#finding-lifecycle) directly during orchestrator QA rather than spawning a separate judge per target. In addition, verify the assigned report language in each report; retry a non-compliant report instead of translating it during consolidation.

Write the consolidated report to `docs/skill-audits/<local-date-yyyy-mm-dd>/summary.md`. Preserve an existing destination by choosing a non-colliding name unless replacement was authorized.

The consolidated report contains:

- `Report language: <tag>` matching the worker assignments;
- the localized findings table from [audit reporting](audit-reporting.md#required-findings-table), including one accounting row for every clean target;
- a localized `Why these changes help` section, with one concise explanation for every retained non-simplification finding (omit when none exist);
- the localized `What can be simplified` section required by [audit reporting](audit-reporting.md#what-can-be-simplified);
- selected evidence tier and validation coverage;
- aggregate menu-budget summary: total `name + description` character count and rough token estimate across all audited targets, flagging outlier descriptions above a 500-character soft cap and any pairwise trigger overlap between sibling skills;
- instruction-rubric coverage and any degraded targets;
- decisions requested, with a recommended default and concrete alternatives;
- deferred or unavailable behavioral evidence;
- a localized `Filtered out by orchestrator QA` appendix containing finding identifier, target, and dismissal reason.
