# CTO integration in AGENTS.md

Only configure on request. Read the current file and identify missing local
instructions that would change CTO action, such as a handoff route or scoped
grant. Link existing owners. Omit global procedure, secrets and live task state.
If nothing is missing, skip creation unless a skeleton was explicitly requested.

```markdown
<!-- x9-cto:start -->
## CTO
<!-- x9-cto:end -->
```

Place a new block after repository rules among the skill blocks. Update only
the marked body. Preserve local meaning, other blocks and all unrelated text.
Stop and report locations for nested, duplicate or unmatched markers.
When `AGENTS.md` is missing and creation authorized, use Repository mode of
`x9-agent-instructions` if available or propose a minimal file. Leave `CLAUDE.md`
alone, but if it does not import or reference `AGENTS.md`, note that the block
will not load automatically in Claude Code and offer adding `@AGENTS.md`. Verify the diff, read back the block, resolve local links and run the
required document checks. Report the actual path and unresolved sources.
