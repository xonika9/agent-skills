# Thin-orchestrator subagent pipeline

Run inventory, planning, and editing directly in the primary session by default; delegate Scout, Planner, or Writer to fresh subagents only when multi-file monorepo inventory or large `AGENTS.md` offloading genuinely warrants context isolation. Keep fresh-context Judge #1 and Judge #2 mandatory for `.agents/policies/` moves and `inline -> split` block migrations so the author never self-reviews its own splits. Small single-line fixes or `README.md`-only edits need neither subagents nor judges.

## Roles and model routing

| Stage | Worker role | Authority | Model route | When required |
| :--- | :--- | :--- | :--- | :--- |
| **1. Scout** | Inventory & budget collector | Read-only | Primary session (or inherited subagent when isolating multi-file inventory) | Optional subagent for large multi-file Create, Audit, or Update |
| **2. Planner** | Section classifier & split/edit planner | Read-only | Primary session (or inherited subagent when isolating large splits) | Optional subagent for large Create, Audit, or Update |
| **3. Judge #1** | Pre-move plan & safety reviewer | Read-only (fresh context) | Resolve `doc_review_*` from `~/.agents/models.json` (key-by-key precedence: `<repo>/.x9-models.json` > `.x9-cto.json` > `~/.agents/models.json`; see `~/.agents/models.md` when present; if no model config exists, use a fresh native subagent) | Mandatory before moving rules into `.agents/policies/` or migrating a rule block (`inline -> split`); also runs before presenting an Audit split plan to the user |
| **4. Writer** | Verbatim mover & context updater | Write (in-scope files only) | Primary session (or inherited subagent when isolating large edits) | Optional subagent for large Create or authorized Update (and after user approval of an Audit proposal) |
| **5. Judge #2** | Post-move fidelity reviewer | Read-only (fresh context) | Same `doc_review_*` route as Judge #1 | Mandatory after Writer moves rules into `.agents/policies/` or migrates a split block |

Only the root session orchestrates; every worker brief explicitly forbids nested subagent dispatch.

## Cross-provider data boundary for judges

Before sending repository files (`AGENTS.md`, `.agents/policies/*.md`, or diffs) to a `doc_review_*` judge on another provider, verify that cross-provider transfer of repository content is authorized by the user or repository instructions and exclude/redact any content marked off-limits to external providers (for example in `### Local`). When cross-provider transfer is not authorized, run the judge on a fresh subagent of the active authorized provider instead (or ask the user once).

## Stage contracts

1. **Scout (read-only):**
   - Inventories all instruction surfaces (`AGENTS.md`, `AGENTS.override.md`, `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, `.claude/rules/*.md`, `.agents/policies/*.md`, `opencode.json*`, `SYSTEM.md`/`APPEND_SYSTEM.md`, nested module files, `README.md`).
   - Runs `check_globals.py --project <repo> --budget --pointers --json` (from `x9-agent-instructions`) and `rule_blocks.py <repo>/AGENTS.md`, plus mechanical git-drift triage (broken relative paths, stale markers, recent manifest/CI/entrypoint commits).
   - Returns a compact structured digest: per-harness byte totals & warnings/failures, top sections/blocks by bytes, rule-block statuses (including `migratable`), and drift findings.

2. **Planner (read-only):**
   - Applies `x9-agent-instructions` (two-question placement test) and [agents-md.md](agents-md.md) to every section `>= ~600 B` or `>= 3` directives when budget headroom is tight or offloading is requested.
   - Produces: (a) a concrete placement map (`T0 inline` vs `T2 .agents/policies/<topic>.md`), (b) exact T1 pointer lines in fixed form (`- Before/When <observable event>, read .agents/policies/<topic>.md (and re-read if compacted) — <one-clause why>.`), (c) any `compound-engineering` `inline -> split` mapping preserving `Local:`, and (d) projected byte totals before/after.
   - Leaves foreign skill blocks (`x9-okf-docs`, `x9-web-stack`, etc.) untouched, reporting only their byte share.

3. **Judge #1 — Pre-Move Plan Judge (fresh read-only context):**
   - Receives **only** the original `AGENTS.md` (or new-repo inventory in Create mode), the Planner's placement map + exact T1 lines, the Scout's budget JSON, and (when migrating a split block) the current stub/body templates — no author narrative.
   - Checks three things before any file is edited:
     1. **Safety / pre-open preservation:** No pre-open, pre-routing, or fail-unsafe invariant (permissions, push/deploy gates, budgets, private-data fences, destructive guards, paid-action reconciliation) is scheduled to move behind a lazy pointer.
     2. **Trigger precision:** A fresh agent reading only each T1 line can tell *before* the dependent action which `.agents/policies/*.md` file to open.
     3. **Proportionality:** Small or turn-1 universal rules are not over-split; foreign skill blocks are not rewritten.
   - **Output contract:** Evidence first (`file:line` or section citations), followed by a single verdict line `VERDICT: PASS` or `VERDICT: FAIL` with concrete blocking items. If `FAIL`, the orchestrator sends findings back to Planner to revise the map before presenting the Audit plan or invoking Writer.

4. **Writer (authorized edits only):**
   - Performs verbatim moves into `.agents/policies/<topic>.md` (with `when:` and `runtimes:` YAML frontmatter), keeping pruning strictly separate from verbatim moves.
   - Updates `AGENTS.md` (and `CLAUDE.md` `@AGENTS.md\n` normalization when authorized), updates inbound references found via `git grep`, and runs `check_globals.py --project <repo> --budget --pointers`, `rule_blocks.py <repo>/AGENTS.md`, and `git check-ignore` on every new policy file.
   - Returns changed-file summary and exact command outputs.

5. **Judge #2 — Post-Move Fidelity Judge (fresh read-only context):**
   - Receives **only** the original `AGENTS.md` (or `git diff`), the resulting `AGENTS.md` + every created/modified `.agents/policies/*.md`, the Writer's mechanical check outputs, and (when a split block was refreshed/migrated) the current stub/body templates.
   - Verifies:
     1. **Zero lost obligations:** Every repository rule outside markers, qualifier, threshold, exception, `Local:` item, and decision ID from the original `AGENTS.md` survived verbatim in either root `AGENTS.md` or `.agents/policies/*.md`. For a `migratable` or `outdated` generator-owned block refreshed to the current template, verify that the shared part matches the current template and that every `### Local` entry and project customization survived.
     2. **Mechanical & boundary integrity:** Foreign skill blocks were not altered; no `@path` import targets `.agents/policies/`; check receipts agree with the written files.
   - **Output contract:** Evidence first, followed by `VERDICT: PASS` or `VERDICT: FAIL` with concrete blocking items. `FAIL` blocks completion until Writer fixes the findings and mechanical checks pass again.

## Degraded fallback (when subagents or configured models are unavailable)

- If a configured `doc_review_*` model is unavailable, stop that judge step and report the unavailability to the user instead of silently substituting another model family.
- When the active runtime exposes no subagent mechanism at all, execute the steps inline and explicitly report Judge #1 / Judge #2 semantic reviews as `degraded` in the final handoff rather than claiming an independent review ran.
