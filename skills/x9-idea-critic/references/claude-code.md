# Claude Code adapter

Use this adapter only when `x9-idea-critic` runs from Claude Code. Inspect the live worker tools and supported model selectors before dispatch because model aliases and delegation schemas can change.

## Claude route and independent judge

Follow [the shared Claude CLI route](claude-cli.md): use `claude_model`/`claude_effort` for the Claude critic and `judge_model`/`judge_effort` for the independent judge. No custom Claude Code agent is required.

## Neon route

Requires a live Antigravity/Neon route (for example via T3 Code `delegate_task` in [the T3 Code adapter](t3-code.md)). When running standalone in Claude Code without a live Neon route that accepts explicit model and effort controls, treat the Neon route as unavailable under the core degradation rules without substituting another model or provider.

## GPT route

Load `x9-codex-delegation`; it owns current Codex invocation, transport, and delegation-log mechanics. Supply `gpt_model` and `gpt_effort` from the core skill's configuration explicitly rather than adopting that skill's configured preferences. Use the live Codex model catalog to confirm the selected model and effort support, then require explicit model and effort controls plus an ephemeral read-only run (`-s read-only`) with disabled hooks, `--skip-git-repo-check`, and the brief on stdin (using the transport lifecycle in [the Claude CLI route](claude-cli.md)). For code ideas, run with the repository root as working directory so the critic can inspect repository files read-only while keeping the brief's credential-exclusion rule; for non-code ideas, use the per-run temporary directory as working directory. Confirm both selected values in the run's configuration report rather than from the critic's self-description, and fail the route if startup reports that a wrapper re-enabled hooks. An unavailable route or rejected control remains a GPT-route failure under the core skill's degradation rules; apply the core telemetry rules to missing post-run evidence.
