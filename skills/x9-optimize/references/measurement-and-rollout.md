# Measurement comparability and rollout controls

Live systems drift with traffic mix, time of day, deploys, and concurrent work. Treat every before/after claim as a hypothesis until window comparability and guardrails are verified.

## Comparable windows

Record exact timestamps with timezone, deployed versions, source queries, sample counts and both windows in the comparison. For campaigns use `iter-<N>/measurement.md`. Standalone measurement ends with the comparison, caveats and recommendation. It does not schedule observations, ship changes or create campaign files.

- **Anchor the after window** strictly after the shipped change actually took effect (merge commit, restart, or deploy timestamp), excluding rollout warm-up or transition noise.
- **Complete buckets and noise band:** end both windows at the last fully ingested bucket (including billing or export settlement lag); treat a delta inside the measured baseline spread as noise rather than an effect.
- **Match workload conditions:** compare similar hours, traffic mix, or job composition whenever possible. When workload composition shifted sharply between windows (for example, a spike in heavy jobs or a seasonal traffic surge), normalize or stratify the comparison and report both raw and stratified figures.
- **Sample floor:** report a percentile only when ~20+ observations lie beyond it (for example `p90` ≈ 200 samples, `p99` ≈ 2,000); otherwise label it `low-sample`. In a campaign, extend observation once within the agreed wait budget if volume is too small. Do not call a win early just because an initial partial window looks favorable (peeking or warm-up bias); only confirmed guard regressions justify cutting an observation window short without explicit owner sign-off.
- **Confounders:** note concurrent merges, infra incidents, or config flips inside the window. If a confounder makes attribution impossible, mark the macro verdict `NOT_PROVEN` and isolate before drawing conclusions. Without a randomized split, check an untouched comparable segment that does not share the changed resource over the same windows — a matching shift points to an external cause. For spend metrics, a price or rate-card change counts as a confounder.
- **Telemetry completeness and filter validity:** verify that ingest sampling rates, quotas, exclusion rules, and query filter keys did not change between windows (a drop in errors or volume after a quota cap or silently dropped filter key is not a win).
- **Task-level denominators:** keep failures, timeouts, and rejections in task-level denominators; when a latency or cost metric covers successes only, report the failure/timeout rate beside it (fast rejections can make latency look better while reliability regresses).
- **Exposed slice vs. system-wide denominator:** when a pack targets a subset of traffic (one route, job class, or flagged cohort), report both the affected-slice delta and the overall macro delta with explicit denominators — neither dilute a real fix into global noise nor extrapolate a slice gain to 100% of traffic. Define the exposed slice by a condition recorded identically before the change, never by an outcome the change alters.

## Three-level before/after reading

Inspect all three levels together:

1. **Micro-signals (mechanism proof):** verify whether each individual change removed the exact waste, retry, latency spike, or error signature it targeted. If a micro-signal did not move, the fix did not land as intended — diagnose that before proposing new work.
2. **Macro target metric (outcome proof):** measure whether the user-facing or system-level target moved by at least the agreed minimum worthwhile gain.
   - When micro-signals confirm the shipped fixes worked yet the macro metric barely moved, the bottleneck has shifted elsewhere. Diagnose the *new* dominant constraint rather than over-tuning the already-fixed component.
   - **Sanity-check magnitude against physical limits:** if a pack removed a component accounting for ~10% of latency or cost yet the macro metric moved by 40%, treat the gain as suspect (confounder, warm-up, skipped work, or broken measurement) until explained.
   - **Neutral changes:** when a shipped change is verified as neutral (within noise on both micro-signals and the macro metric), recommend reverting or removing it rather than keeping dead complexity or stale rollout flags that pollute future baselines.
   - **Confirmatory vs. exploratory:** distinguish confirmatory results (pre-committed macro metric, micro-signals, and workload strata) from exploratory findings (post-hoc sub-segment wins or correlations spotted in logs); treat exploratory findings as hypotheses for the next iteration, never as proof of a macro win.
3. **Guard metrics (safety proof):** check correctness (for model or heuristic outputs, a sampled output-quality check rather than request success alone; when a model judge scores the sample, verify it against human labels on known-good and known-bad outputs before treating it as a guard), error/retry rates, tail latency, resource headroom (CPU, memory, OOM/pressure events), and cost.
   - Any material guard regression takes priority over further optimization: recommend rollback or containment first. After a rollback executes, verify in live telemetry that regressed guard metrics returned to baseline before starting Iteration N+1. If regressed guards do not recover after rollback, pause the campaign and escalate to the owner as an incident.
   - An under-sampled or noisy guard metric is not proof of safety — mark the iteration `NOT_PROVEN` or `DEGRADED` rather than treating missing signal as held.

## Safe rollout controls

Require a concrete protection whenever an optimization touches shared infrastructure, heuristics, thresholds, concurrency limits, or unverified production behavior:

- **Protections menu:** shadow/dry-run mode (compared against guard metrics before enforcing), progressive traffic ramp where routing or feature flags exist, bounded single-step changes (one concurrency slot, batch size, or threshold step at a time), or a runtime kill-switch for instant disable without a full code revert.
- **Automatic rollback trigger:** distinguish hard-harm guards (error rate, data corruption, crashes/OOM, runaway spend from token or retry storms → auto-rollback immediately) from noisy, high-variance guards (for example transient tail latency → pause/notify and require persistence across consecutive buckets before rolling back).
- **Clean revert path:** ensure every pack can be reverted cleanly (`git revert` or single flag flip) without corrupting persistent state. Present levers that cannot be reverted (such as commitment purchases or irreversible migrations) to the owner separately, after revertible iterations have settled the usage baseline.
