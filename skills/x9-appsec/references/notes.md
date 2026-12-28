# Project notes

Security notes let later runs reuse mapped trust boundaries, deployment facts, and owner decisions without re-asking settled questions.

## Consent and disclosure boundary

- **Read-only default:** read relevant existing notes when the project already maintains them. An audit or review request alone does not authorize creating or editing notes files, even when a register already exists—deliver the report and proposed register updates in chat.
- **When to write:** create or update `docs/security/` notes only when the user asks for persistent tracking or agrees to an offer (offer on pre-release audits, not on routine PR reviews). A verified fix of a tracked `SEC-<n>` row may update that row; ordinary development adds no report (without write consent, name the fixed `SEC-<n>` ID and verification check in the reply). When creating Markdown notes, follow the repository's document-metadata rules (e.g., OKF headers if configured).
- **Public or published repos (AppSec-specific):** open findings tell an attacker where to look, so unlike other engineering skills, never write open security findings to tracked files in a public, unknown-visibility, or published-docs repo without explicit owner direction—ask where to keep them first, proposing `docs/security/` excluded via `git rev-parse --git-path info/exclude` (stays local without a committed ignore rule; lost with that working copy).
- **Redaction and non-inheritance:** keep credential values, tokens, personal data, and working exploit payloads out of notes (describe them instead). Record any active-testing authorization (target, environment, limits, grantor) as history only—it never authorizes a later run.

## Layout

Preserve any existing notes files already in the repository (`README.md`, `findings.md`, `audits/`). When creating notes:

- `findings.md` — register of findings/hypotheses plus a per-surface coverage table (surface, last disposition, date, commit).
- `README.md` (optional, when deployment facts exist) — actors, trust boundaries, externally managed controls and owners, owner-stated facts (labelled stated, with date and source), and known traps.
- `audits/YYYY-MM-DD.md` (optional, on full saved pre-release audits) — append-only dated snapshot (add a suffix for a second run that day; never edit prior reports). Do not duplicate narrow chat reviews into boilerplate files.

## Findings register

One row per finding or hypothesis: ID (`SEC-<n>`, assigned in order, never reused or renumbered), problem and affected resource, priority (`—` on `hypothesis` rows until confirmed), status, first seen, last checked, and the report or change that set it.

Statuses (common across `x9-*` audit registers, plus `hypothesis` for unconfirmed security leads awaiting live/runtime proof):

- `open` — confirmed finding, not fixed;
- `hypothesis` — unconfirmed lead, with the decisive missing fact;
- `fixed` — verified gone on current code or config (name the check);
- `accepted` — owner accepts risk (role/handle, reason, and review/expiry date); recheck on or after that date (confirmed remaining risk returns to `open` unless renewed; insufficient evidence keeps prior status/date and reports the missing check);
- `declined` — owner judged not a problem, with reason; do not raise again without new evidence;
- `obsolete` — the concerned code or setup no longer exists.

Match against rows of every status before assigning a new ID so returning findings reopen under their original ID.

## Reading and closing a run

- Before reviewing or fixing, read relevant entries in `findings.md` and `README.md` (and the latest report when comparing or needing deployment context). Treat recorded statuses and owner-stated facts as history; recheck before relying on them.
- For narrow reviews, compare only within the audited scope: leave untouched rows' statuses and last-checked dates intact, and do not dump unrelated IDs or "no previous report" boilerplate.
- On an approved update, recheck every `open`, `hypothesis`, and past-review `accepted` row in scope, update statuses/dates and coverage dispositions, add new rows, and—for full saved audits—open with what changed in scope since the previous report (noting commit and dirty state).

## AGENTS.md block

Do not pitch an `AGENTS.md` block on routine reviews. Offer or update the pointer block only when setting up persistent notes, when a concrete pointer gap exists, or when explicitly requested—and never edit `AGENTS.md` without permission. On authorized edits, replace only the text between markers (adjusting the path and noting if excluded from Git). If `AGENTS.md` is missing, offer creating it (optionally via `x9-agent-instructions` if available) rather than creating it unasked. If `CLAUDE.md` does not import or reference `AGENTS.md`, note that the block will not load automatically in Claude Code and offer adding `@AGENTS.md`.

```markdown
<!-- x9-appsec:start -->
## Security

Security notes for this repository live in `docs/security/`.

- Before changing authentication, authorization, handling of untrusted input, secrets, or deployment configuration, read `docs/security/README.md` (if present) and the `open`, `hypothesis`, and `accepted` rows of `docs/security/findings.md`.
- When a change fixes a finding there, set it to `fixed` and name the check.
<!-- x9-appsec:end -->
```
