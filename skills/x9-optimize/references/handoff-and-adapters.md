# Handoff contracts and runtime adapters

Discover available capabilities live from the active environment before selecting an adapter. Never hardcode machine-specific paths or claim a route that is not present in the current runtime.

## Competing proposals

Run Stage 2 through the strongest available route on every iteration (unless explicitly waived by the owner). Pass one shared brief containing verified baseline numbers, primary source pointers, active hard constraints, protected invariants, explicit unknowns, and the rejected-ideas registry with reopen conditions. Keep the brief to problem and evidence — omit headquarters' preferred mechanism; to test one, assign it to a single candidate and keep at least one unguided:

1. **`ce-bakeoff` (preferred):** pass the shared brief and require the independent judge to verify decisive claims directly against real code and logs, not candidate summaries alone.
2. **Independent subagents (fallback when `ce-bakeoff` is unavailable):** dispatch at least two fresh read-only workers with the shared brief, then dispatch one separate blind verifier with access to the real codebase and telemetry to check every load-bearing claim and synthesize the strongest viable pack.
3. **Single-context analysis (last resort when no subagents exist):** produce at least two distinct candidate approaches and verify every claim against primary files and logs directly; mark the iteration `DEGRADED` because independent judging did not run.

Run a second tightening round only when Round 1 picks a broad direction whose implementation still leaves high-risk edge cases unresolved. Apply any mid-flight external constraint (code freeze, parallel-track ownership, policy limit) as a hard filter before finalizing the pack: route valid out-of-scope findings to their owning track, and surface any high-value exception to the owner separately with measured numbers rather than bundling it in.

## Execution handoff

Pick the highest available and authorized execution route:

1. **Dedicated orchestrator or implementation chat:** when the environment supports multi-chat orchestration (for example a CTO thread or dedicated worktree thread), send the spec, `pack_id`, priority, and any required post-merge step (such as enabling a shadow flag). Never re-send an already active `pack_id` without reconciling its live state first.
2. **Isolated coding subagent:** when no separate orchestrator chat exists, delegate implementation to one bounded coding worker in an isolated workspace/worktree with `approved-spec.md` as its sole contract.
3. **Manual handoff brief:** when no automated execution route exists, deliver `approved-spec.md` (and a single copyable prompt block if the user will paste it into another chat) so a person or external team can execute cleanly.

Shared handoff and acceptance rules for every route:

- Send the [active pack](campaign-state.md#iteration-files) by its recorded `pack_id` and `spec_path`. Verify the executor can read that revision in its workspace, otherwise include its exact text inline. Do not dispatch a superseded pack.
- Only one writer owns a given `pack_id` at a time. Before replacing a failed or abandoned writer, confirm the prior writer has stopped.
- Before starting the "after" observation clock, verify the actual diff, commit/deploy receipt, and test/verification evidence against the spec's scope, hard fence, and required verification — do not rely on the executor's summary or SHA alone — then confirm in live telemetry that the change is active (expected version or flag state served, each new micro-signal emitting).

## `approved-spec.md` domain contract

Before writing the first handoff spec in a session, load `x9-agent-instructions` (when installed) and apply its prompt-quality rubric rather than restating general prompt rules here. Every `approved-spec.md` carries these campaign-specific fields:

- **Identity:** `pack_id`, campaign slug, iteration number, base commit or release identifier, and owner approval reference.
- **Goal and expected micro-signals:** concrete target behavior and the observable micro-signals that will confirm each item worked, or note which bundled items share a signal and will be judged together.
- **Pack scope:** verified file paths, line ranges, config keys, or service boundaries for each approved item.
- **Hard fence:** active constraints and protected invariants from `campaign.md` that must stay untouched.
- **Rollout controls:** shadow/dry-run flags, progressive traffic ramps, kill-switches, bounded steps, or per-guard automatic rollback vs. notify triggers required to ship with the change.
- **Required verification and rollback:** concrete checks required before merge or deploy, plus the exact rollback procedure (`git revert` or flag flip).
- **Out-of-scope handoffs:** any valid finding intentionally excluded from this pack and where it was routed.

## Wake-up and scheduling

After dispatching a pack, establish how headquarters returns for Stage 5:

- **Scheduled wake-up:** when authorized and the host exposes a scheduling or timer tool (or an orchestrator chat can schedule a callback), keep at most one active bounded wake-up handle and record its ID in `campaign.md`. When delivery lands after dispatch, first schedule a short activation check; once live activation is confirmed, set the full-window wake-up matching the expected observation window (enough live traffic to reach the sample floor). Cancel any active scheduled wake-up handle when superseding a schedule, rolling back, or closing the campaign with a terminal status (`COMPLETE`, `PLATEAU`, `BLOCKED`).
- **Manual return:** when scheduling is unavailable or unauthorized, end the turn with the saved checkpoint in `campaign.md` and tell the owner the exact date/time or sample threshold to return with.

## Optional tracker integration

If the repository actively tracks work on a board or issue tracker (such as Trello, GitHub Issues, or Linear) and tracker updates are authorized:

- record each design verdict, owner approval, `pack_id`, before/after measurement verdict, and next wake-up on the campaign's tracking card;
- update the tracker only after `campaign.md` reflects verified reality.

When no external tracker is used, `campaign.md` is the sole campaign record.
