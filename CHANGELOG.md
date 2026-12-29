# Changelog

## Unreleased

### Highlights

### Install / update

### Compatibility

### Breaking changes

## 26.12.29.1 - 2026-12-29

### Highlights

- `x9-tail-audit`: added `x9_tail_audit_auditor_*` model routing support across `.x9-models.json`, `.x9-cto.json`, and `~/.agents/models.json`, configured to Codex `gpt-6.3-astra` (`medium`) in the shared routing table.

### Install / update

No extra setup steps; existing `x9-tail-audit` installations pick up the routing support on update. If you copy the shared model routing config into `~/.agents/`, refresh `models.json` and `models.md` to include `x9_tail_audit_auditor_*`.

### Compatibility

No compatibility changes. Unconfigured installations continue using the previous default model selection.

### Breaking changes

None.

## 26.12.28.2 - 2026-12-28

### Highlights

- `x9-idea-critic`, `x9-skill-creator`, and `x9-agent-instructions`: `x9-idea-critic` now separates critic output into cuts and reachable failures, checks combined cuts for preserved safety, drops stacked unlikely reversible chains while keeping credible serious-harm paths, and shows the trimmed plan without resurrecting dropped hypotheticals; `x9-skill-creator` and `x9-agent-instructions` add counterfactual deletion and narrowing checks (protecting standalone context and real guards), paired simplification evals, and one-pass three-lens deep audits for packages and complex skills while keeping compact single-skill audits inline.
- Reduced friction and mandatory context across the `x9-*` skill pack (`x9-explain-again` kept unchanged): focused audits, reviews, and quick checks now default to inline chat replies without unsolicited files, extra judge layers, or rigid intermediate templates, and configured cross-provider delegation no longer pauses for separate transfer permission, while keeping secret-hygiene, safety, and verification guarantees intact.
- `x9-skill-creator` and `x9-agent-instructions`: single-skill audits and prompt reviews load significantly less context, skip mandatory simplification/orchestration pipelines, and drop unsolicited rule-block pitches; validators fix frontmatter edge cases, false-positive secret/junk flags, project-vs-home budget isolation, and canonical rule-block metadata checks.
- `x9-cto`, `x9-tail-audit`, `x9-hardening`, and `x9-idea-critic`: streamlined CTO decision and delivery flows without dropping `.x9-cto.json` or `automatic-judge.md`; scoped tail-audit repairs to the agreed deliverable; simplified `x9-hardening` around a single pinned baseline and flexible queues; skipped the separate judge on single-critic `x9-idea-critic` runs.
- `x9-optimize`, `x9-project-health`, `x9-appsec`, `x9-test-quality`, and `x9-web-stack`: read-only audits across all four engineering skills now require consent before creating or editing project notes; fixed `opt_loop.py` rollback commit loss, auto-commit edit capture, paired noise calibration, and confirmation guard gaps; fixed `bootstrap.py` shared catalog version conflicts; allowed inline SVG and modern CSS in architecture HTML reports without false `DEGRADED` flags.
- `x9-research`, `x9-personal-vault`, and `x9-okf-docs`: allowed narrow 1–3 source public lookups in `x9-research` directly inline without launching a Collector; fixed HTML validator secret-redaction leaks and `deep` empty-draft overrides; made `x9-okf-docs` optional outside OKF repos; fixed vault undo data-loss risks and exclusion/overwrite bugs; shortened the vault `AGENTS.md` template by half; made OKF frontmatter updates preserve untouched keys and comments and added `--remove-retired`.
- `x9-diagrams`, `x9-video-edit`, `x9-video-transcripts`, `x9-codex-imagegen`, `x9-browser-session`, `x9-wb-product-search`, `x9-maps`, `x9-trello`, `x9-obsidian`, `x9-better-questions`, and `x9-onboarding`: fixed diagram validators (bound text, compressed `.drawio`, Bezier bounds); protected source media and user subtitles from overwrite and fixed color-only audio and verification edge cases; hardened ChatGPT auth checks and atomic PNG publishing; added CLI invocation to `scripts/agent_edge.py` and pinned `chrome-devtools-mcp@1.17.0` across browser setup and the OpenCode profile; added single-pass `x9-onboarding --probe` and made mode-specific prerequisites optional so read-only modes report ready accurately.

### Install / update

- `x9-personal-vault` and `x9-okf-docs` no longer require `x9-agent-instructions` for routine installation.
- Existing repositories using the `x9-context-files-generator` `execution` rule block can refresh it to drop the duplicate re-run rule now covered by the shared global core.

### Compatibility

- `x9-wb-product-search` no longer blocks Claude Code sessions when Opus is not confirmed (replaced with a strong-model recommendation).
- `x9-skill-creator` `validate.py` now accepts either `ruby` with `Psych` or `PyYAML` for strict YAML frontmatter validation.
- `x9-browser-session` `scripts/agent_edge.py` now supports direct CLI verification across macOS and Linux.

### Breaking changes

- `x9-optimize`: removed unused `opt_loop.py` CLI flags (`--next-action-hint`, `--worker-mode`, `--fork-flush-after`) and the `friction` subcommand; `init` now refuses non-empty state directories instead of wiping them with `--force`; branch auto-commit is now opt-in via `--auto-commit` instead of staging unrelated working-tree edits automatically (existing state files remain readable).
- `x9-video-edit`: `render.py` now refuses `--out` paths that would overwrite an input clip or clobber existing contact-sheet images.
- `x9-appsec`, `x9-optimize`, `x9-test-quality`, and `x9-web-stack`: read-only audits no longer create or edit persistent project notes files without user consent.

## 26.12.28.1 - 2026-12-28

### Highlights

- `x9-tail-audit` checks completed work against the original request and approved plan in a fresh context, fixes confirmed omissions and verifies the repairs. It works on code, documents and chat answers. For deployed services and background jobs, it also checks the live result. Ask for a report only to skip edits.

### Install / update

- If you install individual skills, add `x9-tail-audit` alongside `x9-cto` for autonomous delivery.

### Compatibility

- Independent acceptance requires fresh-context subagents. They can use the same model family as the author.

### Breaking changes

- `x9-cto` now uses `x9-tail-audit` for final acceptance in autonomous delivery. Without it, that step returns `NOT_PROVEN`. Other CTO modes are unaffected.

## 26.12.27.2 - 2026-12-27

### Highlights

- `x9-video-edit` fixes multi-segment audio/video drift (`render.py` locks every segment and kept speech chunk to frame-exact video frames and 48 kHz sample counts in `.mov` intermediates, resamples after `loudnorm`, and removes `-shortest` truncation), validates `--audio-only` picture cache reuse with a content/parameter fingerprint, and distributes `scan.py` contact sheets across the full duration of long clips while listing companion text documents (`companion_docs`).
- `x9-video-edit` verification (`verify.py`) now checks video/audio stream alignment, paginates visual joins across multiple sheets without dropping transitions past 12 or shifting pairs on missing frames (including `cover_broll` entry/exit edges), re-transcribes all speech segment starts, ends, speech-to-speech joins, and internal cuts against source transcripts, detects localized speech volume dips relative to source audio without flagging natural pauses, unifies the −1.0 dBTP true-peak limit across scripts and docs, and distinguishes `ok`, `incomplete`, `warn`, and `fail` statuses.
- `x9-video-edit` planning and editing guidance (`SKILL.md`) now clarifies video goal, cut trade-offs (heard vs visual-only vs omitted clips/speakers), keeping spoken demonstrations paired with voice, trimming/covering edge motion, keeping audio fixes scoped without unapproved line substitutions, checking companion notes, and asking before reusing series intros from sibling folders.

### Install / update

No extra setup steps; existing `x9-video-edit` installations pick up the fixes on update.

### Compatibility

No compatibility changes.

### Breaking changes

None.

## 26.12.27.1 - 2026-12-27

### Highlights

- Added `x9-video-edit` for local horizontal 16:9 video montage from a folder of footage, background music, and intro/outro slates: word-timed speech cleanup with envelope-snapped cut edges and optional B-roll jump-cut cover (`at_cut` or `at`), blurred background fit for vertical 9:16 clips, two-level music ducking (loud over events, smooth duck under speech without bleeding into intro/outro audio, plus fast `--audio-only` remix), white balance and color correction with side-by-side preview, and pre-delivery join/loudness/ASR verification.
- Updated `x9-video-transcripts` to route video editing requests explicitly to `x9-video-edit`.
- `x9-personal-vault` now updates existing tracked topics on operational follow-ups (appointments, bookings, referrals, orders, decisions) without waiting for an explicit save request, while keeping one-off utility requests and new-topic creation gated. When ongoing chat access is enabled, weekly reviews scan the week's permitted threads (filtering routine noise by title), check permitted threads for outcomes of stale `active`/`waiting` topics before asking, and avoid repeating unanswered stale-topic questions every week.

### Install / update

- `x9-video-edit` requires `python3`, `ffmpeg`, `ffprobe`, and either `transcribe-cli` (GigaAM v4) or `whisper-cli`. If `x9-video-transcripts` is already set up, its shared local model cache is reused automatically with no extra downloads.
- To enable the new `x9-personal-vault` topic follow-up and weekly reconciliation rules in an existing vault, run an explicit vault update («обнови хранилище»).

### Compatibility

- `x9-video-edit` works with standard FFmpeg builds (including FFmpeg 8/9 `-/filter_complex` and built-in HDR-to-SDR `colorspace` fallback when `zscale` is absent) and runs locally without cloud APIs.

### Breaking changes

None.

## 26.12.25.1 - 2026-12-25

### Highlights

- `x9-cto` now resolves more technical objections before asking the owner. High-impact decisions get up to two revision rounds, the second again challenged by independent critics and a fresh judge. A judge's exact replacement text that leaves the plan unchanged can be applied once and rechecked without using a round.
- `x9-cto` sends a question only the owner can decide to the owner at once, in any revision round, and a disproved key assumption still blocks implementation after the last round. A plain request for a progress report works without the exact `x9-cto report` command.
- `x9-cto` answers "how is it going" in at most five short lines in plain words: what works, what remains, when it will be ready, and what is in the way. It reads the messages of overdue threads instead of trusting their status, and stops to rethink after three aborted runs in a row.
- `x9-maps` checks how deep Esri imagery goes for the mapped area, so zooming in no longer shows gray "Map data not yet available" tiles in less covered places.
- `x9-research` HTML validation accepts source links with parameters such as `&region=` and `&currency=`, and addresses such as `sk-hynix-…` are no longer reported as leaked API keys.
- `x9-optimize` refuses to evaluate or roll back an attempt after the branch was switched, instead of moving the other branch. `evaluate --holdout` fails when no holdout command was configured, and the need for an independent check in `eval` mode is raised before the budget is spent.
- `x9-optimize` reports failed guard output tails in `baseline` and `evaluate` JSON, requires `--recalibrate` before overwriting an already-calibrated baseline, checks headroom, runtime prerequisites (including Docker/OrbStack), and maintenance windows before starting a loop, and notes isolating build/cache directories and ports for concurrent baseline and candidate dev servers.
- `x9-personal-vault` checks no longer report working links from `memory/` as broken, no longer stop on files that are not UTF-8, accept more valid property formats and flag topics without properties. A move plan that touches an already moved folder is rejected before anything changes.
- `x9-obsidian` reads the saved sync mode before `ob sync` and warns when local changes can be overwritten or deleted.
- `x9-browser-session` keeps Ardia tabs in a session named after the task so they can be closed together when the work ends, and adds Ardia guardrails covering `ardia browse script` Playwright differences, `tNN` vs `tab-...` IDs, `tab active` navigation limits, pre-created groups, and reusing user-verified tabs.
- `x9-onboarding` reports a skill that does not exist as blocked instead of ready. Its Claude Code profile sets effort for Opus 5.6, its Codex profile drops three deprecated or ignored settings, and its OpenCode profile disables the Exa MCP server by default and removes `websearch.provider`.
- The `x9-onboarding` OpenCode profile changes its default model from `openai/gpt-6-astra` to `opencode-go/deepseek-v4.1-flash#high`. Its `title` and `explore` agents use `gpt-6-luna`, `astra-high` uses `gpt-6.3-astra`, the DeepSeek agents run through OpenCode Go, and `sol-medium` and `sol-high` (`gpt-6.2-sol`) replace the five `terra-*` agents.
- `x9-agent-instructions` budget and pointer checks find `@path` imports in the middle of a line and skip nested Git worktrees and clones.
- `x9-codex-imagegen` batches keep finished images in the result when another job fails on a file error, and its description now triggers for Antigravity alongside Claude Code and OpenCode.
- `x9-okf-docs` includes root `README.md` when `.x9-okf.json` combines `include` with `"include_readme": true`, normalizes absolute `--paths` inside the root across path/Unicode/case aliases, explains how to pass `<root-dir> --paths <file>` when a file is passed as the root argument, and clarifies the single-file check invocation in `maintain.md`.
- `x9-okf-docs` on Linux no longer checks or edits a different document when the path you name exists but differs from it only by case or Unicode form. It reports that path as out of scope instead.
- `x9-skill-creator` validation matches GitHub heading anchors that contain punctuation, reports the file and line number for possible embedded secrets, and skips explicit placeholder prefixes (`dummy`, `fake`, `mock_`, `REPLACE_WITH`, etc.) in test fixtures.
- `x9-test-quality` audits a few test files directly in the main chat and always reviews rewritten tests as well as removed ones. `x9-appsec` also reviews small diffs in the main chat when they cross several surfaces.
- `x9-project-health` marks every diagnosis made without `ce-bakeoff` as degraded and tracks metrics that did not move. `x9-hardening` cleans up only what its own run created, checks that the local Docker runtime is running before launching macOS Docker workers, ignores duplicate thread-ended wakeups for already settled tasks, verifies worktree dependencies and a baseline green check before fan-out, groups hot-file fixes during triage, skips per-task `CHANGELOG.md` edits in favor of one consolidated Phase 5 update, and merges selected branches individually instead of batch cherry-picks. `x9-web-stack` no longer asks for approval of fixes you already requested.
- `x9-idea-critic` accepts a judge model you configured yourself even when a critic uses the same model. The judge still starts with a clean context and sees anonymized critiques.
- `global-files` adds `t3 usage limits` and `uv run --with <pkg> python3` guidance to the shared core and delegation policy, documents `opencode debug config`'s JSON array shape, scopes Codex's no-`-f` `rm` rule to local shell commands, adds Claude Code Bash guardrails (bare `cd`, macOS `zsh` globs/scalar commands, and `$$(`/`$${`/`$$[` heredocs), expands Antigravity runtime guardrails (`python3` heredocs locally and over SSH, simple `search_web` queries, native subagent T3 MCP limits, and `x9-codex-imagegen` preference), and updates `delegation.md` with remote `t3_project_list` / `target.projectId` resolution, per-provider concurrency caps, defensive Codex review framing, and applying accepted P0–P2 fixes on composite review-and-fix requests.
- `global-files` trims `SHARED PERSONAL CORE` by ~1.8 KB across all five harness files while preserving every invariant, moves Codex's local storage hygiene section into `policies/codex-ops.md`, aligns `models.json`/`models.md` with `x9-hardening` `antigravity` → `claudeAgent` Opus quota failover (using the `opus` alias without pinned versions), and updates `x9_research_writer_*` to reflect Markdown saves running in the root chat.
- Nineteen `x9-*` skills have tighter frontmatter descriptions (cutting ~5.3 KB / ~1.3k startup tokens across every harness), `x9-research` drops the uninstalled `find-docs` reference, `x9-optimize` clarifies its boundary against `ce-optimize`, `x9-hardening` uses `t3 usage limits` for quota checks, `x9-cto` aligns `ce-bakeoff` defaults with `models.md`, and `x9-agent-instructions` updates its `compound-engineering` rule block to follow active `models.md`/`models.json` routing while excluding harness templates and audit fixtures from `check_globals.py --project`.
- `global-files` tells Antigravity to end the turn instead of using its native `schedule` tool in T3 Code, tells Codex to quote `zsh` globs and avoid the reserved variable names `path` and `status`, and has every harness cancel a stopped T3 delegate before replacing it.
- Release versions are now dated by UTC instead of Moscow time, and `scripts/check_package.py` fails when a documented local check list lacks a command that CI runs.

### Install / update

- Updating the skills does not change your OpenCode configuration. If you apply the new `x9-onboarding` profile, connect the OpenCode Go provider first or keep your current default model, and replace any references to the `terra-*` agents.
- To keep using Exa through the OpenCode profile, enable its MCP server yourself and set `EXA_API_KEY`.
- The example `global-files/models.json` now starts the `x9-hardening` Opus ideation and review steps on `antigravity`. Keep `claudeAgent` in your own copy if you do not use Antigravity.
- Merge the updated `global-files` into your own instruction files instead of overwriting them. Copy `policies/codex-ops.md` together with the Codex file, because the storage rules moved there.

### Compatibility

- The `x9-okf-docs` path fix matters where names that differ by case or Unicode form are separate files, as on most Linux systems. On macOS, equivalent spellings of the same path still work.

### Breaking changes

- `x9-optimize`: rerunning `opt_loop.py baseline` after calibration requires `--recalibrate`, and `evaluate --holdout` fails unless `init` was given `--holdout-cmd`.
- The `x9-onboarding` OpenCode profile no longer defines the `terra-medium`, `terra-high`, `terra-fast-high`, `terra-xhigh` and `terra-max` agents.

## 26.12.22.1 - 2026-12-22

### Highlights

- `x9-research` HTML reports make the answer, confidence and comparisons easier to scan on small screens. Deep research pages put the current step or reviewed decision first, with expandable evidence and run details.
- New `x9-web-stack` projects use the built-in `bun check` for both the API and web client. The `bun run typecheck` and `bun run verify` commands stay the same.
- `x9-web-stack` now includes `fast-check` (via `@fast-check/vitest`) in its on-demand stack for property-based and model-based tests.
- `x9-agent-instructions` now plans module boundaries for nested `AGENTS.md` files up front in multi-package repositories, flags bare unscoped links and cross-layer duplication or contradictions during audits, and mechanically warns on nested `AGENTS.md` files missing root routing links or sibling `CLAUDE.md` shims as well as nested `AGENTS.override.md` overrides.
- `x9-agent-instructions` now marks warnings and restrictions that came from another agent as claims to check in handoff prompts. It also removes brevity rules that drop grammar and sets no length target when a document replaces its sources for the reader. When a blocker forces a change of approach, the agent asks before substituting a different result.
- `x9-skill-creator` behavioral evaluations now also test whether a new rule breaks cases where the opposite behavior is correct, and can check whether an existing rule is still needed by removing it alone.
- `x9-hardening` now uses the newest Opus version each provider offers instead of a fixed one, including after a quota switch.
- Both READMEs again list the prompting guides behind `x9-agent-instructions`, updated to Claude Fable 5.2, Claude Opus 5.6 and GPT-6.3.
- `x9-cto` **Task graph** now writes the full draft to a local Markdown file by default and posts a concise summary in chat, resolving the path from an explicit destination, the repository's local artifact or planning convention, or `docs/task-graphs/<stable-slug>.md`. Explicit chat-only or read-only runs keep the draft in chat; external tracker publication remains separately gated.
- `x9-cto` is now scoped purely to bounded CTO decision, planning, and audit sessions (`AUTO`/`MANUAL` CTO, bounded one-revision cross-family critique on high-impact triggers, owner-only edits to authority/safety/acceptance rules, cross-family `Tail audit`, and `x9-cto report`), separating standing queue dispatch out into repository-owned pilot skills.
- The example `global-files/models.json` now routes simplification, review reports, log reading, search and read-only scans to Gemini Helium at `high` effort. `models.md` resolves Claude aliases such as `opus` to the newest version the provider offers.

### Install / update

- If you used `x9-cto pilot`, keep the dispatch loop in a skill inside your own repository before updating, and call `x9-cto report` for progress reports.

### Compatibility

- Bootstrapping a new `x9-web-stack` project requires Bun 1.5 or later. Existing projects are unchanged.

### Breaking changes

- Removed the standing `Pilot` mode (`references/pilot.md` and `x9-cto pilot start|stop|report`) from `x9-cto`. Reports now use `x9-cto report`, and standing conveyor loops live in repository-owned pilot skills instead of sharing context with `x9-cto`.

## 26.12.19.1 - 2026-12-19

### Highlights

- Ordinary `x9-research` keeps simple comparisons with one researcher and splits substantial independent work across parallel tracks. A short evidence record suffices for undisputed, low-stakes facts in chat. Follow-up searches focus on missing requested facts or evidence that could change the conclusion.
- The optional `x9-research deep` mode tests the main assumption behind a proposed choice and compares it with an independent solution. Both searches can run in parallel. Each decision carries its own evidence, and follow-up checks preserve unaffected conclusions without repeating the full comparison.
- Updated the example `global-files/models.json` and `global-files/models.md` routes to use Gemini 4 Neon for simplification, code review reporting, log scouting, project health, test quality, optimization, and web stack auditing, and moved optimization verification to Codex.

### Install / update

- Deep runs require Python 3 and a local T3 Code server with Workflows enabled. The [adapter](skills/x9-research/references/deep-t3.md) installs one workflow with no scheduled trigger.

### Compatibility

- Ordinary research keeps the existing model settings and saved report formats. Deep research is opt-in and stores each run separately.

### Breaking changes

- Manual deep launch files now require `subjects`, one unique label per decision. Finish active runs before installing the new workflow.

## 26.12.18.1 - 2026-12-18

### Highlights

- `x9-personal-vault` can add a monthly Chronicle to new and existing vaults. Daily rules help an agent remember personal news and use it in later conversations. The owner chooses whether to import past chats or schedule reviews.
- `x9-personal-vault` skips intake for empty vaults, respects exclusions during setup and inbox checks, handles child vault pointers and home notes during inspection, and stops transfers on unreadable folders. Upgrades reconcile profile ownership with older memory skills. Late corrections carry through to monthly and yearly reviews.
- `x9-idea-critic` now looks for unnecessary work in both your idea and the critics’ suggestions. It favors finishing in one pass and explains when splitting the work is worth the cost.
- `x9-idea-critic` compares your idea with your current approach when known. It flags trials that cannot answer the question behind a decision without blocking a cheap, reversible attempt.
- `x9-browser-session` now identifies Ardia task tabs using browser tab IDs (`listTabs()` / `ardia browse tab list`) instead of `appTabId`.
- Updated the example `global-files/models.json` routes for scouts, auditors, verifiers, and judges.

