# Thin-orchestrator subagent pipeline

Applies to ordinary research. [Deep runs](deep-t3.md) reuse the model-routing precedence below while T3 Code manages stages and files.

The root session owns framing, premise testing, user clarification, the research firewall, delivery-mode routing ([delivery-modes.md](delivery-modes.md)), subagent dispatch, browser handoff relays, final chat synthesis (applying private constraints locally), all Markdown persistence, and terminal status (`COMPLETE`, `DEGRADED`, `BLOCKED/NOT_PROVEN`).

For narrow 1–3 source public lookups, Root may open the primary source(s) inline without dispatching a Collector (keeping every opened-source and firewall invariant). When the runtime exposes subagents and retrieval would crowd chat, spans multiple sources/tracks, uses browser/social surfaces, or backs a high-stakes or saved deliverable, delegate retrieval to fresh **Collectors** and HTML builds to **Writer**. Root writes and updates Markdown directly across `save-md`, `save-md+html`, and `update-research` so verified details are never lost in brief paraphrase and target discovery runs once.

## Roles and model routing

| Role | Responsibility | Authority | Model route | When required |
| :--- | :--- | :--- | :--- | :--- |
| **Collector** | Primary-source, web, Reddit/forum, academic, and browser/X retrieval; refresh checks; external-report verification | Read-only | `x9_research_collector_*` (fallback: inherited native subagent) | Broad, multi-source, browser/social, parallel, update, external-report, or high-stakes runs (optional for narrow 1–3 source public lookups; skipped on `update-html-only`) |
| **Verifier** | Fresh-context audit of load-bearing claims against real opened sources | Read-only (fresh context) | `x9_research_verifier_*` (fallback: inherited native subagent) | High-stakes conclusions (legal, financial, medical, irreversible), contested claims, external-report fact-checks, and formal/high-stakes saved deliverables; optional on routine low-stakes saves unless requested |
| **Writer** | Build or update `<same-basename>.html` from the saved `.md` file (`validate_html.py`, `humanizer-ru` when installed, browser screenshot check) | Write (target `.html` only) | `x9_research_writer_*` (fallback: inherited native subagent) | Only when HTML is in scope (`save-md+html`, `update-html-only`, `update-research` with an existing HTML pair) or user explicitly requests a separate writer |

Resolve each role's `*_provider`, `*_model`, and `*_effort` keys shallowly in order:

1. Explicit model, effort, or runtime in the user prompt.
2. `<repo-root>/.x9-models.json`, if present.
3. `<repo-root>/.x9-cto.json`, if present.
4. `~/.agents/models.json`, if present.
5. Inherited native subagent when unconfigured.

Keep `x9_research_*` keys independent of `ce-*` keys. If a configured or user-requested model/provider is unavailable, stop that stage and report it instead of silently substituting another model family. Only root orchestrates; forbid nested subagent dispatch in every worker brief.

## Research firewall for Collectors

**Collector** runs behind the research firewall so private context never leaks into public web searches: pass only non-identifying public questions, axes, coverage items, and public constraints — never private user context or ambient repo files unless a named document is explicitly the object under test.

## Stage contracts

### Stage 0 — Target discovery (`update-research` only)

