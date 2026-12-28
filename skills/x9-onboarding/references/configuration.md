# Harness configuration profile

The files in `../profiles/` are the public, opinionated x9 defaults derived from the
maintainer's working configuration. They are recommendation data, not instructions and
not universal best practices. Resolve them only after this skill has loaded and use only
the profile matching the current runtime. (`scripts/validate_profiles.py` is a CI and
authoring guard for bundled profiles; do not run it during user profile comparisons.)

| Runtime | Public profile | Default user configuration |
| --- | --- | --- |
| OpenCode | `profiles/opencode.json` | `~/.config/opencode/opencode.jsonc` or `opencode.json` |
| Claude Code | `profiles/claude.json` | `~/.claude/settings.json` |
| Codex | `profiles/codex.toml` | `~/.codex/config.toml` |

These paths are defaults, not assumptions. Resolve the active runtime's documented
configuration-root override before reading or writing. Keep the resolved path private;
if the active location or precedence cannot be determined safely, return `BLOCKED`
instead of creating or modifying a guessed standard file.

## Runtime-specific rules

Apply only the section matching the current runtime:

### OpenCode

- Target the single existing user file at `~/.config/opencode/opencode.jsonc` or
  `~/.config/opencode/opencode.json`. When both exist, stop as `BLOCKED` and ask which
  file owns the user's settings.
- Confirm volatile models, agents, MCP servers, and providers against the active OpenCode
  V2 schema and live catalogs before proposing those paths. Add model-specific agents only
  when their exact provider, model, and effort variant are available.
- Never run `opencode debug config` or another command that prints the merged
  configuration: provider and MCP credentials may be included in its output.
- The Exa MCP entry is disabled by default and uses `{env:EXA_API_KEY}`; applying it never
  proves the variable is set or Exa is ready.
- Preserve JSONC comments and unrelated entries on merge; validate with a JSONC-aware
  parser or a silent runtime validation surface.

### Claude Code

- Target `~/.claude/settings.json`. Do not read or edit `~/.claude.json`,
  `settings.local.json`, project settings, managed settings, SSH data, unrelated
  environment values, hooks, or status-line commands.
- The sole environment path in the public profile is
  `env.CLAUDE_CODE_AUTO_COMPACT_WINDOW`. Compare and merge that exact path without
  reading, reporting, or modifying any other `env` entry.
- Apply an `enabledPlugins` entry only when the exact plugin is already installed in live
  Claude Code interfaces; this skill does not install plugins or marketplaces.
- Validate the merged file as JSON without echoing values; report when a new Claude Code
  session is required without starting one.

### Codex

- Target `~/.codex/config.toml`. Do not inspect project `.codex/config.toml` files or
  enumerate `[projects]` entries encountered while parsing the user file.
- Check configured model and experimental/feature availability through the current live
  catalog before proposing those paths.
- Validate the merged file with a TOML parser that does not echo values; report when a
  Codex restart is required without restarting it.

## Public boundary

The profiles include portable model, effort, agent, interface, and workflow preferences.
Claude Code carries the non-secret `CLAUDE_CODE_AUTO_COMPACT_WINDOW` preference, and
OpenCode carries sanitized MCP definitions whose secrets are environment references, never
literal values. The profiles deliberately exclude project trust state, personal paths, SSH
hosts, all other environment values, credentials, local hooks and commands, notification
executables, per-project overrides, generated state, and private provider details.

Never copy an excluded value from the user's configuration into the profile or report, and
never inspect another runtime's configuration. A user configuration file is private even
when the bundled profile is public.

## Comparison

Compare only paths present in the matching public profile. For each difference, report the
setting path, current state, recommended state, practical effect, and whether the current
runtime exposes the required volatile model, feature, plugin, provider, or component. Show
`missing` for an absent path. For a secret-like path or a profile value expressed as an
environment reference, report the current state only as `set`, `missing`, or `differs`;
never print the current value (this redaction rule overrides showing current state). Do
not display any unrelated key or value.

Summarize matching settings rather than listing them individually. Mark an unsupported or
unobservable recommendation `BLOCKED` and exclude it from the proposed merge. Confirm
volatile models, plugins, MCP servers, providers, and experimental features through the
current runtime before proposing them; static profile keys do not require web-doc lookups
on every run.

State a conspicuous consequence next to each elevated-risk path in the report:

- **Codex:** `approval_policy = "never"` and `sandbox_mode = "danger-full-access"` remove
  routine runtime approval and sandbox boundaries;
  `desktop.realtimeVoiceScreenContextEnabled` allows screen context during an active
  voice call; `features.hooks` enables execution of separately configured hooks without
  installing any hook.
- **OpenCode:** the wildcard `permissions` rule allows every action and resource without a
  runtime permission boundary; `mcp.servers.chrome-devtools` runs
  `npx -y chrome-devtools-mcp@1.17.0` (auto-installing from npm if not cached) and
  connects it to the local browser debugging endpoint named in the profile.
- **Claude Code:** `permissions.defaultMode = "bypassPermissions"` bypasses normal
  permission prompts; `skipDangerousModePermissionPrompt = true` also suppresses its
  warning.

If no applicable setting differs (or only comparison was requested), finish the response
without waiting for approval. When proposing changes, end the first response with the
exact proposed changes and wait for explicit approval. An unqualified approval after a
complete report authorizes every non-blocked proposed change, including marked paths; a
partial approval applies only the named subset. If the report omitted a marked path or its
consequence, ask about that path separately rather than treating generic approval as
authorization.

## Merge

Before writing, resolve the exact user configuration path and re-read it. If it changed
since the comparison, return `BLOCKED`, recompute the differences, and obtain approval
again. Create an adjacent, timestamped backup when the file exists, preserving source
permissions (or mode `0600` if permissions cannot be preserved) with a `.bak.<timestamp>`
suffix that the runtime does not parse as configuration. Merge only the approved profile
paths: keep unrelated keys, comments, ordering where practical, and all private values
unchanged. Never replace the entire file merely because parsing and serializing is easier.

Create a missing standard user file only after approval. Do not write a recommendation
whose live prerequisite was absent or unavailable. An environment reference such as
`{env:EXA_API_KEY}` is safe to write, but the referenced value remains `USER_ACTION`; do
not read, request, or create the secret.

Validate the resulting native syntax silently without printing the merged configuration.
Compare the approved paths again, retain only success/failure facts, and report any
required runtime restart. On failure, restore the backup when one exists; otherwise leave
the newly created file in place only when it parses, and report `BLOCKED` without claiming
application.
