# Locate

Find where one named metric goes. Read and measure (directly or via a worker when isolating heavy profiler/log output helps), then produce a breakdown with evidence labels and the path to raw data.

## Start cheap

When logs or metrics exist, first check two fast confounders before deep profiling: error or retry storms (elevated failures, timeouts, or retries inflating latency, CPU, or spend) and sudden step-changes aligned with a recent deploy or config change. Then scan the code on the scenario's path for the waste listed in [audit](audit.md#what-counts-as-bad) and label it `code`. Then measure, biggest candidate first. Locating is done when the main cause's share of the metric is measured and the rest is labeled; build the full breakdown below only when no single cause explains the minimum gain.

## Time of one operation

Take start and end from the side of whoever waits. If the data ends earlier, such as at a server event rather than visible output, the missing stretch is a `NOT_PROVEN` segment. For streaming, SSE, WebSockets, or other intentionally long-lived operations, wall-clock duration alone is not a defect: separate time to first useful output from stream lifetime, and inspect avoidable pre-first-output work, active CPU or memory held per open stream, duplicate calls, or post-response work blocking cleanup.

Build the critical path from logs, traces, and browser traces as non-overlapping segments. A segment counts only with evidence that the next event waits for it — a code path, log ordering, or protocol; otherwise it is background and is not added. Close silent gaps with temporary timing marks. A lever's bound is the time it removes from the critical path, which can be less than the segment it shortens.

Work that does not depend on the request can move earlier: into an image or snapshot, pre-started instances, connection pools, warmed caches, a start on the first sign of intent, or binding a prepared resource to the request late. Name what makes the prepared result reusable — version, credentials, freshness, isolation — and do not cache errors or fallback results as the real result; measure the wait both when it is ready and when it is not.

Overhead that may belong to the test environment, such as nested virtualization or a weak machine, is checked on a production-like machine; without one, the bound is `NOT_PROVEN` with the direction in which it may be wrong. Apply the mirror guard on fast hardware: never conclude a path is fast enough solely from a fast developer machine or loopback — state the direction of bias, and note that CPU throttling alone does not model weak GPU, tight memory, or real network and data scale.

## Under load

Choose the load model from the real traffic: independent arrivals become a fixed arrival rate raised in steps; a fixed set of users or workers becomes that many concurrent clients. Never use a fixed-concurrency (closed) model to validate rate targets or overload behavior, because rising latency throttles the client (coordinated omission) and hides queue growth. Confirm the load generator is not the limit. Preserve a realistic mixed workload with think time unless stress-testing a single endpoint intentionally, exclude warm-up and ramp-up from the steady-state window, and use varied synthetic identities or keys per virtual user so one record does not create artificial cache hits or single-row lock contention.

Per step, record the end metric with its sample count scoped per route or operation (a high-volume fast route masks a slow critical one), inspect tail spread (`p99/p50`) and bimodal shapes rather than averages alone, and co-record target resource utilization (CPU, memory, connection or worker pools, queue depth) alongside latency — passing latency near saturation signals an imminent cliff. Use the curve shape as a hypothesis: latency rising steadily points to serialization or saturation, `p99 >> p95` points to intermittent stalls such as GC pauses or queue spikes, and falling throughput at higher load points to contention or thrashing. A saturated resource or a growing queue is a candidate until changing that limit changes the result as predicted; slow time-dependent degradation (memory, pool, or descriptor exhaustion) requires a sustained soak run. Remove work at the limit before adding capacity. Write thresholds into the load script so the run can fail, check the script before a full run, delay early abort evaluation past warm-up, and skip abort-on-fail during spike-recovery runs where returning to baseline is the measurement.

## Memory

Check three distinct failure modes: retained growth (warm up, repeat one action N times, return to rest, and compare snapshots; report growth per repetition and what holds the memory — a bounded cache is not a leak), transient peak footprint during a single operation or batch (such as unbounded loads that risk OOM before returning to rest), and allocation rate or GC pressure during active work (high allocation churn causing CPU or tail-latency spikes even when resting memory stays flat).

## CPU

Profile on a production or optimized build with debug symbols or source maps available under realistic load; if frames resolve only to minified or opaque addresses, report missing symbols and ask to enable them rather than guessing from unmapped frames. A CPU profile omits time blocked on I/O, locks, or scheduling; compare CPU time with wall time first, and if waiting dominates, go back to time of one operation. For a hot function, find why it is called so often before why each call is slow.

## Size

A size limit the owner names is a metric in itself. Without one, tie size to the time or money it costs.

## Money

Split the bill by source — service, route, job, idle or orphaned billable resources, data transfer, and model calls as calls × (input, cached-input, and output tokens × each price), with prices from the provider's current price list or the bill — and compute the cost per unit of work, such as a request or a conversation. Separate measured spend (from billing or usage data), list-price or snapshot forecast (note negotiated or committed rates may differ; annualize only when asked; report multiple currencies separately), and realized saving: never present a forecast as a realized saving, and judge rightsizing, tier, or commitment changes against utilization history or a trial and the fees they shift (retrieval, minimum retention, egress) before committing. When a speed-up costs money, such as idle capacity, show both sides.

## Done

The main cause's share of the metric is measured, the rest is labeled, and each proposed lever has a bound.
