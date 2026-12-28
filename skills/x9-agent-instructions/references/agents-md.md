# Agent-file contract

## What belongs here

Keep project-specific commands, non-obvious architecture boundaries, generated-file owners, dangerous side effects, branch or release constraints and evidence required after common changes. Source versions from manifests and CI. Read the relevant script or job before describing its coverage. Prefer a focused check where available and keep required full gates.

Drop derivable inventories and generic defaults when omission would leave decisions unchanged. Before dropping a duplicate, verify its owner loads for every affected entry point without personal setup. Preserve non-obvious rationale and explicit user overrides. If removing a required safeguard because a tool enforces it, verify that the live check actually catches that violation.

## Ownership and compatibility

Inspect symlinks on instruction files and their parents before following or writing them. Resolve the real owner. A target outside the repository is outside edit scope. Never write an import through a symlink to the canonical file. Replace a symlink only with explicit authorization, unlinking it before creating a regular file.

Preserve unrelated rules and project customizations. Use a full rewrite only when requested. Treat other skills' marked blocks as owned by those skills. An authorized refresh follows the owner's contract. For reordering, move a foreign block intact with its delimiters. See [rule blocks](rule-blocks.md) for this skill's markers and predecessors.

When normalization is authorized or required by the project, keep shared instructions in `AGENTS.md`. Merge unique `CLAUDE.md` rules first, resolving genuine runtime-only exceptions. Unless an exception applies, `CLAUDE.md` contains exactly `@AGENTS.md` plus one final newline. For an existing shim or alias, route substantive work to its real source and mention the routing.

Keep personal preferences out of shared files. Check `CLAUDE.local.md` for conflicts, broken commands and secrets without copying it into the repository. Flag filenames the runtime ignores and behavior hidden inside HTML comments, which runtimes may interpret differently.

## Policy placement

Use the same two questions for project and personal standing rules.

1. Must the rule affect behavior before any recognizable branch or tool trigger, including before opening sensitive files?
2. Could omission cause an unauthorized action, data loss, secret disclosure, budget violation or silent model substitution?

If either answer is yes, keep the invariant inline in the always-loaded file (**T0**). Otherwise move a branch-specific procedure only when skipping it elsewhere saves useful context.

- **T1** is a short pointer at the decision point. Name the observable trigger, path and reason. Use a plain path because `@` imports can load the full body eagerly. Require a fresh read after compaction and stop only dependent work if the file is missing or unreadable.
- **T2** is the conditional body in `.agents/policies/<topic>.md` for a project or `~/.agents/policies/<topic>.md` for personal use. Existing profiles may keep their canonical location. Keep policy modules outside auto-load directories. Give them YAML `when:` and `runtimes:` fields with the trigger and applicable list drawn from `[claude, codex, opencode, antigravity, pi]`. Separate moves from pruning so the original meaning remains traceable.

If a pointer is missed, sharpen its trigger first. Keep the procedure in one place. Check inbound references to moved files and headings, including sibling skills and README links.

## Module boundaries and loading

Use nested instructions for independent modules with distinct commands, ownership or constraints. For a few local rules use path-qualified lines in the root. Keep nested rules additive. Link from root with the relevant trigger because a root launch may miss nested files. Add a sibling `CLAUDE.md` shim when needed for Claude Code discovery and authorized. Check `AGENTS.override.md` for masked rules. A Claude-only path rule cannot own a cross-runtime requirement.

For compatibility or budget decisions see [harness loading](harness-loading.md) and [limits](harness-limits.json). Confirm volatile assumptions against the target runtime before relying on them. Personal overrides may hide truncation for teammates.

## Verification

Run `python3 <skill-directory>/scripts/check_globals.py --project <repo> --budget --pointers`. Use `--cwd <dir>` for a specific Codex launch chain. The script checks static paths and estimates loading. Verify that each affected runtime can reach the procedure under the intended trigger, including imports and overrides. Check the content behind each changed pointer. Report actual overflows or broken targets and include byte deltas when size motivated the change.

Check new instruction and policy files with `git check-ignore` in Git repositories. For normalization compare the shim byte-for-byte and verify that unique rules survived. For new files, full audits or affected blocks, run `python3 <skill-directory>/scripts/rule_blocks.py <repo>/AGENTS.md` if the file exists.
