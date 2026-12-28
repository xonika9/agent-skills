# Broad reviews, pre-release audits, and delegation

Use this reference for **Pre-release audits**, broad multi-surface **Reviews**, local scanner runs, active-testing plans, and optional subagent delegation. All universal invariants and the [confirmation bar](../SKILL.md#confirmation-bar) in `SKILL.md` still apply.

## Pre-release audit workflow

1. Read relevant existing [security notes](notes.md) if the repository maintains them, treating recorded statuses and owner-stated facts as history to verify when a decision depends on them.
2. Expand across every applicable lens in [trust surfaces](trust-surfaces.md) that the project exposes; skip surfaces without a corresponding feature.
3. Ask only for missing deployment facts that could change a decision while continuing independent source review.
4. Assign every applicable surface an evidence-backed disposition: `checked`, `checked (source only)`, `finding`, `hypothesis`, or `not covered`.
5. Record what source cannot establish (gateway policy, hosted identity settings, secret rotation, backups, live headers, audit log retention, alerting). An absent repo setting does not prove an absent deployed control, nor does a present one prove enforcement.

## Local scanners and coverage-gap accounting

- Keep dependency, SAST, and secret scans local with telemetry and cloud auto-configs disabled by default (for example `--metrics=off`) unless the user authorizes sending source or manifests externally.
- Do not install or run untrusted dependencies merely to complete an audit.
- Treat every scanner alert or pattern match as a lead until the affected version, reachable path, configuration, and compensating controls are confirmed.
- Treat an unavailable scanner or a zero-finding, partial, timed-out, or capped run as a coverage gap until you verify what was skipped (failed rulesets, oversized or unextracted files, manifest ranges checked without lockfile resolution) and report those gaps explicitly rather than calling an incomplete scan clean.

## Active-testing plans

When active testing is requested or needed to decide a hypothesis, but any required authorization boundary from [SKILL.md](../SKILL.md#universal-invariants) is missing:

1. Complete source review first to map the authorization model and highest-risk paths.
2. Deliver a bounded test plan specifying: exact target and environment, allowed paths and test accounts (including required cross-principal pairs), prohibited actions and data, rate/time limits, and stop conditions.
3. Wait for explicit authorization before sending attack traffic.

## Optional delegation and independent verification

Stay inline for **Development**, narrow **Reviews**, and small single-service repositories—no `DEGRADED` label is needed for focused inline work.

When a repository is large or spans many independent trust surfaces and the runtime supports subagents:

- **Auditor (read-only):** split applicable [trust surfaces](trust-surfaces.md) into disjoint read-only tracks with no fixed track quota. Briefs carry exact scope/commit, assigned surfaces, relevant existing `findings.md` rows to recheck without pre-judging, owner-stated deployment facts (marked stated), prohibition on edits/active traffic/external scanner uploads/nested delegation, and the untrusted-data fence. Return distilled candidate digests (`path:line`, actor/boundary, input-to-effect trace, missing/defeated control, conditions, scanner gaps, per-surface dispositions)—never raw scanner dumps or full file pastes. A failed, timed-out, or partial track never marks its surfaces `checked`; record them under coverage gaps.
- **Challenger (fresh read-only context):** when candidate findings are non-empty and touch high-risk boundaries (auth, authorization, secrets, tenant isolation, payments) or are contested—or when the user requests independent verification—send only candidate traces and exact scope (no persuasive narrative or priority labels). Skip Challenger on empty candidate lists unless independent coverage verification was explicitly requested. Challenger reads source, upstream middleware, defaults, callers, and any missing readable callees directly (rather than bouncing lookups back to an Auditor) and returns evidence first plus `CONFIRMED`, `HYPOTHESIS`, or `DISMISSED`.
- **Model routing:** when delegating, honor explicit user model requests or configured `x9_appsec_auditor_*` and `x9_appsec_challenger_*` keys in `.x9-models.json`, `.x9-cto.json`, and `~/.agents/models.json` in that order (keeping Challenger on a distinct model from Auditor when two authorized models are configured); otherwise use native inherited subagents. Never silently substitute another model family if a user-requested route fails. Never include live secrets, tokens, or `.env` values in briefs. If independent verification could not run when warranted, note that factually as a limitation.

## Report format

For each **confirmed finding**, ordered by demonstrated impact and practical exploitability (deduplicating shared root causes across source review and active testing):

- **Problem and affected resource**
- **Evidence and conditions** (distinguishing observed facts from unknown deployed settings)
- **Possible harm**
- **Priority with reason** (and conditional assumptions or attacker non-capabilities)
- **Smallest effective fix at the trusted decision point** (preferring the shared enforcement helper/policy boundary; note sibling, bulk, RPC, or job entry points sharing the root cause and any second-order compatibility impact)
- **Verification** (check run or bounded way to verify)

Keep unverified claims in a separate **Hypotheses** section (without priority) stating the decisive missing fact and safe validation path.

Close with:

- **Coverage and untested areas** (per-surface dispositions and scanner/principal-pair gaps)
- **Checks run and results**
- **Residual risk**
- If earlier saved notes exist, open with **what changed in scope** since the last report (see [notes](notes.md)).
- **Pre-release audits only:** state whether the checked evidence supports release, what blocks it, and what remains an owner decision. Never label the whole system safe.
