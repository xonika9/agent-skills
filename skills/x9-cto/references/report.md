# Periodic CTO report

Produce a report on request in the owner's language. Explain what changed for
users, what still needs attention and which choices the CTO made independently.

## Period and evidence

Use the selected interval, otherwise start at the last recorded check time.
If none exists, cover the past 24 hours and say so. Give the check time and
time zone. Disclose gaps, including an unreadable prior timestamp.

Check live sources at report time. Use only those relevant to the project,
such as current artifacts, repository history, active work, CI results,
decision records or the running product. Compare the tested and delivered
revisions before reporting a change as available to users.

Separate changes during the interval from current state. Trace each material
claim to its source and flag conflicting records. Describe what could not be
checked and its effect on confidence. An unavailable source cannot establish
that nothing happened.

## What to include

Lead with the most consequential verified result and any urgent owner action.
Use only sections that apply.

- Keep active problems visible. Give impact, affected users if known, current
  mitigation, remaining risk and the next concrete action or decision.
  Distinguish accepted risks with their source from resolved issues.
- For work in progress, explain what already works, what remains unproven
  and what blocks the next milestone. Give dates only when supported.
- For material CTO decisions, give the reason, trade-off and reversal path.
  Distinguish provisional choices from accepted decisions.
- For finished work, state the observable improvement and evidence. Identify
  any difference between implementation, verification and release.
- Close with next priorities from the project's actual commitments and links
  the owner can use to inspect the evidence.

## Delivery

A chat message is sufficient. For an HTML report optionally use the
[page template](../assets/report-page.html). Localize labels and repeat or omit
sections as needed. Escape inserted text and use only verified safe links.
Remove unused placeholders. Keep important problems expanded.

Only after delivering a regular report with full interval coverage, update
the recorded check time if authorized at the project's designated location.
Leave it untouched for one-offs, custom periods or incomplete evidence.
