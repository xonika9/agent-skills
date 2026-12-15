# CI limits for dead code and duplication

Use the [inspection baseline](prune-audit.md) for the requested scope. In Ratchet mode change only the required local analyzer and CI configuration. Leave existing code intact. In Campaign mode apply these checks before cleanup and tighten affected limits after each verified wave, unless the owner excluded CI changes.

Use the repository's existing verification path. Confirm supported flags with the installed version and keep the same workspaces, entrypoints and exclusions in local and CI runs.

- For dead code, set an issue ceiling at the measured count, per workspace or production scope when appropriate. With Knip, check for `--max-issues` support. Keep stricter existing limits. A count ceiling only prevents net growth. If every new finding must fail, compare finding identities against the base revision.
- For cross-file clones, compare against a trusted base revision using a supported detector such as jscpd. Check that CI has the base available. Tune the minimum block length to ignore boilerplate without hiding repeated logic.
- Check lint coverage for unused imports and variables. Never silence existing findings by widening exclusions.

Verify the actual check on the baseline and demonstrate that exceeding the limit fails, using a temporary fixture or a tighter threshold outside the tracked configuration. If the tool, base or verification is unavailable, report exactly which protection remains unverified. Ask before adding dependencies or blocking checks outside the authorized scope. Do not publish, commit, push or merge without authority.

Report the mode, scope, [status](prune-audit.md#audit-result), before/after file and line counts by area, old and new limits, exclusions, commands with exit codes, and skipped checks with reasons.
