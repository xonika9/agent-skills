# Diagnosis and reality check

## Diagnosis

Run the bake-off on a defined brief: find and prove the current problems of the project, without solutions. Pin it to one commit and record that commit in `run.md`, so that every candidate and the judge see the same tree.

Candidate brief, beyond what `ce-bakeoff` supplies:

- Read-only: no edits, test runs only if they do not write to the tree or shared services, no live systems unless the profile lists a verified read-only route.
- No prior conclusions: candidates do not see earlier diagnoses, other candidates, or the coordinator's opinion. Give them the recurrence list from the previous run as areas to check, not as findings.
- Cover the whole project: code structure, tests and checks (including silenced quality signals: lowered coverage thresholds, blanket lint/type suppressions, disabled tests, hollow verifier scripts that only print or exit `0`), delivery and process, documentation and rules, repository weight, operations, security, and cost. Orient on recent git history (high-churn files, reverts, concentrated fix chains) to focus on active pain rather than cold boilerplate; separate first-party code from vendored or generated trees, and treat paths excluded from a linter or coverage config as unmeasured, not clean. The installed domain skills may be used as methods; a full report from each is not required.
- For each problem: category, impact (`critical`, `high`, `medium`, or `low`), verified facts with source locations and numbers (a secret by its location and type, never its value — and for a leaked secret, note rotation and history/artifact exposure, since removing it from source does not revoke it), root cause, consequence, and a status of `PROVEN`, `PARTIALLY_PROVEN`, or `NOT_PROVEN`. Add a short "considered and cleared" list for patterns that look messy on the surface but are intentional and load-bearing, with source evidence.
- No fixes, plans, or recommendations. They anchor the later design before the owner frame exists.

The judge compares candidates under neutral labels, re-checks disputed claims against the source, and chooses a base. Deterministic tool outputs (failing builds or tests, verified exit codes, CVE version matches) need no debate — focus judge verification on interpretive claims, root causes, and reachability. When checking a cross-file finding, trace the full cited call or data path rather than a single file slice. Never silently drop a `critical` or `high` finding: confirm it, move it to refuted/stale with disproving evidence, or mark it `NOT_PROVEN`. The coordinator adds verified findings from the other candidates, then checks the remaining disputed claims against the source itself.

Write `diagnosis.md` in the run folder in the user's language: the base commit and method; the main diagnosis in a few sentences; the verified problem map; a separate list of refuted, stale, or considered-and-cleared claims with reasons; the `NOT_PROVEN` items; and an explicit coverage and uninspected-scope section (unavailable tools or read-only routes, skipped or sampled areas, or failed candidate passes). Keep the judge verdict as `judge.md` and the candidate reports under `raw/`, unedited except for redacting any secret value.

## Reality check

Before the owner frame, check every claim that depends on live state through the read-only routes in the profile: server health, open features and signup, production settings, limits, backups, versions, and metrics. Use a separate read-only worker when the route lives in another repository or on another machine.

Mark each claim as confirmed live, documents only, or `NOT_PROVEN`. An unavailable tool, unreachable environment, or failed worker is a coverage gap, never a clean check. A document that contradicts the live system is itself a finding about stale documentation, not a live bug. A `NOT_PROVEN` that a read-only route could settle is checked, not repeated. Before stating that a runtime or tool behaves some way, check current documentation or configuration; a guess presented as fact to the owner costs a correction round.
