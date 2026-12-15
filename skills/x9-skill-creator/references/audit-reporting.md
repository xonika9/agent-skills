# Audit reporting

Use this contract for every Audit handoff. Full evidence may live in persistent reports, but the user-facing response must remain useful without opening those files.

## Contents

- [Report language](#report-language)
- [Finding lifecycle](#finding-lifecycle)
- [Required findings table](#required-findings-table)
- [Why these changes help](#why-these-changes-help)
- [What can be simplified](#what-can-be-simplified)
- [Single-target handoff](#single-target-handoff)
- [Batch handoff](#batch-handoff)
- [Filtered findings](#filtered-findings)

## Report language

Select one BCP 47 report-language tag before producing audit output. Use, in order: the language explicitly requested by the user; the primary carrier language of the audit request; the current conversation language. Ask one short question only when those signals still leave a genuinely ambiguous choice. Never derive the report language from the audited skill, its source files, or the repository's documentation language.

The main auditor selects the tag for a single-target audit. In batch mode, the orchestrator selects it once and passes the same exact `Report language: <tag>` to every worker. Record that line in every persistent report under `docs/skill-audits/`.

Write headings, table labels, findings, impact, recommendations, rationale, checklist answers, decisions, deferred evidence, and filtered-finding explanations in the selected language. Localize the human-facing labels of the findings table and final verdict block while preserving their field order and meaning.

Keep exact identifiers, status and severity tokens, paths, commands, code, source quotations, and validator output unchanged. Keep the worker-response protocol literal so the orchestrator can validate it mechanically.

End every persistent per-target report with localized labels for exactly these four semantic fields: `Status`, `Decided here`, `Needs your decision`, and `Remaining/deferred`. For an Audit action, the localized `Decided here` value is normally the equivalent of `None — Audit only`; do not add, remove, or reorder fields.

## Finding lifecycle

A finding begins as a raw auditor or worker claim. Before the final response, the responsible main agent must review its cited evidence, impact, severity, proposed fix, and fit with the skill's declared intent and current user or repository policy.

Retain an issue and choose its remedy by the `What earns a change` rules in the loaded `x9-agent-instructions`; they apply to every finding, including scripts, metadata, and structure. Static evidence may establish a failure path without an observed incident. A forced test proves a mechanism, but may not establish its relevance to the skill's use. Added branches, checks, dependencies, approvals, and recurring work need a concrete benefit that justifies their context and maintenance cost. Use the existing report fields.

Classify each raw finding as:

- **Retained — fix recommended:** evidence and impact hold; no load-bearing choice is required.
- **Retained — user decision:** evidence holds, but intent or policy must be chosen before a fix is safe.
- **Filtered out:** the claim is unsupported, duplicate, outside scope, contradicted by the intended result or user or repository requirements (existing implementation choices remain reviewable), only a style preference without operational impact, or claims behavior beyond the selected evidence tier.

**Simplification judge gate.** When a single-target audit produces at least one candidate to delete, compress, or move content to `references/`, pass the draft candidates and target skill path to an independent fresh-context judge before finalizing: in Claude Code on Claude `opus` (or `claudeAgent` where configured in multi-provider runtimes), and elsewhere on the parent runtime's current model, unless the user explicitly selected another model; if a configured or explicitly requested model is unavailable, stop and report rather than substituting another model. If the runtime has no delegation mechanism, run the same block criteria inline without changing the audit status. The judge must read `SKILL.md`, the affected files, and relevant repository rules or sibling skills directly, record what each fragment protects and what changes without it before issuing a verdict (`delete`, `compress`, `move to references`, or `block`), and block any item that is load-bearing (safety, data-loss or irreversible-action guard, trigger boundary in `description`, standalone requirement, or machine-readable contract such as `onboarding.json`, runtime adapters, or validators) or merely cosmetic. Map passing verdicts to `Retained — fix recommended` (or `Retained — user decision` when intent must be chosen) and `block` to `Filtered out`. Skip the judge when there are no simplification candidates; in batch mode, orchestrator QA applies these block criteria directly without spawning a separate judge.

Do not filter a finding merely because it is Minor, inconvenient, or expensive. Merge duplicate findings into the clearest evidence-backed formulation and keep the strongest justified severity. Audit never implies that a retained recommendation was applied.

## Required findings table

Use one row per retained finding and include all severities. Use this schema for both single-target and batch handoffs:

```text
| Skill | Status | Severity | Area | Finding | Evidence / impact | Recommendation | Decision | Full report |
```

Rules:

- `Severity` is `Blocker`, `Important`, or `Minor`.
- `Decision` is `Fix recommended` or `User decision`.
- `Full report` links the persistent report when one exists; use `—` when a single-target audit did not create one.
- When a skill has no retained findings, include one accounting row with `Severity`, `Area`, `Recommendation`, and `Decision` set to `—`, and `Finding` set to `No retained findings`.
- Prefix every retained `Finding` with a stable identifier such as `F1`, `F2`, and so on. Preserve that identifier in the explanation section and any persistent report.
- Keep cells concise. Evidence should name the exact source path/line or observable behavior and why it matters; detailed logs stay in the full report.

After QA, recompute status from retained findings:

- `clean`: no retained findings;
- `needs your decision`: at least one retained finding has `User decision`;
- `work remaining`: retained findings exist and none require a user decision.
- `degraded`: a required audit route or dependency was unavailable, even if the remaining checks completed.

`degraded` takes precedence over the finding-derived statuses. Keep any user decisions visible in their own section even when the overall audit is degraded.

## Why these changes help

After the table, include one explanation for every retained non-simplification finding, keyed by its identifier (retained simplification findings are explained in `What can be simplified` instead of being repeated here). Keep each explanation short and lead with the practical improvement rather than repeating the finding, evidence, or recommendation; add the material cost or trade-off when the change affects dependencies, compatibility, authority, runtime behavior, or scope. Omit this section when no retained non-simplification findings exist.

## What can be simplified

Always include this section after `Why these changes help`, or directly after the findings table when that section is omitted. Localize its heading as `Что можно упростить` in Russian reports. Start with 1–2 lines of scale: lines in `SKILL.md` plus files/lines in the rest of the skill folder, how many simplification items passed the judge, and estimated lines removed or moved (or an explicit statement that nothing warrants simplification, without inventing items). Order retained items with `SKILL.md` offloading and major cuts first, then `references/` and secondary files, as a numbered list keyed by each item's existing `F<n>` identifier so the user can reply by number. Give each item four short sub-bullets (localized to the report language):

- **What to do:** `[delete]` / `[compress]` / `[move to references]` (Russian: `[удалить]` / `[ужать]` / `[вынести в references]`), exact file, section or line range, and estimated size (e.g., `~40 lines`).
- **Why redundant:** 1–2 plain sentences explaining the drag and why competent model behavior does not degrade without it.
- **What remains:** remove completely, reduce to 1–2 lines, or move to a named `references/` file.
- **Risk:** what could go wrong on change (or state concisely when risk is minimal).

Omit draft candidates, judge-dispute logs, and blocked items from the chat output.

## Single-target handoff

The main auditor owns both the raw audit and final QA. Return:

1. The required findings table.
2. `Why these changes help` when retained non-simplification findings exist.
3. `What can be simplified`, including an explicit no-simplifications statement when applicable.
4. `Action`, selected evidence tier, instruction-rubric result (`applied`, `not applicable`, or `degraded`), simplification-judge result (`fresh-context`, `inline`, or `not run`), and validation result.
5. A short `Needs your decision` section only when table rows use `User decision`; include the recommended default and concrete alternatives.
6. `Decided here` for a Fix action: the safe reasoned changes already applied.
7. `Remaining/deferred`, including `NOT_PROVEN` behavioral claims without presenting the deferral as a finding.

Do not return only the closing status fields or bury Minor findings in prose.

## Batch handoff

Workers produce raw per-target reports. The orchestrator does not repeat every full rubric audit, but it owns cross-report QA and the final judgment:

1. Read every complete worker report.
2. Check each finding against its cited source and the declared skill intent, current user decisions, and repository policy.
3. Challenge every proposed Blocker and Important severity and the proportionality of its remedy; verify Minor evidence rather than dropping it.
4. Merge duplicates, filter unsupported or non-operational recommendations, and apply the simplification-judge block criteria to deletion, compression, or offloading findings.
5. Recompute every target status from retained findings.
6. Write the consolidated report required by [batch-audit.md](batch-audit.md).
7. Return the complete findings table in chat, followed by `Why these changes help`, `What can be simplified`, decisions, instruction-rubric coverage, evidence/deferred scope, and the consolidated-report link.

The final chat table contains every retained Blocker, Important, and Minor finding. `Needs your decision` never determines whether a finding is shown.

## Filtered findings

Keep filtered findings out of the user-facing findings table so it stays actionable. For auditability, the batch consolidated report includes a short `Filtered out by orchestrator QA` appendix with finding identifier, target, and one concrete dismissal reason. Do not copy the full rejected analysis.
