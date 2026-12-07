# Codex adapter

Use this adapter only when `x9-idea-critic` runs from Codex. Inspect only the selected route's live interface before dispatch because model aliases and worker parameters can change.

## Claude route and independent judge

Follow [the shared Claude CLI route](claude-cli.md): use `claude_model`/`claude_effort` for the Claude critic and `judge_model`/`judge_effort` for the independent judge.

## Neon route

Requires a live Antigravity/Neon route (for example via T3 Code `delegate_task` in [the T3 Code adapter](t3-code.md)). When running standalone in Codex without a live Neon route that accepts explicit model and effort controls, treat the Neon route as unavailable under the core degradation rules without substituting another model or provider.

## GPT route

Follow the active global subagent contract and discover the permitted worker interfaces and live model catalog. Confirm `gpt_model` and `gpt_effort` from the core configuration and apply both as explicit execution settings. Use a native worker with `fork_turns: "none"` only when that route is permitted and can apply both settings; otherwise use an available permitted orchestrator-owned fresh worker route (such as `codex exec -s read-only --ephemeral`). Pass the common brief with an explicit read-only contract: for code ideas, read-only repository inspection (excluding credential files) is permitted with no file writes and no nested delegation; for non-code ideas, work from the brief without modifying files or delegating. Record accepted selectors under the core telemetry rules. If no permitted route can apply both settings, the GPT route failed rather than falling back to another model, effort, or provider.
