# Skill quality rubric

## Routing and ownership

- Match `name` to the folder. Lead `description` with the distinguishing user intent. Use a realistic positive request and a neighboring request that should skip the skill to check routing. Keep process detail in the body.
- Compare siblings in the authorized catalog or package. Extend an existing owner for the same intent. For adjacent intents, make the distinction clear on both sides without excluding a skill's own phases. Report conflicts outside edit scope. Merging or retiring skills needs the owner's decision.
- A new owner needs a distinct invocation path or independent consumer. Use directly linked files for shared material. Declare dependencies that a standalone installation needs. Personal instructions and repository defaults cannot replace them.
- Assume portability. State actual runtime restrictions in `description` and in any machine-readable onboarding contract. Keep platform mechanics in adapters. Recheck volatile tools, models and flags before relying on them.

## Workflow and context

- Start with one executor delivering the result directly. Every extra stage, role, report, schema, gate, restriction or check needs a failure it prevents or a decision, isolation or saving lost without it. Cut it when a capable model does the right thing anyway, narrow it when it blocks legitimate work, and merge duplicate guarantees. Keep required boundaries and consumers intact on every supported route. Explain when delegation pays off if used.
- Keep judgment in prose. Put fragile repeatable transformations in `scripts/` and invoke them with an interpreter such as `python3` or `bash`. Bound large results explicitly, save payloads to files and return actionable errors without credentials.
- Keep required rules beside the step they govern. Use conditional links for optional detail in `references/` and templates in `assets/`. Avoid eager `@` imports. Moving material saves context only on routes that can skip it.
- Check reachability from `SKILL.md` via links, commands or a known runtime loader. Verify dynamic dependencies manually. Exclude temporary state, placeholders and secrets.

## Authority and completion

- Distinguish inspection from authorized local edits and consequential actions needing approval. Preserve files, tabs, unrelated work and secrets. For security-sensitive generation, keep trust boundaries, required clarifications and critical warnings inline at the generating step.
- Name observable completion evidence such as a diff, rendered artifact, source trace, command result or reproduced behavior. Inspect that evidence directly.
- For fallible tools and loops, define when to stop or recover, such as a repeated cause or exhausted real budget. Distinguish unavailable evidence from failure and success.
