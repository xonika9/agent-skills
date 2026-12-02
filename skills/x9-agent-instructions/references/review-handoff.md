# Review handoff

On the report-only first pass, return:

1. A concise list of retained changes labeled `C1`, `C2`, and so on.
2. `Why these changes help`, with one matching entry for every retained change.
3. The smallest complete proposed diff that resolves the retained changes and preserves the artifact's intent, with its net line change; justify net growth in `Why these changes help`.
4. What was and was not verified.

For findings about pauses, permission requests, unfinished work, or divergence from user intent, cite the target file and exact rule. Distinguish observed behavior from predicted risk, and explicit requirements from the reviewer's interpretation.

Keep each explanation short and lead with the practical improvement rather than repeating the finding or diff; add the material cost or trade-off when the change affects dependencies, compatibility, authority, runtime behavior, or scope. Omit the section when there are no retained changes.

When edits were already authorized, replace the proposed diff with the actual diff, changed-file summary, and validation evidence. Do not imply that a report-only recommendation was applied.