### Install / update

- After installing the updated skill, ask the agent to “update my vault” and review the proposed changes. Existing vaults keep their current rules until you approve an update.

### Compatibility

- Personal memory works with local notes. History import needs access to the selected conversations or an export. Automatic reviews require a compatible scheduler.

### Breaking changes

None.

## 26.12.17.1 - 2026-12-17

### Highlights

- `x9-appsec`, `x9-project-health`, `x9-test-quality`, `x9-optimize`, `x9-web-stack`, and `x9-skill-creator` now run their heavy audit, campaign, loop, and behavioral-eval modes as thin orchestrators with dedicated `references/orchestration.md` contracts, fresh-context independent verification, inline bounds for small tasks, and optional per-role model routing (`x9_appsec_*`, `x9_project_health_*`, `x9_test_quality_*`, `x9_optimize_*`, `x9_web_stack_*`, `x9_skill_creator_*`) in `global-files/models.json` and `global-files/models.md`.
- `x9-idea-critic` now lets the main chat weigh independent criticism against your goals and project stage. It can recommend fixing a problem now, revisiting it later or accepting the risk and keeping the idea intact.
- `x9-video-transcripts` now defaults to bilingual GigaAM v4 with Silero VAD. Existing transcripts remain intact.
- Call `x9-optimize` to diagnose a slowdown, verify a fix, run local experiments or measure a live metric across releases. A diagnosis leaves code unchanged. A live campaign requires approval for each change.
- `x9-project-health` now handles dead-code audits, cleanup and CI limits. Asking what can be removed leaves the repository unchanged. Setting CI limits preserves existing code.
- `x9-project-health` can produce a standalone architecture report without a full project checkup. `x9-agent-instructions` handles repository files alongside prompts and rules.
- `x9-cto` can map open decisions before planning or turn an approved plan into a draft task graph without starting implementation.
- `x9-optimize` restores staged and unstaged changes separately on rollback, stops measurements at the time limit and requires confirmation of the current candidate for `COMPLETE`. Live campaigns retain each approved pack's specification.
- `x9-cto` keeps the active pilot schedule during replacement, preserves the reporting interval after one-off reports and matches tracker items within their original plan.
- `x9-project-health` requires separate permission to update decision logs and validates nested diagrams and duplicate status fields.
- `x9-agent-instructions` protects hand-written policy files, limits budget data shared with reviewers and counts unconditional Claude rules even when the root instructions file is missing.
- `x9-hardening` remembers experiments, failed approaches and owner decisions across runs of the same repository, produces product-owner-readable itemized reports with explicit Opus quota failover and provider reporting, and adds an owner-gated Phase 5 integration workflow for selected branches. Repeat runs explain why a retry is worthwhile and keep separate reports and branches even on the same day.
- Added `x9-hardening` (T3 Code only) to run multi-model overnight or batch campaigns across any repository in `stress-test` (read-only reliability/bug hunting), `improve` (isolated worktree improvements), or `variants` (competing prototypes) mode: 3-model ideation (`opus`, `gpt-6.3-astra`, `gemini-4-neon`), critic triage (`gpt-6.3-astra` high) with a plain-language owner gate and optional extra ideation round, queued `opencode-go/deepseek-v4.1-flash` worker threads via `t3_thread_launch`, and sharded Claude Opus verification critics (6–10 tasks per shard) into a standalone morning report. Added `x9_hardening_*` routing keys to `global-files/models.json` and `global-files/models.md`.
- Removed `x9-codex-delegation`, `x9-opencode-sessions`, and `x9-loop-engineering` from the package; `x9-idea-critic` in Claude Code now runs `codex exec` directly with explicit model/effort confirmation, stdin temp-file transport, and hook-disable verification.

### Install / update

