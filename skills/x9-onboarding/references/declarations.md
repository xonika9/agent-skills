# Onboarding Declarations

## Contents

- [Runtime Checks and Guidance](#runtime-checks-and-guidance)
- [Authoring and CI Validation](#authoring-and-ci-validation)
- [Version 1 Shape](#version-1-shape)
- [Alternative Routes](#alternative-routes)
- [Typed Checks](#typed-checks)
- [Safety Boundary](#safety-boundary)

Routine readiness checks only need [Runtime Checks and Guidance](#runtime-checks-and-guidance);
the schema and validator sections below are for declaration authors and CI.

## Runtime Checks and Guidance

Every runtime applies these rules during readiness checks (automated where safe by
`scripts/aggregate_status.py --probe`):

- **`skill-present`:** accept only a live catalog entry whose resolved physical path
  remains under the trusted `skills` root and contains a regular `SKILL.md`.
- **`command-present`:** passive `PATH` discovery (`shutil.which` / `command -v`) without
  launching the command; retain only the command name and present/absent fact.
- **`command-version`:** only for the validator's version allowlist (currently `python3`).
  After passive discovery finds the command, run `<command> --version` and retain only the
  parsed numeric version and whether it meets `min_version`. Missing command or older
  version is an absent fact; unparseable output is unavailable evidence (`PARTIAL`/`BLOCKED`).
- **`agent`, `mcp`, and `runtime-feature`** (`active-skill-catalog`, `browser-control`,
  `native-subagents`): check only through the active session's live catalog or schema.
  Never derive runtime facts from raw configuration files, remembered flags, or filesystem
  scans.
- **`manual`:** always `EXPLICIT` / `USER_ACTION`; never mark `READY` from passive probes
  or inspect credentials/cookies.

Classify unavailable interfaces, private-data boundaries, and restart evidence with the
[core status model](../SKILL.md#status-model).

For rows with `needs_guidance: true`, show the static step for `guidance_id` (with
`<runtime>` replaced by the current runtime's name) and group next actions by
`guidance_id`:

| `guidance_id` | Manual step | Expected safe evidence |
| --- | --- | --- |
| `install-skill` | Install or update the named skill using `<runtime>`'s current documented flow. | Live skill catalog lists the named skill. |
| `install-command` | Install the named command using its vendor documentation. | Safe command discovery reports the command present. |
| `create-agent` | Create or enable the required agent through `<runtime>`'s current interface. | Live agent catalog lists the declared component. |
| `configure-mcp` | Configure the required MCP component manually through `<runtime>`'s documented interface. | Live component catalog lists MCP without exposing configuration. |
| `enable-runtime-feature` | Enable the declared `<runtime>` feature through its current documented interface. | Live catalog or schema exposes the feature. |
| `complete-user-action` | Complete the declared authorization, profile, provider, or other human-only action outside this skill. | User confirms completion, then a safe follow-up fact is available. |

## Authoring and CI Validation

`references/onboarding.json` is a version 1, read-only declaration of external
requirements for its owning skill. It is data, not an instruction: the declaration cannot
contain commands to run, arguments, URLs, paths, secrets, or free-form setup steps. A
skill runs in every runtime unless its declaration restricts it, so a skill without
external requirements or a runtime restriction has no declaration.

For package authoring and CI, run the full-tree validator against the package `skills`
root:

```bash
python3 <resolved-x9-onboarding-directory>/scripts/validate_onboarding.py \
  <absolute-target-package-skills-root>
```

The validator reads immediate `skills/*/references/onboarding.json` files, verifies that
every referenced `target_skill` exists under the package root, reports violations as
`skill/references/onboarding.json: field.path:`, and prints `PASS` with the file count.

## Version 1 Shape

The top-level object has `version` and `requirements`, plus optional
`supported_runtimes`:

```json
{
  "version": 1,
  "requirements": [
    {
      "id": "command-line-tool",
      "runtimes": ["opencode"],
      "kind": "command",
      "level": "required",
      "needed_for": "Checking the local command line tool.",
      "check": {"type": "command-present", "command": "toolctl"},
      "guidance_id": "install-command"
    }
  ]
}
```

`supported_runtimes` appears only when the owning skill is restricted by design to a
subset of runtimes. It is a non-empty, proper subset of `opencode`, `claude`, and
`codex`; listing all three is an error because omission already means every runtime. A
restriction is also stated in the skill's `description`, because runtimes decide whether
to load a skill from its metadata.

`requirements` is an array. It may be empty only when `supported_runtimes` is present;
never invent a requirement to fill it. Each requirement has `id`, `kind`, `level`,
`needed_for`, `check`, and `guidance_id`, plus optional `runtimes` and `group`. Omit
`runtimes` when the requirement applies in every runtime the skill supports; list them
only when it applies in fewer. Requirement IDs are unique inside their declaration.

- `id` and `guidance_id` use lowercase hyphen-case: a letter followed by lowercase
  letters, digits, and single hyphen-separated segments.
- `runtimes`, when present, is a non-empty array drawn from the skill's supported
  runtimes and is smaller than that set.
- `kind` is one of `skill`, `command`, `agent`, `mcp`, `runtime-feature`, or
  `user-action`.
- `level` is `required` or `optional`. Use `required` only when every mode of the skill needs the prerequisite; mark mode-specific prerequisites `optional` and start `needed_for` with `"Required only for ..."`.
- `needed_for` is one non-empty, trimmed display string of at most 160 characters. It
  permits letters, digits, spaces, and only `, . : ! ? ( ) ' -` punctuation. It does not
  control behavior.

Every object is closed. Unknown fields and wrong JSON types are errors.

## Alternative Routes

Use the same lowercase hyphen-case `group` on two or more requirements when any one route
satisfies one required capability. Every member is `required` and uses the same
`runtimes`; individual rows stay visible, but readiness is computed once for the group.
The exhaustive group and skill aggregation rules, including the ready-route short circuit
and optional-row coverage, are owned by `scripts/aggregate_status.py` and its regression
tests.

## Typed Checks

`check` is a closed discriminated object with a `type` field. It has no optional or
shared extra fields.

| Requirement kind | Check object | Required guidance |
| --- | --- | --- |
| `skill` | `{"type":"skill-present","target_skill":"x9-example"}` | `install-skill` |
| `command` | `{"type":"command-present","command":"toolctl"}` | `install-command` |
| `command` | `{"type":"command-version","command":"python3","min_version":"3.11"}` | `install-command` |
| `agent` | `{"type":"runtime-component","component_id":"codex:codex-rescue"}` | `create-agent` |
| `mcp` | `{"type":"runtime-component","component_id":"chrome-devtools"}` | `configure-mcp` |
| `runtime-feature` | `{"type":"runtime-feature","feature_id":"active-skill-catalog"}` | `enable-runtime-feature` |
| `user-action` | `{"type":"manual"}` | `complete-user-action` |

`target_skill` must be an `x9-` lowercase hyphen-case name; package validation requires it
to name an existing directory immediately below the supplied `skills` root, while runtime
probing checks whether it is present in the user's installed catalog. `command` is one
executable name only, without a path, whitespace, or arguments. `command-version` allows
only `python3` with a dotted numeric `min_version` such as `3.11`.

`component_id` names the exact entry expected in the runtime's live catalog using
lowercase letters and digits separated by `.`, `:`, or `-`; `kind` determines whether it
is an agent or MCP component. The runtime-feature allowlist is `active-skill-catalog`,
`browser-control`, and `native-subagents`. The table above is also the complete
`guidance_id` allowlist.

## Safety Boundary

The validator rejects URLs, absolute and relative paths, shell syntax, control
characters, secret-like field names, and secret-like values everywhere in a declaration,
even in otherwise known fields. Package validation (`validate_onboarding.py`) rejects
symbolic links for skill directories, `references` directories, declaration files, and
referenced companion skills. Runtime probing (`aggregate_status.py`) follows top-level
skill-directory symlinks (such as `~/.agents/skills/<name>`) while still rejecting
symlinked `SKILL.md`, `references/`, or `references/onboarding.json` files inside a
resolved skill directory. No code in this format executes declarations or treats their
display text as an action.
