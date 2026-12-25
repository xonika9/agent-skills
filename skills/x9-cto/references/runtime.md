# Runtime mechanics

Use the active runtime's exposed goal, task, and subagent primitives. Discover
current capabilities and the installed skill name before relying on them; do not
invent tools or assume that a plugin and a direct installation use the same
invocation spelling. The examples below describe invocation forms, not proof
that a particular installation exposes them.

### Launch defaults

For every top-level chat this skill launches, and every prompt it prepares for
the owner to launch, read `.x9-cto.json` at the repository root if present.
For each field, use the user's explicit choice for that launch, then the
file's value, inheriting from the launching agent only if both are absent.
The file covers only those chats and the subagent route written into their
prompts. This chat's own subagents keep the runtime's routing, and a launched
chat that loads this skill follows the route its prompt carries instead of
applying the `chat_*` fields to its own subagents. The file is flat JSON:

| Field | Meaning |
|---|---|
| `chat_provider` | provider instance for the chat, such as `claudeAgent` or `codex` |
| `chat_model` | an exact model ID, or a family alias such as `opus` or `sonnet`: the model of that family with the highest version in the chosen provider's live catalog at launch |
| `chat_effort` | value of the provider's effort option (in T3 Code, `effort` for Claude and `reasoningEffort` for Codex) |
| `subagent_runtime` | `opencode`, or `native` for the chat runtime's own routing, in which case `subagent_model` is ignored |
| `subagent_model` | for `opencode`: `default`, or an exact `<providerID>/<model>` with an optional `#<variant>` that maps to the runtime's variant option (in T3 Code, the `variant` option) |
| `bakeoff_native_*`, `bakeoff_gpt_*`, `bakeoff_neon_*`, `bakeoff_big_count` | `ce-bakeoff` candidate provider, model (exact ID or family alias), effort, and count per family; inherits from `~/.agents/models.json` when omitted from `.x9-cto.json` |
| `bakeoff_judge_*` | `ce-bakeoff` judge provider, model, and effort; inherits from `~/.agents/models.json` when omitted from `.x9-cto.json` |

A repository's own CTO process may give a chat kind or a subagent job fields
of its own in this file. Where it does, launch a chat of that kind with that
kind's provider, model, and effort instead of `chat_*`, and take the subagent
route, the bake-off candidates, and the bake-off judge from its table instead
of `subagent_*` and `bakeoff_*`. The fields above then apply only to a kind or
job that process does not name.

Resolve the chat model in the live catalog (in T3 Code,
`orchestrator_capabilities` with a search for the alias) and pass the resolved
ID with the chat's provider and effort on every launch (in T3 Code,
`modelSelection` with `instanceId` and the effort option), because a launch
without them inherits the launching chat's model and effort; when the launch
result shows other values, correct them with `t3_thread_configure`. When the
catalog has no match, report that instead of substituting another model. Write the subagent route into the prompt, because the launched chat does
not read this file; the route covers every subagent of that chat, including
reviews. For `default`, the prompt tells the chat to run its subagents on
OpenCode with the default model and variant of the OpenCode
configuration in effect, read from `opencode debug config` and passed
explicitly. Whenever an agent using this skill, including a launched chat,
runs `ce-bakeoff` and the user named no candidate models or judge, it resolves
the candidates (`bakeoff_native_*`, `bakeoff_gpt_*`, `bakeoff_neon_*`) and
judge (`bakeoff_judge_*`) from the active model-routing configuration
(`~/.agents/models.json` with `.x9-models.json` and `.x9-cto.json` overrides,
per `~/.agents/models.md`) unless a repository CTO process table overrides
them, falling back to the bake-off's own rules only when no active routing
defines them. The
repository's own rules own what may be launched; this file only chooses
providers, models, and runtimes.

### Cross-model subagents in T3 Code

Applies only when running inside T3 Code (its `t3-code` orchestration tools
are present) and the user asks for subagents on a model or provider other than
the head agent's, for example "orchestrate on Opus, subagents on GPT". The
chosen route covers every delegated unit, including research and review,
until the user changes it, and overrides the default subagent model policy.
Choose the provider, model, and options from `orchestrator_capabilities`.
When the user asks for subagents on OpenCode without naming a model, use the
`opencode` provider instance with the default model of the OpenCode
configuration in effect, read from `opencode debug config` and passed as
`<providerID>/<model>`, with the variant that configuration names and none
otherwise; a model or variant the user names replaces this default. If no
default is configured, the catalog does not list the chosen model, or it marks
the instance unable to run child tasks, report that instead of substituting
another model. The
T3 orchestration instructions and its tool descriptions own the delegation,
continuation, and review-round mechanics; follow them rather than this file.
A child result is text: verify its files, checks, and commits in the tree
before integrating. What may be sent to another provider follows the
repository's cross-provider rule in `AGENTS.md`.

Judge, Grounding, autonomous CE run, Prompt, and Report invocations are also runtime-native:

| Runtime | Manual Judge | Automatic Judge | Grounding | Autonomous CE run | Prompt | Report |
|---|---|---|---|---|---|---|
| OpenCode | — | — | `/x9-cto ground` | `/x9-cto auto` | `/x9-cto prompt` | `/x9-cto report` |
| Codex | `$x9-cto judge` | `$x9-cto auto-judge` | `$x9-cto ground` | `$x9-cto auto` | `$x9-cto prompt` | `$x9-cto report` |
| Claude Code | `/x9-cto judge` | `/x9-cto auto-judge` | `/x9-cto ground` | `/x9-cto auto` | `/x9-cto prompt` | `/x9-cto report` |

An exact invocation means the installed entry point for the active runtime plus
the whole mode token. A plugin may expose a qualified name. Resolve it from the
active catalog rather than manufacturing an alias. A missing route is reported
as unavailable; writing a prompt does not establish that a chat was launched.

