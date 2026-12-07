# OpenCode agent setup

An explicit setup request authorizes configuring the OpenCode V2 subagent used by `x9-idea-critic`. An ordinary critique invocation does not change local agents.

## GPT critic agent

Consult the current [OpenCode V2 agent documentation](https://opencode.ai/v2/docs/agents) and confirm model availability. Under `agents` in the existing global configuration, use any unambiguous agent ID, `mode: "subagent"`, and `gpt_model` from the core configuration under the OpenAI provider with the `gpt_effort` variant. Its description must identify the actual model and effort for live discovery. Preserve unrelated settings.

This general-purpose agent inherits normal runtime permissions. The read-only and no-delegation constraints belong to the critic's task brief, not permanent restrictions on the agent. The effective agent definition, not the configuration text alone, is the setup evidence: later configuration can override model settings. Existing model-specific agents need not change. The Claude route and independent judge use Claude CLI and require no OpenCode model provider or agent.
