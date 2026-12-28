# T3 Code routes

Use `orchestrator_capabilities` before the first delegation to verify the
selected providers, models and effort options. Resolve family aliases to the
latest matching live ID. Use the provider's option key for the configured
effort, such as `effort`, `reasoningEffort` or `thought_level`.

Launch fresh `delegate_task` calls with `role: "review"` and `mode: "async"`.
Set `target.providerInstanceId`, `target.model` and `target.options` from each
resolved role. Send only the applicable brief in `task`. Follow host recovery
rules for interrupted workers. Keep unavailable routes visible.

For panels only, after collecting critiques launch a separate fresh delegate
with the resolved judge settings and anonymized assessment brief.
