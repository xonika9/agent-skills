# The rules block in AGENTS.md

The block gives every agent working in the project the development rules it cannot recover from code or tooling, without depending on this skill being invoked. This skill owns only the content between `<!-- x9-web-stack:start -->` and `<!-- x9-web-stack:end -->`; everything outside the markers belongs to the repository.

## Format

```markdown
<!-- x9-web-stack:start -->
## Development rules

<one line: what the block covers and that project rules outside the block take precedence>
<only when stack notes exist: one line naming `findings.md` (e.g. `docs/stack/findings.md`), `docs/decisions/` if present, and setting fixed findings to `fixed` with the check>

### Before finishing
### Structure
### Data and access
### Database
### Never edit by hand
<!-- x9-web-stack:end -->
```

- Recommended outline: keep the headings above when applicable, omit empty headings, and add a focused heading (such as `Client` or `Dependencies`) if the project's unenforced rules need one.
- Keep the block concise (about 60 lines or fewer between markers): one imperative rule per bullet with real project paths and commands, adding a short reason clause only when it guides edge cases.

## Choosing rules

Start from [rules.md](rules.md). Include a rule only when all three hold:

1. It applies to this project now (the layer exists or the on-demand trigger has happened).
2. Nothing mechanical enforces it here (rules enforced by lint, types, tests, or CI stay out; an unenforced rule that should be automated is an audit finding, not a block line).
3. An agent would plausibly break it during ordinary work.

**Before finishing** always names the project's verified single verify command from its manifests (if none exists, report that instead of inventing one). For projects on a different stack, express chosen principles in that stack's terms and paths, omitting template-only mechanics.

## Writing and updating

- **No markers yet:** insert the block after the repository's own rules, alongside any other skills' marked blocks. If `AGENTS.md` does not exist yet (on bootstrap or an explicit rules-block request), create it cleanly with a one-line project summary and the block (optionally using `x9-agent-instructions` if installed for full repository context files; standalone creation without it is valid and not degraded). If `CLAUDE.md` does not import or reference `AGENTS.md`, note that the block will not load automatically in Claude Code and offer adding `@AGENTS.md`.
- **Existing markers:** replace only the content between the markers; never alter text outside them. If markers are ambiguous or malformed, stop and ask instead of guessing boundaries.
- **Project priority and conflicts:** project rules outside the block always take precedence. When generating the block, omit any pool rule already covered outside and never emit a rule that contradicts an explicit project rule. If an existing file already contains conflicting rules outside vs. inside the markers, report the conflict for the user without editing outside the markers.

## Done

The diff touches only the marked block (plus the insertion point or new `AGENTS.md` on first write), the block stays within budget, every listed command was verified (or explicitly labelled unverified), and every included rule passes the three inclusion tests above.
