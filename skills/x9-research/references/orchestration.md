# Thin-orchestrator subagent pipeline

Keep the root chat thin on every `x9-research` run. The root session owns question framing, premise testing, load-bearing user clarification, the research firewall, delivery-mode routing, subagent dispatch, user handoff relays, final chat synthesis (applying local private constraints), Markdown-only persistence, and terminal status acceptance (`COMPLETE`, `DEGRADED`, `BLOCKED/NOT_PROVEN`).

When the active runtime exposes subagents, delegate broad/multi-axis retrieval, noisy scraping, firewall-isolated lookups, and HTML generation/validation to subagents; narrow single-axis lookups that need neither multi-axis fan-out nor research-firewall isolation may run directly in the root chat. For Markdown-only persistence (`save-md` and Markdown-only `update-research` with no existing HTML pair), the root chat handles OKF discovery, Markdown creation/updates, index/log updates, and `x9-okf-docs` validation directly so verified details are not dropped in brief paraphrase.

## Roles and model routing

| Role | Responsibility | Authority | Model route | When required |
| :--- | :--- | :--- | :--- | :--- |
| **Collector** | Web, primary-source, Reddit/forum, academic, and browser/X retrieval; external-report claim checking; targeted gap-closing follow-up | Read-only | `x9_research_collector_*` (fallback: inherited native subagent) | Broad/multi-axis topics (2–5 parallel tracks), noisy scraping, or firewall-isolated lookups (optional for narrow single-axis lookups without private-context isolation needs; skipped on `update-html-only`) |
| **Verifier** | Fresh-context verification of the claim ledger against real opened sources | Read-only (fresh context) | `x9_research_verifier_*` (fallback: inherited native subagent) | Mandatory for durable (`save-md`, `save-md+html`, `update-research`) and high-stakes conclusions |
| **Writer** | HTML presentation builds (`humanizer-ru`, `validate_html.py`, browser screenshot capture) plus paired OKF discovery, Markdown, and index/log updates when HTML is in scope | Write (in-scope research files only) | `x9_research_writer_*` (fallback: inherited native subagent) | Only when [delivery routing](delivery-modes.md) creates or updates HTML (`save-md+html`, `update-html-only`, or `update-research` with an existing HTML pair), or when the user explicitly requests a separate writer route; Markdown-only persistence runs inline in the root chat |

Resolve each role's `*_provider`, `*_model`, and `*_effort` keys shallowly from highest to lowest:

1. Explicit model, effort, or runtime named in the user prompt.
2. `<repo-root>/.x9-models.json`, if present.
3. `<repo-root>/.x9-cto.json`, if present.
4. `~/.agents/models.json`, if present.
5. Native subagent on the inherited parent model when the keys are unconfigured.

Keep `x9_research_*` keys independent of `ce-*` routing keys. If a configured or user-requested model or provider is unavailable, stop that stage and report the unavailability instead of silently substituting another model family.

Only the root session orchestrates; every worker brief forbids nested subagent dispatch.

## Cross-provider data boundary

