# Claude Code adapter

Use this adapter only when `x9-idea-critic` runs from Claude Code. Inspect the live worker tools and supported model selectors before dispatch because model aliases and delegation schemas can change.

## Claude route

Follow [the shared Claude CLI route](claude-cli.md). No custom Claude Code agent is required.

## Project scout

Use [the Claude CLI scout variant](claude-cli.md#scout-variant). A native subagent does not qualify, because its tools cannot be limited to reading for one call.

## GPT route

Load `x9-codex-delegation`; it owns current Codex invocation, transport, and delegation-log mechanics. Supply `gpt_model` and `gpt_effort` from the core skill's configuration explicitly rather than adopting that skill's configured preferences. Use the live Codex model catalog to confirm the selected model and effort support, then require explicit model and effort controls plus an ephemeral read-only run with disabled hooks, `--skip-git-repo-check`, the packet's empty temporary directory (from [the Claude CLI route](claude-cli.md)) as working directory (`-C <dir>` or `cd`) rather than the repository root, and the sealed packet on stdin. Running outside the repository keeps repository `AGENTS.md` and workspace files out of the critic's reach, though user-level instruction files and globally configured MCP servers may still load. Confirm both selected values in the run's configuration report rather than from the critic's self-description, and fail the route if startup reports that a wrapper re-enabled hooks. An unavailable route or rejected control remains a GPT-route failure under the core skill's degradation rules; apply the core telemetry rules to missing post-run evidence.
