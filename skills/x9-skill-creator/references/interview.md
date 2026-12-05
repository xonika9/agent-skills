# Focused skill questions

Ask only for information that cannot be recovered from the request, existing skill, repository, or runtime. Ask the smallest sufficient set of questions; stop when the contract is implementable.

## Load-bearing questions

- Does a native runtime feature, project instruction file, or plain script already do the job, and does the scope hold one job?
- What real user phrases should trigger it, and what adjacent request should not?
- Which runtimes and canonical location?
- For each claimed runtime, is the skill `model-invoked` or `user-only`, and what real invocation path supports that choice?
- Does another skill consume it?
- What inputs and artifacts are in scope?
- What actions may change local or external state?
- Which step is deterministic enough to require a script?
- What exact evidence separates complete, degraded, and failed? (For subjective quality, ask for 2–3 real good and bad outputs with why each bad output fails.)
- Which existing skill already owns part of this contract, and what stays a link to it rather than a copy?
- Does this meet the [ownership boundary](quality-rubric.md#ownership-boundary-j)? If it does not, which existing owner or directly linked shared file serves the need?

## Distill a completed chat workflow

When the user asks to turn a workflow just performed in the conversation into a skill, skip the blank-slate interview:

1. Extract the steps, tools used, user corrections, and real inputs/outputs from the session history.
2. Check overlap against installed or repository skills before proposing a new owner.
3. Present the extracted draft contract and ask only about step-level rigidity, failure handling (ask vs. fallback vs. fail loudly), and non-triggers.

## Build from a repository or docs corpus

When distilling a skill from an external repository or documentation set:

- Run a bounded coverage pass against the source's top-level docs/API surface: include core concepts, primary APIs, main feature areas, and integration gotchas; exclude install boilerplate, changelogs, narrow edge cases, and baseline knowledge agents already have. Stop once no major surface lacks a reference.
- Record source provenance (URL or path plus commit SHA or snapshot date) in `metadata` so later audits can diff upstream changes instead of re-reading the entire source.
