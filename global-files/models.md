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
- Map `*_effort` to the target provider's option: `effort` (`claudeAgent`), `reasoningEffort` (`codex`), `thought_level` (`antigravity`), `variant` (`opencode`), `thinking` (`pi`).
- For `opencode` routes with no `*_model` key (`code_write_provider`, `review_fix_provider`), read the target OpenCode's configured default model and variant via `opencode debug config` and pass them explicitly.
- If a configured model or provider is unavailable, follow the shared unavailability rule in global instructions (do not silently substitute another model or runtime).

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
| `x9_research_writer_*` | `x9-research` OKF discovery, durable Markdown writing/updates, and HTML report build/validation |
| `x9_idea_critic_claude_*`, `x9_idea_critic_gpt_*`, `x9_idea_critic_neon_*`, `x9_idea_critic_judge_*` | `x9-idea-critic` three-model critics and independent judge/synthesizer |
| `x9_hardening_ideate_claude_*`, `x9_hardening_ideate_gpt_*`, `x9_hardening_ideate_neon_*` | `x9-hardening` Phase 1 three-model ideation |
| `x9_hardening_triage_*` | `x9-hardening` Phase 2 critic triage and queue assembly |
| `x9_hardening_worker_*` | `x9-hardening` Phase 3 queued overnight worker threads |
| `x9_hardening_review_*` | `x9-hardening` Phase 4 sharded verification critics (6–10 tasks per shard) |
| `x9_hardening_integrate_*` | `x9-hardening` Phase 5 owner-gated integration of selected branches |

## `ce-bakeoff` and `ce-bakeoff big`

- Candidates come only from `bakeoff_native_*`, `bakeoff_gpt_*`, and `bakeoff_neon_*`.
- Plain `ce-bakeoff` launches each family's `*_count` candidates (default: 1 per family, 3 total).
- `ce-bakeoff big` launches `bakeoff_big_count` candidates per family (default: 3 per family, 9 total). Run `big` only when the user explicitly requests it.
- Both modes use the single `bakeoff_judge_*` judge at its configured effort, a model that authors no candidate, because a judge from a participating family ranks its own family higher.

## Avoiding duplicate cross-model review

In `ce-doc-review` and `ce-code-review`, disable the skill's built-in external cross-model pass unless the user explicitly requests an extra pass, because a second model family already participates through `doc_review_*` and `code_review_verdict_*`.
