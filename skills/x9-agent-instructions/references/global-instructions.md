# Global instruction files

The personal global instructions live in one file per runtime:

- `~/.config/opencode/AGENTS.md`
- `~/.claude/CLAUDE.md`
- `~/.codex/AGENTS.md`
- `~/.pi/agent/AGENTS.md`, if it exists
- `~/.gemini/AGENTS.md` for Antigravity, if it exists

They all share one block, between `<!-- BEGIN SHARED PERSONAL CORE -->` and `<!-- END SHARED PERSONAL CORE -->`. Keep that block byte-identical in every file, and read all the files before changing any of them.

A standing rule earns always-loaded context only when omitting it would make a capable agent behave differently or repeat a known failure.

Classify every retained global rule by scope and activation tier. Cross-runtime, cross-project behavior belongs in the shared core; runtime-only behavior stays outside it in that runtime's file; repository behavior belongs to repository context; task-specific material points to its existing canonical owner instead of being copied globally. Keep a rule global when it must apply before task routing or any narrower context can load. A global review proposes the correct owner but does not create repository files or skills.

## Activation tiers and policy modules

Assign every standing rule (global or repository) to one of four tiers using the two-question test (when it applies; whether omission fails unsafe):

- **T0 (Always-on invariant):** inline at the top of the always-on file. Required when the rule applies before any recognizable trigger OR omitting it fails unsafe (unauthorized action, data/secret leak, destructive command, silent model substitution).
- **T1 (Trigger spine):** one inline line per moved T2 unit in fixed form: `- Before/When <observable event>, read <path> (and re-read if compacted) — <one-clause why>` (or `load <skill>` when the canonical owner is an installed skill). Use a plain path, never an eager `@path` import.
- **T2 (Conditional body):** full procedure stored outside harness auto-load directories — `~/.agents/policies/<id>.md` for personal rules, `.agents/policies/<id>.md` for repository rules — with YAML frontmatter declaring `when:` and `runtimes:`. Move only fail-safe procedures above ~600 B or ≥ 3 directives; separate verbatim moves from pruning so qualifiers and thresholds are never dropped mid-move. If a T2 file is missing, unreadable, or lost after compaction, stop only the dependent action and report (or re-read before proceeding).
- **T3 (Enforced):** linter, pre-commit hook, CI check, or harness permission/hook rule. Drop prose only from the surface where deterministic enforcement actually exists.

Order each global file as `T0 -> T1 -> runtime tail`. Limits and loading mechanics for all five harnesses live in [harness-limits.json](harness-limits.json) and [harness-loading.md](harness-loading.md). Both are dated snapshots: before a `--budget` result leads you to move or cut a rule, recheck the cited limit in that harness's current documentation and update both files if it changed.

Resolve this skill's directory from the loaded `SKILL.md`, not from the caller's working directory, and run:

```bash
python3 <skill-directory>/scripts/check_globals.py
```

`check_globals.py` must pass from an unrelated working directory whenever the global files changed. Extended modes verify budgets and pointers without mutating files:

- `--repo <path>`: require all five files under `<path>/global-files/` and check shared-core parity.
- `--budget`: measure effective always-on UTF-8 bytes and directive counts per harness against `harness-limits.json` (resolving `@path` imports, `@[label](path)` includes, unconditional `.claude/rules/`, and Codex `config.toml` `project_doc_max_bytes`).
- `--pointers`: verify every `policies/*.md` file has a matching T1 pointer in each listed runtime, every pointer target exists and is non-empty, and no `@path` import targets a policy module.
- `--project <repo> [--cwd <dir>]`: check the deepest root-to-leaf instruction chain of a repository combined with the active global file, plus per-section and per-block byte share.
- `--json`: emit machine-readable JSON for orchestrator or scout subagents.
