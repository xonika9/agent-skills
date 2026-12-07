# OpenCode adapter

Use this adapter only when `x9-idea-critic` runs from OpenCode. Before dispatching a selected route, inspect only its live interface: `claude --help` for Claude or the subagent/model catalogs for GPT. Available agents and model assignments can change.

## Claude route and independent judge

Follow [the shared Claude CLI route](claude-cli.md): use `claude_model`/`claude_effort` for the Claude critic and `judge_model`/`judge_effort` for the independent judge.

## GPT route

Only the user-facing root session may launch a native OpenCode subagent for a GPT critic. Select a live agent whose effective assignment exactly matches `gpt_model` under the OpenAI provider and `gpt_effort` from the core configuration; do not infer either property from the agent name. Each critic runs in a fresh child session with the common brief unchanged (it carries the shared **Read scope**).

Record the catalog assignment under the core telemetry rules. If no agent has the configured assignment, the route failed under the core skill's degradation rules; do not substitute a different model, an inherited model, or another provider.

## Agent prerequisite

An ordinary critique invocation does not change local agents. Only for an explicit setup request, read [the OpenCode agent setup guide](opencode-setup.md) (GPT critic agent).
