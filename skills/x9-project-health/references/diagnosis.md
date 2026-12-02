# Diagnosis and reality check

## Diagnosis

Run the bake-off on a defined brief: find and prove the current problems of the project, without solutions. Pin it to one commit and record that commit in `run.md`, so that every candidate and the judge see the same tree.

Candidate brief, beyond what `ce-bakeoff` supplies:

- Read-only: no edits, test runs only if they do not write to the tree or shared services, no live systems unless the profile lists a verified read-only route.
- No prior conclusions: candidates do not see earlier diagnoses, other candidates, or the coordinator's opinion. Give them the recurrence list from the previous run as areas to check, not as findings.
- Cover the whole project: code structure, tests and checks, delivery and process, documentation and rules, repository weight, operations, security, and cost. The installed domain skills may be used as methods; a full report from each is not required.
- For each problem: category, impact (`critical`, `high`, `medium`, or `low`), verified facts with source locations and numbers (a secret by its location and type, never its value), root cause, consequence, and a status of `PROVEN`, `PARTIALLY_PROVEN`, or `NOT_PROVEN`.
- No fixes, plans, or recommendations. They anchor the later design before the owner frame exists.

The judge compares candidates under neutral labels, re-checks disputed claims against the source, and chooses a base. The coordinator adds verified findings from the other candidates, then checks the remaining disputed claims against the source itself.

Write `diagnosis.md` in the run folder in the user's language: the base commit and method; the main diagnosis in a few sentences; the verified problem map; a separate list of refuted or stale claims with the reason; and the `NOT_PROVEN` items. Keep the judge verdict as `judge.md` and the candidate reports under `raw/`, unedited except for redacting any secret value.

## Reality check

Before the owner frame, check every claim that depends on live state through the read-only routes in the profile: server health, open features and signup, production settings, limits, backups, versions, and metrics. Use a separate read-only worker when the route lives in another repository or on another machine.

Mark each claim as confirmed live, documents only, or `NOT_PROVEN`. A document that contradicts the live system is itself a finding about stale documentation, not a live bug. A `NOT_PROVEN` that a read-only route could settle is checked, not repeated. Before stating that a runtime or tool behaves some way, check current documentation or configuration; a guess presented as fact to the owner costs a correction round.
