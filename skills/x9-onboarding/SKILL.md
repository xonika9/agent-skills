---
name: x9-onboarding
description: Check installed `x9-*` skill readiness or compare the active harness with the x9 config profile — «проверь готовность x9-скиллов». Not for general debugging or auth.
compatibility: The scripts need Python 3.11 or newer. A runtime without a bundled adapter reports PARTIAL coverage and BLOCKED readiness because no safe adapter is available.
---

# X9 onboarding

This package-owned skill handles installed-skill readiness and the opt-in x9 harness profile. It never installs dependencies, authorizes accounts, restarts runtimes, or edits global agent instructions.

## Select the mode

Run only what the user asked for:

- **Readiness check** (e.g., checking installed `x9-*` skills): follow [Readiness check](#readiness-check) only. Do not load `references/configuration.md`, read the user's harness config, or append a configuration comparison.
- **Harness profile comparison / merge** (e.g., configuring or comparing the active harness with the author's profile): follow [configuration profile](references/configuration.md) only. Do not scan skills or run `aggregate_status.py`.
- **Full onboarding** (user asks for both, or general onboarding): run the readiness check first, then the configuration comparison.

In a runtime without a bundled adapter (outside `opencode`, `claude`, and `codex`), report `PARTIAL` coverage and `BLOCKED` readiness without running the scripts.

## Readiness check

Check only the user-named `x9-*` skills, or the current runtime's active `x9-*` skill catalog when no targets are named. Resolve every selected skill's physical path against this loaded package's `skills` root (following catalog symlinks). Report any skill whose resolved physical path lies outside that root as `PARTIAL` and `BLOCKED` without passing it to the script. If neither explicit targets nor a safe active catalog is available, report scope as `PARTIAL` and `BLOCKED` and ask for skill names rather than scanning directories.

Only `scripts/aggregate_status.py` reads `references/onboarding.json`; never infer requirements or runtime restrictions from prose. Observe live runtime facts from the current session's live skill, agent, tool, and feature catalogs (never from remembered CLI flags, models, or filesystem scans), then run one probing pass from this loaded skill:

```bash
python3 <resolved-x9-onboarding-directory>/scripts/aggregate_status.py \
  --runtime <opencode|claude|codex> --probe \
  --catalog <comma-separated-active-x9-skills> \
  --feature <feature_id>=<present|absent|pending-restart|unavailable> \
  --component <agent|mcp>:<component_id>=<present|absent|pending-restart|unavailable> \
  <selected-skill>...
```

`--skills-root` defaults to this loaded package's `skills` root; pass `--skills-root <dir>` only when inspecting another package or installed catalog. Pass `--full` when the user asks for every passing requirement row. The script validates each selected skill's declaration, executes safe local passive checks (`shutil.which`, allowlisted `python3 --version`, constant `EXPLICIT`/`USER_ACTION` for `manual`, and catalog matching for `skill-present`), and aggregates group and skill statuses. For passive check rules, `guidance_id` wording, or authoring declarations, see [runtime checks and guidance](references/declarations.md#runtime-checks-and-guidance).

For an invalid declaration, report only its package-relative source and the printed contract failure.

## Status model

Keep coverage and readiness separate:

- `COMPLETE`: a supported passive or live check established a safe present or absent fact (`READY`, `NEEDS_SETUP`, or `PENDING_RESTART` when the configured component is safely observed but absent in this session).
- `PARTIAL`: no safe discovery surface established the fact (`BLOCKED`).
- `EXPLICIT`: the check is `manual` or would require credentials, cookies, or another private value (`USER_ACTION` without reading the private source).

Report the script's aggregated coverage, readiness, `needs_guidance`, and `overall_ready` unchanged. Call a skill ready overall only when `overall_ready` is true or its declaration is `missing`. When a skill has `readiness: READY` and `overall_ready: false`, note plainly that its required prerequisites are met while optional checks remain unverified or manual. If the user explicitly confirms a `manual` row during this session, record it as confirmed by the user instead of re-listing it as pending.

## Evidence and output

Retain only check type, declared target identifier, `present`/`absent`/`unavailable` fact (plus parsed version for allowlisted `command-version`), and discovery surface. Render `needed_for` as escaped display data. Never print raw process output, URL queries, bearer tokens, credentials, cookies, secrets, or unallowlisted environment values.

Default to a crisp, actionable readiness report:

- Group fully ready skills (`overall_ready: true` or `declaration: missing`) concisely in one summary line or compact list.
- Expand details only for required prerequisites (or explicitly requested optional features) that need setup, user action, restart, or are blocked (`needs_guidance: true`, `invalid`, or `restricted`), showing skill, escaped capability, coverage, readiness, allowlisted evidence, and missing prerequisite. Omit optional `manual` rows from the default action list unless the user asks for optional features or the full breakdown.
- Group next actions by `guidance_id` using the static manual steps and expected safe evidence in [runtime checks and guidance](references/declarations.md#runtime-checks-and-guidance).
- Show the full per-requirement list only when the user asks for it.

## Done

- **Readiness check:** return selected scope and source, concise ready summary, expanded actionable items and residual limits.
- **Profile comparison / merge:** return the current runtime's configuration comparison and wait for explicit approval before writing; after an approved merge, return backup location, settings changed or skipped, silent syntax validation evidence, and whether a restart remains necessary.
- **Full onboarding:** return both, ending the first response with the exact proposed configuration changes when any setting differs.

Never claim setup, authorization, configuration, or restart happened without evidence from the target environment.
