# Skill patterns: bad → better

Use the principle, not the wording.

## Triggering

Bad: `description: Creates a skill, writes files, then validates.` Or sibling A excludes sibling B, while B does not exclude A.

Better: `description: Use when the user asks to create or audit an Agent Skill — «создай скилл», "audit skill". Do not use for ordinary code.` Partition siblings symmetrically on the real discriminator and verify exclusions do not block the skill's own workflow phases.

## Runtime

Bad: one body mixes `~/.claude/skills`, Codex metadata, and exact current CLI flags.

Better: shared method in `SKILL.md`; Claude/Codex mechanics in separate runtime adapters that require live verification for load-bearing details.

## Freedom

Bad: a prose agent computes byte offsets, or a bundled script dumps 50 KB of raw JSON to stdout and exits 1 with `"Request failed"`.

Better: a deterministic script owns byte-sensitive work, writes large payloads to a file, prints a short status plus output path, requires explicit `--limit`, and includes actionable API error text.

## Audit simplification

Bad: a simple read-only summarizer requires a plan, approval, two critics, and a status journal. The audit checks each step for clarity and reports no defects because the steps agree.

Better: unless an actual requirement needs those mechanisms, propose replacing them with a direct summary and source check. Name the removed stages and retain the required result and authority boundaries.

## Authority

Bad: "Research the topic and update the repository" when the user only asked for an answer.

Better: gathering and answering are authorized; persistent artifacts require an explicit request or a repository workflow already in scope.

## Preservation

Bad: `git checkout -- <file>` to remove an agent's unintended edit.

Better: inspect the diff and restore only the known generated change from a pre-edit snapshot or inverse patch.

## Context and freshness

Bad: model rankings, temporary experiment counters, and permanent method live together; or an MCP-backed skill immediately blocks when the MCP server is offline despite an equivalent CLI.

Better: durable method and minimal quickstarts in the skill, volatile routing behind live discovery, and a compact 1:1 MCP-to-CLI fallback table when a CLI alternative exists.

## Progressive disclosure

Bad: unlinked `references/advanced.md`, `@references/guide.md` force-loaded on activation, or the same rule copied into every runtime branch.

Better: the body uses normal Markdown links with clear load conditions; one canonical rule is referenced by thin adapters; security-critical warnings stay inline.

## Completion

Bad: "Make sure the migration worked."

Better: all required fields validate and pre/post body hashes, BOM, and line endings match.

## Behavioral evidence

Bad: lint exits 0, therefore the skill is declared effective.

Better: lint exits 0 and clean-context positive, near-miss, failure, authority, and completion assertions pass.

## Degradation

Bad: one of two critics fails, but the synthesis is presented as complete.

Better: return `DEGRADED`, name the missing route, and limit the conclusion accordingly.

## Clarity

Bad: an interview is mandatory even when the request fully specifies scope and output.

Better: ask only the questions whose answers cannot be recovered and materially change the implementation.
