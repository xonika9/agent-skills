# Global instruction files

Personal files may exist at `~/.config/opencode/AGENTS.md`, `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.pi/agent/AGENTS.md` and `~/.gemini/AGENTS.md` (Antigravity). Discover the installed subset. Do not create missing runtimes during a sync.

Read all present files when editing the shared personal core or deciding shared versus runtime placement. Keep the block between `<!-- BEGIN SHARED PERSONAL CORE -->` and `<!-- END SHARED PERSONAL CORE -->` byte-identical, including line endings. For a single-runtime tail edit inspect that file and its relevant dependencies, preserving the shared block unchanged.

Keep cross-runtime, cross-project behavior in the core and runtime-specific behavior in its tail. Point repository and task rules to their owners. For conditional procedures use the [policy placement test](agents-md.md#policy-placement).

## Checks

Run `python3 <skill-directory>/scripts/check_globals.py` from the resolved installation for parity across existing personal files. Use `--repo <path>` for the full set of five published files under `global-files/`.

- `--budget` reports effective sizes and directive counts. Headroom warnings are advisory. Verify relevant [loading assumptions](harness-loading.md) and [thresholds](harness-limits.json) before acting on them. Update those snapshots only when maintaining this skill itself.
- `--pointers` checks policy paths, non-empty targets, declared runtime coverage and eager imports. Inspect the trigger and contents manually.
- `--project <repo>` without `--repo` checks only the project. Add `--json` for machine-readable local diagnostics. Keep personal settings and paths private.
