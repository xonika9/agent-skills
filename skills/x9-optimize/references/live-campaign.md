# Live metric campaigns

## Scope and state

For metric selection, rank the strongest two or three bottlenecks by measured impact using telemetry, delivery or incident logs and relevant project notes. Use `x9-test-quality` if available for test or CI diagnosis. Stop with a recommendation when selection alone was requested. Otherwise settle one metric with the owner, its exact endpoints, unit, source and environment, guard metrics, minimum worthwhile gain, constraints and limits on iterations, spend and waiting.

Keep one durable campaign record in the agreed project or private evidence location. Follow [notes consent](notes.md) before creating repository files. Reuse existing campaigns including `docs/metric-loops/<slug>/`. For new persistent performance notes use `campaigns/<slug>/` under the notes folder. The coordinator maintains the record and reconciles authorized tracker updates afterward.

- `campaign.md` holds the metric contract and query, active constraints and freezes with sources, remaining budget, rejected ideas with evidence needed to reopen, and the next check with any scheduled handle. Track each approved pack by iteration, unique `pack_id`, approval reference, scope, active or superseded status, executor, shipped ref, windows, outcome and guards. Link the active spec when applicable.
- `iter-<N>/measurement.md` records exact windows, versions, source commands or queries, counts, signals per change, outcome and guard deltas, caveats and pointers to durable private evidence.
- For separate execution, freeze the approved scope in `iter-<N>/spec.md`. Suffix replacement specs only, preserving earlier approvals and linking successor IDs. Existing nested or flat `approved-spec.md` files stay at their recorded paths.

Version any owner-approved correction to the metric or query and recompute both windows. If old data cannot be recomputed, mark the break and reset cumulative comparisons and plateau counts.

## Resume and wake-ups

Before acting on a return, fork or scheduled wake-up, reconcile the recorded active pack, approval and spec identity with actual Git, review, release, flag, telemetry and tracker state. Ignore stale callbacks for closed or already processed work. Adopt in-flight delivery without duplicate dispatch. Resolve ambiguous identity, concurrent writers and new constraints before continuing. For failed delivery, confirm the earlier writer stopped before retrying the same scope or seeking approval for a replacement.

During observation check actual sample counts and elapsed time against the wait budget. With scheduling permission and host support, keep one bounded callback for activation or the next measurement. Record and retire it when replaced, rolled back or closed. Otherwise save the checkpoint and give the exact return time with timezone or sample condition.

## Choose and approve a change

Use [comparable windows and rollout controls](measurement.md#comparable-live-windows). Check target and guard queries against an independent count. Estimate normal variation from 2–3 unchanged comparable windows when possible, otherwise mark the estimate assumed. Reuse a verified after window as the next baseline only if still comparable. Show physical bounds when the goal looks unreachable.

When telemetry isolates a clear fix, propose it directly. For genuinely open or high-risk choices, or on request, compare independent proposals using `ce-bakeoff` when available or authorized read-only scouts and a separate verifier. Give them the same evidence, constraints, unknowns and rejected ideas without steering the mechanism. Judge against primary code and telemetry. If independence is unavailable, identify that limitation and compare feasible options directly unless independent review was required.

Present one recommended pack with exact targets, expected effect or upper bound, load and cost, trade-offs, verification, rollout protection, rollback triggers and path. Explain material alternatives. Obtain explicit owner approval for each pack before implementation or dispatch, distinguishing implementation, deployment, rollback and scheduling authority. Seek renewed approval for changed scope or risk.

## Execute and verify

Keep one writer per active pack. In a single-agent project the coordinator may implement the approved pack directly, retaining the approved scope and rollout terms in `campaign.md`. For team, multi-thread or explicitly separated work, use `x9-agent-instructions` when available before composing the handoff. Include ID, iteration, approval, base revision, affected paths or settings, protected invariants, expected signal per change, checks, rollout and rollback in the immutable spec. Send the recorded ID and exact accessible revision to one authorized executor, or deliver the spec to the owner for manual handoff.

Check the real diff and test evidence against the approval. Verify deployment receipt and actual activation (served version, flag state and signal emission) before starting the after window. Compare mechanism, overall outcome and guards. Address regressions first and verify recovery after rollback. For low volume extend observation once within budget. If still inconclusive, request a budget decision or stop with the missing evidence.

## Close or continue

Record the verified result once, explain the decisive numbers and caveats and name the next decision or checkpoint. Continue within budget while a worthwhile lever remains.

- `COMPLETE` requires the live goal on comparable load with guards holding and temporary diagnostics, neutral changes and obsolete rollout controls removed or assigned for cleanup.
- `PLATEAU` means two consecutive verified iterations improved their mechanism without a worthwhile overall gain, or remaining feasible gains fall below the agreed bar. Confounded or under-sampled windows do not count.
- `BLOCKED` means a freeze, missing data, persistent noise, dependency or exhausted budget prevents a supported conclusion. Name the unblocking condition and leave uncertain effects `NOT_PROVEN`.
