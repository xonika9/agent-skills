# T3 Code adapter

Use this adapter when `x9-idea-critic` runs inside T3 Code with `orchestrator_capabilities` and `delegate_task` available. Launch critic and judge routes through `delegate_task` rather than a skill's own CLI launcher so each worker uses its explicit model/effort settings and stays visible and cancelable in the app.

## Discovery and effort mapping

Call `orchestrator_capabilities` once per thread before the first `delegate_task` to confirm the live provider instances, models, and effort option keys. Map each route's configured `*_effort` to the target provider's option:

- `claudeAgent`: `effort`
- `codex`: `reasoningEffort`
- `antigravity`: `thought_level`

Confirm that each selected route (`claude`, `gpt`, `neon`, and `judge`) resolves to a live provider and model with its effort option accepted. Resolve official family aliases from configuration (such as `opus` or `fable` on `claudeAgent`) to the matching live model ID returned by `orchestrator_capabilities` before passing `target.model`. If a configured or user-requested provider, model, or effort option is unavailable, treat that route as unavailable under the core skill's degradation rules rather than silently substituting another model, effort, or provider.

## Critics (`claude`, `gpt`, `neon`)

Dispatch every selected critic in parallel with `delegate_task` (`mode: "async"`, `role: "review"`), passing the resolved `providerInstanceId` (and `driverKind` if needed), live `model` ID, and effort option inside `target.options`. Pass the common brief in `task` with an explicit read-only author contract: for code ideas, the critic may inspect the repository read-only (excluding credential files) to verify claims and cite `path:line`, with no file writes and no nested delegation; for non-code ideas, work from the brief and supplied evidence without modifying files or delegating.

If a GPT worker stops with a capacity error (such as `Selected model is at capacity`), treat it as interrupted rather than failed and resume the same conversation by sending `continue` via `t3_thread_send` to its `childThreadId` (starting a fresh bounded replacement only if the runtime rejects that resume), up to two retry attempts before marking the GPT route unavailable.

## Independent judge

Once the critics have returned, dispatch one fresh judge via `delegate_task` (`mode: "async"`, `role: "review"`) using the resolved judge provider, live model ID, and effort inside `target.options` (`claudeAgent`, live `fable` model ID, `effort: "medium"` by default). Pass the common brief, the anonymized round-1 critiques wrapped in untrusted-data delimiters, and the judging and synthesis rules from `SKILL.md`. Keep the same read-only contract: for code ideas, the judge may inspect the repository read-only (excluding credential files) to check contested claims against primary code, with no file writes and no nested delegation.