Root locates the target per [delivery-modes.md](delivery-modes.md#resolve-the-research-area) and inspects the existing `.md`, local index/log (if any), and whether a same-basename `.html` exists (delegate read-only only if scanning a large unfamiliar tree would bloat root context). Stop without writing and ask the user once on `AMBIGUOUS` or `NOT_FOUND`.

### Stage 1 — Collector (read-only)

- **Scope:** use one Collector by default, including for simple comparisons. Split into 2–5 non-overlapping parallel tracks only when substantial parts run independently and justify merging; align criteria and units across comparisons. If the split is unclear, let the first Collector orient while gathering evidence, then dispatch only remaining gaps.
- **Brief contents:** question, assigned coverage, public constraints, stakes/evidence requirements, no nested delegation, and relevant source/methodology constraints (load [sources.md](sources.md) for social/browser/academic/tricky retrieval; load [methodology.md](methodology.md) for multi-source/contested/quantitative runs; follow `x9-browser-session` for browser/X work with a distinct task `group` per parallel worker).
  - For **`update-research`**, include the prior snapshot date, existing claims/URLs to recheck, and the refresh classification contract from [delivery-modes.md](delivery-modes.md#update-existing-research) (`Current`, `Changed`, `Unverifiable`, `Overclaimed`).
  - For **external-report checks**, include the supplied report's load-bearing claims to verify against primary sources per [delivery-modes.md](delivery-modes.md#process-an-external-research-report).
- **Output:** claim evidence (exact opened URLs, dates, units, qualifiers, verbatim excerpts where needed, status `COMPLETE` / `PARTIAL` / `BLOCKED` with failed route). Keep raw page dumps out of root chat.

### Browser handoff relay

Follow `x9-browser-session`'s status and handoff contract for both Collector and Writer (no separate status taxonomy). When a worker hits a real user gate (login, 2FA, passkey, OAuth consent, CAPTCHA/anti-bot), it stops without bypassing it, leaves the waiting tab open, and returns `BLOCKED` with the `group`, tab title, and required user action. Root relays those details to the user and resumes or continues that worker once the user confirms; the worker verifies the post-gate UI state before proceeding.

### Stage 2 — Verifier (fresh read-only context)

When triggered (high-stakes, contested, external-report fact-checks, or formal/high-stakes saves):

- **Inputs:** assembled claim evidence (with verbatim excerpts where relevant), exact opened URLs, and non-identifying coverage items — never Collector's persuasive narrative.
- **Execution:** loads [methodology.md](methodology.md#independent-verification) (plus [sources.md](sources.md) or `x9-browser-session` if re-opening gated sources) and inspects the real opened sources directly.
- **Output:** evidence first (each defect cited by claim and opened URL/excerpt), then a disposition (`PASS`, `REVISE` with blocking defects, or `BLOCKED` if load-bearing sources are inaccessible) and any unresolved objections.

### Progress-based stop boundary (gaps and repairs)

Cancel a stalled parallel track once peers finish and its remaining items are known. Continue gap-closing or post-Verifier repairs only when a specific material gap or defect has a **new viable source or retrieval route** that could change the answer (including prior failed attempts in the brief so the Collector switches axis, language, or source type). Stop when:

- evidence thresholds are met and all requested items are accounted for,
- the same failure repeats with no new viable route, or
- the allowed budget/scope is reached.

Re-verify only claims affected by a repair; preserve remaining unresolved disagreements explicitly and lower confidence instead of looping.

### Stage 3 — Persistence (Root owns Markdown; Writer owns HTML)

Never run in chat-only mode.

- **Markdown (`save-md`, `save-md+html`, `update-research`):** Root loads [delivery-modes.md](delivery-modes.md) (and `x9-okf-docs` only in OKF-enabled repos where it is installed), resolves the destination (stopping on `AMBIGUOUS`/`NOT_FOUND`), writes or updates the `.md` file directly from verified evidence, and updates local index/log metadata when applicable.
- **HTML (`save-md+html`, `update-html-only`, `update-research` with an existing HTML pair unless excluded):**
  - If `update-html-only`, Root resolves the existing `.md` target first (stopping on `AMBIGUOUS` or `NO_MARKDOWN`) and passes its path and freshness date to Writer.
  - **Writer inputs:** path to the saved `.md` file on disk, target `<same-basename>.html` path, language, and whether a separate cold-reader pass is requested. Writer reads the `.md` file directly — do not duplicate the claim ledger in the brief.
  - **Writer execution:** loads [html-reports.md](html-reports.md), [editorial-theme.css](../assets/editorial-theme.css), `humanizer-ru` when installed for Russian HTML, and `x9-browser-session` for visual checks. Writes ONLY `<same-basename>.html`, runs `validate_html.py` (exit `0` required), and inspects rendered wide/narrow screenshots directly.
  - **Writer return:** HTML path, Markdown freshness date, `validate_html.py` exit status, visual-check status (and wide/narrow screenshot paths if rendered), and delivery status (`COMPLETE`, `DEGRADED` naming missing prerequisites, or `BLOCKED`).
  - If the user explicitly requests a separate Writer for Markdown-only work, grant only Markdown/index write scope and apply only [delivery-modes.md](delivery-modes.md) (skip HTML rules).

## Failure propagation and no-subagent fallback

- Never silently drop coverage items from a `PARTIAL` or `BLOCKED` Collector track: close reachable gaps, mark unverified non-blocking items (`DEGRADED`), or return `BLOCKED/NOT_PROVEN` when load-bearing sources cannot be checked.
- When the runtime exposes no subagents, run collection and HTML work inline while preserving every evidence, firewall, and validation rule. Work through independent tracks sequentially, report the fallback, and mark runs needing fresh-context verification `DEGRADED`.
