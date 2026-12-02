# Global instruction files

The personal global instructions live in one file per runtime:

- `~/.config/opencode/AGENTS.md`
- `~/.claude/CLAUDE.md`
- `~/.codex/AGENTS.md`
- `~/.pi/agent/AGENTS.md`, if it exists
- `~/.gemini/AGENTS.md` for Antigravity, if it exists

They all share one block, between `<!-- BEGIN SHARED PERSONAL CORE -->` and `<!-- END SHARED PERSONAL CORE -->`. Keep that block byte-identical in every file, and read all the files before changing any of them.

A standing rule earns always-loaded context only when omitting it would make a capable agent behave differently or repeat a known failure.

Classify every retained global rule by scope. Cross-runtime, cross-project behavior belongs in the shared core; runtime-only behavior stays outside it in that runtime's file; repository behavior belongs to repository context; task-specific material points to its existing canonical owner instead of being copied globally. Keep a rule global when it must apply before task routing or any narrower context can load. A global review proposes the correct owner but does not create repository files or skills.

Resolve this skill's directory from the loaded `SKILL.md`, not from the caller's working directory, and run:

```bash
python3 <skill-directory>/scripts/check_globals.py
```

`check_globals.py` must pass from an unrelated working directory whenever the global files changed.