- **Collector** always runs behind [the research firewall](methodology.md#research-firewall): pass only non-identifying public questions, axes, coverage items, and public constraints — never private user context or ambient repository files unless a named document is explicitly the object under test.
- **Verifier and Writer:** before sending local user files, private supplied reports, or local vault/repository research notes to a role routed to another provider, confirm cross-provider transfer of that content is authorized by the user or repository instructions and exclude or redact off-limits material. When cross-provider transfer is not authorized, run that role on a fresh subagent of the active authorized provider (or ask the user once).

## Stage contracts

### Stage 0 — Target discovery (`update-research` only)

Before refreshing an existing research note, locate the target via [OKF discovery](delivery-modes.md#resolve-the-research-area) and inspect the existing Markdown, area entry point, update log, and whether a same-basename HTML file exists. Run this read-only discovery directly in the root chat (delegate read-only only when scanning a large unfamiliar research tree would bloat root context).

- **Output:** either one resolved target digest (path, freshness date, existing claim ledger and URLs, HTML presence) or `AMBIGUOUS` (short candidate list) / `NOT_FOUND` with zero file writes. The root orchestrator asks the user once on `AMBIGUOUS` or `NOT_FOUND`.
- **`update-html-only`** skips Stage 0, Collector, and Verifier and dispatches Writer directly for discovery plus HTML rebuild; Writer stops without writing on `AMBIGUOUS` or `NO_MARKDOWN`.

### Stage 1 — Collector (read-only)

- **Narrow or single-axis request:** run directly in the root chat when no research-firewall isolation or heavy page scraping is needed; otherwise dispatch 1 Collector.
- **Broad or multi-axis request** (3+ independent axes, multi-option comparisons, or 15+ opened pages): on an unfamiliar or fast-changing topic, optionally run 1 quick orientation Collector before fixing axes, then fan out 2–5 non-overlapping read-only Collector tracks.
- **External-report verification:** dispatch Collector(s) to check the supplied report's load-bearing claims against primary sources per [external-report rules](delivery-modes.md#process-an-external-research-report).
- **Brief contents:** research question/axis, coverage items, non-identifying constraints, explicit tool-step budget (for example 8–12 steps per track), prohibition on nested delegation, and pointers to load [sources.md](sources.md) and [methodology.md](methodology.md) (plus `x9-browser-session` when browser or X/Twitter retrieval is needed).
- **Parallel browser isolation:** assign each parallel browser Collector a distinct `x9-browser-session` task `group` in its brief and forbid acting on or closing tabs outside that group.
- **Stragglers and gap closing:** cancel a stalled straggler once other tracks finish and remaining gaps are known. After tracks return, revise the coverage list if findings broke a scope assumption or exposed a decision-relevant axis, and dispatch at most one targeted follow-up Collector pass for remaining reachable gaps.
- **Acceptance / Output contract:** distilled claim digest only (never raw page dumps), containing per-claim findings with exact verbatim opened URLs, publication/effective dates (`not-stated` when absent) and access dates, normalized periods/units/bases for numeric or pricing claims, short verbatim supporting excerpts for high-stakes/contested/rule/rate/deadline claims, disconfirming searches performed, unresolved conflicts, clean-absence vs. failed-retrieval notes, and status (`COMPLETE`, `PARTIAL`, `HANDOFF_REQUIRED`, or `BLOCKED` with the failed route).

### Browser handoff relay

If a Collector (or Writer during visual HTML inspection) hits a login, 2FA, passkey, OAuth consent, or interactive security gate, it stops without solving or bypassing it, leaves the waiting tab open, and returns `HANDOFF_REQUIRED` with the `group`, tab title, and required user action. The root orchestrator relays those details to the user and dispatches a follow-up worker once the user confirms completion; the follow-up worker verifies the post-gate UI state before proceeding.

### Stage 2 — Verifier (fresh read-only context)

Required for durable (`save-md`, `save-md+html`, `update-research`) and high-stakes chat conclusions.

- **Inputs:** only the assembled claim ledger (with verbatim supporting excerpts), exact opened source URLs, and non-identifying scope/coverage items — never the Collector's persuasive narrative or pre-judging hints.
- **Execution:** loads [methodology.md](methodology.md#independent-verification) (plus [sources.md](sources.md) or `x9-browser-session` when re-opening gated sources) and inspects the real opened sources directly.
- **Acceptance / Output contract:** evidence first (each defect cited by claim and opened URL/excerpt), followed by one verdict line — `VERDICT: PASS`, `VERDICT: REVISE` (with blocking defects), or `VERDICT: BLOCKED` (load-bearing sources inaccessible) — plus any unresolved objections.
- **Repair cap:** on `VERDICT: REVISE`, run at most one targeted Collector repair pass and a scoped Verifier re-check on repaired claims. Remaining unresolved disagreements stay explicit in the disposition and lower confidence instead of looping.

### Stage 3 — Persistence (root chat for Markdown-only; Writer for HTML modes)

Never run in chat-only mode.

- **Markdown-only (`save-md`, or `update-research` with no existing HTML pair and no HTML request):** the root chat loads [delivery-modes.md](delivery-modes.md) and `x9-okf-docs`, resolves the destination (stopping without writing on `AMBIGUOUS` or `NOT_FOUND`), writes or updates the Markdown file and local index/log directly from the verified claim ledger and verifier disposition, and runs `x9-okf-docs` validation.
- **HTML modes (`save-md+html`, `update-html-only`, `update-research` with an existing HTML pair) or explicit separate writer route:** dispatch Writer as the single authoritative writer for all paired local research artifacts (`docs/research/...`, dossier index/log, `.md`, `.html`):
  - **Inputs:** delivery mode, resolved target (or area discovery rules), verified claim ledger with verbatim excerpts and opened URLs, verifier disposition, and update/HTML exclusions. Writer consumes only these bound inputs; an explicit `BLOCKED` or non-complete upstream return always outranks pre-existing files on disk.
  - **Execution:** loads [delivery-modes.md](delivery-modes.md), `x9-okf-docs`, [html-reports.md](html-reports.md), [editorial-theme.css](../assets/editorial-theme.css), `humanizer-ru` for Russian HTML, and `x9-browser-session` for visual rendering. Stops without writing and returns `AMBIGUOUS`, `NOT_FOUND`, or `NO_MARKDOWN` whenever target resolution requires user input.
  - **Acceptance / Output contract:** written file paths, Markdown freshness date, exact `validate_html.py` command and exit status (`0` required for HTML), `humanizer-ru` and browser visual-check statuses (plus wide/narrow screenshot paths when HTML was rendered, so the root orchestrator can run a fresh cold-reader pass on the screenshots and route any unclear or contradictory layout findings back to Writer for one targeted fix), and delivery status (`COMPLETE`, `DEGRADED` naming missing dependencies, `AMBIGUOUS`, `NOT_FOUND`, `NO_MARKDOWN`, or `BLOCKED`).

## Failure propagation and no-subagent fallback

- A `PARTIAL` or `BLOCKED` Collector track never silently drops its coverage items: close reachable gaps in the follow-up pass, mark unverified non-blocking items explicitly (`DEGRADED` when the load-bearing conclusion stays supported), or return `BLOCKED/NOT_PROVEN` when load-bearing sources cannot be checked.
- When the active runtime exposes no subagent mechanism at all, run Collector and HTML Writer work inline while preserving every evidence, research-firewall, and validation rule. Report the inline fallback explicitly in the handoff; for durable or high-stakes conclusions where independent verification was required, record the missing fresh-context check and mark the run `DEGRADED`.
