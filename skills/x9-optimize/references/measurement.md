# Measurement and rollout

## Evidence for any comparison

Set the metric, endpoints, workload, minimum worthwhile gain, correctness and resource guards, sample plan and budget before comparing. For lab runs hold toolchain versions, build flags, data, machines, load and cache conditions constant. Record the commit, environment and unavoidable background load. Compare production-tuned configurations fairly. Profile separately from timed runs. Keep small samples in the reply. Store verbose profiles, traces and load outputs in private files outside the tracked tree.

Check that the timed work finished and produced the intended output. Count failures, rejections, parse errors and timeouts in task denominators. Report those rates beside success-only latency or cost. Verify requests reached the server, writes completed, iterators were consumed, promises awaited and optimizers or caches could not skip constant inputs. Reject gains from shifting cost beyond the window where the same user or system still pays it. For prepared resources, measure misses and readiness costs too.

A microbenchmark can locate waste. Judge the change on the agreed end-to-end metric and guards. Investigate gains beyond the critical-path share or physical limits before crediting them. When lab and field disagree, check device, data scale, network, cache, authentication and concurrency. A fragile synthetic case alone does not establish a live regression.

## Local comparison and bounded fixes

- Measure a browser action on a production build with a lightweight trace. For servers measure many requests per run, reporting counts, duration and unfinished requests. Apply the percentile sample floor below.
- For a bounded fix, collect 3–5 clean baseline runs, apply one change, then collect the same number under identical conditions. Discard warmup for steady-state comparisons and reset state for cold starts. One run per side suffices for deterministic counts such as bytes. Never extend a series just until it wins.
- Check correctness before timing and guards alongside the metric. Keep all writers of derived caches, indexes or denormalized fields in sync and account for backfills. A median gain must reach the chosen minimum and clear baseline noise with guards passing. For an unspecified threshold on a positive timing metric, a starting assumption is 10% with the baseline range as a noise floor. Report assumptions.
- For drift, gains close to noise or multiple hypotheses, use [paired experiments](experiment-loop.md) within scope. Declare a fresh comparison in advance. Leave inconclusive effects or unmeasured guards `NOT_PROVEN`. In a fix, revert only your own unsuccessful trial edits and remeasure the whole scenario after a keep. A measurement-only request ends with the comparison, without changes or rollback.

Report who benefits, before/after numbers and conditions, guard results, what was kept or reverted and remaining uncertainty. Propose a lightweight regression check for substantial wins if useful.

## Comparable live windows

Record both windows with exact timestamps and timezone, deployed versions, environment, source queries and counts. Start the after window only once the change is actually serving, excluding rollout warm-up. End each at the last fully ingested bucket, accounting for billing or export settlement lag.

- Match hours, traffic mix and job composition. For material mix shifts, stratify or normalize and show both raw and adjusted results. Report the exposed slice and system-wide metric separately with explicit denominators. Define exposure by a condition recorded identically before and after, independent of the outcome.
- Check ingest sampling, quotas, exclusions and filter keys. List concurrent releases, incidents, configuration and price changes. Without randomization, check an untouched comparable segment that does not share the affected resource. Matching shifts suggest an external cause. Mark attribution `NOT_PROVEN` when confounded.
- Require roughly 20 observations beyond a percentile (about 200 for p90 or 2,000 for p99). Label smaller samples insufficient. Avoid early wins from partial windows. Cut observation short only for confirmed guard regressions or with owner approval.

## Interpret live results

1. **Mechanism.** Did the targeted retry, spike, error signature or waste actually disappear? Diagnose a missing signal before moving on.
2. **Outcome.** Did the overall metric reach the preselected gain above normal variation? If only the mechanism improved, locate the next constraint. Post-hoc segment wins are hypotheses. Recommend removing verified neutral changes and stale flags.
3. **Guards.** Check correctness, errors, retries, tail latency, CPU and memory headroom, pressure events and spend. Sample model or heuristic output quality and validate judges against known good and bad human labels. Missing or noisy guards leave safety unproven.

## Safe rollout

Before changing shared infrastructure, heuristics, thresholds, concurrency or uncertain live behavior, select a concrete control such as shadow comparison, progressive ramp, bounded steps or a kill switch. Define a clean revert or flag flip that preserves persistent state. Separate irreversible migrations and purchases for owner decision after the usage baseline settles.

Agree on automatic rollback for hard harm such as corruption, crashes, OOM, error spikes or runaway spend. For noisy tails, pause and notify, requiring persistence across agreed buckets. Contain regressions first within authorization. After rollback verify live guards returned to baseline before continuing. If they do not recover, pause and escalate as an incident.
