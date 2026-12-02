---
when: "Delegating work to a subagent, worker, or external model"
runtimes: [claude, codex, opencode, antigravity, pi]
---

# Shared delegation policy

- Write worker briefs in English and user-facing results in the user's language. Include the goal and completion bar, non-derivable context, scope and authority, required evidence, and expected output; for a code change, also whether restructuring is welcome or the change must stay minimal; preserve load-bearing source wording and the active skill's specialist prompt and output contract. Add a rule, check, or contingency only for a situation the task, its sources, or an observed failure gives reason to expect; a merely conceivable one does not earn a line. Rarity alone does not dismiss a credible risk of data loss, secret exposure, or an irreversible action.
- Do not prescribe the fix, and leave investigation open: the worker may read live state, logs, and real data and run non-mutating experiments wherever the task reaches. Fence only destructive, external, costly, or shared-state actions, each with its reason. When the worker cannot reach live data, supply real samples instead of described formats.
- The parent owns task decomposition, integration, and final acceptance, and checks decisive findings against primary evidence.
- A GPT worker that stops with a capacity error such as `Selected model is at capacity` is interrupted, not failed. Resume the same conversation by sending `continue`: in T3 Code, `t3_thread_send` to its `childThreadId` (resuming an interrupted turn is not a new review round); for a native Codex subagent, its follow-up control. Start a fresh bounded replacement only when the runtime rejects that resume. Report failure only after two supported retry attempts fail.
- When a worker runs through OpenCode and the user names no model, use the target OpenCode's configured default model and variant: read them from that OpenCode (for example `opencode debug config`) and pass them explicitly, because an omitted model may inherit the parent's. Naming OpenCode selects the runtime, not a model, so do not pick one from a catalog search.
- Before delegating for Compound Engineering (`ce-*`), `ce-bakeoff` (including `big`), or multi-model work, read `~/.agents/models.md` and `~/.agents/models.json` if present (key-by-key precedence: `<repo-root>/.x9-models.json` > `.x9-cto.json` > `~/.agents/models.json`). Explicit model, effort, or runtime choices in the prompt win.
