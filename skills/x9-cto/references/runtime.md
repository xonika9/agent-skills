# Runtime

Use the installed catalog spelling, including a plugin qualifier when present,
plus the whole mode token. Check availability before relying on a route. Follow
the host's launch, isolation, recovery and cancellation contracts. A model
setting confers no authority to launch a chat or share repository data.

## Launch defaults

Read repository-root `.x9-cto.json` as a flat JSON object for a top-level chat
or its launch prompt. Resolve each key separately. Explicit user choices win,
then applicable repository process fields for that chat kind or job, then
these defaults, then inheritance from the launcher. Preserve unrelated keys.

| Keys | Meaning |
| --- | --- |
| `chat_provider`, `chat_model`, `chat_effort` | Provider instance, exact model ID or family alias, and provider effort for the launched chat |
| `subagent_runtime`, `subagent_model` | `native` ignores the model. For `opencode` use `default` (configured model and variant) or `<providerID>/<model>#<variant>` with optional variant |
| `bakeoff_native_*`, `bakeoff_gpt_*`, `bakeoff_neon_*` | Candidate provider, model, effort and count per family |
| `bakeoff_big_count`, `bakeoff_judge_*` | Large-run count per family and judge provider, model and effort |

For shared model routes including bake-off defaults follow the active routing
policy. Merge per key from highest to lowest priority after explicit choices
and applicable process overrides: `.x9-models.json`, `.x9-cto.json`,
`~/.agents/models.json`, then the consuming skill's defaults.

Resolve aliases to the newest matching live provider model. Apply provider,
model and effort explicitly. Report unavailable selections or mismatches
without silent substitution. Include the subagent route in the launch prompt
for all its workers, including reviews. The current chat's subagents keep their
own routing. Never apply `chat_*` as worker defaults.
