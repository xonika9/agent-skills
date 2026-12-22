# Harness instruction limits and loading mechanics

Verified against primary documentation on 2026-12-20. Machine-readable thresholds live in [harness-limits.json](harness-limits.json).

| Harness | Always-on surfaces | Truncation / budget limit | Conditional / lazy primitives |
| :--- | :--- | :--- | :--- |
| **Codex** | `~/.codex/AGENTS.md` (or `AGENTS.override.md`) + root-to-CWD `AGENTS.md` chain | Cumulative `project_doc_max_bytes` (`32,768 B` default; overridable in `config.toml`) across the project root-to-CWD chain (global `~/.codex/AGENTS.md` is loaded separately); silently stops/truncates when exhausted | Skills (`SKILL.md`), nested `AGENTS.md` at module boundaries (loaded at launch when starting in that subdirectory, not dynamically below CWD), hooks (`[features] hooks = true`) |
| **Antigravity** | `~/.gemini/AGENTS.md` + ancestor `AGENTS.md` / `GEMINI.md` | `24,000 B` per file after expanding `@[label](path)` includes (line-boundary truncation); `20,000`-token aggregate `defaultRulesBudget` demoting overflow to file path pointers | Skills (`SKILL.md`), `hooks.json`; do not place portable lazy modules in `.agents/rules/` |
| **Claude Code** | `~/.claude/CLAUDE.md`, root `CLAUDE.md` (with eager `@path` imports), unconditional `.claude/rules/*.md` and `~/.claude/rules/*.md` (lacking `paths:`) | Launch-loaded `CLAUDE.md` up to `4 MiB` (`<200` lines recommended for adherence); `MEMORY.md` caps at `200` lines / `25 KB`; on-demand subdir `CLAUDE.md` & `paths:` rules truncate at `40,000` chars (200K ctx) / `150,000–200,000` chars (1M ctx); hook `additionalContext` caps at `10,000` chars | Subdirectory `CLAUDE.md` (on `Read`/`Write`/`Edit`/read-Bash), native subdirectory `AGENTS.md` (on `Read` only when no ancestor `CLAUDE.md`/`CLAUDE.local.md` exists), `.claude/rules/*.md` and `~/.claude/rules/*.md` with `paths:` frontmatter, Skills (`SKILL.md`), Hooks, `claudeMdExcludes` |
| **OpenCode** | `~/.config/opencode/AGENTS.md` + ancestors + `opencode.jsonc` `instructions` array | No documented hard byte limit on `AGENTS.md` (tool read outputs cap at `2,000` lines / `50 KB`) | Lazy nested `AGENTS.md` discovery on file read/dir listing below workspace, Skills, Plugins (`experimental.chat.system.transform`) |
| **Pi** | `~/.pi/agent/AGENTS.md` + ancestors + `SYSTEM.md` / `APPEND_SYSTEM.md` | No documented hard byte limit on `AGENTS.md` (handled via compaction) | Skills (`SKILL.md`), TypeScript extensions (`before_agent_start`) |

## Empirical adherence context

- **IFScale** (*How Many Instructions Can LLMs Follow at Once?*, https://arxiv.org/abs/2507.11538): simultaneous instruction-following accuracy degrades with rule density (primacy bias and omissions) well before hard context limits.
- **Evaluating AGENTS.md** (https://arxiv.org/abs/2602.11988): bloated always-on context increases cost and does not improve task success on average; non-inferable local constraints remain useful.
- **Configuration Smells in AGENTS.md** (IEEE SCAM 2026, https://arxiv.org/abs/2606.15828): audit of 100 OSS repos found Lint Leakage (62%), Context Bloat ≥200 lines (42%), Skill Leakage (35%), Init Fossilization (24%), Conflicting Instructions (16%), and Blind References (unscoped pointers).
