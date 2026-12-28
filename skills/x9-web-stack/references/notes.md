# Project notes

Stack notes let recurring audits reuse prior findings, declined decisions, and unchecked-area context without repeating settled recommendations. Deliberate template departures live in `docs/decisions/` (when created); notes link to them rather than restating them.

## Consent and read-only default

- **Read existing notes when present:** before an audit, read `docs/stack/findings.md` (or the repo's existing stack-notes path), `docs/stack/README.md` if present, `docs/decisions/` if present, and the latest report only when comparing history. Treat recorded statuses as history; recheck before relying on them.
- **Read-only default:** a read-only audit or narrow stack check delivers its report in chat by default. An audit request alone does not authorize creating or editing notes files, even when `docs/stack/findings.md` already exists—report proposed register changes in chat and write them only when the user asks for tracking or agrees. **Bootstrap does not create `docs/stack/`** — the scaffolded repo itself records the initial baseline.
- **When to write:** create or update `docs/stack/` only when the user asks for persistent tracking or agrees to an offer. A verified fix of a tracked `WS-<n>` row may update that row; writing fixes or updating the `AGENTS.md` block adds no audit report. When creating Markdown notes, follow the repository's document-metadata rules (e.g., OKF headers if configured).

## Layout

Preserve any existing notes files (`README.md`, `findings.md`, `audits/`) already in the repository. When creating or maintaining notes:

- `findings.md` — register of findings, described below.
- `README.md` (optional, when non-code context exists) — what cannot be read from source (e.g., no deploy access) and dated owner-stated facts. Keep findings out of it.
- `audits/YYYY-MM-DD.md` (optional, on saved full audits) — append-only dated report (suffix for a second run that day; never edit earlier reports). Do not duplicate narrow chat checks into boilerplate files.

## Findings register

One row per finding: ID (`WS-<n>`, assigned in order, never reused or renumbered), rule ID from [rules.md](rules.md), what is wrong and where, priority (`—` on `hypothesis` rows until confirmed), status, first seen, last checked, and the report or change that set it.

Statuses (common across `x9-*` audit registers, plus `hypothesis` for unconfirmed stack/runtime suspicions awaiting deploy or runtime proof):

- `open` — found and not fixed;
- `hypothesis` — unconfirmed suspicion, with the deciding fact;
- `fixed` — verified gone on current code or config (name the check);
- `accepted` — owner accepts the tradeoff or risk (with reason and review/expiry date where relevant);
- `declined` — owner chose not to act, with reason or decision record; do not propose again without new evidence;
- `obsolete` — the concerned code or setup no longer exists.

Match against rows of every status before assigning a new ID so returning findings reopen under their original ID.

## Reading and closing a run

- For narrow audits, compare only within the audited scope: leave untouched rows' statuses and last-checked dates intact, and omit unrelated IDs or "no previous report" boilerplate.
- On an update to existing notes, recheck every `open` and `hypothesis` row in scope, update statuses/dates, add new rows, and—when saving a full `audits/YYYY-MM-DD.md` snapshot—record date, commit/dirty state, scope, and what changed in scope since the previous report (including layer class changes).

## Pointer in the rules block

Do not automatically pitch `AGENTS.md` edits on every review. Only when persistent stack notes exist and the [rules block](agents-block.md) is being written or updated (or a concrete pointer gap is worth offering), include the opening line naming the notes path. Never edit `AGENTS.md` without permission.