- For the new transcript default, [install `transcribe-cli`](skills/x9-video-transcripts/references/models.md#engine-setup) and run `transcripts.py check --download` (about 256 MB).
- Update the plugin or install the replacements below. Remove obsolete standalone links or copies and update explicit skill calls. Architecture reports still require `x9-diagrams` and Python 3.
- Remove any standalone symlinks or local copies of `x9-codex-delegation`, `x9-opencode-sessions`, and `x9-loop-engineering`.

### Compatibility

- Use `--engine whisper` for the previous backend. Explicit `--lang auto`, languages outside Russian and English, `--prompt`, `--no-context` and ggml models select Whisper automatically.
- Existing project rule markers, performance notes, experiment state, live campaign records and decision maps remain in place. Resume with the corresponding skill below.
- For `x9-optimize`, reconcile older open attempts that started with local changes and lack a saved Git index before resuming. Resolve `git add -N` entries before starting. Reconfirm older results that lack a candidate reference. Repeating a development measurement alone yields `NOT_PROVEN`.
- `x9-idea-critic` in Claude Code now checks for the `codex` CLI directly in `onboarding.json` instead of requiring `x9-codex-delegation`.

### Breaking changes

| Retired command | Use instead |
| --- | --- |
| `x9-performance`, `x9-metric-loop` | `x9-optimize` |
| `x9-architecture-scout`, `x9-code-prune` | `x9-project-health` |
| `x9-context-files-generator` | `x9-agent-instructions` |
| `x9-decision-map`, `x9-task-graph` | `x9-cto` |

- Removed `x9-codex-delegation`, `x9-opencode-sessions`, and `x9-loop-engineering`.

## 26.12.15.1 - 2026-12-15

### Highlights

- Added `x9-trello` to read and change Trello boards, lists, cards, and comments: every write is confirmed against Trello's response, an interrupted write is checked on the board before any retry so it never leaves a duplicate, and the key and token are read from the environment or the project's `.env` without executing it and sent in a header instead of the URL.
- Added `x9-code-prune` for cross-file dead-code audits, CI growth ratchets (`knip --max-issues`, `jscpd --fail-on-new-clones`), and multi-wave behavior-preserving cleanup campaigns (unused files/exports/dependencies, test-only production seams, unreachable scripts/harnesses, cross-file clones, and oversized assets), with per-wave surface-baseline diffs, fresh-context preservation reviews, and symmetrical trigger boundaries across `x9-test-quality`, `x9-performance`, `x9-architecture-scout`, and `x9-web-stack`.
- `x9-browser-session` now works in your own Ardia through the `ardia` CLI by default, including DevTools work; Browse in the Edge automation profile and `chrome-devtools` MCP remain the fallback.
- `x9-idea-critic` now criticizes in proportion to the stakes: cheap, reversible ideas are no longer blocked by unproven assumptions, objections must show a plausible failure in your actual use to survive, the goal itself is left alone unless the facts contradict it, and a sound idea gets a short "go ahead" instead of a revision. Revised versions keep your idea as proposed and no longer pile on checks, approvals, metrics, or phases that no concrete problem requires.
- `x9-agent-instructions` now writes prompts for a capable executor that lacks context, not competence: a typical prompt is just the goal and the facts the executor cannot find on its own, restrictions are limited to the ones you set and to irreversible, external, costly, or shared actions, short prompts stay plain prose, and boilerplate like "read the code first", "follow the existing style", or "ask if unsure" is cut. Skills that use it as their instruction rubric, such as `x9-skill-creator` and `x9-context-files-generator`, follow the same bar.
- Fixes from the December skill audit: `x9-optimize` now gives every budget stop a terminal status and stops retrying a stuck `infra_abort`; `x9-personal-vault` inspection prints a short summary and writes the full report to a file, so large folders no longer flood the agent's context; `x9-task-graph` accepts current `ce-plan` plans that no longer carry a readiness label; `x9-onboarding` no longer blocks skills installed through symlinks and counts skills without a declaration as ready; `x9-research` collectors are no longer capped at a fixed step budget; `x9-cto` keeps the tail audit `NOT_PROVEN` when no subagent can run; `x9-okf-docs` waits for approval before replacing your own metadata values; `x9-wb-product-search` names itself in its Codex starter prompt.
- New `x9-web-stack` projects run knip in `bun run verify`, so an unused file, export, or dependency fails the check from day one instead of piling up; audits report a project whose verify command has no dead-code check and point a large existing backlog to an `x9-code-prune` ratchet.
- `x9-code-prune` now runs knip on Node in Bun repositories too, because `knip-bun` can fail on tool configs that call Node-only APIs, such as a Vitest config.
- Clearer routing between neighbouring skills: `x9-cto`, `x9-architecture-scout`, `x9-appsec`, and `x9-metric-loop` now state their exclusions symmetrically, and the `x9-optimize` and `x9-code-prune` descriptions are shorter.
- `x9-metric-loop` no longer triggers on «штаб оптимизации» or «продолжи кампанию оптимизации», so these phrases no longer pull a project's own optimization-campaign skill into the live-metric loop; ask for a live metric in plain words («улучши живую метрику между выкатками») or call the skill by name.
- When a delegated model is unavailable, the shared global instructions still stop and report by default, but now allow the fallback a repository's model-routing rules name for that job, and require each such substitution to be named in the final report.
- The release gate and `CONTRIBUTING.md` now run every check that CI runs, including the `x9-codex-imagegen` regression test, which CI now runs too.

### Install / update

- `x9-trello` is included in the full plugin and can also be installed individually as `x9-trello`. If you used a separately installed `trello` skill, remove it so both do not trigger on the same requests.
- For the default browser route, install Ardia and its agent skill (`npx skills add ardia-browser/plugins --skill ardia -g`).

### Compatibility

- Without the `ardia` command, `x9-browser-session` uses the existing Browse and Edge setup and reports the fallback.
- `x9-web-stack` readiness now requires `docker`, which project bootstrap already needed for the dev database. `x9-browser-session` readiness no longer requires `ardia` when another browser route is available.
- `inspect_vault.py inspect` prints a summary instead of the full JSON; read the full report from the `report_file` path it prints, or pass `--out <file>`.

### Breaking changes

None.

## 26.12.9.1 - 2026-12-09

### Highlights

- `x9-research` writes saved Markdown notes directly in the main chat instead of handing them to a separate writer, so verified details are not lost in a handoff; a writer subagent now handles only HTML reports.
- Skills no longer force subagents where one session does the job: `x9-context-files-generator`, `x9-performance`, `x9-cto` (reading chat tails), and `x9-project-health` (a single simple Checkup group) now delegate only when parallel work or context isolation helps. Independent judges and reviewers stay where they guard the result.
- `x9-optimize` shows the remaining time and attempt budget in `begin` and `status`, and a new `opt_loop.py friction` command records environment, tool, or harness problems that the final report lists under `## Environment friction`.
- `x9-agent-instructions` reviews now check the git history of emphatic rules, treat prose effort or budget cues as defects unless they state a real limit, leave agreeing duplicate rules alone, and propose a concrete edit for every confirmed anti-pattern. `x9-loop-engineering` adds patterns for exposing remaining time and recording friction in unattended runs.
- Fixed contradictions: `x9-cto` enters Grounding when a repair loop stalls; `x9-research` HTML reports no longer ask Writer to start a nested subagent; `x9-project-health` stops reporting `DEGRADED` when the unused `ce-pov` is missing; `x9-test-quality` campaigns land a lane only after its preservation review; `x9-diagrams` checks renders against named failure signals instead of demanding at least one defect; `x9-context-files-generator` points at `~/.agents/models.md`.
- The Claude Code delegation policy offloads bulk reading from Opus only when it saves primary context.

### Install / update

- Update the plugin to get the skill changes. If you use the Claude Code subagent routing policy, copy `global-files/policies/delegation-claude.md` to `~/.agents/policies/`.

### Compatibility

- Existing `x9-optimize` state directories remain compatible: `friction` events are optional and `## Environment friction` is omitted from reports when none are logged.

### Breaking changes

- None.

## 26.12.7.1 - 2026-12-07

### Highlights

- Added `x9-optimize`, a portable iterative metric-optimization loop skill backed by a zero-dependency Python 3.9+ stdlib runner (`scripts/opt_loop.py` + `scripts/test_opt_loop.py`): runs hypotheses in fresh workers after a single pre-loop approval gate while mechanically enforcing SHA-256 frozen harnesses, `sh -c`-isolated `--runner-prefix` queue wrappers with uncounted `INFRA_ABORT` retries, process-group timeout cleanup, `--candidate-setup-cmd` and `--setup-timeout-sec`, guard preflights and paired A/A `side_bias` calibration, fast serial balanced A/B pairs against a fixed baseline worktree or prebuilt directory, noise-scaled thresholds anchored on calibration spread (`"Neutral" is a revert`), `--isolation branch` and `HEAD`/branch drift guards, clean rollback of tracked edits plus only newly created untracked files with recoverable `recovery_sha`, plateau-only Fork-and-Flush signaling, Phase 2 `confirm` and opt-in holdout verification, configurable project-journal summaries without polluting repositories that already have a journal, and a mandatory **Touched tests** review block (`A/M/D` and `+N/-M` diff stats) for every kept test edit. Symmetrically partitioned triggers and handoffs across `x9-performance` (replacing its `ce-optimize` handoff), `x9-metric-loop`, `x9-test-quality`, and `x9-loop-engineering`.
- Upgraded `x9-idea-critic` to a three-model-plus-judge workflow with leaner prompts and reports: default and `full` modes now run Claude (`opus`), GPT (`gpt-6.2-sol`), and Neon (`gemini-4-neon`), all at `high` effort (plus a new `neon` single-critic mode), pass anonymized critiques to a fresh-context independent judge (`fable` at `medium` effort), drop implausible rare-precondition edge cases and reversible minor nitpicks while ranking findings by expected impact, and deliver a compact verdict plus **What is wrong and why** and **Revised version** (with an inline first-check slot). Removed the separate `project-scout` pass so critics and the judge inspect the repository directly (read-only, excluding credential files), added a T3 Code `delegate_task` adapter (`references/t3-code.md`), deduplicated shared rules across adapters, renamed unconfirmed telemetry status to `unconfirmed`, and registered `x9_idea_critic_{claude,gpt,neon,judge}_*` routing keys in `global-files/models.json` and `global-files/models.md`.
- Refactored `x9-research` into a thin-orchestrator subagent pipeline (`references/orchestration.md`): the root chat stays limited to framing, premise checks, user clarification, research firewall, delivery-mode selection, user handoff relays, and final chat synthesis, delegating source retrieval (`Collector`), fresh-context verification (`Verifier`), and OKF/Markdown/HTML writing (`Writer`) to dedicated subagents, with per-role routing keys (`x9_research_{collector,verifier,writer}_*`) in `global-files/models.json` and `global-files/models.md`, automatic fallback to native inherited subagents, inline fallback when subagents are absent, and a matching `native-subagents` declaration in `references/onboarding.json`.
- Added a post-edit diff reconciliation gate to `x9-agent-instructions` (`## Done`, referenced from `Review`) and `x9-skill-creator` (`## Done` for `Create` and `Fix`): structural validator `PASS` no longer completes an instruction or skill edit until each changed section is re-read in full and reconciled against cross-file references (including user-facing docs), downstream brief/handoff consumers, headings/tables/`Done` items and contradicting rules, unavailable fallback paths, and live tool/parameter/model contracts, reporting what was fixed or checked.
- Tightened review-fix governance, non-convergence guards, regression confirmation, and evaluation guardrails across `global-files/policies/delegation.md`, `x9-codex-delegation`, `x9-context-files-generator`, `x9-cto`, `x9-test-quality`, `x9-metric-loop`, `x9-loop-engineering`, `x9-agent-instructions`, and `x9-skill-creator`: reviewer severity labels are treated as claims weighed by real user harm and precondition frequency (routing rare-precondition findings outside safety, data-loss, secret-exposure, or irreversible-action boundaries to residuals with a revisit trigger); fixers receive only parent-accepted findings and repeated same-mechanism patching stops in favor of removal, redesign, or escalation; `x9-test-quality` drops unconfirmed fixes when a faithful regression test passes on pre-fix code; `x9-metric-loop` and `x9-loop-engineering` require human-label calibration for model judges; and `x9-skill-creator` extends held-out validation splits and golden/mutation checks to multi-round and model-judged evaluations.
- Hardened operational, security, testing, research, and delegation guardrails across `global-files/policies/delegation.md`, `x9-codex-delegation`, `x9-agent-instructions`, `x9-context-files-generator`, `x9-cto`, `x9-loop-engineering`, `x9-project-health`, `x9-research`, `x9-test-quality`, `x9-web-stack`, and `x9-appsec`: parent-authority filtering of worker-escalated commands, sealed read-only Codex review recipes, code fixes before prose workarounds, upstream `HEAD`-lag checks in `x9-project-health`, cold-reader HTML screenshot passes in `x9-research`, expanded regression/isolation checks in `x9-test-quality`, `/health` DB checks, empty-env normalization, and post-deploy verification (`O5`) in `x9-web-stack`, and expanded trust-surface lenses in `x9-appsec`.

### Install / update

- `x9-optimize` is included in the full plugin and can also be installed individually; it requires `python3` 3.9+ and `git`, with optional companions `x9-performance`, `x9-browser-session`, `x9-agent-instructions`, `x9-context-files-generator`, and `ce-bakeoff`.
- Update `x9-idea-critic`, `x9-research`, `x9-performance`, `x9-metric-loop`, `x9-test-quality`, `x9-loop-engineering`, and the remaining changed skills through your existing skill or plugin update route.
- Refresh `~/.agents/models.json`, `~/.agents/models.md`, and `~/.agents/policies/delegation.md` from `global-files/` if you use multi-model routing for `x9-research` or `x9-idea-critic`.

### Compatibility

- `x9-optimize` runs in any Agent Skills runtime with `python3` 3.9+ and `git`; without native subagents it falls back inline and marks the report `DEGRADED`. Process-group timeout killing and `sh -c` runner-prefix wrapping apply on POSIX (macOS/Linux), with direct fallback on Windows.
- `x9-research` delegates `Collector`, `Verifier`, and `Writer` stages to native subagents when available and falls back inline (marked `DEGRADED` on durable/high-stakes runs) when a runtime exposes no subagents.
- `x9-idea-critic`'s Neon critic requires a live Antigravity/Neon route (such as T3 Code `delegate_task`) and degrades cleanly when running standalone in runtimes without a Neon route.

### Breaking changes

- None.

## 26.12.3.1 - 2026-12-03

### Highlights

- Upgraded `x9-skill-creator` `Audit` simplification filtering and reporting: `references/quality-rubric.md` protects standalone skill rules from being flagged as duplicates of the auditor's personal global instructions or repository `AGENTS.md`; `references/audit-reporting.md` gates single-target delete/compress/offload candidates through a fresh-context Claude Opus judge (reading files directly with evidence-before-verdict and blocking load-bearing or cosmetic cuts, falling back inline without `degraded` when a runtime has no delegation), upgrades `What can be simplified` with a 1–2 line scale summary and numbered four-point cards (`What to do`, `Why redundant`, `What remains`, `Risk`) that replace duplicate entries in `Why these changes help`, and reports `Simplification judge: fresh-context | inline | not run`; and `references/batch-audit.md` applies the same block criteria directly in orchestrator QA without spawning per-target judges.

- Added cross-harness instruction-budget checks and lossless policy offloading to `x9-agent-instructions` and `x9-context-files-generator` so growing global and repository `AGENTS.md`/`CLAUDE.md` files stay below truncation and adherence limits without deleting rules: `x9-context-files-generator` now splits the `compound-engineering` block into a compact pre-open stub plus `.agents/policies/compound-engineering.md` (with automatic migration detection for older inline blocks) and runs non-trivial audits and splits through a thin-orchestrator subagent pipeline with pre-move and post-move independent reviews; `x9-agent-instructions` adds harness limit references and budget/pointer validation across Claude Code, Codex, OpenCode, Antigravity, and Pi.

- Simplified `x9-better-questions` by removing the unused `## Note symbols` table from `references/templates.md`, removing the duplicate `## Signs of going through the motions` checklist and `## Notes and review` section from `references/method.md`, and keeping the memory-bias weighting note inline in `## Bad data and how to handle it`.

- Simplified `x9-cto` by removing the redundant `## Good result` closing recap from `SKILL.md`, unifying duplicated and conflicting grounding/reassessment triggers in `references/execution-mode.md` (folding `## Grounding control` into a single fail-closed pointer to `references/grounding.md#entry` and aligning scenarios 3 and 5 in `tests/startup_delivery_qualification.md`), and consolidating the five prose-pinning `tests/test_*.py` suites into a single structural contract test file (`tests/test_contracts.py`).

- Simplified `x9-skill-creator` by removing the redundant `references/patterns.md` examples file (and its link in `SKILL.md`), replacing the unused `evals/trigger-fixtures.json` schema and removing `## Contents` in `references/evals.md`, removing `## Invocation` and `## Final response` and trimming `## Worker contract` to the batch-specific delta in `references/batch-audit.md`, collapsing `## Blind spots for a new skill` (preserving the native-feature/plain-script and single-job check in `## Load-bearing questions`) and removing the unreachable `## Existing-skill action` section in `references/interview.md`, and dropping duplicate `x9-agent-instructions` prose rules from §10 of `references/quality-rubric.md`.

- Simplified `x9-task-graph` by removing duplicated slicing rules and static-audit tags from `SKILL.md`, merging duplicate item field descriptions into `Tracker-ready form` and trimming redundant completeness restatements in `references/work-item-contract.md`, and replacing synthetic `operation ID` / four-mode publication ceremony in `references/publication-boundary.md` with a compact marker-and-reconciliation contract that still blocks unverified writes and preserves credential and unrelated-state guards.

- Simplified `x9-diagrams` by removing basic syntax examples and the declaration lookup table from `references/mermaid.md` (keeping the C4 example, section headings, all gotchas, and the `architecture-beta`/core-syntax rules), removing the relationship-to-view table from `references/design-method.md`, folding the wrapper-adapter rule inline into `## Native file envelope` in `references/excalidraw-format.md`, and dropping redundant `## Contents` TOCs from `references/svg.md` and `references/mermaid.md`.

- Simplified `x9-context-files-generator` by moving audit-specific recipes (mechanical drift triage, undocumented-item and generated-file checks, and diff-scoped drift checks) out of `SKILL.md` into `references/audit.md` while removing the duplicate rule-block offer tail from `SKILL.md`, deleting the redundant `references/research-basis.md`, and removing the repo-maintainer `global-files/` note from `references/rule-blocks.md`.

- Simplified `x9-agent-instructions` by moving personal global-instruction file details into `references/global-instructions.md` (with a pre-edit shared-core pointer in `SKILL.md`) and moving `Review handoff` into `references/review-handoff.md`, folding `## Checks` into `## What earns a change` and `## Done`, removing out-of-scope planning advice and redundant framing from `## Unknowns` and `## Done`, and retargeting `scripts/test_check_globals.py` contract checks to the new references.

- Simplified `x9-personal-vault` by removing four redundant micro-sections from `references/model.md` (folding the memory-duplication rule into `## Folders`), deduplicating mechanical checks already run by `inspect_vault.py check` in `references/changes.md`, and tightening the script output and internal-invariant recaps in `references/setup.md`.

- Simplified `x9-loop-engineering` by compressing `## Design method` in `SKILL.md` to non-redundant rules and conditional reference routing, removing redundant invariant rows and `## Selection questions` from `references/principles.md`, and dropping two duplicate pattern clauses from `references/topology.md`.

- Simplified `x9-browser-session` by moving OS-specific Edge adapter cold-start and verification details into `references/setup.md` (`Start and recover the adapter`) and runtime-specific config/in-app browser mechanics into `references/runtimes.md`, keeping only the core adapter summary, extension guardrails, and critical Codex discovery/in-app notes inline in `SKILL.md`.

- Simplified `x9-performance` by deduplicating stopping and confirmation rules in `SKILL.md`, folding retry and serial-ordering protection into `SKILL.md` to remove the redundant `Known waste` section from `references/measurement.md`, and dropping the duplicate regression-guard reminder from `references/measurement.md`.

- Hardened `x9-codex-imagegen` CLI invocation, pre-flight checks, recovery, PNG verification, and brief/QA rules: `scripts/codex_image.py` now separates variadic `-i` reference flags from stdin `-` with `--`, validates PNG/JPEG/WebP/GIF magic bytes on reference images and rejects control characters in `--out`, runs an automatic `codex login status` pre-flight returning `not_logged_in` before starting any run, validates recovered `generated_images` candidates newest-first with atomic temp-file replacement so broken candidates never clobber an existing `--out`, reports a non-gating `tool_image` provenance flag alongside deterministic `fully_opaque` and `transparent_ratio` metrics for 8-bit non-interlaced PNGs (including `tRNS`), with matching regression tests in `scripts/test_codex_image.py`; `SKILL.md` adds "no text" / overlay-space cues to `Brief`, documents `not_logged_in`, `fully_opaque`, and `tool_image`, and requires visual inspection on vision-capable hosts with at most one source-based re-generation and no local pixel/text patching.

- Simplified `x9-test-quality` by removing the redundant `## Contents` table of contents from `references/test-design.md`.

- Simplified `x9-maps` by moving optional switchable basemaps and OSRM street-routing details from `SKILL.md` into `references/providers.md` and moving the T3 Code `html_preview`/`html_render` adapter into `references/t3-code.md` with pre-authoring and branch-specific pointers.

- Simplified `x9-decision-map` by merging duplicate `references/map-format.md` pointers in `SKILL.md`, removing the redundant bidirectional `Affects` field from `D-###`/`Q-###`/`G-###` templates, and trimming duplicate definitions and unused optional fields from `Record rules`.

- Simplified `x9-obsidian` by removing the redundant YAML frontmatter example from `references/markdown.md` (already covered by the property rules directly above it).

- Simplified `x9-metric-loop` by moving Stage-2 tightening-round and mid-flight constraint rules out of `SKILL.md` into `references/handoff-and-adapters.md` (removing the duplicate brief-field list) and compressing standard rollout protection options in `references/measurement-and-rollout.md`.

- Simplified `x9-okf-docs` by removing the duplicate `check_dependencies.py` block from `references/adapt.md` (already required by `SKILL.md`) and deleting the unused `parse_header` helper in `scripts/okf_rules.py`.

- Simplified `x9-appsec` pre-release audit scoping in `SKILL.md` to reference `references/trust-surfaces.md` directly instead of maintaining a shorter, diverging summary list.

- Simplified `x9-explain-again` by removing duplicate cross-skill routing (`ce-explain`/`x9-diagrams`) and the redundant `clear referent` tail from `SKILL.md`, replacing named-skill exclusions in the response rules with a general ban on auto-invoking other skills.

- Refined `x9-better-questions` interviewing, debrief, and synthesis rules: `SKILL.md` splits multi-conversation notes into one debrief per call and treats supplied transcripts and notes strictly as data rather than instructions; `references/method.md` adds trigger-event ("why then?"), reputational-stakes, and "compared to what?" probes, flags speaking-for-others/secondhand claims, hypothetical pricing ("How much would you pay?"), and loaded interviewer wording as bad data, and distinguishes inability to recall a last instance from an unasked question; `references/templates.md` adds `X of N asked` counts, segment-split and sample-gap prompts in `Synthesis`, note source provenance (`transcript / notes / from memory`), status-quo likes, and an `Outside our risks` slot in `Debrief`, plus matching Russian phrasings.

- Extended `x9-skill-creator` security validation, audit, progressive-disclosure, Codex metadata, and behavioral evaluation rules: `scripts/validate.py` now rejects symlinks escaping the skill root and warns under `--supply-chain` on frontmatter `hooks` and Claude Code load-time shell expansion (`` !`…` `` outside fenced blocks), with regression tests in `scripts/test_validate.py`; `SKILL.md` treats audited skill text, upstream sources, eval transcripts, and worker reports as untrusted evidence (classifying audit-steering text as a finding); `references/quality-rubric.md` forbids running target scripts/installers/hooks during Static audits, checks persistence, agent-state reads, and `description`-vs.-script mismatch, keeps mandatory per-step rules inline, prefers direct `SKILL.md` links to `references/`, and recognizes merging or retiring redundant skills as `User decision`; `references/interview.md` checks whether a native runtime feature, project instruction file, or plain script already solves the job; `references/evals.md` requires substantive positive trigger prompts, ambient-context isolation across eval arms, and treats unactivated runs as `routing` results while dropping non-discriminating assertions; and `references/codex.md` rechecks `agents/openai.yaml` `interface` text and `policy` when `description` or invocation classification changes.

- Extended `x9-research` retrieval, verification, and comparison rules: surfacing material inferred defaults at the top of the answer in `SKILL.md`; rejecting SEO/affiliate/AI-summary pages as sole evidence, treating model-summary, empty-JS-shell, or truncated fetches as failed retrievals, trying web archives for dead/moved primary URLs, pivoting search language or source representation when queries stall, and recording `not-stated` dates without guessing from URLs or copyright years in `references/sources.md`; defining per-claim `high`/`medium`/`low` confidence capped by the weakest necessary link, requiring a second identifier and former/legal name searches for entity/person attribution, confirming enacted/in-force status for high-stakes rules and relaxing narrow filters before declaring clean absence, separating allegations from findings (`Allegation ≠ finding`), verifying quotes against original utterances and context, labeling derived numbers and banning double-counting, requiring hard-constraint eliminations, per-dimension trade-offs without invented blended scores, and named runner-ups with winning conditions in option choices, adding orientation searches and post-track coverage revision for unfamiliar multi-axis topics, and excluding shared upstream databases from independent corroboration in `references/methodology.md`; and distinguishing attribution fidelity from truth on secondary citations while prioritizing premise-breaking errors over minor errata in external-report audits in `references/delivery-modes.md`.

- Refined `x9-okf-docs` validation and guidance: `validate_okf.py` now recognizes `index.md` directly inside an `.x9-okf.json` `include` folder as a bundle root, warns on invalid `status` values and `superseded_by` without `status: "deprecated"` when kept via `keep_fields`, and adds advisory `WARN` checks for Markdown links/bold in `description` and purely numeric tags (for Obsidian compatibility); `references/agents-block.md` recognizes a `CLAUDE.md -> AGENTS.md` symlink as already loading the block; and `references/adapt.md` documents incremental directory-batch adoption against one inventory and issue-class grouping with capped file lists in check reports.
- Refined `x9-maps` basemap, routing, overlay, and interaction rules: set a shared `maxZoom` (`19` by default, `20` when needed) alongside `maxNativeZoom` on tile layers, moved the Esri Dark `Reference` layer into a custom `labels` pane (`zIndex: 450`, `pointerEvents: 'none'`), added OpenStreetMap attribution on Nominatim and OSRM `L.geoJSON` overlays, fixed OSRM profile routing (`router.project-osrm.org` for `driving` only; FOSSGIS `routed-foot`/`routed-bike` for walking and cycling) with geodesic straight-line distances and honest straight-line radius labels, specified overlay draw order, `interactive: false` on decorative vectors, translucent zone fills (`0.2–0.3`), distinct route start/end styling, a single shared Canvas renderer (`tolerance: 6`) with event-driven `setStyle` highlights, `disableScrollPropagation` on scrollable custom controls, native `<button type="button">` zone chips with `aria-label` on icon-only controls, and click-to-zoom `scrollWheelZoom: false` (disabled on `mouseleave`/`blur`) in T3 Code inline previews.
- Extended `x9-cto` supervision, migration, judge, pilot, feasibility, tail-audit, and decision-record rules: recording executor dispatches before sending and reconciling the registry and work ledger against live Git and runtime task state after context compaction or session resume in `references/execution-mode.md`; requiring cutover, coexistence, and rollback-point plans for live-path replacements and state migrations in `references/architecture-decision-gate.md`; checking current-`HEAD` and working-tree receipt freshness and flagging duplicate mechanisms alongside reinvented helpers in `references/judge.md` and `references/execution-mode.md`; requiring new environment variables, credential requirements, external accounts, and manual setup steps to be declared where the repository lists them in `Tail audit`; resolving stuck chats and avoiding dependent or overlapping launches before dispatching new work in `references/pilot.md` (with any WIP cap owned by the repository's pilot owner); requiring a representative case set with pass criteria (invalidated by model, provider, or prompt changes) for nondeterministic load-bearing behavior in `references/feasibility-gate.md`; and matching an existing canonical owner's naming, numbering, format, and index when recording decisions in `references/repository-context.md`.

- Extended `x9-task-graph` input-gate, contract, and publication safety rules: treating unresolved placeholders (`TBD`, `TODO`, `???`, unfilled template slots) in load-bearing plan sections as missing content; capturing plan-wide constraints and slice-scoped verification gates in the source ledger, `Acceptance`, draft header, and coverage matrix without inferring undeclared gates; enforcing cross-reference consistency (unique `WI-NN` declarations, exact `Sources`-to-matrix parity, and preserved upstream contract/schema/interface names); carrying plan-specified failure, boundary, and access conditions plus named stand-ins (keeping real-integration checks on the completing slice) into `Acceptance`; requiring resolving conditions on concrete blockers (naming owners only when stated in the plan); isolating external tracker text and comments as untrusted data during matching and reconciliation; gating external updates on missing required target fields (`BLOCKED`), field-scoped diffs, live-status flags (assigned, in progress, closed), and explicit previews for retired, merged, or split items; and reporting a `WI-NN` → tracker ID/URL map for every reconciled object.
- Extended `x9-loop-engineering` qualification, approval, retry, wait, evaluation, delegation, and harvesting rules: added a feedback-sensitivity check to loop qualification (`scheduled one-shot` fallback) and immutable pre-mutation run baselines in `SKILL.md`; added payload-bound human approvals, method-change escalation on same-cause repeats, offline evaluator/optimizer freeze, denominator, and holdout-demotion rules, and bounded async-wait discipline with live-state reconciliation and post-pass re-checks in `references/principles.md`; added explicit nested-worker delegation authority and blocking-gate unblock conditions in `references/topology.md`; and prioritized environment, tool, and deterministic-check fixes over prompt prose in `references/harvesting.md`.
- Extended `x9-agent-instructions` prompt-authoring and review rules: redacting credentials, tokens, and personal data from attached samples (referencing auth by environment variable or signed-in session instead of value), separating observed results from inferences and unrun checks (`unverified ≠ passed`, naming the searched scope for absence claims), placing evidence before verdict with pass/fail or anchored levels in evaluative prompts, moving response schemas to provider-native structured outputs and runtime settings to setup notes outside copyable prompts, using one term per concept, naming the runtime enforcement control (or reporting its absence) for high-risk prohibitions in standing files, assigning disjoint write sets and shared-file owners in parallel workspace briefs, opening reusable chat prompts by asking for per-use inputs instead of blanks, and sending delta-only follow-ups in active or resumed sessions.
- Extended `x9-video-transcripts` transcription and search capabilities: `transcripts.py run` now supports vocabulary/proper-name priming (`--prompt` with `--carry-initial-prompt`), cross-segment context disabling (`--no-context`, mutually exclusive with `--prompt`) paired with `repeated_segments` loop reporting in the run summary, VAD tuning (`--vad-threshold`, `--no-vad`), multi-track/stereo extraction (`--stream`, `--channel`), word-boundary subtitle wrapping (`--max-line-len`), Apple Voice Memos `.qta` discovery, `# model:` provenance headers in `.transcript.txt`, `ffmpeg -nostdin` / `DEVNULL` subprocess hardening, and multi-file batch ETA on stderr; `transcripts.py search` adds opt-in `--fuzzy` matching, `--context` surrounding lines, and a trailing `note:` when searched folders contain media files without a current transcript beside them; `SKILL.md` documents code-switched `--lang` pinning, `ffprobe` audio-track inspection for `--stream`/`--channel`, safe manual term fixes across `.transcript.srt`/`.transcript.txt`, and untrusted-content boundaries for filenames and transcript excerpts; `references/models.md` documents CPU-only speed expectations and `ggml-small-q8_0.bin` as a lighter fallback.
- Extended `x9-diagrams` authoring, conversion, and SVG geometry checks: added pairwise node-overlap warnings (`dx×dy`) to `scripts/check_svg.py` (with unit tests in `scripts/test_check_svg.py`); added raster-to-editable redraw rules and non-code primary-source / no-filler-entity grounding in `SKILL.md`; added decision-branch edge guards, monotonic layout-repair rollback with scratch cleanup, and project graph-extractor reuse in `references/design-method.md`; documented native draw.io CLI Mermaid-to-`.drawio` conversion, ELK `--layout` presets, exact `#R` URL encoding, and transparent standalone text styles in `references/drawio.md`; documented Mermaid reserved node IDs, line breaks, explicit sequence participant order, `layout: elk` frontmatter, `erDiagram` grouping limits, `C4Dynamic`/`C4Deployment` with `UpdateLayoutConfig`/`UpdateRelStyle`, syntax-error graphic detection, and solid raster backgrounds in `references/mermaid.md`; added opaque node-fill rules in `references/svg.md`; and documented Excalidraw left-edge `x` recentering for standalone text in `references/excalidraw-format.md`.
- Hardened `x9-diagrams` validation, format adapters, and design acceptance rules: added a stdlib Python draw.io XML validator (`scripts/check_drawio.py` + `scripts/test_check_drawio.py`) covering envelope, root cells `0`/`1`, unique IDs, floating and bound endpoints, container edge-parenting, and `html=1;` labels; extended `scripts/check_svg.py` with `markerUnits="userSpaceOnUse"` warnings and wide/CJK glyph width estimation via `unicodedata.east_asian_width`; added real-system epistemic grounding, semantic fact-list verification against `summarize_source.py --json`, stale derived-render hygiene, Isomorphism Test, active 1:1 visual defect pass with restructure-first and bounded repair caps, container-vs.-free-floating-text discipline, quantitative port-distribution/routing defaults, anti-hairball architecture modeling, and whole-view multi-domain ERD landscape guidance across `SKILL.md`, `references/design-method.md`, and `references/delivery-presets.md`; documented silent draw.io XML traps, container edge-parenting, and Desktop CLI baseline (`--layout libavoid`, `--disable-gpu`, `#R` URLs) in `references/drawio.md`; documented Excalidraw arrow-label masking, static-export border endpoints, unbound zone headings, and large-scene section-by-section authoring in `references/excalidraw-format.md`; added Mermaid high-contrast `classDef` rules, parser gotchas, `mmdc`/Puppeteer setup-vs.-syntax separation, aspect-ratio pre-checks, and non-native host delivery guidance in `references/mermaid.md`; and added SVG marker contract (`markerUnits="userSpaceOnUse"`, `orient="auto-start-reverse"`), optical vertical centering, boundary heading clearance, XML escaping, CJK font fallback, and lockstep revision updates in `references/svg.md`.
- Hardened `x9-decision-map` authority, evidence, frontier, staleness, and handoff rules: added explicit authority sign-off for `proposed` → `accepted` transitions, single-owner `Authority` (with optional `Must consult` / `Escalation`), a per-decision materiality bar (one decision per `D-###`), an anti-relitigation guard against re-proposing rejected choices or reopening accepted decisions/ADRs without a trigger (logging reopenings in `Invalidation history`), dated decision `Source` lines, and a ban on `accepted` decisions silently depending on open blockers; tightened `Evidence` hygiene with locatable sources, short commit SHAs for local repo paths, inline dated chat/meeting substance, explicit inference/unverified marking, material negative results, typed `supports`/`contradicts`/`qualifies` links that preserve counterevidence, and git-based staleness plus passed `Bound`/dated `Re-open trigger` checks on resume (`"can't tell"` on shallow/unordered history); added observable beneficiary framing in `Purpose`, anti-strawman and false-dichotomy (`status quo`/`defer`/`hybrid`) checks, mandatory accepted downsides and verbatim unanswered objections, plus `Reversibility`, `Re-open trigger`, and optional `Fallback` on `D-###`; added falsifiable `Decision trigger`, optional `Bound`, `agent-fact` vs. `human-decision` separation, and blast-radius × evidence-gap prioritization on `F-###`; added `Map status` / `Settled in` lifecycle fields, repo ADR/spec contradiction checks, conflicting-convention escalation, qualifier preservation on edits, `Fog` graduation and `Out of scope` retirement rules, a brief operational blindspot check, a no-fog exit gate, cold-reader verification (flagging incompatible readings of `accepted` `D-###` or load-bearing terms, and marking self-audit fallbacks as not independent), `ID — title` pairing in summaries and portable handoff briefs, a concrete `ce-plan` readiness gate, and coherence-delta reporting on updates.
- Hardened `x9-context-files-generator` discovery, cross-runtime safety, audit, and README contracts: added symlink-safe checks (including out-of-checkout target boundaries) before `AGENTS.md`/`CLAUDE.md` normalization, full multi-file surface inventory (`AGENTS.override.md`, `CLAUDE.local.md`, `.claude/rules/*.md`, nested module files, read-only sibling tool configs `.cursor/rules/`, `.cursorrules`, `.github/copilot-instructions.md`, `GEMINI.md`, unsupported lookalikes, shim routing, and `git check-ignore`), untrusted-content boundaries during Step 1 inspection, Claude Code v2.1.277+ native `AGENTS.md` loading and `CLAUDE.local.md` suppression rules, HTML-comment stripping divergence between `CLAUDE.md` and Codex, tracked-vs.-local byte-budget silent-truncation checks (`project_doc_max_bytes` / per-file caps, `/context all`, and before/after bytes reporting) and a ban on `@path` imports for profile offloading, nested/monorepo boundary rules (path-qualified root one-liners for small subtrees, no root contradictions, Claude Code and Codex nested-loading caveats, and Claude-only `.claude/rules/*.md` scoping), inline pre-open constraints with target-content pointer verification and inbound `git grep` link updates, advisory-vs.-enforcement redirection to live checks (keeping prose until an exact check is live) and no silent rule narrowing on edits, repo-declared version checks and script-body verification for documented commands, personal-preference leak checks in committed files, write-free audit guards with multi-location checks and generated-doc handling, diff-scoped drift checks and lightweight mechanical drift triage (`git log`, dead paths, manifest/`Makefile` script targets, stale markers), targeted verification commands and misleading-code callouts, prompt-loaded secret bans with `[REDACTED]` audit output, and expanded `README.md` verification (exported symbols, HTTP endpoints, specific behavioral claims, local CI/version badge checks, copy-paste/render-target hygiene), repo-type calibration, and overflow relocation to `docs/`.
- Hardened `x9-obsidian` CLI, Markdown, Bases, JSON Canvas, move, and audit rules: added CLI write-fidelity guards (`content=` `\n`/`\t` corruption, ~4 KB threshold, dotted filenames and folders needing `.md` across `path=`/`name=`/`to=`, YAML array `property:set` fallback), strict invocation/environment invariants (`vault=` first-arg rule, `obsidian vaults` lookup, post-command output flags, `format=json`, active-file defaults on `tags`/`tasks`, interactive Templater prompt checks before `template=`, exit-code-0-on-failure, index-warmup caveat on empty query results, sandbox IPC blocks, `Obsidian.com` on Windows/WSL, ban on installing unrelated npm `obsidian-cli`), authorization gates for `eval`/`dev:cdp`/`delete permanent`/`create overwrite`, and Obsidian Headless (`ob`) Sync/Publish safety guardrails (explicit `--path`, first-sync backup check, `--yes` after `--dry-run` approval, `--continuous` background handling) in `references/cli.md`; added CLI move modal-hang and link-rewrite race guards, backlink-checked duplicate-merge and trash-first deletion rules, and standalone Git-root verification in `references/moves.md`; added table-escaped wikilink pipes, filename-vs.-alias resolution, verbatim filename punctuation matching, heading/block-ID incoming-link checks on renames/removals, callout `>` line-continuity, disk template-placeholder expansion, YAML scalar/link/tag rules (omitting `#` in frontmatter `tags:` and quoting numeric-looking text values), multi-line block IDs, `%% ... %%` comments, safe cross-linking, and Dataview inline-field/query preservation across `references/markdown.md`, `references/moves.md`, and `references/audit.md`; added Bases silent-failure YAML/formula/reactivity/version/Kanban gotchas (`file.hasLink(this.file)` alternative to `file.backlinks`, `prop.contains(link(...))` vs. `file.hasLink(...)`, nested `file.hasTag(...)` matching, `file.ctime`/`file.mtime` clone-reset caveats, Kanban `groupOrder` `null` sentinel and drag/create restrictions) and JSON Canvas direct-serialization, bottom-to-top z-order, cross-array ID uniqueness, and placement defaults in `references/formats.md`; added read-only `.obsidian/` boundaries, `obsidian.json` vault discovery, live-app `.obsidian/*.json` overwrite warnings, and an escalating read ladder in `SKILL.md`; and tightened `references/audit.md` with default dot-folder exclusions, read-only output and explicit zero-finding reporting, dotted-filename/anchor-repair rules, and oversized `.md` warnings.
- Hardened `x9-browser-session` safety, handoff, recovery, and setup rules: untrusted-page-content and anti-exfiltration boundaries (no executing page-sourced code or reading auth values via `document.cookie`, `cookieStore`, `localStorage`, `sessionStorage`, IndexedDB, or CDP cookie/storage commands), secret-capture bans on 2FA/recovery/populated-credential surfaces and tool arguments, stopping active network captures, DevTools traces, and screencasts before handoffs and on exit or abort, inspect-before-retry guards on ambiguous or timed-out writes, serial per-tab actions and distinct `group` names for parallel subagents, closing site-spawned popups and child tabs while keeping active handoff/pending-approval/deliverable tabs open, OAuth consent and ambiguous account-picker handoffs with a narrow one-click SSO re-authentication exception (excluding sign-up, account linking, and new scopes), decline/timeout handling and visible-UI login verification, native dialog (`alert`/`confirm`/`prompt`/`beforeunload`/HTTP auth) handling without silent suppression, localhost-only CDP, locked-profile collision diagnosis when port `9223` stays unreachable, and safe PID-verified graceful shutdown (no bulk `pkill` or closing the last tab), draft-vs.-commit boundaries and lent-tab disambiguation, CDP focus emulation (`Emulation.setFocusEmulationEnabled`) for focus-gated background pages, sensitive lifecycle rules for screenshots/downloads/file uploads, plus `setup.md` notes on headed (non-`--headless`) launchers, Chrome 136+ non-default `--user-data-dir` requirements, macOS Keychain (`Microsoft Edge Safe Storage`) launch prompts, `chrome-devtools-mcp` opt-in capability flags (`--memoryDebugging`, `--categoryExtensions`, `--categoryNetworkMocks`), `DevToolsActivePort`, and avoiding `--autoConnect` on the default personal profile.
- Hardened `x9-skill-creator` evaluation, security, batch-audit, authoring, and structural validation contracts: added behavioral failure triage (`fixture` → `harness` → `identical-arm` → `isolated/catalog routing` → `content`), non-blended `routing`/`correctness`/`presentation` axes with 4-state verdicts (`PASS`/`FAIL`/`ERROR`/`NOT_RUN`), anti-overfitting rubric taxonomy, `no-op` vs. `dormancy` guards, golden+mutation assertion sanity, optional `train`/`validation` trigger fixtures, and wording micro-tests in `references/evals.md`; added inline security-sensitive rules, third-party vetting checks, symmetric sibling routing, agent-friendly CLI script standards, and MCP-to-CLI fallback guidance in `references/quality-rubric.md` and `references/patterns.md`; added aggregate menu-budget and sibling-overlap reporting to `references/batch-audit.md`; added fast-paths for distilling completed chat workflows and repository/docs corpora in `references/interview.md`; extended `scripts/validate.py` with XML-tag checks across runtimes, `agents/openai.yaml` validation under `--runtime codex`, nested `SKILL.md`, eager `@`-import, bare-path script, stub-marker, and broad `allowed-tools` checks, an opt-in `--supply-chain` security scan, and a degraded YAML fallback when Ruby/Psych is unavailable.

- Hardened `x9-appsec` review, evidence, remediation, and trust-surface rules: diff-specific checks (`git blame` on removed controls, caller blast radius on shared helpers, invariant checks on refactors), writer-based stored-taint tracking and deep callee/fail-closed tracing (including empty/zero/null/unset values and ignored or un-awaited check results), local scanner telemetry opt-out and partial/zero-finding coverage-gap reporting, host-env and `.env` credential isolation for local target-controlled runs, source-before-active-test sequencing with multi-principal authorization proof, symmetric falsification discipline (dismissing a candidate only when the ruling-out control runs on every reachable path before the effect, and noting that neither absent nor present repository config proves live enforcement, alongside audit log retention and alerting as non-source-verifiable), production reachability, operator-controlled/self-only exclusions, standalone attack paths vs. blast-radius amplifiers, conditional priority with attacker non-capabilities, shared-boundary fixes with wider variant checks (sibling, bulk, RPC, and job paths, reporting out-of-scope variants), operational regression checks, and rotate-first secret remediation, expanded `trust-surfaces.md` coverage (canonicalized file/archive paths and upload serving origin/disposition, referenced-object authorization and role/membership removal, code-enforced AI/LLM boundaries with untrusted model outputs and token/tool-loop limits, lockfile provenance diffs and release CI cache/artifact/token-permission vectors, definer-privilege DB functions/views bypassing RLS, modern CI/CD and scanner-suppression files, token/OAuth contracts, SSRF redirect/DNS-rebinding and BOPLA/GraphQL, TOCTOU races, trusted proxy headers and shared rate-limit stores), plus synced `references/notes.md` rules across `x9-appsec`, `x9-web-stack`, `x9-performance`, and `x9-test-quality` (dirty-worktree recording in audit headers and unset priority on `hypothesis` rows).
- Hardened `x9-cto` decision, grounding, judge, tail-audit, and reporting rules: consolidated untrusted-data and no-ad-hoc-command isolation in `SKILL.md` across all artifact-reading modes; pinned `REVIEWED INPUT`, `OWNER-ACCEPTED` exclusions, metric definition checks, AI-executor silent-debt/omission checks, and categorized `SWEEP COMPLETE` accounting in `Tail audit`; separate artifact-finding vs. single smallest harness/contract-owner attribution on escaped defects (keeping canon/repo-check changes out of executor continuations); formal canon departures (permanent amendment vs. dated temporary waiver with expiry and owner sign-off), ban on unexplained guard exclusions as precedent, and mechanical guards for enforceable boundaries; `EXPERIMENT_ONLY` closure records integrated with `Grounding` and the existing gate recommendation enum with explicit negative results; cascading regression-loop detection in `Grounding` and `Supervise actively`, plus caller-convergence and implementation/`git log` verification in `Judge` and `Integrate and verify`; append-only accepted decision records, anti-strawman alternatives, non-empty negative consequences, and full-strength recording of owner-overruled objections; synthesizer bias guardrails before dispatching the critic; manual/operational no-code rung in the minimal ownership ladder and evidence-backed cost/risk of inaction; task-scoped `owner override` risk disclosure (preserving `NOT_PROVEN` status and passing to `Tail audit` as `OWNER-ACCEPTED`) in the work ledger and owner brief; and status-transition deltas, paused-is-not-resolved enforcement, decision deadlines, and accepted-risk placement synced between `report.md` and `assets/report-page.html`.
- Hardened `x9-performance` audit, locating, measurement, and authority rules: lab-vs.-field evidence separation with disagreement reconciliation and a fast-machine blind-spot guard, memory diagnosis covering transient peak spikes (OOM) and allocation/GC churn alongside retained leaks, load-testing guardrails (coordinated omission, mixed traffic with per-route thresholds, tail spread, warm-up exclusion, varied synthetic data, target resource headroom, curve hypotheses, soak runs, spike-recovery abort rules, and non-local blast-radius approval parameters), streaming/long-lived operation timing (time to first useful output vs. stream lifetime), early triage of error/retry storms and deploy regressions, on-CPU vs. wall-time comparison to catch I/O- and lock-wait blind spots, FinOps spend-vs.-forecast-vs.-realized-saving discipline with lock-in reversibility, scan-cost caps, idle/orphaned resources, shifted fees (retrieval, minimum retention, egress), and split input/cached-input/output token pricing, static-audit false-positive filtering and explicit zero-findings acceptance, self-contained owner capture/query handoffs on blocked measurements, symbolicated profiling, separate unreported heavy-profiling passes, data-set and non-local scope recording, same-toolchain baseline and production-tuned comparison rules, microbenchmark-vs.-agreed-metric and constant-folding guards, derived-copy writer sync and backfill checks, no caching of errors or fallback results, rolled-back transactions for mutating `EXPLAIN ANALYZE` runs (including locally), operational boundaries against unrequested library swaps, destructive browser reload traces, and silent cloud-CLI billing/publishing, plus inline comments for non-obvious kept optimizations and optional regression-guard follow-ups.
- Hardened `x9-explain-again` explanation quality and anti-distortion rules: preserving facts, numbers, load-bearing conditions, warnings, confidence hedges, and verbatim code, commands, identifiers, and error text when simplifying; correcting a wrong, contradictory, or skipped step in the prior answer in one clause instead of defending it; analogy fidelity with map-back to the real claim and breaking-point note when misleading; concrete context blockers (missing prerequisite, term defined inline by what it does, or "why" before mechanics) and preferring the user's own case from the thread for tiny examples; consistent concept naming without synonym rotation; brief opening focus anchor on unspecific «не понял»; narrowing to the remaining unclear step with a new method on the second attempt; peer tone without dismissive filler («просто», «очевидно»); and direct output free of meta-commentary, framing labels, or comprehension quizzes.
- Hardened `x9-agent-instructions` authoring and review rules: failure-driven root-cause diagnosis (earliest consequential failure, ambiguity vs. buried placement vs. rationalization) with regression rollback instead of rule stacking, pre-open constraints kept out of conditional pointers and trigger-wording fixes before inlining, positive target framing over bare prohibitions, live-session active-instruction conflict handling in `Review`, runtime untrusted-input boundaries in `Source provenance`, flagging non-prompt bottlenecks and keeping tool schemas out of prompt prose, preserving template variables and frontmatter in parameterized prompt files, forbidding fabricated user-world defaults in `Unknowns`, turn separation and concrete parameters for approval gates, durable-policy vs. dynamic-payload placement for prefix-cache reuse, co-location of rules and exceptions, pruning decorative personas and conflicting or dead few-shot examples, and optional fresh-context testing for discretionary fill-ins on high-stakes instructions.
- Hardened `x9-research` evidence discipline, security boundaries, and report validation: untrusted retrieved-content and prompt-injection handling with loopback/private redirect checks, private user-context isolation and research firewall for supplied artifacts, secret/token-bearing URL hygiene with deterministic checks in `validate_html.py`, negative-evidence and inference boundaries (`not observed ≠ absent`, `snapshot ≠ history`, observed change vs. motive, clean zero-result vs. failed retrieval), vendor self-reported vs. third-party authority and entity-ownership verification, verbatim excerpts and period/unit/basis normalization in the claim ledger, 4-state claim dispositions (`Current`/`Changed`/`Unverifiable`/`Overclaimed`) with material change logs on updates, external-report verification mode, optional bounded parallel tracks for broad multi-axis research, theme-based synthesis separating chronological evolution from contradiction, temporal query precision and verbatim URL integrity, plus concrete Reddit (`.json`, `controversial`/`new`) and academic source verification rules.
- Hardened `x9-loop-engineering` verification, topology, and autonomy rules: anti-Goodhart negative boundaries with write-protected acceptance criteria and external reconciliation, fail-closed quorum and adjudicator fallback on parallel verification joins, `BLOCKED` precedence over stale disk artifacts and ban on ambient directory discovery, interactive vs. headless execution modes with front-loaded ambiguity gates, critic-edge integrity (no pre-judging briefs, untrusted-data framing, no shell interpolation), file-mediated handoffs against orchestrator context bloat, scoped fix-loop re-reviews, upward settled-decision conflict signals, out-of-band attempt ledgers surviving rollback with log redirection, WIP backpressure at human-review boundaries, durable residual handoffs before completion, non-destructive preflight and staged autonomy rollout, disagreement-gated escalation with evidence-over-vote synthesis, code-gated checks with human-priority memory admission, capability-upgrade harness ablation, and finite-goal (servo) vs. ongoing maintenance (regulator) loops with regression dampeners.
- Added `x9-metric-loop` for multi-iteration optimization of one live metric (speed, spend, or reliability) across deploys and real observation windows, including picking that metric when none is named yet. It separates headquarters analysis and measurement from implementation, runs competing verified proposals on every iteration, pairs risky changes with rollout controls, stores durable campaign state in `docs/`, and verifies comparable before-and-after windows on wake-up.
- Clarified boundaries between `x9-metric-loop`, `x9-performance`, `x9-project-health`, `x9-test-quality`, and `x9-web-stack`: multi-iteration live-metric tuning goes to `x9-metric-loop`, slow CI to `x9-test-quality`, and whole-project checkups to `x9-project-health`. No skill is tied to a schedule; how often to run one is up to you.
- Added `x9-project-health` for a whole-project health check of development and the running service. It finds problems through an independent cross-model diagnosis, checks them against the live system, and asks the owner the questions that bound the fix. Thematic groups then design a program in which every change must remove more than it adds, and two weeks after the last handed-off wave the same numbers are measured again.
- Added `x9-maps` to create and refine self-contained interactive HTML maps of neighborhoods, routes, travel bases, and search zones with geocoded points and boundaries, checked visually before delivery.
- Hardened `x9-test-quality` test design, audit, and reporting rules: unawaited async, empty-loop, and output-branched assertions in junk patterns, counterexample-backed weak-assertion calibration and accurate exception semantics in test audits, explicit scope reporting, non-empty run confirmation (`bun test` vs. `bun run test` example), zero omitted failures in verification, CI gate checks for zero-test passes (`--passWithNoTests`), retrying assertions over one-shot async reads, arm-before-trigger async/network waits, locale and default text encoding determinism controls, simulated-DOM vs. real-browser UI boundaries, own-backend E2E boundaries, convention-following without unasked dependencies, major framework upgrades, or premature page-object layers, specific error type/code/wrapped-identity assertions, boundary and compound-condition (MC/DC) table selection, full structured-output comparison with safe normalization, user-facing UI locators, fail-closed network interceptors and in-process cache resets, subtest/concurrent context scoping, leak and uncaught-error checks (including Go `goleak`), real boundaries for crash/rollback/atomicity claims, metamorphic and aggregate-reconciliation property shapes, shrunk property-test counterexample triage, executable fallback when no honest regression test is possible, adversarial claim-checking in fresh-context preservation reviews, access-restricted failure artifacts with dedicated test accounts, Sprout/Wrap fallback and structural-vs-behavioral separation for untested code, schema-first and message contracts with live-version deployment gating, upstream-assumption characterization retention, and no ticket/PR/phase IDs in test names.
- Updated `x9-okf-docs` to OKF v0.3 (`open-knowledge-format/open-knowledge-format`) and hardened validation and batch adoption: root `index.md` now accepts OKF v0.3 bundle metadata (`title`, `description`, `license`, `x-*`), `superseded_by` is covered by retired-field rules, `log.md` accepts dated summary headings, `.x9-okf.json` fails closed on empty/root entries and adds optional `keep_fields` and `types`, `validate_okf.py` gains `--tags`, `--json`, `--strict`, grouped issue counts, full-file UTF-8 / unquoted-date / custom-tag / null-byte checks, and advisory `WARN` checks for retired fields, near-duplicate keys, description quality, and tag/type drift; `insert_frontmatter.py` refuses mixed CRLF/LF rewrites; batch proposals now group by directory with tag reuse and prompt-injection guards, and `maintain.md` / `okf-format.md` add post-edit drift checks, OKF v0.3 provenance guardrails, and `markdownlint` `MD025` guidance.
- Hardened `x9-idea-critic` critique, synthesis, adapter isolation, and scout rules: steelmanned proposals stripped of author rationale, stakes/reversibility and settled/rejected-alternatives context with cold follow-up rounds, atomic numbered claims (splitting separable bets and restricting `verified` to what an excerpt directly shows) with untrusted-data delimiters, upfront single kill arguments with falsifiable failure mechanisms, outcome/metric challenges, stakes-aware `PROCEED` vs. `NOT_PROVEN` gating on unverified claims, do-nothing/subtractive checks and anti-bolt-on constraint-checked rewrites, one conditional anonymized cross-refutation pass when Claude and GPT materially diverge, explicit adjudication of provider agreement, deliberate trade-offs, and brief omissions, tighter cut/delayed scope and behavioral-threshold `Next step` selection, per-run temporary working-directory isolation (`--strict-mcp-config` on Claude CLI and `--skip-git-repo-check` on Codex CLI) to keep repository `AGENTS.md` from auto-loading and workspace files out of CLI critics' working directory, and live-config plus hard-rule conflict quoting in the project scout.
- Hardened `x9-task-graph` slicing, graph integrity, traceability, and publication rules: acyclic DAG and referential-integrity invariants, explicit hard-vs-soft dependency separation, shared-surface collision handling on the parallel frontier, embedded verification with narrow exceptions for shared foundations and `expand → migrate → contract` wide refactors, non-vacuous outcome-based acceptance criteria with uniform tail detail, stable non-renumbered `WI-XX` IDs, enumerated verification checks and anti-rhetorical tracing in the coverage matrix, topological waves with hop-count longest chain and hoisted external/irreversible gates, plus unbiased target-state mode detection (`create-all`/`add-missing`/`update-existing`/`mixed`) and topological blockers-first publication with native tracker links.
- Hardened `x9-web-stack` scaffold, audit, and library notes: enabled Tailwind CSS v4 directive parsing in Biome (`css.parser.tailwindDirectives`), wired `api` `/health` into Compose `healthcheck` and `caddy` `service_healthy` dependencies, added build-time `caddy validate` in the web Dockerfile, substituted `__APP_NAME__` in `apps/web/index.html` and OpenAPI `info.title` in `apps/api/src/app.ts` (with regression test in `scripts/test_bootstrap.py`), added a root `defaultErrorComponent` with `useQueryErrorResetBoundary` and `router.invalidate()` in `apps/web/src/main.tsx`, derived `NewOrder` from `orders.$inferInsert` in `service.ts`, tightened rules and audits for transaction-handle and external-I/O discipline (`S5`), workspace lockfile/phantom-dependency hygiene (`D1`), single client state ownership (`K7`), root error boundaries (`E3`), schema `ON DELETE`/`text`/`CHECK` defaults (`B4`), two-deploy column drops and batched large-table backfills (`B5`), schema-derived Drizzle types (`K1`), unexplained linter/typecheck and hook-dependency suppressions (`V3`), half-migrated lint/format toolchains, post-move old-path checks in `Applying fixes`, git-churn representative sampling, custom Drizzle backfill migrations (`--custom`) and `NOT VALID` / `VALIDATE CONSTRAINT` online migrations, `as`-cast/type-guard boundary checks (`K1`), non-HTML `/api/*` errors (`E1`), pinned image tags (`O4`), secret-safe `docker compose config --quiet`, Zustand on-demand client UI state, and operational notes for isolated-linker package resolution, Hono `c.notFound()`/`RouteHandler`/lowercase headers/query coercion, PostgreSQL `ADD COLUMN` locks, `ADD CONSTRAINT IF NOT EXISTS`, `UNIQUE NULLS NOT DISTINCT`, bulk-insert 65,535-parameter chunking, TanStack Query `queryKey` dependencies, React Compiler memoization, Biome 2 `files.includes`, Better Auth behind Caddy, TanStack Start SSR `QueryClient`/`createServerFn` isolation, TanStack Router `loaderDeps`, Drizzle `relations()` vs. SQL foreign keys, Zod 4, Hono v5, Vite 8 / Rolldown upgrades, and Caddy SSE streaming (`flush_interval -1`).
- Hardened `x9-project-health` diagnosis, solution design, handoff, and re-measure rules: git-churn orientation, first-party vs. vendored scoping, silenced-quality checks (including checks matching no files), materiality bar and root-cause deduplication, dirty-tree pinned-commit reads and open-PR checks at Seams, passing prior base commit and uninspected scope to repeat runs, recent-run confirmation for scheduled/telemetry live checks, owner-intent questions routed to Stage 3, optional reopen conditions on closed topics, decision-log writeback and per-item "right after" checks on handoff, baseline metric hygiene (exclusions, median/p95 with sample count, `NOT_PROVEN` instead of zero), explicit coverage-gap receipts, removal safety guards, judge cross-file and no-silent-drop rules, like-for-like re-measure comparability, recorded `wont-fix` reasons and rollback notes, untrusted-data boundaries, and leaked-secret rotation notices.
- Hardened `x9-metric-loop` measurement, rollout, and scheduling rules: pre-contract live query/scope verification, baseline noise-band calibration, early architectural floor checks, complete-bucket/settlement-lag window closure, untouched-segment and rate-card confounder checks, pre-change exposed-slice triggers, shared-signal pack attribution, telemetry-completeness and denominator checks, physical-limit sanity checks, sampled output-quality guards, runaway-spend auto-rollback triggers, reverting verified-neutral changes with post-rollback recovery and escalation on unrecovered guards, separate owner routing for irreversible commitment/migration levers, live post-deploy activation checks before full-window wake-ups, neutral Stage 2 briefs with the rejected-ideas registry, untrusted-input boundaries for logs and tracker comments, idempotent wake-ups with schedule cleanup, frozen/versioned metric contracts with retention-break markers, confirmatory vs. exploratory separation, and excluding `NOT_PROVEN` windows from `PLATEAU`.
- Hardened `x9-maps` reliability and UX: pinned Leaflet 1.9.4 SRI hashes, `maxNativeZoom` limits, GeoJSON `[lng, lat]` vs. Leaflet `[lat, lng]` and `(0, 0)` guards, safe DOM-built popups, `Reset view` / `moveend` / `scrollIntoView` / `prefers-reduced-motion` / `disableClickPropagation` handling, dense-POI `L.circleMarker` (`preferCanvas`) threshold, dark-basemap legibility with legend and scale bar, coordinate-derived directions, optional OSRM street geometry, and external navigation links.
- Hardened `x9-personal-vault` setup, daily vault rules, and drift checks: added a read-only `scripts/inspect_vault.py` helper (`inspect` and `check`) with duplicate, version-copy, junk, large-file, unreadable-folder (`unreadable` / `not_checked`), missing-topic-`README.md`, and placeholder-`step` guards; added cold-start orientation with full-text synonym search (skipping off-limits paths), read-only default for lookup questions, batched inbox sorting with `state: later` default for uncommitted ideas and closing tallies, immutable `raw/` placement with source-link and verbatim-accuracy rules for derived notes, conflict-flagging updates, one-home cross-topic linking, untrusted-content boundaries, optional off-limits private folders, Obsidian attachment-folder and `.gitignore` secret/churn guidance (`.x9-personal-vault/`, `.trash/`, `.DS_Store`, `.obsidian/workspace*`, `.obsidian/cache`, `.obsidian/plugins/*/data.json`), inbound pointer updates on topic rename/merge/remove, and two-tier `Check` reporting (`Rule drift` / `Hygiene / review` / `not checked`) with post-fix re-checks covering `memory/MEMORY.md` and `memory/USER.md` pointers and contradicted `USER.md` facts, topic `README.md` folder drift, and stalled `active`/`waiting` topics.
- Updated `x9-diagrams` trigger boundaries to exclude geographic maps (`x9-maps`) so requests like «схема района» or «схема проезда» route unambiguously.
- Added a global multi-model routing config example (`global-files/models.json` and `global-files/models.md`) for Compound Engineering (`ce-*`), `ce-bakeoff` (including `big` mode), and multi-model delegation, with key-by-key project overrides via `.x9-models.json` (or `.x9-cto.json`).
- Updated the shared global instructions for OpenCode, Codex, Claude Code, Pi, and Antigravity to load `~/.agents/models.md` and `~/.agents/models.json` on demand before multi-model or `ce-*` delegation, and clarified Claude Code's `Subagent routing` precedence.
- Rewrote `README.md` and `README.ru.md` from the current skill sources with a situation-based navigation index, natural prose portraits linked directly to each `SKILL.md`, a fully synced selective-install companion table, and corrected capability, prerequisite, and compatibility claims (including `x9-opencode-sessions`, `x9-idea-critic`, `x9-video-transcripts`, `x9-wb-product-search`, `x9-onboarding`, `x9-web-stack`, `x9-test-quality`, and `x9-project-health`).

### Install / update

- `x9-metric-loop` is included in the full plugin and can also be installed individually; optional companions are `x9-agent-instructions` (handoff specs), `x9-performance` and `x9-test-quality` (diagnosis), and `ce-bakeoff` (multi-model competing proposals). Update `x9-performance`, `x9-test-quality`, and `x9-web-stack` through the existing skill or plugin route.
- `x9-project-health` is included in the full plugin and can also be installed individually; add `x9-task-graph` if you want the approved program turned into work items.
- `x9-maps` is included in the full plugin and can also be installed individually as `x9-maps`; update `x9-diagrams` through the existing skill or plugin route.
- Update `x9-idea-critic` through the existing skill or plugin route.
- Symlink or copy `global-files/models.json` and `global-files/models.md` to `~/.agents/` and `global-files/policies/*` to `~/.agents/policies/`, and update the installed global instruction files for Claude Code, Codex, OpenCode, Pi, and Antigravity.

### Compatibility

- `x9-metric-loop` uses `ce-bakeoff` or independent subagents for verified competing proposals and host timers or peer chats when available; without independent verification the iteration is labelled `DEGRADED`, and without timers or peer chats it falls back to saved checkpoints and manual handoff briefs in `docs/`.
- `x9-project-health` uses Compound Engineering (`ce-bakeoff`, `ce-pov`) and subagents for the full method; without them it offers to install Compound Engineering, and if you decline it runs on independent subagents and marks the result `DEGRADED`.
- `x9-maps` requires network access to Nominatim and basemap tile servers; when tiles, the Leaflet CDN, or a visual preview route are unavailable, delivery is labelled `DEGRADED`.
- Projects without `.x9-models.json` inherit global defaults from `~/.agents/models.json`; existing `.x9-cto.json` files continue to work as project overrides.

### Breaking changes

- None.

## 26.11.30.1 - 2026-11-30

### Highlights

- In autonomous delivery, `x9-cto` now gives each parallel executor that writes repository files its own worktree (unless the repository forbids it) instead of sharing one workspace split by file ownership.
- `x9-cto` executor prompts now name how the executor checks a UI or CI result itself — preview, browser, device, or watching CI — and its pilot marks chats as done once their work is integrated or dropped so the thread list shows only live work.
- The `x9-cto` pilot now starts each scheduled tick by loading `x9-cto` and the repository's pilot owner, so a compacted chat keeps both, and it answers executor questions within the CTO's decision rights or puts owner-reserved ones to the owner in the same reply instead of holding them for the report.
- `x9-cto` executor prompts now mark which lines are owner decisions with their source; every other line can be amended by the CTO chat named in the prompt.
- `x9-appsec` now reviews telemetry and analytics privacy: joinable identifiers, leaked private model or endpoint names, overly precise device data, and opt-out gaps across client surfaces.

### Install / update

- Update `x9-cto` and `x9-appsec` through the existing skill or plugin route.

### Compatibility

- Repositories whose workflow forbids branches or worktrees keep a single shared workspace.

### Breaking changes

- None.

## 26.11.28.1 - 2026-11-28

### Highlights

- The shared global instructions for every runtime and `x9-browser-session` now direct agents to try in-scope web UI steps via `x9-browser-session` first (when no CLI, API, or connector handles them) instead of asking the user to do them manually upfront, handing off only at an actual gate (auth, interactive check, unapproved mutation) or after the browser route fails.
- `x9-browser-session` now includes `--silent-debugger-extension-api` in its Edge launcher recipes to suppress the Chromium debugging infobar, and documents that Codex's in-app browser is unavailable outside the Codex desktop app (such as delegated runs inside T3 Code).
- The shared global instructions for every runtime now route native non-browser GUI tasks on the host to `cua-driver` instead of other desktop-automation tools or upfront user handoffs, while keeping browser work in `x9-browser-session`.
- `x9-codex-imagegen` now supports parallel batch generation (`--batch <jobs.json>`, up to 3 concurrent Codex runs by default) and directs agents to run multiple independent images in one parallel batch instead of sequentially.

### Install / update

- Update `x9-codex-imagegen` and `x9-browser-session` through the existing skill or plugin route, and update the installed global instruction files for Claude Code, Codex, OpenCode, Pi, and Antigravity.

### Compatibility

- Single-image `--brief-file` / `--out` invocations in `x9-codex-imagegen` are unchanged.

### Breaking changes

- None.

## 26.11.26.1 - 2026-11-26

### Highlights

- The repository now includes global instructions for Antigravity (`global-files/antigravity/AGENTS.md`, installed as `~/.gemini/AGENTS.md`), and `x9-agent-instructions` checks that their shared part matches the other runtimes when that file exists.
- In Russian replies, the global instructions for every runtime now let agents use common IT jargon such as «задеплоить» or «смержить» instead of inventing Russian calques for it. Untranslated English words in Russian sentences are still ruled out, except for exact names, commands, and paths.
- The Pi global instructions (`global-files/pi/AGENTS.md`) now wait for long-running commands inside the turn as a single foreground `bash` call without `timeout` so idle-session timeouts do not leave work unattended.
- `x9-diagrams` now recognizes an already installed `pele` library as a local Mermaid renderer for Pele-backed targets or browserless Mermaid-to-SVG exports, while keeping Mermaid.js targets marked `DEGRADED` when only `pele` is available because its layout, theming, and HTML-label support differ.
- `x9-cto` pilot updates number newly reported questions after unchanged open ones.

### Install / update

- Update `x9-agent-instructions`, `x9-diagrams`, and `x9-cto` through the existing skill or plugin route, and update the installed global instruction files for Claude Code, Codex, OpenCode, and Pi. For Antigravity, merge the rules you want from `global-files/antigravity/AGENTS.md` into `~/.gemini/AGENTS.md`.

### Compatibility

- The `x9-agent-instructions` global check fails when `~/.gemini/AGENTS.md` exists but lacks the shared core or has a different one; without that file it works as before.
- `pele` is optional for `x9-diagrams` and is neither bundled nor required.

### Breaking changes

- None.

## 26.11.22.1 - 2026-11-22

### Highlights

- The repository now includes global instructions for Pi (`global-files/pi/AGENTS.md`), and `x9-agent-instructions` checks that their shared part matches the other runtimes when Pi has a global instruction file.
- The Codex global instructions retain the `rm -f` restriction for routine removals, bound command waits by the session's limits, and prevent duplicate tasks when retrying creation. Codex handles its managed worktrees and provides its own completion guidance. The subagent rules retain model, context, and failure-handling preferences in a shorter form.
- The Claude Code global instructions no longer include the rule to run multi-line scripts from a scratchpad file.

### Install / update

- Update `x9-agent-instructions` through the existing skill or plugin route, and update the installed global instruction files for Codex and Claude Code. For Pi, merge the rules you want from the new example into `~/.pi/agent/AGENTS.md`.

### Compatibility

- The `x9-agent-instructions` global check fails when `~/.pi/agent/AGENTS.md` exists but lacks the shared core or has a different one; without that file it works as before.

### Breaking changes

- None.

## 26.11.20.2 - 2026-11-20

### Highlights

- The global instructions for Claude Code, Codex, and OpenCode load `x9-agent-instructions` or `x9-skill-creator` again before every proposed instruction edit, even when the skill ran earlier in the conversation, so proposals made after a long chat was compacted go through the skill's checks instead of being written from memory.

### Install / update

- Update the installed global instruction files for Claude Code, Codex, and OpenCode; skills need no update.

### Compatibility

- No compatibility changes.

### Breaking changes

- None.

## 26.11.20.1 - 2026-11-20

### Highlights

- The Claude Code plugin shows the same x9 icon as the Codex plugin.
- `x9-agent-instructions` adds checks drawn from OpenAI's GPT-6.2 guide: prompts for long or delegated work ask for a final report readable without the progress history, an unclear detail is handled by stating a reversible assumption and continuing, and code briefs name the behavior existing callers rely on.
- `x9-codex-delegation` briefs ask a one-shot Codex run to finish authorized steps instead of ending on an offer, and to check the result against the brief.
- `x9-loop-engineering` adds a pattern for keeping the instruction and history prefix stable between turns, so models keep their earlier reasoning and prompt cache.
- The global Codex instructions tell the model not to end a turn on an offer of a step the request already authorizes.
- Both READMEs link to OpenAI's GPT-6.2 guide among the prompting method's sources.
- The global instructions for Claude Code, Codex, and OpenCode drop a tool-batching rule that every runtime's own system prompt already carries, and state the subagent brief requirements once.
- `x9-skill-creator` runs batch-audit workers in Claude Code on Opus at medium effort.
- The global Codex instructions tell a Codex chat to wait on a running command with the longest poll the tool accepts instead of many short checks.
- `x9-cto` lets a repository set the model per kind of launched chat and per helper job in `.x9-cto.json`: where the repository's own CTO process names such fields, a merge-train or deploy chat is launched on its own provider, model, and effort instead of the shared `chat_*` values.
- `x9-agent-instructions` delivers compact text on the first pass — prompts, proposed instruction edits, and fixes in skill and global-instruction audits alike: before handing it over, it drops every sentence that would not change what the executor does, so asking to shorten it no longer removes content that was never needed.
- `x9-appsec` saves security notes after a pre-release audit only when the owner agrees, the same as after a review.
- `x9-okf-docs` proposes its `AGENTS.md` block in a repository that says nothing about OKF and installs it only after the user agrees, and it reports when an existing `CLAUDE.md` without `@AGENTS.md` would keep the block from reaching Claude Code.
- `x9-browser-session` describes the current Browse tab model and commands, closes pages it opened through `chrome-devtools`, and keeps the Avito rules in a reference loaded only for Avito.
- `x9-onboarding` computes group, coverage, and readiness statuses with a script instead of prose, and flags the OpenCode `chrome-devtools` server as a setting with noticeable consequences.
- `x9-web-stack` refuses to create a project inside another Git repository before copying any files.
- `x9-explain-again` re-explains the main conclusion when the whole answer was unclear instead of asking which part.
- `x9-better-questions` no longer starts on meeting notes that only need minutes, action items, or a follow-up message.
- `x9-codex-imagegen` stops when a revised brief is refused for the same reason, `x9-opencode-sessions` reports `UNKNOWN` instead of resending after an unconfirmed send, and `x9-decision-map` recommends the next planning skill instead of starting it.
- `x9-architecture-scout` checks that a report carries its adaptive layout rules and leaves their effect to the required browser check; `x9-diagrams` checks work on Python 3.9.
- Several skills drop repeated or outdated text: `x9-codex-delegation`, `x9-context-files-generator`, `x9-personal-vault`, `x9-research`, `x9-skill-creator`, `x9-test-quality`, and `x9-video-transcripts`.
- The global Claude Code instructions run multi-line scripts from a file instead of inline heredocs, and the global Codex instructions delete files without `-f`, so neither runtime stops for an approval prompt on routine commands.
- `x9-cto` writes its owner report in the owner's language and drops rules restated from other files.

### Install / update

- Update through the existing skill or plugin route, and update the installed global instruction files for Claude Code, Codex, and OpenCode.

### Compatibility

- `x9-architecture-scout` reports no longer need an element with `class="report-grid"`; only the adaptive CSS hooks are checked.

### Breaking changes

- The `--exclude` and `--include-readme` flags of the `x9-okf-docs` scripts are removed; folder scope lives only in `.x9-okf.json`.

## 26.11.16.1 - 2026-11-16

### Highlights

- `x9-agent-instructions` adds checks drawn from the Claude Fable 5.2 prompting guide: absolute "never" and "always" rules need a scope or exception path, approval and stopping conditions must not be broader than the risk, code briefs state whether restructuring is wanted, ordinary obstacles are worked through while deliberate blockers are reported, and prompts no longer ask the model to think less, write out its reasoning, or watch a token budget.
- Review explanations in `x9-agent-instructions` are short with the improvement first, instead of a hard two-sentence limit that made them choppy.
- `x9-skill-creator` flags standing delegation instructions that do not say when delegation pays off, audits several skills directly while they fit in one context instead of always starting the batch workflow, asks all needed clarifying questions at once, and keeps audit explanations short without a hard sentence limit.
- The global instructions for Claude Code, Codex, and OpenCode ask that a code-change brief for a subagent say whether restructuring is welcome or the change must stay minimal. The Claude Code file also explains why implementation goes to Sonnet workers, sends file lookup, log reading, and test runs to Haiku, names migrations and performance work as reasons to implement on Opus, moves to a larger model instead of raising effort past `high`, keeps Opus at `high` for synthesis and judgment while source reading goes to cheaper workers, and drafts user-facing text on Opus at `medium`.
- Both READMEs link to the Claude Fable 5.2 prompting guide among the method's sources.

### Install / update

- Update through the existing skill or plugin route.
- Update the installed global instruction files for Claude Code, Codex, and OpenCode.

### Compatibility

- The Claude Code routing sends cheap reading to the `haiku` alias. Per Anthropic's model guide, that alias resolves to Haiku 5.5 on the Anthropic API from Claude Code v2.1.293 and to an older Haiku on other cloud providers.

### Breaking changes

- None.

## 26.11.14.1 - 2026-11-14

### Highlights

- `x9-research` now also handles choices and recommendations that depend on current prices, availability, or rules, asks up front about constraints that change the result, closes reachable gaps instead of estimating them, and hands off an answer the user can act on without another search: place, price with conditions, and an opened link.
- When an agent asks again, open questions keep their original order at the top of a block renumbered from 1, and new questions go after them, so a reply such as `1а` no longer lands on a question that was just inserted.
- `x9-cto` gives a report on request in any CTO chat, with no running pilot needed: every state is checked against the board, merges, deploys, and executor chats at report time, problems are marked by whether people are affected and whether a plan exists, and the CTO's own decisions come with reasons the owner can follow. Where the chat renders HTML, the report is a phone-friendly page.
- Starting a CTO pilot moves the repository's reminders from earlier CTO chats into the current one, so they no longer fire in a chat nobody reads.
- `x9-web-stack` adds the rule "ready before own": behaviour an installed library or the platform already provides is taken from it, and an audit reports hand-written copies of it, such as home-made keyboard handling, validation, or fetch caches.

### Install / update

- Update through the existing skill or plugin route.
- Update the installed global instruction files for Claude Code, Codex, and OpenCode to adopt the new order for repeated questions.

### Compatibility

- The CTO pilot no longer sends a scheduled 09:00 report; ask for a report when you want one.

### Breaking changes

None.

## 26.11.13.1 - 2026-11-13

### Highlights

- Global instructions for Claude Code, Codex, and OpenCode now load `x9-agent-instructions` before an agent proposes or changes a standing instruction (an instruction file, rule, task file, or prompt for another chat) and `x9-skill-creator` before it works on a skill, even when the conversation is about something else. Subagent briefs are unaffected, so delegation adds no context.
- `x9-agent-instructions` now rejects vague rules that cannot be checked, rules already owned by another loaded file, and rules carrying dates or incident stories. Every proposed standing rule comes with a line showing what behavior it changes, where a duplicate was searched for, and that it has no date or incident, so a skipped check is visible.
- Release versions now use `YY.M.D.N`: month and day are written without a leading zero, for example `26.11.3.1` instead of `26.11.03.1`. Already published versions are unchanged.

### Install / update

- Update through the existing skill or plugin route to receive the revised `x9-agent-instructions`.
- Update the installed global instruction files for Claude Code, Codex, and OpenCode to adopt the new shared rule.

### Compatibility

- No new dependencies; published versions keep their zero-padded numbers.

### Breaking changes

- Version checks now reject zero-padded month or day components. Scripts that build or parse release numbers must use `YY.M.D.N`.

## 26.11.11.1 - 2026-11-11

### Highlights

- New `x9-better-questions` skill helps you get facts instead of polite approval from conversations with customers and users, following Rob Fitzpatrick's *The Mom Test*. It prepares a conversation plan with a cheat sheet, rewrites draft questions that invite flattering answers, sorts conversation notes into facts, polite noise, and real commitments, rehearses with you as a polite customer, and after a series of conversations gives a plain verdict to continue, narrow the audience, or stop. A series can be kept in a research folder so results build up across weeks.
- Browser work in Claude Code, Codex, and OpenCode now goes through Browse, one tool for all three, in the dedicated Edge automation profile on macOS and Fedora. Agent tabs open in the background and cannot take over the window, so the user can keep working in Edge; logins, 2FA, and payment confirmations are handed to the user in the tab and resume after a real click. `chrome-devtools` MCP stays for performance traces, Lighthouse, and other DevTools work and as the fallback route.
- OpenCode global instructions run a command whose result a later step needs, such as tests, a build, or a release check, in the foreground and keep the turn open until it finishes. Under T3 Code, its result now reaches the chat and the chats waiting on it instead of arriving in a hidden turn.

### Install / update

- Update through the existing skill or plugin route to get `x9-better-questions`.
- Install Browse and pair its extension with the Edge automation profile by following step 3 of the browser setup guide; adding the extension takes one click in the store and one pairing code.
- Update the installed OpenCode global instructions to adopt the new runtime rule.

### Compatibility

- The browser skill no longer uses the `agent-edge` fallback or, by default, the Codex ChatGPT browser extension; an installed `agent-edge` can stay but is no longer called. Avito pages now open through Browse with the same traffic rules.

### Breaking changes

None.

## 26.10.26.1 - 2026-10-26

### Highlights

- Browser work on Linux now reaches the dedicated Edge automation profile even when Edge was closed at session start: the browser skill starts the adapter's launcher, waits up to 30 seconds for the debugging endpoint, verifies the profile, and only then declares a controller unavailable. The skill describes the Linux adapter (profile, launcher, MCP wrapper, profile check through the process arguments) next to the macOS one, and its `agent-edge` fallback and `chrome-devtools` MCP wrapper work on Linux, with the wrapper staying alive while Edge is closed and refusing tool calls when the port belongs to another profile.
- Global instructions for Claude Code, Codex, and OpenCode make a worker launched through OpenCode use that OpenCode's configured default model and variant, passed explicitly, unless the user names another model. A parent Claude or Codex agent in T3 Code no longer picks a model from a catalog search or inherits its own model when asked only to "run it through OpenCode", and changing the default no longer requires editing model names in prompts.
- When the user asks the CTO for OpenCode subagents without naming a model, `x9-cto` now uses the default model of the OpenCode configuration in effect instead of a model fixed in the skill, so changing that default no longer requires editing the skill.
- The CTO reads the models for the chats it launches, and for their subagents, from a `.x9-cto.json` file at the repository root. One project can pin a model family and a subagent runtime for its launched chats while another inherits the launching agent's model, and changing a model is a one-line edit in that project with no skill change. A family alias follows new releases automatically. The same file can name the default candidates of a bake-off, so they need not be repeated in every request.
- The CTO pilot reacts to messages from the chats it launches, which report every end of their work, and ticks every 2 hours only as a fallback for a chat that ended silently. Finished work is integrated as soon as it is reported instead of on the next half-hourly tick, and idle ticks no longer spend tokens on reading unchanged chats.
- The CTO pilot answers each message from a launched chat in one line when the work goes as planned and writes more only when something needs the owner's attention, so a night of routine handovers no longer produces pages of output, while returns, stops, failed deploys and questions still stand out.
- A newly started CTO pilot sends every chat still working on the board its own address, so a pilot can move to a new chat while launched chats run and their end-of-work messages reach the new pilot instead of the stopped one.
- Each pilot tick hands the reading of executor chats, running checks and branches to a cheaper fact-extraction worker and gets back a short digest, so the CTO chat spends its context and its stronger model only on integration, launches, pushes and owner questions.
- Global instructions for Claude Code, Codex, and OpenCode resume a GPT worker interrupted by a capacity error in the same conversation by sending `continue` (in T3 Code, to its child thread) instead of starting a fresh copy, and start a replacement only when the runtime rejects that resume.
- Global instructions for Claude Code, Codex, and OpenCode make answers easier to follow: status and next-step replies say what happens next and what the user must do, internal codes and statuses are replaced with plain words or explained first, and re-asked questions are gathered into one numbered block. An answer to a question no longer counts as the go-ahead signal an agent said it would wait for.
- Global instructions for Claude Code, Codex, and OpenCode let an agent asked only to design or think something through inspect with read-only commands while still launching, changing, and spending nothing until told to proceed. In Claude Code, the Opus/Sonnet routing now covers only Claude Code workers, so a worker run through OpenCode without a named model keeps that OpenCode's configured default instead of receiving a Claude model.
- The Compound Engineering block that `x9-context-files-generator` writes into repositories now has review fixes that touch authorization, money, data writes, deletion or migration, concurrency, or an irreversible external action re-reviewed once on their own, so such fixes no longer reach a merge checked only by tests. Ordinary fixes still get no repeat review. Refresh the block in existing repositories to pick this up.

### Install / update

- Update through the existing skill or plugin route to receive Linux browser support, the CTO pilot and launch defaults, and the revised global instructions.
- For Linux Edge work, follow the new Linux adapter section in the setup guide to install the launcher, the MCP wrapper, and the fallback; replace an installed older `agent-edge` wrapper.
- Update the installed global instruction files for Claude Code, Codex, and OpenCode to adopt the revised shared rules.
- Refresh the Compound Engineering block in existing repositories through `x9-context-files-generator` to pick up the delta review rule; optionally add `.x9-cto.json` at the repository root to pin models for launched chats.

### Compatibility

- CTO OpenCode subagents without a named model now use the default model and variant of the OpenCode configuration in effect instead of a fixed model; a missing default, an unlisted model, or an unable instance is reported instead of substituting another model.
- `.x9-cto.json` covers only launched top-level chats and the subagent routes written into their prompts; the launching chat keeps its runtime routing.
- The Linux adapter is verified on Fedora with Microsoft Edge; a profile path containing spaces fails closed, and an MCP server already marked failed stays without tools for that session while the run continues through the fallback chain.
- No new mandatory dependencies; the Linux adapter uses the existing `python3`, `curl`, `lsof`, and `agent-browser` with `--cdp`, `--session`, and `--pin-tab`.

### Breaking changes

None.

## 26.10.21.1 - 2026-10-21

### Highlights

- Browser work respects any explicitly selected browser or controller, and setup checks the Codex extension only for its own route. The one-shot write-capable Codex example now follows the existing ephemeral-session policy.
- Architecture reports reject empty or incorrectly placed diagram explanations, context-block checks reject stray closing markers, and combined skill validation enforces each selected runtime's metadata types. Onboarding accepts equivalent runtime lists in either order, and OpenCode session timeouts reject non-finite values before dispatch.
- OKF proposals consistently distinguish document metadata from their addressing and evidence fields. Instruction-file creation agrees with completion criteria, the shared block excludes `GEMINI.md`, and readiness declares the instruction-writing rubric required by OKF and personal-vault setup.
- Test and security audits keep saving their notes, while changes to persistent repository instructions require authority to edit those instructions. Performance fixes continue independently of pending owner decisions, readers cover only relevant areas, and CTO and idea-critic handoffs retain every material mismatch or evidence question without arbitrary count limits. Diagram corrections can change a faulty relationship within the requested fix; research presentation updates reuse their Markdown evidence without requiring a new research pass.
- Web-stack cleanup removes example tables through a new migration and preserves applied migration history.
- Transcription rejects a source that changes during recognition before replacing previous outputs, instead of marking an outdated transcript current.
- Global instruction examples delegate only through Codex or Claude Code, preserve two supported retry attempts for GPT capacity errors before switching, report an unavailable option before using the other, and stop delegated work when neither is available. OpenCode and Terra delegation exceptions are removed. Idea critiques can use a permitted orchestrator route that applies the configured model and reasoning effort.
- Claude Code global instructions now delegate self-contained implementation from settled plans to Sonnet at high effort by default. Opus remains responsible for planning and review, and can handle implementation when complexity, impact, or demonstrated Sonnet limitations warrant it. Failed checks prompt diagnosis rather than an automatic model switch.
- Claude Code worker routing is now unambiguous at the edges and about a fifth shorter: only the listed Opus and Sonnet routes are used unless the user or an applicable skill chooses another model; forks are used only when the parent's model and effort already match the role; and small changes stay in the main session when a brief would cost as much as the change.
- Prompt, instruction-file, `AGENTS.md`/`CLAUDE.md`, README, and skill reviews no longer pad artifacts with rules for merely conceivable failures: a change needs a concrete defect or a credible failure in actual use, the smallest fix wins, re-reviewing an unchanged text applies the same bar rather than hunting for something new, and "no changes needed" is a valid result. Prompt and instruction-file reviews report the net line change of proposed edits. CTO and Codex delegation briefs now follow the same instruction rules instead of their own copies, and skill audits flag skills that restate them.
- The English and Russian READMEs are now a short storefront: example requests with their results, what sets the skills apart, a catalog grouped by everyday work, software development, and working with agents, one table of companion skills for selective installation, and for each skill a plain-language task name, when it helps, what you get, copyable phrases to ask with, and only the requirements that affect installation. Detailed behavior stays in each skill's own documentation, and upgrade steps stay in this changelog.
- Global instructions for Claude Code, Codex, and OpenCode keep subagent briefs free of contingencies for merely conceivable situations; credible risks of data loss, secret exposure, or irreversible actions still belong in the brief, however rare.

### Install / update

- Update through the existing skill or plugin route to receive these audit fixes. Review and merge the updated global instruction examples through the existing installation process.
- Update the installed Claude Code global instructions to adopt the revised worker routing. Explicit user model choices and skill-assigned models retain their existing priority.
- Update the installed global instructions for Claude Code, Codex, and OpenCode to adopt the revised shared rule for subagent briefs.

### Compatibility

- CTO handoffs use `opencode-go/deepseek-v4.1-flash` at `high` when the user explicitly selects OpenCode subagents without naming a model. An explicit model or variant overrides that default; an unavailable selection is reported without substitution. Global instruction examples otherwise restrict delegation to Codex and Claude Code.
- Bundled diagram checks require Python 3.9 or newer. OKF and personal-vault readiness now require `x9-agent-instructions` for writing local instruction rules; this reflects their existing workflow requirement.
- Test and security audit notes remain part of the audit result; their `AGENTS.md` blocks are proposed when instruction-file changes are not authorized.

### Breaking changes

None.

## 26.10.19.1 - 2026-10-19

### Highlights

- New `x9-cto` supports repository-grounded product and architecture decisions, executor handoffs, Judge, Grounding, and accountable delivery. Ordinary consultation writes no files; autonomous delivery requires independent final review, and the explicit `auto` mode uses the installed Compound Engineering chain without silently replacing missing integrations. Decisions account for user setup, ownership cost, feasibility, and whether fixes preserve the original requirement.
- Test, stack, security, and performance audits keep project notes with stable finding IDs, statuses, evidence, and comparisons with earlier runs. Reports distinguish newly detected findings, regressions, fixed items, and unchecked areas; test campaigns retain resumable ledgers, stack bootstrap records its baseline, and security audits track coverage and dated risk acceptance.
- Performance audits measure the main paths locally and, when fixes are requested, work through every finding within the agreed scope and per-metric budget. Existing metrics, guards, and authority are reused. A speedup counts only when the intended work ran, output stayed correct, and failures, rejections, and timeouts were included.
- Code-idea critiques gain a separate read-only project scout on the main session's model. Critics distinguish verified facts, conversation claims, and assumptions; dismissing an objection requires refuting evidence. A missing or declined scout leaves an explicitly limited critique available.
- Repository context generation offers reusable instruction blocks for execution, sources of truth, documentation, dependency updates, interface references, and Compound Engineering, including after a clean audit. Refreshes preserve local rules and specialist ownership; new blocks follow the repository's own rules. CE overrides retain fresh workers, unit commits, acceptance and review order, and existing paid-check authority without requiring a work registry or new verification machinery.
- Skill audits include concrete simplifications or explain why none are justified. Reviews distinguish useful local reminders from needless duplication, weigh recurring cost and credible serious risks, and avoid findings for inapplicable criteria. An audit can finish with documented defects; scoped fixes report unrelated existing issues without expanding the work.
- Vault undo preserves recovery copies and stops before writing through replaced directory links. Transcript publication preserves user partial files and data behind links, and an interrupted output pair stays stale for an ordinary rerun. OKF rejects ambiguous Unicode-normalized paths and accounts for instruction-file changes while preserving vault memory.
- Research HTML checks reject external resources, SVG resource mutation, redirects, duplicate attributes, and CSS image-set dependencies while retaining source URLs. Architecture reports may omit unused Tailwind. Diagram conversion preserves complete draw.io labels and flags SVG text omitted from summaries; validators resolve from their loaded skill directories.
- The browser fallback verifies Chromium process arguments, uses a named controller session and pinned task tab, and propagates a lost-tab failure. Its profile-boundary regression test now supplies a valid command so it reaches the profile check. Image generation delivers an existing PNG when prompt metadata is missing and verifies requested transparency rather than treating an alpha channel as proof.
- Releases now use `YY.MM.DD.N`: the Moscow date and daily sequence starting at 1. The next number is computed automatically without a separate version confirmation; published historical versions remain unchanged. Repository guidance points to the contributor checks and keeps work on `main` separate from commit authority.

### Install / update

- Update through the existing skill or plugin route. Install `x9-cto` with that route; if migrating from a repository-specific CTO skill, verify discovery before removing its source. Its `auto` mode requires `ce-plan`, `ce-work`, `ce-simplify-code`, and `ce-code-review`; conditional decision support uses `ce-pov`, `ce-bakeoff`, `ce-brainstorm`, and `ce-ideate`. Independent CTO review modes need subagents; basic consultation needs none of these integrations.
- Replace an installed `agent-edge` wrapper from `skills/x9-browser-session/scripts/agent_edge.py`. The verified macOS fallback needs Python 3, curl, lsof, and an agent-browser version supporting `--session` and `--pin-tab`; native and MCP routes do not gain the Python dependency.
- The web-stack starter now checks Node before creating files, alongside Python, Bun, Git, and Docker; CI installs Node for the Vitest runner.
- In OpenCode, the idea-critic scout needs a separate read-only subagent that inherits the main session's model. In Codex, it needs the `codex` CLI for an isolated read-only run. Readiness declarations now include these conditional routes, the CTO integrations, and the optional context-file companion used by security and test audits when `AGENTS.md` is missing.

### Compatibility

- Calendar versions identify release date and order, not compatibility. Both plugin manifests, changelog headings, and GitHub tags use the same number; incompatible changes and migration steps remain documented here.
- Performance notes are still saved during audits, but changing their `AGENTS.md` block needs authorization to change repository instructions. Security notes require an owner-selected location before the first write in public repositories, repositories of unknown visibility, or projects that publish docs as a site. Active-test authority never carries into a later run.
- A missing project scout degrades only independent fact gathering. Codex's read-only sandbox prevents writes but does not confine reads to the repository; credential files are excluded by instructions and secret values are removed before results reach a critic on another provider.
- The Wildberries workflow declares its existing requirement for a verified current Opus session in Claude Code; an unavailable or unverified model blocks the search. Codex and OpenCode are unaffected.
- Bundled global instruction examples use only Claude and GPT families for multi-model work unless requested otherwise, and resume a capacity-interrupted GPT worker twice before switching models or reporting failure. Codex task creation discovers current tools and reconciles uncertain outcomes before retrying. Review and merge these changes if you use the examples.
- Mixed transcript pairs left by an older version are not detected retroactively; rerun them with an explicitly requested `--force`.

### Breaking changes

- `agent-edge` requires a unique non-default `AGENT_BROWSER_SESSION` for the whole task and command-first calls such as `agent-edge snapshot --json`. The wrapper owns connection, session, and pinning flags and rejects overrides. Browser profile and port switches must use Chromium's equals-value syntax.
- `x9-codex-imagegen` returns `status: incomplete` and exit code 1 for a verified PNG whose final prompt is unavailable. Consumers must deliver the existing `out` file and report the missing metadata rather than retry generation.
- Test, stack, and security audits now write their notes; test and security audits also add or refresh a pointer block in an existing `AGENTS.md`. Project code, tests, and configuration still change only when fixes are requested.
- Release identifiers now have four calendar components instead of three semantic components. Scripts that parse release numbers as SemVer must adapt to `YY.MM.DD.N`.

## 4.1.0 - 2026-10-13

### Highlights

- New `x9-performance` skill finds where a system spends time, memory, CPU, size, or money it does not need to and removes the waste on any stack. An audit returns a ranked plain-language report of cheap fixes, owner decisions, and missing data; a named complaint is turned into a confirmed metric with defaults for owners who don't know the numbers. A change is kept only when alternating before-and-after runs all show the gain; waits are replaced by the condition they guarded, and load, profiling, or paid runs beyond the local machine need permission. Reading goes to subagents while measurements run one at a time, and every attempt is recorded in the project's `docs/performance/` notes with a marked pointer block in `AGENTS.md`.
- The maintainer's private release workflow now checks each new or changed skill for a by-design runtime restriction as well as its external prerequisites, so a skill that cannot run in some runtime is caught before release rather than in use. The workflow also runs in OpenCode, confirming the version through its structured question tool.
- `x9-idea-critic` now runs both the Claude and GPT critics at `high` effort by default instead of `medium`, for deeper critiques at a higher usage cost.

### Install / update

- Install the new `x9-performance` skill through your existing installation route; it needs no new command or paid service.
- In OpenCode, point the `x9-idea-critic` GPT subagent at the `high` effort variant, or set `gpt_effort` back to `medium` in the skill's `config.json`.

### Compatibility

- Critiques from `x9-idea-critic` take longer and use more of each provider's allowance. An OpenCode subagent still configured for `medium` no longer matches the configured effort, so the GPT route fails until it is updated.

### Breaking changes

- None.

## 4.0.0 - 2026-10-12

### Highlights

- Skill authoring, research, architecture reports, and release checks enforce their documented contracts. Explicit prompt-fix requests apply authorized local edits without another approval round; inspection-only reviews remain report-first. Browser routing respects an explicit controller choice, shared rules point to their owner, and declaration diagnostics reveal only public schema field names.
- OpenCode session reads reject mismatched session or message identities, and unavailable preview storage blocks dispatch explicitly. Tracker publication uses a distinct idempotency key for each mutation and preserves reconciled successes across retries. Wildberries recommendations and independent checks respect an explicit request to omit reviews and state that evidence boundary.
- Codex image generation preserves verbatim prompt whitespace, hides proxy credentials from diagnostics, rejects malformed PNG output, and distinguishes newly generated results from existing images.
- Vault and OKF operations preserve changed user files and supported metadata during writes, recovery, and undo; transcript generation rejects source collisions, including hardlinks and temporary outputs. Vaults on exFAT and FAT drives work, undo succeeds after the source folder was removed or when the vault is reached through a linked path, a failed OKF rollback names the files to check by hand, and notes keep their Finder created and modified dates when OKF writes their header. Explicit file exclusions take precedence over folder inclusion.
- `x9-onboarding` declarations can require a minimum `python3` version. A declaration lists runtimes only where they differ: a missing skill-level list means every runtime, and a missing list on a requirement means every runtime the skill supports. Onboarding now declares its own Python 3.11 requirement, `x9-okf-docs` declares Python 3.9 the same way instead of a manual check, and `x9-context-files-generator` and `x9-skill-creator` count `x9-agent-instructions` as required.
- Every skill now runs in every Agent Skills runtime by default and is checked in OpenCode, Claude Code, and Codex. Skills no longer list supported runtimes in their text; that list appears only in the readiness declaration and description of the three skills tied to specific runtimes by design: `x9-codex-delegation`, `x9-codex-imagegen`, and `x9-opencode-sessions`. Skills that previously named only Claude Code and Codex, such as `x9-appsec`, `x9-web-stack`, and `x9-wb-product-search`, are no longer limited to them.
- `x9-idea-critic` treats a critique from the one available provider as a complete result and names the missing provider briefly; a Claude answer without model telemetry is kept instead of failing the route.
- Every `x9-architecture-scout` report now includes at least one diagram, matching its validator; `x9-okf-docs` consistently removes retired OKF fields from documents whose content it edits, unless the repository's Local rules keep them. Readiness now requires `x9-diagrams` for architecture reports and declares `x9-context-files-generator` for authorized vault instruction-file normalization.
- The web template enforces supported import boundaries, validates local test-database targets, handles request failures consistently, and resumes partial setup while preserving existing files and catalog entries and refusing linked write destinations or catalog version conflicts. Amounts outside the database integer range fail request validation, server logs omit exception text, and client retries cover only network failures and `5xx` responses.
- `x9-diagrams` gains composition guidance for architecture changes and manual sequence views, document/slide/print size presets, and a worked SVG comparison; whole-view previews preserve their delivery mode, and requested print output is checked at its physical size.
- The Claude Code global file now routes each delegated worker by model and reasoning effort together: Opus at high effort for analysis, diagnosis, planning, and reviews; Opus at medium effort for implementation; Sonnet at high effort only for bounded search and fact extraction. A model that a skill assigns to a role it defines now takes precedence, as in the Codex and OpenCode files, so skills such as code review keep their mid-tier reviewers.
- `x9-diagrams` can deliver a diagram as a self-contained SVG file for articles, slides, and READMEs, with an optional HTML preview; a bundled checker catches broken references, unsafe content, and layout collisions before the browser render is inspected.
- `x9-diagrams` now holds diagrams to a numeric complexity budget and one or two focal accents, states its plan and cuts before drawing, and offers patterns for trust boundaries, lifecycles, and bottlenecks.
- Diagram conversions start from a compact summary of an Excalidraw, draw.io, or SVG source and end with a ledger of what was merged, simplified, or dropped; the Excalidraw checker also warns about connectors crossing unrelated shapes, shared attach points, and colliding labels, while retaining current native Excalidraw fonts 7–10.

### Install / update

- Update through your existing installation route. Custom onboarding declarations must omit full three-runtime lists and requirement lists that repeat their skill's runtime scope. Keep supported-runtime restrictions only in the declaration and remove Boolean `metadata.internal` from portable skills.
- Update the Claude Code global file for the revised model-and-effort routing; model-pinned custom agents are no longer needed. Install `x9-diagrams` with architecture scout, and `x9-context-files-generator` when normalizing existing vault instruction files.
- New web projects receive the corrected template; existing projects need the relevant template changes applied explicitly. No new paid service or model download is required.

### Compatibility

- Filesystem checks reject a linked or changed parent folder and a file edited during the run, but do not make a multi-file operation atomic or guard against folders swapped mid-run. Older vault journals remain readable; copies without recorded identity and metadata are kept for manual review during undo.
- The web test guard accepts only localhost or 127.0.0.1 databases ending in _test; IPv6 loopback URLs are refused because the tested postgres.js parser does not preserve that endpoint. Browser rendering, live databases, and model execution require their own runtime verification.
- Onboarding reports `x9-onboarding` as needing setup when `python3` is older than 3.11, such as the stock macOS interpreter, and `x9-context-files-generator` or `x9-skill-creator` as needing setup without `x9-agent-instructions`. The web template's oversized-body limit is documented: bodies above the server cap get a bare `413` without the problem-details body.
- More delegated work runs on Opus, which uses more of its usage allowance.
- SVG rendering needs a browser engine; without one, an SVG result is reported as `DEGRADED`. Excalidraw geometry warnings do not fail the check unless `--strict-geometry` is passed.

### Breaking changes

- Skills, reports, HTML inputs, package metadata, excluded runtime links, and unsafe recovery destinations that previously bypassed their documented checks are now refused. Portable validation rejects Boolean `metadata.internal`; runtime-specific validation still permits it. Existing user content is preserved.
- Onboarding declarations that list all three runtimes, or repeat the skill's runtimes on a requirement, are now refused; delete those lists. The package check also refuses supported-runtime lists in a skill's text.

## 3.13.0 - 2026-10-12

### Highlights

- Worker briefs now keep investigation open: the shared core and `x9-agent-instructions` fence only destructive, external, costly, or shared-state actions, each with its reason, give the goal and completion bar instead of a prescribed fix, and supply real samples when the worker cannot reach live data.

### Install / update

- Update the global instruction files for each runtime and the skill package to receive the new brief rules.

### Compatibility

- No new requirements.

### Breaking changes

None.

## 3.12.0 - 2026-10-12

### Highlights

- The global instruction files are shorter: the question-asking rule and the rule about reporting failed tools each appear once, and the shared core no longer restates when `x9-browser-session` stops trying routes, which the skill itself defines. The Claude Code file no longer reserves Haiku for explicit requests, so a skill may now choose it for a bounded adversarial or judge role.

### Install / update

- Update the global instruction files for each runtime to receive the shorter rules.

### Compatibility

- No new requirements.

### Breaking changes

None.

## 3.11.0 - 2026-10-12

### Highlights

- Add `x9-personal-vault`. It gathers one person's scattered notes and documents into a single vault with an inbox the user fills and the agent only sorts, one topic folder per matter grouped by an `area` property, staged streams such as videos inside their topic, and an archive; topics are named as the user would say them, without dates. Another matter of the same kind, such as a second renovation, becomes an episode inside the existing topic instead of a new topic with a year in its name; one question keeps one note, and a wholesale rewrite moves the previous version to the topic's archive instead of leaving parallel copies; every entry `README.md` carries its folder name in `aliases`, so Obsidian shows topic names instead of a row of `README`s. The agent inspects the folder and any other folders the user names, asks only what it could not tell, and changes nothing until the user approves one plan listing every move. A bundled script copies with checksum verification and keeps Finder tags, never overwrites even when names differ only in letter case or Unicode form, never writes through a link to an external disk, refuses cloud placeholders, keeps editing projects and media in place behind links, and writes a journal that undoes everything except a confirmed removal of originals; that removal runs separately and only when an independent identical copy exists. The daily rules go into a marked block in the vault's `AGENTS.md`, so ordinary sessions keep the vault in order without invoking the skill. Notes outside the inbox, raw material, archive, memory, and templates carry OKF metadata through `x9-okf-docs`, including notes brought in from old folders, whose bodies stay byte-identical; when the agent starts in a parent folder, the vault keeps its own `AGENTS.md` and the parent gets a marked pointer, because Codex never reads instruction files below its starting folder. The skill handles structural changes and checks. `x9-context-files-generator` leaves that block to it, and `x9-obsidian` leaves vault structure to it while keeping link audits.
- Add `x9-video-transcripts`. It transcribes the user's own video and audio files locally with whisper.cpp, from one clip to a whole folder, writing `<name>.transcript.srt` and a timestamped `<name>.transcript.txt` beside each recording or into a mirrored library folder. Reruns transcribe only new, changed, or failed files, a failed file does not stop the batch unless the same recognizer error repeats, and the agent sees progress lines and a summary instead of the transcript text. A search command finds where something was said, returning the file and timestamp while tolerating letter case, ё/е, and Russian word endings.
- `x9-okf-docs` now keeps only the header an agent needs to choose a document: `type`, `title`, a one-line `description`, and up to five English `tags`, all four required. It no longer writes `generated`, `verified`, `status`, `stale_after`, `sources`, or `timestamp`, so an ordinary edit needs no script. A new document's header is written by hand and checked with one command; a folder is adopted from a reviewed manifest whose preview lists every existing value it keeps or replaces. The scripts run on the Python 3.9 and Ruby that ship with macOS, accept dates in existing properties, explain YAML that older libyaml cannot read instead of failing with a traceback, compare file names regardless of letter case or Unicode form, and read a folder's exclusions from `.x9-okf.json`. A new option removes retired fields from a folder or from named documents. Every repository gets the same marked OKF block in `AGENTS.md`, copied from one template with a short local part; an agent brings documents it works on in line and leaves the rest alone. `.x9-okf.json` can limit scope to listed folders. `x9-context-files-generator` no longer rewrites another skill's marked block, the `x9-personal-vault` block points to the OKF block instead of restating it, `x9-obsidian` audits leave OKF headers to `x9-okf-docs`, and `x9-research` finds earlier research by `title`, `description`, `tags`, and `type` alone.
- The maintainer's private release workflow now checks that every published skill is linked into the personal `~/.agents/skills` and `~/.claude/skills` directories on both maintainer machines, adds any missing links itself, and blocks the release on broken or stale ones, so a newly added skill no longer stays invisible locally.

### Install / update

- Update the skill package to use `x9-personal-vault`. Install `x9-okf-docs` with it, and `x9-obsidian` when the vault is used in Obsidian.
- Update the skill package to use `x9-video-transcripts`. On first use it asks for `ffmpeg` and `whisper-cli` if they are missing and downloads its two default models, about 875 MB.

### Compatibility

- `x9-personal-vault` uses portable Agent Skills structure and is packaged for Claude Code and Codex. Its file script needs `python3` and supports macOS and Linux; it requires `x9-okf-docs` and its prerequisites for note metadata; Obsidian and Git are optional.
- `x9-okf-docs` scripts need Python 3.9 or newer and Ruby with Psych; the versions bundled with macOS work.
- `x9-video-transcripts` uses portable Agent Skills structure and is packaged for Claude Code and Codex. Its script needs `python3`, `ffmpeg`, and `whisper-cli`; it was verified on macOS with Apple Silicon.

### Breaking changes

- `x9-okf-docs` removes `--touch`, `--migrate-v01`, `--declare-version`, `--whole-bundle`, `--actor`, `--profile`, and `--target-version`, and earlier inventories must be recreated. Existing `generated`, `timestamp`, and other retired fields stay in documents until `--remove-fields` removes them. Repository instructions that tell agents to run `--touch` after an edit should point to `x9-okf-docs` instead; the skill replaces such a section on its first write.

## 3.10.0 - 2026-10-08

### Highlights

- Add `x9-test-quality`. During ordinary work, agents quietly check every new test against the behavior it protects and the regression it would catch, write a test the user asks for after at most one sentence of advice, and handle red tests without silencing them. On request it audits an existing suite for tests that prove nothing, duplicate stronger tests, or keep production code alive only for themselves, and audits how a project organizes testing: size classes and timeouts, which checks run on every change, after merge, on a schedule, and before release, affected-only runs, contracts between services, flaky-test quarantine, a green main branch, reproducible environments, real databases in persistence tests, migrations in CI, and coverage as a gap finder. The project audit is scaled to the project's size and reports at most five main findings with a step-by-step plan; changes are made only after approval, and on request the adopted rules are recorded in the project's `TESTING.md`.
- `x9-web-stack` treats end-to-end tests as an on-demand layer, added when a user flow needs them, so an audit no longer reports a project without Playwright as missing a core layer. Its audits point to `x9-test-quality` when the tests themselves need a review. Its schema rule explains why UUID keys keep `gen_random_uuid()` (self-hosted Supabase defaults to PostgreSQL 17, which has no `uuidv7()`), and it suggests RustFS for larger self-hosted deployments.

### Install / update

- Update the skill package to use `x9-test-quality` and to receive the `x9-web-stack` changes.

### Compatibility

- `x9-test-quality` uses portable Agent Skills structure, is packaged for Claude Code and Codex, is not tied to a language or test runner, and adds no required dependency.

### Breaking changes

None.

## 3.9.1 - 2026-10-08

### Highlights

- `x9-codex-imagegen` no longer leaves Codex generating in the background when the agent stops a run: the whole run is terminated and reported as `interrupted`, so a repeat cannot produce a duplicate image. With `--verbatim`, the result now returns the exact prompt that was sent, and a `codex` command that cannot start is reported instead of crashing the script.

### Install / update

- Update the skill package to receive the `x9-codex-imagegen` fixes.

### Compatibility

- No new requirements.

### Breaking changes

None.

## 3.9.0 - 2026-10-08

### Highlights

- Questions at the end of an agent response now follow one format: numbered questions, lettered answer options, and a localized heading, so a whole set can be answered as `1а, 2б`.
- Add `x9-web-stack` for TypeScript web applications: start a new project from a verified Bun, React, Hono, and PostgreSQL scaffold, audit an existing project on this or another stack, and keep a marked development-rules block in the project's `AGENTS.md`. `x9-context-files-generator` now leaves that block to `x9-web-stack`.
- Add `x9-codex-imagegen`: Claude Code, OpenCode, and other harnesses on any model can generate images through the user's Codex subscription without an image API key. The agent hands Codex a brief, Codex shapes the prompt with its own image skill, and the result counts only as a verified PNG returned with its final prompt; an image Codex generated but did not save is recovered instead of generated again.
- `x9-idea-critic` now runs its GPT critic on `gpt-6.1-sol`.

### Install / update

- Update the global instruction files for each runtime to receive the question format.
- Update the skill package to use `x9-web-stack`.
- Update the skill package to use `x9-codex-imagegen`.
- Update `x9-idea-critic` to receive the new GPT model.

### Compatibility

- The question format is shared by OpenCode, Codex, and Claude Code; no new dependency is required.
- `x9-web-stack` is packaged for Claude Code and Codex. Bootstrapping a project needs `python3`, `bun`, and `git`, plus Docker for the dev database; audits need only read access.
- `x9-codex-imagegen` needs `python3` and the `codex` command signed in with a ChatGPT account. Inside Codex, use Codex's own image skill instead. On a network that drops silent connections, set `X9_CODEX_IMAGE_PROXY` to an HTTP proxy whose route keeps them open.

### Breaking changes

None.

## 3.8.0 - 2026-09-29

### Highlights

- Add `x9-appsec` for risk-based review of public sites and their backends, APIs, jobs, data stores, and deployment, with explicit scope required before active testing of a running target.
- Copy-ready prompts are now delivered in one code block across OpenCode, Codex, and Claude Code.
- Browser sessions now retry safe page loads after temporary errors or CAPTCHA screens; Avito refreshes the warning or challenge twice before reporting degraded access.

### Install / update

- Update the skill package to use `x9-appsec` for public sites and web applications.
- Update the global instruction files for each runtime to receive the shared rule.
- Update `x9-browser-session` to receive the bounded page recovery guidance.

### Compatibility

- `x9-appsec` uses portable Agent Skills structure and adds no required runtime dependency.
- The rule is shared by all three runtimes; no new dependency is required.
- Browser recovery uses the existing selected tab, controller, and profile in all three runtimes.

### Breaking changes

None.

## 3.7.0 - 2026-09-23

### Highlights

- `x9-idea-critic` can critique with one available provider when the other subscription is unavailable and clearly marks the loss of independent review. Claude and GPT effort levels are configurable separately; both default to `medium` to limit usage on newer models.

### Install / update

- Update `x9-idea-critic` to receive the new defaults. OpenCode users should match their critic subagent's model and effort to `skills/x9-idea-critic/config.json` when configuring that route.

### Compatibility

- Existing `claude`, `gpt`, and `full` modes remain available. Set `claude_effort` or `gpt_effort` to `high` in `config.json` to retain the previous default effort.

### Breaking changes

None.

## 3.6.0 - 2026-09-23

### Highlights

- `x9-onboarding` now recommends a `450000`-token auto-compaction window for Claude Code instead of `375000`.
- `x9-agent-instructions` distinguishes pasted source material from user instructions when drafting prompts and keeps authorized work moving around reversible obstacles. `x9-skill-creator` runs validator regression tests when the validator changes while continuing to validate each target skill.
- OpenCode presents prompts intended for another chat as one copyable code block. Both READMEs link to the Claude Opus 5.5 prompting guide alongside the existing GPT-6 guide.

### Install / update

- Update the plugin or affected skills to receive the revised instructions and onboarding profile. Existing Claude Code configuration changes only if you explicitly approve the new recommendation through `x9-onboarding`.

### Compatibility

- The skill package retains its Claude Code, Codex, and OpenCode routes; the copy-ready prompt rule is specific to OpenCode. No new dependency is required.

### Breaking changes

None.

## 3.5.0 - 2026-09-18

### Highlights

- `x9-idea-critic` now keeps its Claude and GPT model selectors in a two-value `config.json`; the defaults use Claude Opus and GPT-5.6 Sol at `high` effort across supported runtimes. Its critics retain every decision-relevant objection for private synthesis without an arbitrary finding cap, while the user receives a concise recommendation, grouped changes, a stronger proposal, and one testable next step instead of route-by-route reports and audit-oriented status fields.

### Install / update

- Update `x9-idea-critic` to switch future model changes through `skills/x9-idea-critic/config.json`. OpenCode resolves any native subagent whose live assignment matches the configured GPT model and `high` effort, so the skill no longer pins an agent name; onboarding reports confirmation of that matching assignment as an explicit user check.

### Compatibility

- Claude Code, Codex, and OpenCode keep the same `claude` and `gpt` modes. Claude CLI must accept the configured Claude selector, and the active GPT runtime must expose the configured OpenAI model at `high` effort.

### Breaking changes

None.

## 3.4.0 - 2026-09-17

### Highlights

- `x9-browser-session` now resolves allowlisted hosts before initializing a controller and checks lazily discoverable live tools before declaring the `chrome-devtools` MCP route unavailable.
- `x9-obsidian` now audits vault health separately from repair, confines internal paths to the selected vault, detects stale coordinated edits, checks Canvas geometry, and keeps remote-preview validation within authorized network scope.
- `x9-diagrams` now recommends prose or a table when either answers more directly, removes diagram elements that do not contribute to the stated question, and treats indistinguishable connector paths as a visual failure.

### Install / update

- Update `x9-browser-session` to receive the corrected allowlist and MCP-discovery order; existing browser profiles and controller configuration remain unchanged.
- Update `x9-obsidian` to receive the audit and path-safety guidance; existing vault structure, metadata, and settings remain unchanged.
- Update `x9-diagrams` to receive the refined medium-selection, removal, and connector-traceability guidance; existing native diagram files remain unchanged.

### Compatibility

- OpenCode, Claude Code, and Codex retain their existing browser surfaces and fallback routes; the change only clarifies when the allowlisted MCP branch is selected and how its live tools are discovered.
- Vault audits use a verified Obsidian CLI when available and otherwise report bounded filesystem evidence. The change adds no runtime dependency or required vault convention.
- The shared diagram method remains format-independent and adds no runtime dependency or new delivery format.

### Breaking changes

None.

## 3.3.0 - 2026-09-13

### Highlights

- `x9-onboarding` now compares the active Codex, OpenCode, or Claude Code user configuration with sanitized maintainer profiles and can merge the explicitly approved settings while preserving unrelated private configuration and a local backup. The Claude profile keeps only the two core plugin recommendations and includes the maintainer's non-secret `375000`-token auto-compaction window.

- Architecture-report checks resolve the supported narrow-screen CSS cascade instead of accepting an overridden or inapplicable declaration, and reject duplicate HTML attributes that could conceal unapproved resources or inline layout overrides. OpenCode reads reject malformed response envelopes, and unchanged OKF provenance retains its original YAML and full timestamp precision.

- Shared global instructions now allow the smallest sufficient set of material questions and give exploratory work an explicit evidence threshold or search boundary for completion.

- Skill checks now reject malformed Excalidraw fields and non-finite tolerances, CSS that does not provide the required responsive layout, and empty OpenCode read responses. Task publication distinguishes recovery by native idempotency key from recovery by a searchable marker.
- Onboarding reports use consistent privacy and alternative-route states. Browser routing follows the current Codex control interface, and context-file audits, research, critique, and loop instructions have clearer completion and ownership boundaries.
- OKF metadata records new generation provenance from the explicit actor, and saved research retains OpenCode support through aligned OKF prerequisites. Local release checks include the service skill and architecture-report regressions required by CI.

- Prompt and skill authoring now use shorter routing descriptions, preserve existing authorization for safe continuation, and calibrate completion and verification to the intended executor; behavioral evaluation details have a single conditional owner.

- Added `x9-obsidian` for vault-scoped note edits, link-preserving moves, properties, Bases, and Canvas without imposing a personal organization system.

- Browser previews and tests now preserve the selected browser/profile instead of opening empty isolated contexts. Reconnection requires establishing the controller's actual target before continuing, and research HTML checks use the same browser-routing policy.

### Install / update

- Updating `x9-onboarding` adds configuration comparison but does not change a harness automatically. Applying the bundled profile requires a complete difference report followed by explicit user approval; model-, plugin-, provider-, and feature-specific settings remain conditional on live availability.

- Update the skill package together to keep browser ownership, research/OKF prerequisites, onboarding contracts, and release checks aligned. The update does not modify installed runtime configuration.

- Update `x9-browser-session` and `x9-research` together to pick up the aligned preview instructions; no browser configuration changes are required by this update.

### Compatibility

- The bundled configuration profiles cover OpenCode V2, Claude Code, and Codex. They exclude literal credentials, personal paths, SSH data, project state, local hooks, and generated configuration; elevated permission and voice-screen settings must be disclosed before approval.

- OKF operations use the same filesystem and Python/Ruby tools in OpenCode, Claude Code, and Codex. Runtime-specific model behavior is not established by the deterministic checks.

- `x9-obsidian` supports filesystem work with optional Obsidian CLI access; app link resolution, view rendering, and sync delivery are reported separately from structural checks.

- Testing in the selected working browser remains supported. A disposable profile for broad network capture now requires explicit user approval.

### Breaking changes

- Architecture reports now require grid layout selectors and media conditions from the documented deterministic subset: for example, replace `body main.report-grid` with `main.report-grid` inside `@media (max-width: 600px)`. Grid declarations must use simple compound selectors in style blocks, and layout media rules must use a pixel `max-width` from 390 up to (but not including) 1280. Unsupported conditions, shorthands on `.report-grid`, and declarations that leave it multi-column at the narrow checkpoint fail validation even if an older validator accepted them. Migrate existing reports using `x9-architecture-scout/references/report-contract.md` and recheck their rendering before release.

- OKF v0.2 `stale_after` and `sources[].last_modified` now require ISO 8601 date-times with an explicit UTC offset. Previously accepted quoted date-only values must be corrected with an intentionally chosen time and offset; the tools do not infer a timezone or migrate those values automatically.

## 3.2.0 - 2026-09-05

### Highlights

- `x9-idea-critic` now uses provider-level `claude` and `gpt` routes with centralized model defaults: the official `fable` alias and GPT-6 Astra, both at `high` effort, across Claude Code, Codex, and OpenCode.
- `x9-browser-session` hardens its verified Edge adapter by binding remote debugging to localhost, moving it to port `9223`, checking that the endpoint belongs to the expected automation profile, and preserving authenticated profile state without isolated browser contexts.
- `x9-agent-instructions` now preserves scope-critical user wording in continuation briefs and retains targeted behavioral guidance only when observed failures or current model documentation support it.
- Shared global instructions now require current primary evidence for fast-changing technical claims, batch independent read-only work, favor direct execution, and inherit the primary model for substantive Codex/OpenCode delegation.
- `x9-opencode-sessions` now finds the standard per-user OpenCode V2 installation when automation runs with a minimal `PATH`.

### Install / update

- Existing users of the documented Edge adapter must update the launcher, MCP endpoints, and `agent-edge` wrapper from port `9222` to `9223`; the wrapper now also verifies the owning browser process and profile.
- `x9-idea-critic` requires Claude CLI with Fable access in all three runtimes. OpenCode users also need the documented general-purpose `astra-high` subagent; the skill does not modify local configuration automatically.
- Codex/OpenCode users adopting model inheritance should remove lower-cost subagent defaults from their local configuration; the published instructions do not change runtime model settings automatically.

### Compatibility

- `x9-idea-critic` retains the `gpt` mode. Official Claude aliases follow the service's current target, and every Claude CLI result must identify the selected critic model.
- OpenCode session inspection no longer depends on shell startup files exposing `~/.local/bin`.
- `x9-agent-instructions` regression tests now resolve repository files correctly when launched through an installed skill symlink.
- Obsolete maintainer planning and audit snapshots were removed; no shipped skill or installation artifact depends on them.

### Breaking changes

- `x9-idea-critic` replaces the model-specific `opus` mode with the provider-level `claude` mode. Its Claude Code Claude route now requires Claude CLI instead of optionally using a native Opus agent.
- The documented Edge adapter now uses CDP port `9223`; installations copied from the previous `9222` recipe must update the launcher, MCP configuration, and `agent-edge` wrapper together.

## 3.1.0 - 2026-08-27

### Highlights

- Telegram tasks now default to the authenticated Telegram Web session instead of the macOS app or Computer Use, while explicit desktop-app requests remain supported.
- `x9-opencode-sessions` now preserves large Sessions API responses instead of receiving truncated JSON when the OpenCode CLI writes to a captured pipe.
- Added `x9-decision-map` for durable, pre-plan records of material decisions, sharp open questions, fog, dependencies, and the next evidence-gathering frontier.
- Added `x9-task-graph` for turning an approved implementation-ready plan into dependency-aware, tracker-ready vertical work items with complete source coverage.
- Added `x9-architecture-scout` for HTML architecture reports that compare plausible directions and expose boundaries, ownership, coupling, and change hotspots without changing production code.
- Added `x9-explain-again` for repairing explicit confusion about the immediately preceding substantive answer without turning a new explanation request into a false reference.
- `x9-agent-instructions` now requires completion bars to account for known enumerable sets and makes branch-specific context pointers conditional and testable.
- `x9-skill-creator` now classifies invocation separately for every claimed runtime and checks the ownership boundary before it creates or judges a skill owner.
- `x9-context-files-generator` now keeps root-local rules in root `AGENTS.md` while assigning branch-specific procedures to profile documents with verified conditional pointers.
- `x9-agent-instructions` and `x9-context-files-generator` now distinguish model invocation in each supported runtime from portable structural compatibility.
- The English and Russian skill catalog now state that `x9-architecture-scout` writes an HTML report and describe `x9-task-graph`'s runnable frontier without implying a queue.
- Published global instructions now route Telegram work through the authenticated web session, remove the former mandatory `find-docs` route, and give Codex explicit batching, descendant-waiting, and worker-communication rules.

### Install / update

- Update `x9-opencode-sessions` to apply the large-transcript fix; its command interface is unchanged.
- Full-plugin users receive the four new skills on update. Selective installations can add only the process that matches the problem; `x9-task-graph` still requires an approved plan.
- `x9-architecture-scout` requires `python3` for structural report validation; `x9-diagrams` is optional and used only when an architecture diagram is needed.

### Compatibility

- Long OpenCode sessions can now be inspected without transcript degradation caused by the CLI pipe buffer.
- The new skills are structurally compatible with Claude Code and Codex; their stated boundaries remain in force: decision maps are not implementation plans, task graphs do not publish or implement work, architecture scouting is read-only, and explanation repair needs a recoverable immediately previous answer.
- The global instruction examples no longer force every library-documentation request through `find-docs`; installations that need that policy should retain it as a local rule.

### Breaking changes

None.

## 3.0.0 - 2026-08-24

### Highlights

- Native worker briefs now use English across OpenCode, Claude Code, and Codex while preserving load-bearing source wording and returning user-facing results in the user's language.
- Global instructions now carry a compact worker-brief contract that requires non-derivable context, proportional evidence, scope fidelity, and specialist-prompt precedence without loading the full `x9-agent-instructions` skill before dispatch.
- Applied the August repository audits: package metadata now stays synchronized across Claude Code and Codex, published global cores are checked in CI, installed global files are checked byte-for-byte before release, and documented package checks match the automated gate.
- Hardened `x9-opencode-sessions` metadata filtering so session locations remain available for precise selection while internal skill text stays private.
- Documented the repository-wide package validation and release gates, including their evidence, blocking conditions, and known coverage gaps.
- `x9-idea-critic` now runs every selected Opus and GPT critic at `high` effort, assigns every `full` critic its declared lens, and uses sealed evidence packets instead of broad source access. Claude CLI routes disable inherited customizations and tools, Codex sealed runs reject re-enabled hooks, and native routes distinguish accepted controls from unavailable post-run telemetry.
- `x9-idea-critic` now ends critiques with any load-bearing questions followed by a direct decision, one immediate action, and an observable condition for proceeding, revising, or stopping.
- Added `x9-onboarding` to check whether installed or updated `x9-*` skills are ready, distinguish check coverage from readiness, and provide a manual checklist without changing the environment.
- Added an OpenCode route to `x9-idea-critic`, combining fresh Claude CLI sessions for Opus critics with explicitly identified native GPT subagents.
- Added `x9-opencode-sessions` for bounded OpenCode V2 session discovery, text-only message inspection, activity and completion checks, and preview-first cross-branch coordination.
- Split the installable global instructions into dedicated OpenCode, Codex, and Claude Code files while preserving their shared personal core.

### Install / update

- Full-plugin users receive `x9-opencode-sessions` on update. Individual installations require Python 3 and the OpenCode V2 `opencode2` CLI.
- Full-plugin users receive `x9-onboarding` on update. Selective installations should include it when the user wants an installation-readiness check.
- Existing users can link each harness to its matching file under `global-files/<harness>/`; back up local global instructions before replacing them with links.

### Compatibility

- Changes to production package/release gates and release workflows now require `Unreleased` coverage, while test-only and auxiliary files remain exempt.
- Skill validation accepts a YAML boolean only for `metadata.internal`; string values and booleans on other metadata keys are rejected.
- Onboarding declarations now reject requirement runtimes that are not listed in their owning skill's `supported_runtimes`.
- `x9-idea-critic` now supports independent OpenCode routes when Claude CLI exposes the required Opus controls or the live subagent catalog explicitly identifies a GPT-family agent; default and full runs still require every selected route for a complete result.
- `x9-opencode-sessions` is OpenCode V2 only. It uses native `subagent` for the current parent session's children and the V2 Sessions API for other OpenCode branches; Claude Code, Codex, and cross-harness sessions are unsupported.
- `x9-browser-session` now supports OpenCode through the live `chrome-devtools` MCP, with the same task-page, private-surface, and unattended fallback safeguards as its existing routes.
- `x9-onboarding` has read-only adapters for OpenCode, Claude Code, and Codex. Other runtimes report `PARTIAL` coverage and `BLOCKED` readiness; it never installs dependencies, authorizes accounts, changes files or configuration, or restarts a runtime.
- The former top-level `global-files/AGENTS.md` and `global-files/CLAUDE.md` paths were replaced by harness-specific paths.

### Breaking changes

- `x9-onboarding` introduces no breaking changes.
- Skills that declare `metadata.internal` must use the YAML boolean `true` instead of the string `"true"`.
- Consumers of the published global files must update references to the new harness-specific paths.

## 2.4.0 - 2026-08-17

### Highlights

- Made `x9-browser-session` serialize Avito browsing across agents and controllers,
  reuse captured listing data, passively re-inspect transient IP or security checks
  after five seconds, and stop without escalating controller fallbacks when the check
  persists or Avito returns an explicit throttling or access-control signal.
- Synchronized the published Codex global-instruction example with the current safe
  reconciliation rules for non-idempotent task creation.

### Install / update

- Full-plugin users can update in place. Selective installations should update
  `x9-browser-session`; no skill-name or configuration migration is required.

### Compatibility

- Browser routing outside Avito is unchanged. Avito work now runs serially and returns
  `DEGRADED` instead of switching controllers when throttling or access controls persist.
- Existing global-instruction examples remain opt-in references; the new Codex task
  reconciliation rules do not modify personal runtime configuration automatically.

### Breaking changes

None.

## 2.3.0 - 2026-08-02

### Highlights

- Added an extensible `chrome-devtools` MCP allowlist, initially containing `avito.ru`; matching domains bypass the browser extension in both runtimes and preserve `agent-edge` only as the unattended fallback.
- Synchronized the published global-instruction examples with the current question-format and browser-retrieval fallback rules while keeping their shared core byte-identical.
- Made `x9-idea-critic` turn upheld criticism into a self-contained stronger proposal, with a change map and verdict-specific handling for revised, surviving, killed, or unproven ideas.
- Hardened `x9-loop-engineering` with conditional patterns for authoritative derived state, recoverable public lifecycle mutations, version-scoped continuity, task-first self-repair, and evidence-bound realized execution traces.
- Made repository-backed diagram creation source-first, preserve existing structure and supported fonts until rendered proof passes, and use a clipboard round trip for faithful browser verification.
- Tightened Excalidraw structure checks for escaped control tokens, native soft wrapping, semantic hard breaks, deleted bindings, and target-version normalization.
- Strengthened rendered diagram evidence with content-viewport fit checks, post-normalization stability, explicit whole-view versus scrollable delivery, and protection from blocking native choosers.

### Install / update

- Full-plugin users can update in place; no data or skill-name migration is required.
- Selective Codex installations that use an allowlisted browser target need the `chrome-devtools` MCP route from the `x9-browser-session` setup guide.

### Compatibility

- Browser routing outside entries in the `chrome-devtools` MCP allowlist is unchanged; the list currently routes `avito.ru` through MCP in Codex as well as Claude Code.
- Existing `x9-idea-critic` modes and provider routes are unchanged; successful critiques now include an evidence-grounded next version of the idea.
- Existing simple and linear workflow guidance is unchanged; the new loop recovery, versioning, self-repair, and lineage patterns apply only when those mechanisms exist.
- Existing Excalidraw scenes remain supported, but invalid control text, dangling bindings, unstable wrapping, or unsupported hard line breaks now fail the stricter checker until corrected or explicitly allowed.

### Breaking changes

None.

## 2.2.0 - 2026-07-29

### Highlights

- Renamed `x9-okf-adapt` to `x9-okf-docs` and reduced its always-loaded instructions to a short route selector; maintenance, adoption, and migration details now load only when needed.
- Updated the skill for OKF v0.2 with separate official and curated validation profiles, reserved-file handling, truthful `generated` metadata, and read-only-by-default v0.1 migration.
- Added incremental `--touch` migration so substantively edited documents converge to OKF v0.2 without scanning or rewriting the rest of a repository.
- Made `x9-okf-docs` the canonical owner of version-specific OKF rules. On the first OKF write, it replaces a copied version, field contract, or former skill name in `AGENTS.md` while preserving repository-specific scope.
- Made durable research read `generated.at` first while retaining `timestamp` as a legacy fallback.

### Install / update

- Existing OKF v0.1 repositories require no immediate rewrite. Normal work can migrate named documents through `--touch` and lazily repair stale repository instructions; bulk audit remains optional.
- Full-plugin users receive `x9-okf-docs` on update. Individual-skill users must remove `x9-okf-adapt`, install `x9-okf-docs`, and may leave repository instructions to self-repair on the first OKF write.

### Compatibility

- OKF v0.1 remains readable through documented fallbacks. Incremental migration keeps `timestamp` synchronized by default and requires Python 3, Ruby/Psych, and an explicit actor.

### Breaking changes

- The curated profile now writes `generated.by` and `generated.at` instead of creating legacy `timestamp`; callers applying manifests must pass `--actor`. Official OKF validation is available separately through `--profile okf`.
- The discoverable skill name changed from `x9-okf-adapt` to `x9-okf-docs`; the former name is not retained as a duplicate alias.

## 2.1.0 - 2026-07-29

### Highlights

- Renamed `x9-excalidraw-diagrams` to `x9-diagrams` and expanded it into one research-backed method for choosing, creating, reviewing, and converting native Excalidraw, Mermaid, and draw.io diagrams.
- Added format-specific Mermaid and draw.io adapters while preserving the native Excalidraw checker, current font/binding rules, and regression tests.
- Kept the distributed skill focused on operational guidance by removing the maintainer-only research ledger.
- Added a constraint-based format matrix, explicit ownership boundary with specialized Mermaid-only skills, and separate structural plus rendered completion gates for all supported formats.
- Split completion evidence by selection, creation, conversion, and review; tightened degraded-result reporting and the Excalidraw basic-subset checker without requiring both supported fonts in every scene.

### Install / update

- Full-plugin users can update in place and invoke `x9-diagrams`. Individual-skill users must remove `x9-excalidraw-diagrams` and install `x9-diagrams`; the old name is not retained as an alias.

### Compatibility

- `x9-diagrams` remains portable across Claude Code and Codex. Complete proof requires Python 3 plus a faithful Excalidraw renderer, a target-compatible Mermaid renderer, or a compatible diagrams.net editor/exporter for the selected format; missing visual proof is reported as `DEGRADED`.

### Breaking changes

- The public skill name and path changed from `x9-excalidraw-diagrams` to `x9-diagrams`. Direct invocations, selective-install records, and local symbolic links using the old name must migrate to the new name.

## 2.0.0 - 2026-07-28

### Highlights

- Made `x9-idea-critic` select the promised provider family explicitly, isolate volatile Claude Code and Codex mechanics in runtime adapters, and declare a reproducible lens/provider matrix for `full` mode.
- Made `x9-research` leave an inspectable independent-review disposition, assign browser and delivery rules to one owner, support correct HTML language metadata, and validate deterministic Markdown/HTML requirements with a bundled regression-tested checker.
- Made `x9-skill-creator` structural validation runtime-aware for portable Agent Skills, Claude Code, and Codex, with stricter frontmatter constraints, duplicate-key detection, and complete bundled-resource reachability checks.
- Updated the Claude Code adapter for current trigger and frontmatter behavior, and removed duplicated judge-checklist cardinality from batch audits.
- Made `x9-agent-instructions` reviews report-first, pair every retained change with a concise practical rationale, and apply only explicitly approved recommendations.
- Made `x9-skill-creator` load `x9-agent-instructions` as the required rubric for agent-facing prose while keeping skill-audit reporting self-contained.
- Made `x9-agent-instructions` reference installed skills by discoverable name, reject machine-specific `SKILL.md` paths, and omit redundant requests to read repository context already injected by the runtime.
- Made `x9-context-files-generator` load `x9-agent-instructions` as a bounded companion rubric for agent-facing prose while keeping repository structure, preservation, and README work under its own contract.
- Added the Excalidraw workflow now published as `x9-diagrams`, with fit-to-view legibility, role-based typography, controlled routing, a render-and-inspect completion gate, and structural detection of clipped explicit text lines.
- Made persistent `x9-skill-creator` audit reports follow the user's requested or request-carrier language through one batch-wide `Report language` tag while preserving exact technical literals, source quotations, and validator output.

### Install / update

- Existing `x9-idea-critic` and `x9-research` users can update in place; no dossier migration is required.
- Structural validation now accepts repeatable `--runtime portable|claude|codex` flags; omitting the flag keeps the portable profile as the default.
- The full plugin already installs both required skills. Users who copy individual skills should install `x9-skill-creator` together with `x9-agent-instructions`.
- Users who copy `x9-context-files-generator` individually should install `x9-agent-instructions` alongside it for complete agent-file creation and review.
- The diagram skill is included in the full plugin and can also be installed individually as `x9-diagrams`.

### Compatibility

- `x9-idea-critic` still supports Claude Code and Codex, but unavailable provider-family selection now fails the affected route instead of silently substituting another model.
- `x9-research` HTML delivery now requires Python 3 for deterministic pair validation and accepts the document's actual BCP 47 language tag instead of forcing Russian metadata.
- `x9-skill-creator` now declares its existing Python 3 and Ruby/Psych validation dependency explicitly. Existing portable skills remain valid, while runtime-specific frontmatter must be checked with the matching profile.
- Without `x9-agent-instructions`, `x9-skill-creator` can still run structural checks but reports full Create, Audit, and Fix work on agent-facing prose as degraded.
- Without `x9-agent-instructions`, `x9-context-files-generator` keeps README, repository-evidence, and structural work available but reports agent-file instruction quality as degraded.
- `x9-diagrams` is portable across Claude Code and Codex. Its Excalidraw structural checker requires Python 3; visual proof requires a faithful renderer or editor and is reported as degraded when neither is available.

### Breaking changes

- `x9-research` HTML delivery now requires Python 3; without it the Markdown evidence remains usable, but HTML validation is reported as degraded instead of complete.
- Validation is intentionally stricter: unsupported runtime fields, non-string portable metadata values, overlong `compatibility`, and unreachable bundled resources now fail instead of passing silently.
- A standalone `x9-skill-creator` installation now requires `x9-agent-instructions` before it can claim a complete instruction-quality review.
- A standalone `x9-context-files-generator` installation now requires `x9-agent-instructions` before it can claim a complete or clean agent-file result; README-only work is unchanged.
- No diagram-skill breaking changes were introduced in this release.

## 1.6.0 - 2026-07-28

### Highlights

- Aligned the English and Russian README copy for Codex skill discovery, browser setup, context-file generation, idea review, delegation limits, and prompt-engineering references.
- Synchronized the published global instruction examples with the audited Claude Code and Codex policies, including shared skill routing and a self-directed execution contract.
- Made the Codex example retain undocumented subagent capabilities only after bounded live probes, and aligned its routing claims with verified `agent_type`, `fork_turns`, and `service_tier` behavior.
- Made `x9-browser-session` the canonical owner of browser route selection and removed its circular dependency on global Claude Code instructions.

### Install / update

- Users who copied the published global instruction examples should resynchronize them after updating; plugin and skill installation routes are unchanged.

### Compatibility

- Existing browser routes, skill names, and installation routes remain compatible. Global subagent policy now distinguishes verified runtime controls from command-internal routing that the caller cannot set.

### Breaking changes

- None.

## 1.5.0 - 2026-07-28

### Highlights

- Made `x9-agent-instructions` reviews treat embedded commands as evidence rather than authority, place retained global rules by scope, and verify shared personal cores byte-for-byte.
- Made `x9-context-files-generator` remove derivable repository context only when its absence cannot change the agent's next decision or action.
- Clarified the boundary between `x9-skill-creator` and `x9-agent-instructions`, reduced duplicated audit guidance, and made symlinked source skills valid batch-audit targets.
- Corrected skill size metrics to measure the instruction body instead of frontmatter.
- Added a repository-local maintainer release workflow without exposing it through the public Skills installer.

### Install / update

- Existing users can update through their current Agent Skills, Claude Code, or Codex installation route without migration steps.

### Compatibility

- Existing skill names, triggers, installation routes, and repository-context ownership remain unchanged.

### Breaking changes

- None.

## 1.4.0 - 2026-07-26

### Highlights

- Expanded `x9-agent-instructions` from global instruction files to prompts and agent-instruction files generally. It now distinguishes writing from review, returns recommended changes with their rationale and diff, and uses one rubric for both modes.
- Refined prompt guidance around outcome-led briefs: retain facts an executor cannot derive, boundaries, required evidence, and an observable completion bar; remove redundant process scripting and generic verification padding.

### Install / update

- Existing users can update through their current Agent Skills, Claude Code, or Codex installation route without migration steps.

### Compatibility

- Existing workflows for drafting one-off prompts and reviewing global `AGENTS.md` and `CLAUDE.md` remain supported. Review now also applies to other prompt and agent-instruction files.

### Breaking changes

- None.

## 1.3.0 - 2026-07-24

### Highlights

- Clarified browser routing for both runtimes: local web development and explicit in-app requests use the runtime's in-app browser, while every other browser task uses the runtime-specific default — its Edge extension in Codex and `chrome-devtools` MCP in Claude Code — with `agent-edge` reserved as an unattended fallback.
- Expanded the `x9-browser-session` skill with sticky explicit-surface selection, shared Edge focus-safety and task-tab isolation rules, and defined runtime-specific fallback chains.
- Synchronized the sanitized global instruction examples with the runtime-specific routes and their explicit in-app browser boundaries.

### Install / update

- Existing users should keep the Edge extension and local CDP endpoint configured as described in the `x9-browser-session` setup guide. No migration steps are required.

### Compatibility

- Local web development and explicit in-app or built-in browser requests continue to use the runtime's in-app browser, and that explicit choice stays sticky through connection failures.
- Other browser work now follows a defined runtime-specific default and fallback chain instead of a generic runtime selection. The `agent-edge` route remains an unattended fallback for periods when the user is not working in Edge.

### Breaking changes

- None.

## 1.2.0 - 2026-07-23

### Highlights

- Added explicit research delivery routing: plain requests stay in chat, save or folder requests persist Markdown, and HTML requests add a same-basename reader presentation without replacing the evidence-oriented work file.
- Added OKF-frontmatter discovery for existing subject areas and research files, including automatic synchronization of an existing same-basename HTML presentation when the underlying research is updated.
- Added a reusable responsive light editorial theme without imposing one report layout, plus a Russian HTML editing pipeline with `humanizer-ru` and a post-edit fact and citation check.
- Made one-off agent briefs follow the user's language by default while preserving exact technical literals and documented target-language constraints.

### Install / update

- Existing users can update through their current Agent Skills, Claude Code, or Codex installation route without migration steps.

### Compatibility

- Existing plain research requests remain chat-only. Existing saved research remains Markdown-first; a missing HTML file is created only when HTML output is explicit, while an already paired HTML file follows later research updates automatically.
- Existing skill names and installation routes are unchanged. Standing machine-facing policy remains English by default; only one-off brief language selection was clarified.

### Breaking changes

- None.

## 1.1.0 - 2026-07-23

### Highlights

- Made idea-critique synthesis preserve every verdict-changing finding while turning upheld issues into a complete, dependency-aware revision agenda.
- Refined loop engineering around the smallest sufficient topology, hierarchical ownership, proportional contracts and evidence, durable resumption, lifecycle handling, and correctly classified retry budgets.
- Made the published global-instruction examples keep Russian as the carrier language of technical explanations while separating exact English identifiers and reference names from narrative prose.

### Install / update

- Existing users can update through their current Agent Skills, Claude Code, or Codex installation route without migration steps.

### Compatibility

- Kept existing skill names and installation routes unchanged while expanding the public guidance and output contracts for idea critique and loop engineering.

### Breaking changes

- None.

## 1.0.0 - 2026-07-22

### Highlights

- Reworked the public guide into a problem-first catalog that explains the practical role of every skill and keeps contribution, validation, and security guidance concise.
- Restored the intended contracts for social research, authenticated personal browsing, cross-provider idea critique, cross-harness context files, subscription-aware Codex delegation, and packaging recurring workflows as skills.
- Added a batch-audit workflow that discovers project-owned skills, delegates bounded fresh-context reviews, preserves raw evidence, and consolidates every retained finding through orchestrator QA.
- Expanded loop engineering with topology guidance for choosing, composing, and validating reliable multi-agent workflows.
- Hardened temporary-file and opt-in telemetry handling, context-file authority boundaries, OKF dependency checks and semantic metadata repair, single-target validation, and Wildberries search verification.

### Install / update

- Existing authenticated-browser users should add the privacy flags documented in `x9-browser-session` to their `chrome-devtools-mcp@latest` configuration, then restart Claude Code or Codex.
- Other users can update through their existing Agent Skills, Claude Code, or Codex installation route without migration steps.

### Compatibility

- Declared the public skill names, installation and update routes, and supported behavior stable enough for normal compatibility guarantees starting with 1.0.0.
- Added same-task changelog rules, release-time diff reconciliation, and a CI gate that catches release-relevant changes when `Unreleased` is empty.
- Defined deterministic release-version selection rules and replaced stale runtime facts with live `--help`, documentation, schema, and session-metadata checks.

### Breaking changes

- None.

## 0.2.0 - 2026-07-22

### Highlights

- Rebuilt the public presentation around a clear English landing page, a matching Russian version, a compact skill catalog, and a distinct visual identity.
- Added contributor, security, conduct, issue, and pull request guidance for a more predictable open-source workflow.

### Install / update

- Simplified the primary installation path to the interactive `npx skills add xonika9/agent-skills` flow while keeping native Claude Code and Codex plugin alternatives.
- Added a maintainer recording plan for a short, real product demonstration.

### Compatibility

- Clarified that the package follows the open Agent Skills format, targets Claude Code and Codex, and documents runtime-specific exceptions and companion skills.
- Added validated Codex plugin identity assets and a project brand color.
- Made the Wildberries workflow execute entirely in the current Claude Code or Codex runtime instead of delegating between them.
- Restored a portable authenticated Chromium/CDP contract while retaining the verified Microsoft Edge adapter.
- Made the global-instructions validator independent of the caller's working directory.
- Published sanitized Claude Code and Codex runtime adapters alongside the shared global-instructions core, without machine-specific installation paths.

### Breaking changes

- None.

## 0.1.0 - 2026-07-22

- Первый публичный выпуск скиллов `x9-*` для AI-агентов с поддержкой Agent Skills.
- Установка всего набора как плагина для Claude Code или Codex.
- README с проблемами, которые решают скиллы, сравнением способов установки и ссылкой на Telegram.
- Пример общего `SHARED PERSONAL CORE` для глобальных `AGENTS.md` и `CLAUDE.md`.
- Репозиторные инструкции для поддержки README, changelog, plugin manifests и release-тегов.
- Автоматический GitHub Release после успешной проверки новой версии в `main`.
- Инструкция по работе с отдельным профилем Edge через CDP и запасной маршрут `agent-edge`.
- Установка и обновление через CLI `skills`.
