# OpenCode adapter

Use this adapter only when `x9-idea-critic` runs from OpenCode. Before dispatching a selected route, inspect only its live interface: `claude --help` for Claude or the subagent/model catalogs for GPT. Available agents and model assignments can change.

## Claude route

Follow [the shared Claude CLI route](claude-cli.md).

## GPT route

Only the user-facing root session may launch a native OpenCode subagent for a GPT critic. Select a live agent whose effective assignment exactly matches `gpt_model` under the OpenAI provider and `gpt_effort` from the core configuration; do not infer either property from the agent name. Each critic runs in a fresh child session with only the sealed packet and an explicit instruction to use no tools and execute directly without further delegation. The absence of per-call tool or file ACLs is a runtime limitation, not route failure, because source content is already bounded by the packet.

Record the catalog assignment under the core telemetry rules. If no agent has the configured assignment, the route failed under the core skill's degradation rules; do not substitute a different model, an inherited model, or another provider.

## Project scout

Launch the scout as a native subagent only when a live agent's effective permissions deny every action except `read`, `grep`, and `glob`, and it has no configured model so it inherits the host session's model. Without such an agent the scout route is unavailable.

## Agent prerequisite

An ordinary critique invocation does not change local agents. Only for an explicit setup request, read [the OpenCode agent setup guide](opencode-setup.md) (GPT critic agent and read-only scout agent).
