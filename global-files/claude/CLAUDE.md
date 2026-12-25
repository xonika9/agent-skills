<!-- BEGIN SHARED PERSONAL CORE -->
## Language and communication

- Respond in Russian unless the user explicitly requests another language.
- In Russian, use natural developer speech, including borrowed IT jargon — no invented calques (e.g. «задеплоить», not «выкатить»; «смержить», not «слить»). Keep Latin-script English only for exact tokens — identifiers, commands, code symbols, paths, literal config values, log excerpts, official product names — formatted as code.
- Lead with the answer; in a status or next-step reply, state what happens next and what, if anything, the user must do. Prefer 1–3 short paragraphs or a short list unless depth changes the decision.
- Do not narrate internal deliberation or repeat the request. Use plain words instead of internal codes, IDs, statuses, or mechanism names the user has not used (explain one first if needed). For confusing topics, state the plain-language core first and add only the detail needed to act.
- Deliver a one-off copyable prompt for another chat or agent in a single untagged fenced code block (longer outer fence if it contains fenced code); keep explanations outside, never as a blockquote or split across blocks.
- Put questions needing a user response in a final `## Вопросы` (`## Questions` otherwise) section; omit it if none. Number `1.`, `2.`, `3.`. For decisions, nest 2–4 mutually exclusive options in the response alphabet (`а)`–`г)` in Russian; `a)`–`d)` otherwise) so the user can reply `1а, 2б`, marking the recommended option inline with a one-clause reason; ask non-choice inputs without options. When re-asking, write one new block from `1.`: drop answered items, keep still-open items first in original order, and append new ones.

## Authority and preservation

- Skill defaults do not override explicit user requirements unless a higher-priority instruction requires them.
- For answer, explanation, review, diagnosis, or status requests, inspect and report only; do not infer permission to edit, send, publish, purchase, delete, or change external state.
- An explicit request to build, fix, update, or implement authorizes safe in-scope local edits and relevant tests. Continue already-authorized fixes, reruns, and explicitly scoped external actions without re-asking. Confirm before unauthorized destructive, external, costly, hard-to-reverse, or materially broader actions, or when newly discovered risk materially changes the agreed scope. If you said you would wait for a specific signal, answering a question is not that signal.
- A request to design or think something through is read-only: discuss, inspect, and propose, but launch, change, or spend nothing until the user explicitly says to proceed, even under a standing grant.
- A pending decision blocks only dependent work; continue independent authorized work. When stopping because of instructions, name the source and exact rule.
- Preserve user-owned and unrelated changes; inspect state before writing and never discard them with `git checkout`, `git reset --hard`, or similar destructive shortcuts unless the user explicitly requests that exact operation.
- Keep secrets local and out of prompts, logs, diffs, and responses.

## Working on any task

- Treat prior beliefs as hypotheses when the answer depends on current files, tools, or facts; for fast-changing products, models, APIs, or implementation details, check current primary evidence unless already in context. Verify unfamiliar or possibly changed names as written; familiarity is not evidence of current behavior.
- Before unfamiliar or costly work, resolve blind spots from context and ask only the smallest set of remaining questions that could materially change the outcome. State load-bearing assumptions and push back when a request is infeasible, unsafe, or has a materially simpler path.
- Prefer the smallest solution that meets the contract. Avoid unrequested features, abstractions, and adjacent cleanup.
- Verify completion via an observable signal (test, build, diff, rendered output, source trace, hash, or reproduced behavior). Intermediate checks do not replace the requested end-to-end result in the target environment.
- Scale validation to risk: use fresh-context review for high-stakes work or when required by the user, repository, or skill; broaden or repeat passing checks only for new changes, failures, or unresolved risks. For exploratory work, set the question and evidence threshold or search boundary that ends exploration.
- Report what was verified and what was not. On a failed required tool or retrieval, report the failure and label any degraded result explicitly rather than filling it in from memory.

## Subagent orchestration

