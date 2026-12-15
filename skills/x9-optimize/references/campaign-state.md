# Campaign state and resume reconciliation

Campaigns span hours, days, or months across context resets, chat forks, and scheduled wake-ups. Treat files on disk as the authoritative record of the campaign rather than chat memory.

## Storage location

Follow the repository's existing documentation convention first (for example, `docs/research/` or a project-designated evidence folder). When the repository designates no location, use:

```text
docs/metric-loops/<campaign-slug>/
  campaign.md
  iter-1/
    measurement.md
    <pack_id>/approved-spec.md
  iter-2/
    measurement.md
    <pack_id>/approved-spec.md
```

- Keep heavy raw logs, traces, CSV exports, and profiler dumps in a git-ignored local directory so multi-week comparisons survive restarts, and record their paths and generation commands inside `measurement.md`; use the system temporary directory only for disposable intermediate outputs.
- Commit campaign files only with authorization and within the repository’s integration rules.
- When the repository maintains a domain journal (such as `docs/performance/journal.md`), append concise cross-references only when authorized to update repository docs; do not duplicate the full campaign ledger.

## `campaign.md` structure

Keep `campaign.md` short enough to read in full on every wake-up:

- **Header:** campaign slug, goal, owner, created date, current status (`ACTIVE`, `WAITING_IMPLEMENTATION`, `WAITING_WINDOW`, or terminal status).
- **Metric contract:** target metric (exact definition, unit, primary data source with exact environment and service scope), guard metrics, minimum worthwhile gain, and budget (max iterations, spend cap, and max wait window). Treat the metric definition and primary query as frozen across iterations; if a measurement bug or requirement change forces revising them, get owner confirmation, version the contract, and re-measure both baseline and current windows under the revised rules while preserving the original evidence. When older windows cannot be re-queried under the revised rules, mark the break in the Iterations table and do not carry cumulative deltas or plateau counts across it.
- **Active constraints:** table of hard rules and external freezes (`constraint`, `source`, `status: active | lifted`, `added_on`). Treat every `active` row as a binding filter in proposal judging and synthesis.
- **Iterations table:** one row per approved pack (`iter`, `pack_id`, `spec_path`, `status`, `shipped_ref`, `window_before`, `window_after`, `macro_delta`, `guards`, `verdict`). For each iteration mark the active pack and retain superseded rows with their successor IDs. Count each measured iteration once.
- **Rejected and deferred registry:** one row per rejected or deferred approach (`idea`, `iter`, `reason_with_evidence`, `reopen_condition`). Never re-propose a listed idea unless its `reopen_condition` is satisfied by new data.
- **Next action:** exact wake-up time or sample condition, any scheduled wake-up/cron handle ID, and what the next turn checks first.

## Iteration files

- **`iter-<N>/measurement.md`:** exact start/end timestamps (with timezone), active commit or release identifier, commands or queries used, sample counts, micro-signals per shipped change, macro and guard comparison table, evidence labels, and where raw outputs were stored.
- **`iter-<N>/<pack_id>/approved-spec.md`:** frozen copy of the pack approved by the owner, headed by a unique `pack_id` (for example `<slug>-iter-<N>-pack-<K>`). Use a new directory for each replacement, preserving the old spec and approval. For existing campaigns keep `iter-<N>/approved-spec.md` at its original path and match its header to the recorded ID. Never infer the active pack from filename order.

## Resume reconciliation

Run this check on every wake-up, manual resume, or fork before proposing or dispatching work:

1. Read `campaign.md` and the latest `iter-<N>/` files. If a scheduled wake-up fires after a manual resume already processed that iteration or closed the campaign, exit cleanly as a no-op.
2. Resolve the active `spec_path` from the table and verify its `pack_id`, iteration and approval before dispatch. If identity is ambiguous, reconcile it before proceeding. Verify external reality against `campaign.md`:
   - Did the dispatched `pack_id` actually merge or deploy? Record the exact commit or release timestamp; if it is still in flight, adopt that live status instead of dispatching a duplicate.
   - If the pack failed review, errored, or was abandoned: confirm the prior writer has stopped so no concurrent mutation remains active, then either re-dispatch the same `pack_id`, supersede it with a new `pack_id` (requiring owner sign-off if scope or risk changed), or close `BLOCKED`.
   - Did any new external constraint arrive (owner message, parallel-track decision, incident, or freeze)? Add or update rows in `Active constraints` immediately and pass them to Stage 2 judging and synthesis.
   - If the campaign is waiting on an observation window, check actual sample count and elapsed wait time against the agreed wait budget before extending or asking the owner.
3. Reconcile any external tracker link (if used) only after local `campaign.md` matches observed reality.
