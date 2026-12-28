# Project notes

Testing notes let later audits and multi-session pruning waves build on prior findings, declined decisions, and quarantine history without repeating settled work. Adopted rules and commands belong in `TESTING.md` (when requested), not here.

## Consent and read-only default

- **Read existing notes when present:** before an audit or pruning wave, read `docs/testing/findings.md` (or the repo's existing testing-notes path), `TESTING.md` if present, any active campaign folder when resuming, and the latest report only when comparing history. Treat recorded numbers and statuses as history; recheck before relying on them.
- **Read-only default:** a read-only project audit, test audit, or narrow question ("why is CI slow?") delivers its report in chat by default. An audit request alone does not authorize creating or editing notes files, even when `docs/testing/findings.md` already exists—report proposed row changes in chat and write them only when the user asks for tracking or agrees.
- **When to write:** create or update `docs/testing/` only when the user asks for persistent tracking or agrees to an offer. An authorized pruning wave or a verified fix of a tracked `TQ-<n>` row may update that row; ordinary test writing adds no report. When creating Markdown notes, follow the repository's document-metadata rules (e.g., OKF headers if configured).

## Layout

Preserve any existing notes files (`findings.md`, `audits/`, `campaigns/`) already in the repository. When creating or maintaining notes:

- `findings.md` — register of findings and the quarantine snapshot.
- `audits/YYYY-MM-DD.md` (optional, on saved full audits) — append-only dated report (suffix for a second run that day; never edit earlier reports). Do not duplicate narrow chat answers into boilerplate files.
- `campaigns/<subsystem>/` (optional, when multi-session subsystem pruning needs durable checkpoints) — baseline, owner partitions, unified contract map, and status.

Keep raw runner logs outside the repository; store only summaries and where raw output lived.

## Findings register

One row per finding: ID (`TQ-<n>`, assigned in order, never reused or renumbered), what is wrong and where, priority, status, first seen, last checked, and the report or change that set it.

Statuses (common across `x9-*` audit registers; `hypothesis` is omitted because test/CI findings are verified directly from code or run output):

- `open` — found and not fixed;
- `fixed` — verified gone on current code or config (name the check);
- `accepted` — owner accepts the risk or tradeoff (with reason and review/expiry date where relevant);
- `declined` — owner chose not to act, with reason; do not propose again without new evidence;
- `obsolete` — the concerned code or setup no longer exists.

Match against rows of every status before assigning a new ID so returning findings reopen under their original ID.

**Quarantine snapshot:** rebuild the full quarantine snapshot in `findings.md` (each quarantined test with owner, linked issue, and expiry) **only during a full quarantine inventory**. Narrow audits that did not inspect quarantine must leave the existing snapshot and its date untouched.

## Reading and closing a run

- For narrow audits, compare only within the audited scope: leave untouched rows' statuses and last-checked dates intact, and omit unrelated IDs or "no previous report" boilerplate.
- On an update to existing notes, recheck every `open` row in scope, update statuses/dates, add new rows, and—when saving a full `audits/YYYY-MM-DD.md` snapshot—include commit/dirty state, scope, what changed in scope since the previous report, and observed suite-health metrics with their source (marking unmeasured metrics as not measured).

## AGENTS.md block

Do not pitch an `AGENTS.md` block on routine reviews or narrow checks. Offer or update the pointer block only when setting up persistent notes, when a concrete pointer gap exists (such as adding `TESTING.md`), or when explicitly requested—and never edit `AGENTS.md` without permission. On authorized edits, replace only the text between markers (adjusting paths and omitting `TESTING.md` if absent). If `AGENTS.md` is missing, offer creating it (optionally via `x9-agent-instructions` if available) rather than creating it unasked. If `CLAUDE.md` does not import or reference `AGENTS.md`, note that the block will not load automatically in Claude Code and offer adding `@AGENTS.md`.

```markdown
<!-- x9-test-quality:start -->
## Testing

The testing rules for this repository are in `TESTING.md`; audit notes live in `docs/testing/`.

- Before changing the test setup, CI test stages, or quarantine, read `docs/testing/findings.md`; do not reintroduce a finding recorded as `fixed` or propose one recorded as `declined` without new evidence.
- When a change fixes a finding in `docs/testing/findings.md`, set it to `fixed` and name the check.
<!-- x9-test-quality:end -->
```