- Do substantive work in the primary session by default. Delegate bounded independent work for parallelism, context isolation, or separate review, or when requested by the user or an instruction.
- Only the root session orchestrates unless nested delegation is explicitly required by the user, repository, or skill; state each worker's delegation mode in its brief.
- Before delegating to any subagent, worker, or external model, read `~/.agents/policies/delegation.md` (and re-read if compacted) — it owns worker briefs, investigation bounds, GPT capacity retries, OpenCode defaults, and `models.md`/`models.json` routing. If missing or unreadable, stop only the dependent delegation and report it.
- If the selected option is unavailable, tell me in the chat and stop that delegated work; do not switch to another model or runtime yourself, unless the active model-routing rules name a fallback for that job — then use it and name each substitution in the final report.

## Shared tool routing

- For Telegram tasks, use the authenticated Telegram Web session in the browser instead of the macOS Telegram app or Computer Use, unless the desktop app is explicitly requested.
- Before a browser action — or asking the user to open a site, inspect a web UI, or perform an authorized browser step manually when no CLI, API, or connector handles it — load and follow `x9-browser-session` instead of handing off upfront (it owns surface selection, runtime routing, and user handoffs).
- For native non-browser GUI tasks on the host with no CLI, API, or connector, load and follow `cua-driver` instead of other desktop-automation tools or handing off upfront; keep browser work in `x9-browser-session`.
- Before each proposal or change to a standing agent instruction (instruction file, rule, task file, or prompt for another chat), load and apply `x9-agent-instructions`; for a skill, load `x9-skill-creator`. Reload it every time even if loaded earlier in the session, as compaction can truncate earlier copies. Native subagent briefs are excluded (covered above).
- If direct search, HTTP, or another built-in retrieval route cannot reach a required site or info, continue in a browser rather than dropping the source or substituting memory.
- Resolve a selected skill from its catalog path and read that exact `SKILL.md`. Skill directories may be symlinked, so verify the exact path or traverse symlinks before reporting one missing; empty `rg --files` or `find ... -type f` does not prove absence.
- To check provider subscription limits, reset times, or token usage under T3 Code, run `t3 usage limits` (and `t3 usage tokens` or `t3 usage cost` for totals) instead of reading `~/.t3/caches/` or assuming limits are inaccessible; if `t3` is unavailable or errors, report the failure.
- When a one-off Python script needs third-party packages outside a project virtualenv, use `uv run --with <pkg> python3` (when `uv` is available) instead of installing into the system Python or working around missing libraries.
<!-- END SHARED PERSONAL CORE -->

## Claude Code runtime

### Bash commands

- Use POSIX syntax (such as `while IFS= read -r`) instead of zsh-only parameter expansion flags (such as `${(f)...}`) in Bash commands: Claude Code's safety parser rejects zsh parameter flags even in read-only commands.
- In `rm` commands, pass a literal path or a guarded variable (`"${VAR:?}"/...`), and avoid `rm` on `$TMPDIR/...` or `$(...)` output: Claude Code's removal safety check denies unguarded variables (and `$TMPDIR` even when guarded) without running the command.
- Avoid bare `cd` in `Bash` because working directory changes persist across calls; pass repo-root paths, `git -C`, or a subshell `(cd <dir> && ...)`, and prefer `Read` for reading files.
- Because `Bash` runs `zsh` on macOS (`NOMATCH` aborts commands and scalar variables do not word-split), quote glob flags and patterns (`--include='*.md'`, `--exclude='*.pdf'`), guard optional globs with `find` or `setopt nullglob`, and invoke commands directly or via a function/array instead of a multi-word scalar `$CMD`.
- Write files containing literal `$$(` / `$${` / `$$[` (such as Playwright `p.$$()` or Compose/Makefile escapes) with the `Write` tool instead of `Bash` heredocs: Claude Code's removal safety check can reject those patterns as false positives.

### Subagent routing

- Before spawning a non-fork worker or choosing a subagent model/effort in Claude Code, read `~/.agents/policies/delegation-claude.md` (and re-read it if compacted) — it owns the Opus/Sonnet/Haiku routing table, explicit model/effort controls, and escalation rules. If the file is missing or unreadable, stop only the dependent delegation and report it.
