# Diagnosis and audit

Define the symptom from the affected person's perspective, including start and end events, scenario, build, data scale and expected load. If the complaint is ambiguous, ask what action they take and what they see. Separate provider time and charges from the project's control over call count, ordering and payload.

## Start cheap

Check for error or retry storms and step changes aligned with recent deploys or configuration before profiling. Trace callers to an active path, accounting for upstream caching, batching, pagination and rate limits. Look for fixed sleeps, polling despite available notifications, repeated queries or queries inside loops, serialized independent work, development builds and costs growing with history or data size.

For a named problem, measure the largest plausible contributor first. Stop when its measured share explains the opportunity and the remaining uncertainty cannot change the decision. Otherwise build the breakdown below. Use temporary local instrumentation in a disposable copy for read-only work. Leave no diagnostic edits behind.

For a broad audit, map main user paths, startup, background jobs, the development loop, infrastructure and spend. Use the owner's priorities, otherwise start locally with the main user paths. Triage with 1–2 quick production-build runs per path. Reserve 3–5 repetitions under relevant cold and warm conditions for slow, resource-heavy or high-impact paths. Track memory and size where relevant. As rough interaction cues, 0.1 s feels instant, 1 s is noticeable and 10 s risks losing attention. Check current web thresholds before relying on them.

## Time of one operation

Measure from the side of whoever waits. If a server event precedes visible output, label the unobserved interval `NOT_PROVEN`. For streaming, SSE or WebSockets separate time to first byte and first useful output from stream lifetime. Check work before the first output, active CPU and memory per open stream, duplicate calls and post-response work delaying cleanup.

Build the critical path from traces or logs as non-overlapping segments. Include a segment only when the next event demonstrably waits for it (call path, log ordering or protocol). Instrument silent gaps. A lever can remove at most the wait it eliminates on the critical path, which may be smaller than the segment itself.

Move request-independent work into images, snapshots, pre-started instances, connection pools or warmed caches. Consider starting at first intent or binding prepared resources to requests late. Account for version, credentials, freshness and isolation before reuse. Keep errors and fallback responses out of the result cache. Measure the wait with and without a prepared result.

Nested virtualization and weak machines may exaggerate overhead. Fast developer hardware and loopback may hide it. Check on a production-like machine or state the direction of bias and leave the bound unproven. CPU throttling alone misses weak GPUs, limited memory, real networks and data scale.

## Under load

For independent arrivals, step up an open fixed arrival rate. For fixed user or worker populations, model that concurrency. A closed client slows down as latency rises, hiding overload and queue growth through coordinated omission. Use an open model to validate rate targets. Check generator headroom. Mix realistic operations and think times unless intentionally stressing one endpoint. Vary synthetic identities and keys to avoid artificial cache hits and single-row locks. Exclude warm-up and ramp-up from steady state.

At each step record latency, throughput and sample counts per operation so popular fast routes cannot mask slow critical ones. Inspect tail spread (`p99/p50`) and bimodality. Co-record CPU, memory, connection and worker pools and queue depth. Passing latency near saturation can hide a capacity cliff.

- Steadily rising latency suggests serialization or saturation. A large p99–p95 gap suggests intermittent stalls such as GC pauses or queue spikes. Falling throughput at higher load suggests contention or thrashing.
- Confirm a suspected limit by changing it and checking the predicted response. Use a sustained soak for gradual memory, pool or descriptor exhaustion. Remove work at the limit before adding capacity.
- Preflight the load script and encode failure thresholds. Delay early abort checks past warm-up. In spike-recovery tests continue through the recovery interval within safety limits to measure the return to baseline.

## Memory

Distinguish retained growth, transient peak and allocation churn. For retention, warm up, repeat one action N times, return to rest and compare snapshots. Report growth per repetition and retaining references, distinguishing bounded caches from leaks. For peaks, measure within one operation or batch where unbounded loads can cause OOM before rest. For churn, measure allocation rate and GC pressure during activity. Resting footprint can stay flat while CPU or tail latency spikes.

## CPU

Compare CPU time with wall time first. A CPU profile misses I/O, locks and scheduling waits. If waiting dominates, trace the critical path. Otherwise profile an optimized build under realistic load with debug symbols or source maps. Report missing symbols and obtain mappings before attributing opaque frames. Check call frequency before optimizing individual calls.

## Size and spend

Treat an explicit size limit as its own metric. Otherwise tie size to time or money.

Split the bill by service, route, job, idle or orphaned resources, transfer and model calls. Price input, cached input and output tokens separately using actual call volumes and current provider rates or the bill. Compute cost per unit of work such as a request or conversation. Show the idle-capacity price of faster responses.

Separate measured spend, forecast and realized savings. List prices may differ from negotiated or committed rates. Annualize only on request and keep currencies separate. Before recommending rightsizing, a new tier or a commitment, check history or a trial and include shifted fees such as retrieval, minimum retention and egress.

## Decide and report

For diagnosis, show the measured share, remaining guesses and the maximum plausible effect of each lever. If only the owner can capture missing evidence, supply a runnable query, command or capture checklist with known build, action and output details.

For an audit, rank actionable findings by impact and frequency against fix cost. Name the affected users or resources, location, evidence, confidence, a feasible fix and how to measure it. Verify purportedly unused resources have real impact and no late consumers before proposing removal. Separate local fixes from owner decisions about cost, lock-in, shared systems, core dependencies, user behavior or data formats. Identify meaningful gaps and what would settle them. If measured paths already meet targets without material waste, say so.

When fixes were also requested, close evidence gaps measurable within budget and take authorized items through [bounded comparison](measurement.md), largest payoff first. Defer only dependent items. Recheck the main paths after cumulative changes. Account for each scoped fix with before/after and guard results or the reason it was reverted, declined or left open. Pass the same scenario, metric and guards to any separate implementer.
