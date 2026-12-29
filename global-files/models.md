# Global Model Routing

Applies to Compound Engineering (`ce-*`), `ce-bakeoff` (including `big`), and multi-model delegation. Skill defaults do not override these routes.

## Resolution and overrides

Merge keys shallowly in this order (highest wins):

1. Explicit model, effort, or runtime named in the prompt.
2. `<repo-root>/.x9-models.json`, if present.
3. `<repo-root>/.x9-cto.json`, if present.
4. `~/.agents/models.json`.

A repo override only needs the keys it changes; unlisted keys inherit from `~/.agents/models.json`. Repo-specific process keys (for example `chat_*` or `board_*`) stay owned by that repository.

## Dispatch and effort mapping

- In T3 Code, launch cross-provider routes with `delegate_task` instead of a skill's own CLI launcher.
- For `"opus"` and `"sonnet"` aliases (on `claudeAgent` or `antigravity`), resolve to the newest available version of that family in live `orchestrator_capabilities` rather than an older version listed earlier or marked `favorite`.
- Map `*_effort` to the target provider's option: `effort` (`claudeAgent`), `reasoningEffort` (`codex`), `thought_level` (`antigravity`), `variant` (`opencode`), `thinking` (`pi`).
- For `opencode` routes with no `*_model` key (`code_write_provider`, `review_fix_provider`), read the target OpenCode's configured default model and variant via `opencode debug config` and pass them explicitly.
- If a configured model or provider is unavailable, follow the shared unavailability rule in global instructions: do not substitute another model or runtime unless a fallback is named below (then report each substitution).

## Route table

| Keys | Task / stage |
| :--- | :--- |
| `plan_research_*` | `ce-plan` research |
| `plan_deepening_*` | `ce-plan` deepening |
| `visual_design_*` | Visual design variants and UI exploration |
| `doc_review_*` | `ce-doc-review` |
| `code_write_provider` | `ce-work` implementation units |
| `simplify_*` | `ce-simplify-code` |
| `code_review_*` | `ce-code-review` review pass |
| `code_review_verdict_*` | `ce-code-review` synthesis and verdict |
| `code_review_report_*` | `ce-code-review` report writing |
| `review_fix_provider` | Targeted fixes from review findings |
| `debug_probe_*` | `ce-debug` probes |
| `log_scout_*` | Reading raw logs, metrics, and receipts (facts only; no decisions or edits) |
| `bakeoff_native_*`, `bakeoff_gpt_*`, `bakeoff_neon_*`, `bakeoff_big_count`, `bakeoff_judge_*` | `ce-bakeoff` and `ce-bakeoff big` |
| `research_*` | General research, requirements, decisions, and root-cause diagnosis |
| `search_*_claude`, `search_*_gpt` | Bounded search and fact extraction |
| `x9_research_collector_*` | `x9-research` source collection, browser/social tracks, external-report checks, and gap-closing passes |
| `x9_research_verifier_*` | `x9-research` fresh-context claim-ledger and source verification |
| `x9_research_writer_*` | `x9-research` OKF discovery and HTML report build/validation (Markdown-only saves run in the root chat) |
| `x9_idea_critic_claude_*`, `x9_idea_critic_gpt_*`, `x9_idea_critic_neon_*`, `x9_idea_critic_judge_*` | `x9-idea-critic` three-model critics and independent judge/synthesizer |
| `x9_hardening_ideate_claude_*`, `x9_hardening_ideate_gpt_*`, `x9_hardening_ideate_neon_*` | `x9-hardening` Phase 1 three-model ideation |
| `x9_hardening_triage_*` | `x9-hardening` Phase 2 critic triage and queue assembly |
| `x9_hardening_worker_*` | `x9-hardening` Phase 3 queued overnight worker threads |
| `x9_hardening_review_*` | `x9-hardening` Phase 4 sharded verification critics (6–10 tasks per shard) |
| `x9_hardening_integrate_*` | `x9-hardening` Phase 5 owner-gated integration of selected branches |
| `x9_appsec_auditor_*` | `x9-appsec` read-only trust-surface inspection and local security scans |
| `x9_appsec_challenger_*` | `x9-appsec` fresh-context finding verification against upstream controls and callers |
| `x9_project_health_scanner_*` | `x9-project-health` read-only architecture, dead-code/duplication, and reality-check scans |
| `x9_project_health_writer_*` | `x9-project-health` HTML architecture report build, validation, and browser render checks |
| `x9_project_health_worker_*` | `x9-project-health` bounded cleanup-campaign wave execution |
| `x9_project_health_verifier_*` | `x9-project-health` fresh-context completeness pass and cleanup preservation review |
| `x9_test_quality_auditor_*` | `x9-test-quality` parallel read-only lane ledgers, junk-pattern sweeps, and project-audit inventory |
| `x9_test_quality_editor_*` | `x9-test-quality` bounded owner-boundary cleanup/repair batches and campaign lane cutovers |
| `x9_test_quality_reviewer_*` | `x9-test-quality` fresh-context preservation review of deleted or rewritten tests |
| `x9_optimize_scout_*` | `x9-optimize` parallel read-only area sweeps and heavy log/trace/profile inspection |
| `x9_optimize_worker_*` | `x9-optimize` fresh single-hypothesis experiment attempts and multi-file local fixes |
| `x9_optimize_verifier_*` | `x9-optimize` fresh-context `suspicious_gain`/diff audits and blind competing-proposal judging |
| `x9_web_stack_auditor_*` | `x9-web-stack` parallel read-only stack, config, CI, and churn-hotspot audit inspection |
| `x9_web_stack_verifier_*` | `x9-web-stack` optional fresh-context check of contested or high-impact audit findings |
| `x9_skill_creator_auditor_*` | `x9-skill-creator` bounded-group batch audit workers |
| `x9_skill_creator_eval_runner_*` | `x9-skill-creator` optional override for isolated behavioral-eval runner arms (defaults to the target runtime/model under test) |
| `x9_skill_creator_eval_judge_*` | `x9-skill-creator` fresh-context artifact-based behavioral-eval judge |
| `x9_tail_audit_auditor_*` | `x9-tail-audit` fresh-context read-only auditors and repair rechecks |

## `ce-bakeoff` and `ce-bakeoff big`

- Candidates come only from `bakeoff_native_*`, `bakeoff_gpt_*`, and `bakeoff_neon_*`.
- Plain `ce-bakeoff` launches each family's `*_count` candidates (default: 1 per family, 3 total).
- `ce-bakeoff big` launches `bakeoff_big_count` candidates per family (default: 3 per family, 9 total). Run `big` only when the user explicitly requests it.
- Both modes use the single `bakeoff_judge_*` judge at its configured effort.

## `x9-hardening` Opus quota failover

- For `x9-hardening` Opus routes (`x9_hardening_ideate_claude_*`, `x9_hardening_review_*`), keep the `"opus"` alias (never pin an Opus version) and resolve it to the newest Opus listed by the active provider in live `orchestrator_capabilities`.
- Start on `antigravity` (`thought_level` from `*_effort`). Check `t3 usage limits` before launching; if `antigravity` quota for Claude models is exhausted (or fails mid-run on quota), automatically fail over to `claudeAgent` (mapping `*_effort` to `effort`) for that subtask and subsequent Opus subtasks in the run, and record each failover in the final report.

## Avoiding duplicate cross-model review

In `ce-doc-review` and `ce-code-review`, disable the skill's built-in external cross-model pass unless the user explicitly requests an extra pass, because a second model family already participates through `doc_review_*` and `code_review_verdict_*`.
