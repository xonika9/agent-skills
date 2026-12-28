# Project notes

Read relevant existing measurement instructions, findings, decisions and journal entries. Recheck current numbers and reopen rejected approaches only with new evidence. Follow the project's existing location, including `docs/optimization/`. Preserve existing `README.md`, `journal.md`, reports and markers.

## Consent and scope

A read-only audit, diagnosis, or one-off check reports in chat by default—an audit request alone does not authorize creating or editing notes files, even when a register already exists (report proposed register changes in chat and write them when the user asks for tracking or agrees). A bounded fix alone never creates a notes folder. Create `docs/performance/` only when the owner requests persistent tracking or explicitly accepts it. Authorized campaigns or verified fixes of tracked entries may update the maintained register or journal within scope. When creating Markdown notes, follow the repository's document-metadata rules (e.g., OKF headers if configured).

- `findings.md` tracks one finding per stable `PERF-<n>` ID. Match across all statuses before assigning the next number. Never renumber or reuse IDs. Record location, impact and evidence, status, first seen, last checked and the supporting check or report. Statuses (common across `x9-*` audit registers, omitting `hypothesis` because performance findings require measurement, plus `superseded` for experiments replaced by a better variant): `open`, `fixed` (verified on current code), `accepted` (owner accepts tradeoff, with reason and review/expiry date where relevant), `declined`, `obsolete`, or `superseded` (link replacement). Reopen recurrences under the original ID.
- Compare only the audited scope. Leave untouched rows' dates and statuses intact. Distinguish newly detected issues from newly introduced regressions. On full audits, an optional `audits/YYYY-MM-DD.md` snapshot records scope, revision, measured conditions, changes since the prior audit and gaps. Preserve earlier snapshots. Avoid empty registers or boilerplate reports.
- Append one compact `journal.md` entry per completed wave or relevant tracked change. Include revision, conditions, before/after, guards, touched tests, rejected directions and what evidence would reopen them. Link campaign records and sanitized evidence where appropriate. Keep raw logs and per-attempt tables outside the tracked tree. Reserve `README.md` for reproducible measurement methods, invariants and pitfalls.

## Repository pointer

Offer or update a pointer only at persistent setup, on explicit request or for a concrete missing rule. Editing `AGENTS.md` requires permission. If absent, use the repository workflow of `x9-agent-instructions` when available and authorized, otherwise leave the pointer pending. Place a new block after project rules among existing skill blocks, adjusting paths to actual notes. For updates replace only the contents of the existing marker pair, including legacy `<!-- x9-performance:start -->` / `<!-- x9-performance:end -->`. Avoid duplicate blocks. If `CLAUDE.md` does not import or reference `AGENTS.md`, note that the block will not load automatically in Claude Code and offer adding `@AGENTS.md`.

```markdown
<!-- x9-optimize:start -->
## Performance

Consult relevant findings and measurement instructions in `docs/performance/` before tuning. Preserve the conditions protected by waits, retries and limits. Record measured outcomes and the evidence for closing tracked findings. Revisit rejected approaches only with new evidence.
<!-- x9-optimize:end -->
```
