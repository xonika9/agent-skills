# Measurement comparability and rollout controls

Live systems drift with traffic mix, time of day, deploys, and concurrent work. Treat every before/after claim as a hypothesis until window comparability and guardrails are verified.

## Comparable windows

Record both the **before** and **after** windows explicitly in `iter-<N>/measurement.md`:

- **Anchor the after window** strictly after the shipped change actually took effect (merge commit, restart, or deploy timestamp), excluding rollout warm-up or transition noise.
- **Match workload conditions:** compare similar hours, traffic mix, or job composition whenever possible. When workload composition shifted sharply between windows (for example, a spike in heavy jobs or a seasonal traffic surge), normalize or stratify the comparison and report both raw and stratified figures.
- **Sample floor:** report a percentile only when ~20+ observations lie beyond it (for example `p90` ≈ 200 samples, `p99` ≈ 2,000); otherwise label it `low-sample`. When volume is too small within the agreed wait budget, extend observation before deciding the next pack.
- **Confounders:** note concurrent merges, infra incidents, or config flips inside the window. If a confounder makes attribution impossible, mark the macro verdict `NOT_PROVEN` and isolate before drawing conclusions.

## Three-level before/after reading

Inspect all three levels together:

1. **Micro-signals (mechanism proof):** verify whether each individual change removed the exact waste, retry, latency spike, or error signature it targeted. If a micro-signal did not move, the fix did not land as intended — diagnose that before proposing new work.
2. **Macro target metric (outcome proof):** measure whether the user-facing or system-level target moved by at least the agreed minimum worthwhile gain.
   - When micro-signals confirm the shipped fixes worked yet the macro metric barely moved, the bottleneck has shifted elsewhere. Diagnose the *new* dominant constraint rather than over-tuning the already-fixed component.
3. **Guard metrics (safety proof):** check correctness, error/retry rates, tail latency, resource headroom (CPU, memory, OOM/pressure events), and cost.
   - Any material guard regression takes priority over further optimization: recommend rollback or containment first.

## Safe rollout controls

Require a concrete protection whenever an optimization touches shared infrastructure, heuristics, thresholds, concurrency limits, or unverified production behavior:

- **Shadow / dry-run mode:** log what the new rule *would* have done under live load before enabling enforcement, and compare shadow logs against guard metrics first.
- **Bounded step size:** change one concurrency slot, batch size, or threshold step at a time instead of jumping multiple levels at once.
- **Automatic rollback trigger:** pair higher utilization or tighter thresholds with an observable health signal (for example local memory pressure, error-rate spike, or timeout surge) that automatically falls back to the safe baseline.
- **Runtime kill-switch:** provide an environment variable or config toggle to disable a risky optimization instantly without waiting for a full code revert.
- **Clean revert path:** ensure every pack can be reverted cleanly (`git revert` or single flag flip) without corrupting persistent state.
