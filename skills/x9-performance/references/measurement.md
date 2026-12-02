# Measurement

Change one thing and decide whether to keep it. A worker runs the measurements and writes the raw numbers to a file outside the repository.

## Unit

One scenario with its conditions recorded: commit, build mode, machine, load (including any background load the run could not stop), cold or warm start, versions, data set, and for non-local data the account, environment, and deployed version. Timed runs carry no heavy profiler, tracer, or debugger; profile in a separate pass whose numbers are not compared. Separate lab measurements (controlled local, staging, or synthetic runs) from field data (aggregated production or real-user telemetry): a lab improvement does not prove field impact until field data accumulates, and when the metric is a live-user or production outcome, missing field data stays `NOT_PROVEN`. Never compare before and after across a compiler, runtime, or major dependency version boundary — rerun the baseline on the same toolchain. In a browser, one user action on a production build, read from a lightweight trace. On a server, percentiles over many requests in a run; report a percentile only with about 20 samples beyond it, together with the request count, duration, and unfinished requests.

## Keep rule

Alternate before and after runs under identical conditions, with the count fixed in advance: 5 per side, or 3 when the spread is at most half the minimum gain or the removed work visibly disappears from the trace. A count that does not vary between runs, such as bytes, queries, or tokens, needs one run per side.

- **Better:** every after-run beats every before-run, and the median improves by at least the minimum gain. Keep the change.
- **Not confirmed:** anything else. Revert, or declare a larger comparison in advance within the budget.

Measure guard metrics in the same runs; name any guard that could not be measured in the verdict, and let the owner decide. Stop a run that takes three times the baseline duration and count it as failed.

## Known waste

Before removing a sleep, poll, retry, or serial step, record why it exists and what condition it stood in for — a readiness signal, a notification, a completed write — and wait for that condition instead.

## Fake wins

Reject a gain that moves the cost to where the same person or system still pays it, hides work outside the measured window, or needed a test changed. Moving request-independent work earlier is legitimate under [locate](locate.md#time-of-one-operation).

A gain counts only when the runs show the work happened. Each run counts failed, rejected, and timed-out operations and checks the output, because a failing or skipped path is often faster than a working one. The measured work falls inside the window: the request reached the server, the rows were written, the result was used, not left in an unconsumed iterator, an unawaited promise, or a value the compiler can discard or precompute from constant inputs. A microbenchmark locates; the keep rule applies to the agreed metric. When comparing approaches or libraries, run each with production settings; a side held back by a naive default compares configurations, not implementations — tune it or call the comparison inconclusive. A gain larger than the change could give — beyond the lever's [bound](locate.md#time-of-one-operation) or the disk, network, or cores it runs on — measured something else; find what before keeping it. When lab and field data disagree, reconcile before deciding: field bad with lab good means the lab scenario missed real conditions (device, network, data scale, cache or auth state, concurrency) — do not dismiss the complaint; field good with lab bad means a synthetic or cold edge case is fragile — do not claim users are currently failing.

## Order of work

Check correctness before the metric. A change that adds or alters a derived copy — cache, search index, denormalized field — keeps every writer of the source in sync and backfills existing data where needed. Change one thing at a time. After a kept change, re-measure the whole scenario: the main cause moves. Record every attempt, including reverted ones, in the journal described in [notes](notes.md). After a substantial kept win, note whether a lightweight regression guard on the same metric (a deterministic budget check or alert) is worth proposing to the owner. Runs on a shared staging environment go one at a time, with rollback.

## Handing off to ce-optimize

When the target is code measured by a local command, several variants should be searched, and ce-optimize is installed, read its current spec schema and preparation contract. Before handing over, establish authority for its preparatory changes, including branches and commits; its later approval gate does not authorize earlier actions. If preparation conflicts with project rules or lacks authority, or the schema cannot express the guards, run the experiment here. Otherwise write a spec with the metric, guard metrics, minimum gain, serial execution when the metric is time, and the measurement harness in its immutable scope, then run ce-optimize with it. Afterwards, record its kept and reverted experiments in the journal.

## Done

Each attempt has a journal entry with its verdict, kept changes pass the project's checks, and what was not verified is named.
