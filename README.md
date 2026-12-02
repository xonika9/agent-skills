<p align="center">
  <img src="assets/x9-agent-skills-hero.jpg" alt="" width="100%">
</p>

<p align="center">
  Language: <strong>English</strong> · <a href="README.ru.md">Русский</a>
</p>

# x9 Agent Skills

[![View x9 Agent Skills on skills.sh](https://skills.sh/b/xonika9/agent-skills)](https://skills.sh/b/xonika9/agent-skills)
[![Validation workflow status](https://github.com/xonika9/agent-skills/actions/workflows/validate.yml/badge.svg)](https://github.com/xonika9/agent-skills/actions/workflows/validate.yml)
[![Latest release](https://img.shields.io/github/v/release/xonika9/agent-skills?label=release)](https://github.com/xonika9/agent-skills/releases/latest)

Practical [Agent Skills](https://agentskills.io/) for Claude Code, Codex, OpenCode, and other agents. They turn loose requests into grounded work: research built on sources opened for you, shopping checks in your own browser, measured speed-ups, tests that catch real regressions, and prompts agents actually follow.

The `x9-` prefix keeps these skills easy to find and avoids collisions with similarly named packages. In Claude Code or Codex, type `/x9` to see the installed plugin skills.

> I share field notes on AI models and developer tools in [Контролируемые галлюцинации](https://t.me/+DOZWlhI4r4EyYjgy), a Russian-language Telegram channel.

## What it looks like

Talk to your agent in your own words; the matching skill steps in.

| You say | You get |
| --- | --- |
| "Research whether this claim is true" | An answer built from sources opened during the run, with key claims verified, counter-evidence searched for, and gaps named plainly. |
| "Find me a good kettle on Wildberries under 3,000 ₽" | A short list built in your logged-in session after checking the exact variant, seller, price per unit, recent low ratings, and buyer photos. |
| "The catalog page is slow, find out why" | Measured causes ranked by impact without touching code — and if you ask for a fix, a change stays only when repeated before-and-after runs prove it helped. |

Across the package, the skills share four habits: they check evidence instead of guessing, ask before anything destructive, costly, or external, leave notes in the project across audits (security notes only with your consent) so past decisions aren't lost, and state runtime or setup limits openly in [Compatibility](#compatibility).

## Find the right skill

You don't need to remember skill names — describe what you want and the right one takes over. Use this map to browse.

### Research, ideas, and your own files

**Find out and choose**
- [Research](#x9-research) — grounded answers, topic deep dives, and up-to-date buying choices built from opened sources, with optional Markdown or HTML reports.
- [Your own browser](#x9-browser-session) — lets the agent work in background tabs of your logged-in browser and hand you the tab for logins, 2FA, or payments.
- [Wildberries picks](#x9-wb-product-search) — compares and verifies Wildberries listings down to the exact variant, seller, unit price, low ratings, and buyer photos. *Opus in Claude Code.*

**Think it through**
- [Idea critic](#x9-idea-critic) — sends independent Claude and GPT critics to pressure-test an idea, then synthesizes a stronger version and one next step.
- [Customer conversations](#x9-better-questions) — *The Mom Test* prep, question reviews, call debriefs, series verdicts, and role-play rehearsal so you get facts instead of polite praise.
- [Decision map](#x9-decision-map) — turns a tangled initiative into one durable map of settled decisions, open questions, fog, and next discovery steps.
- [Explain it again](#x9-explain-again) — didn't follow the agent's last answer? Hear it again through an analogy, concrete example, causal breakdown, or plainer words.

**Your notes, documents, and recordings**
- [Video and audio transcripts](#x9-video-transcripts) — offline, timestamped transcripts of local recordings and phrase search to find where you said something.
- [Personal vault](#x9-personal-vault) — gathers scattered notes into one structured vault with verified moves, undo support, and rules written into `AGENTS.md`.
- [Obsidian](#x9-obsidian) — searches, audits, and edits an Obsidian vault without breaking links, properties, Bases, or Canvas.
- [Markdown headers](#x9-okf-docs) — adds, validates, and cleans up compact OKF headers so agents can find the right Markdown file without reading the whole folder.

**Pictures, diagrams, and maps**
- [Diagrams](#x9-diagrams) — chooses formats, creates, reviews, and converts editable Excalidraw, Mermaid, draw.io, or SVG diagrams verified by rendering.
- [Interactive maps](#x9-maps) — builds single-file HTML geographic maps of neighborhoods, routes, and zones from verified coordinates.
- [Images through Codex](#x9-codex-imagegen) — generates or edits verified PNG images (including parallel batches) through your Codex subscription. *Agents other than Codex.*

### Software and agents

**Faster, safer, sturdier software**
- [Speed and waste](#x9-performance) — finds where time, memory, CPU, or cloud/LLM spend actually goes, and keeps fixes only when before-and-after measurements prove a gain.
- [Live metric campaigns](#x9-metric-loop) — runs multi-iteration optimization on one live metric across real deploys and observation windows.
- [Tests that catch bugs](#x9-test-quality) — keeps junk tests out during everyday coding, audits flaky or redundant suites, and right-sizes testing and CI.
- [Web security](#x9-appsec) — guides secure implementation, reviews changes, and runs pre-release trust-boundary audits across browser, API, workers, data stores, and deployment.

**Understand and steer a project**
- [Architecture scout](#x9-architecture-scout) — produces a read-only HTML architecture report mapping boundaries, coupling hotspots, and competing directions.
- [Project health](#x9-project-health) — runs a cross-model checkup of code and live service, builds a subtraction-first fix program, and re-measures two weeks later.
- [Web stack](#x9-web-stack) — scaffolds a modular TypeScript web app (Bun, React, Hono, PostgreSQL) or audits structure and dev rules in any web project.
- [CTO](#x9-cto) — repo-grounded technical leadership, from quick scope calls and report checks to grounding drift, leading delivery, and period reports.
- [Task graph](#x9-task-graph) — compiles an approved, implementation-ready plan into vertical work items with dependencies and full requirement coverage.

**Set up and tune your agents**
- [Onboarding](#x9-onboarding) — checks which installed `x9-*` skills are ready and optionally merges selected settings from the author's harness profile with a backup.
- [Prompts and instructions](#x9-agent-instructions) — writes self-contained task prompts, audits standing rules, and keeps global instruction files in sync.
- [Repository context files](#x9-context-files-generator) — creates, audits, and updates `AGENTS.md`, `CLAUDE.md`, and `README.md` from real project commands and CI.
- [Skill creator](#x9-skill-creator) — builds, fixes, and audits Agent Skills (single or batch) with structural checks across portable, Claude Code, and Codex formats.
- [Agent loops](#x9-loop-engineering) — designs bounded multi-step or multi-agent workflows with saved state, checkpoints, and clear stop conditions.

**Spread work across agents**
- [Codex from Claude Code](#x9-codex-delegation) — delegates bounded coding, review, or browser tasks to Codex and verifies the actual diff locally. *Claude Code only.*
- [OpenCode chats](#x9-opencode-sessions) — finds, reads, continues, and waits on other OpenCode V2 chats without duplicate sends. *OpenCode V2 only.*

## Install

```bash
npx skills add xonika9/agent-skills
```

The interactive installer lets you choose the skills, agents, and scope. Afterwards, ask your agent to run a readiness check with [`x9-onboarding`](skills/x9-onboarding/SKILL.md):

```text
Check whether my installed x9 skills are ready to use
```

<details>
<summary><strong>Claude Code and Codex plugins</strong></summary>

To install the complete package as a managed plugin:

```bash
claude plugin marketplace add xonika9/agent-skills
claude plugin install x9-agent-skills@xonika9
```

```bash
codex plugin marketplace add xonika9/agent-skills
codex plugin add x9-agent-skills@xonika9
```

In Claude Code, plugin skills use the plugin namespace, for example `/x9-agent-skills:x9-research`.

</details>

<details>
<summary><strong>Installing only some skills</strong></summary>

Some skills rely on companion skills from this package, and selective installation does not add them automatically:

| If you install | Also install |
| --- | --- |
| `x9-research` | `x9-browser-session` (optional, for browser-gated sites, X/Twitter, and HTML inspection), `x9-okf-docs` (optional, for saving/updating Markdown research) |
| `x9-wb-product-search` | `x9-browser-session` (required) |
| `x9-idea-critic` (in Claude Code) | `x9-codex-delegation` (required for the GPT critic) |
| `x9-personal-vault` | `x9-okf-docs` and `x9-agent-instructions` (required); `x9-obsidian` (optional, for Obsidian links/Bases); `x9-context-files-generator` (optional, to tidy an existing `CLAUDE.md`) |
| `x9-architecture-scout` | `x9-diagrams` (required) |
| `x9-context-files-generator`, `x9-skill-creator`, `x9-okf-docs` | `x9-agent-instructions` (required for agent-facing rules and skill prose) |
| `x9-performance` | `x9-browser-session` (optional, for browser timing), `x9-context-files-generator` (optional, if the repo has no `AGENTS.md`) |
| `x9-appsec`, `x9-test-quality` | `x9-context-files-generator` (optional, if the repo has no `AGENTS.md`) |
| `x9-web-stack`, `x9-cto` | `x9-agent-instructions` (optional, for rule blocks or handoff prompts), `x9-context-files-generator` (optional, to create a missing `AGENTS.md`) |
| `x9-metric-loop` | `x9-agent-instructions` (optional, for handoff specs), `x9-performance` and `x9-test-quality` (optional, for diagnosis) |
| `x9-project-health` | `x9-task-graph` (optional, to turn an approved program into work items) |
| `x9-loop-engineering` | `x9-skill-creator` (optional, to package a designed loop as a skill) |
| `x9-codex-delegation` | `x9-agent-instructions` (optional, for writing briefs), `x9-browser-session` (optional, for delegating logged-in browser work) |

Add `x9-onboarding` if you want the post-install readiness check. To browse the catalog without installing, run `npx skills add xonika9/agent-skills --list`.

</details>

Clone or fork the repository only if you want to maintain your own variants; you will merge upstream updates yourself.

---

## Research, ideas, and your own files

### Find out and choose

<a id="x9-research"></a>
#### Research · [`x9-research`](skills/x9-research/SKILL.md)

Most agents answer from memory and sound sure of it. This skill treats what the model already "knows" as an unverified hypothesis: it checks the premises of your question, builds its answer from sources opened during the run, searches for disconfirming evidence, and shows source disagreements openly instead of smoothing them over.

Use it wherever current facts matter — verifying a claim, digging into a topic, reading lived experience on Reddit or X/Twitter, or choosing between options whose prices, versions, or rules keep changing. For a purchase or offer, you get the specific pick, an opened link, and the price with its conditions so you can act without searching again. If key sources stay unreachable, it returns `BLOCKED/NOT_PROVEN` rather than guessing from memory. By default it answers in chat; on request it saves or refreshes durable Markdown research and can build a standalone HTML report, with independent verification on high-stakes or durable conclusions.

*Try:* "Is it true that …?" · "Which of these options should I buy, and where?" · "Research X, save it, and build an HTML report"

*Good to know:* Works out of the box for web research in chat. Add `x9-browser-session` for X/Twitter (requires a logged-in X session) and browser-gated sites, `x9-okf-docs` for saved Markdown research, `python3` for HTML report validation, and `humanizer-ru` for Russian HTML editing. Skips library API docs and store-specific flows owned by other skills.

<a id="x9-browser-session"></a>
#### Your own browser · [`x9-browser-session`](skills/x9-browser-session/SKILL.md)

A clean test browser misses your logins, region, cart, and feeds; an agent working in your active window steals your focus. This skill picks the lightest surface that fits (an API or CLI first, your runtime's in-app browser for local dev previews, or a dedicated Edge automation profile for logged-in web work), opens only task-owned background tabs, and closes them when done.

When a site asks for a login, 2FA code, passkey, or payment confirmation, the agent hands you the tab and continues after you act. It never solves CAPTCHAs, never falls back to a clean browser when an authenticated session is required, and applies strict sequential anti-throttling rules on `avito.ru`. For DevTools work — traces, Lighthouse, console, or network inspection — it routes through `chrome-devtools` MCP on the same profile.

*Try:* "Open this page in my logged-in browser and check my order status" · "Check my cart and delivery date in my browser" · "Set up the Edge automation profile for browser tasks"

*Good to know:* Logged-in Edge automation requires a one-time setup from the [setup guide](skills/x9-browser-session/references/setup.md) (`browse` CLI/MCP, one-click Chrome Web Store extension paired with a one-time code, and `chrome-devtools` MCP; verified on macOS and Fedora Linux, with optional `python3` on Linux).

<a id="x9-wb-product-search"></a>
#### Wildberries picks · [`x9-wb-product-search`](skills/x9-wb-product-search/SKILL.md)

Wildberries ratings and default "by popularity" sorting are skewed by ads and merged multi-variant cards whose reviews belong to another item. This skill works inside your real logged-in Wildberries session so prices, stock, and delivery match your region, sorts by rating, isolates reviews for the exact variant tile, and checks recent low ratings, recurring complaints, seller reliability, unit prices, and buyer photos.

You can ask for an open shortlist or compare specific Wildberries links you already found. Category checks adapt to food, pet food, OTC medicine, electronics, clothing, and consumables, and high-risk finalists (food, medicine, kids, pets) go through an independent verification pass. It adds items to cart or favorites only on your explicit command and never places an order without showing the exact total and getting separate confirmation.

*Try:* "Find a good electric kettle on Wildberries under 3,000 ₽" · "Compare these three Wildberries listings and check if the reviews match the exact variant"

*Good to know:* Wildberries only. Requires `x9-browser-session` and a logged-in Wildberries session (or explicit permission for sessionless fallback); optional native subagents enable independent finalist verification. **In Claude Code, the current session must run on Opus.**

---

### Think it through

<a id="x9-idea-critic"></a>
#### Idea critic · [`x9-idea-critic`](skills/x9-idea-critic/SKILL.md)

A chat that helped you shape an idea is too polite to tear it apart. When you explicitly ask to criticize or red-team an idea, this skill packages one neutral, sealed brief (separating verified facts from assumptions) and sends it to fresh-context Claude and GPT critics. For code ideas, a read-only project scout inspects the repository first so the proposing chat cannot cherry-pick facts.

You get a plain four-part verdict: recommendation, what to change, a stronger version of the idea, and one next step. By default it runs one Claude critic and one GPT critic, or you can ask for a single provider (`claude` / `gpt`) or a `full` multi-lens panel. If one provider is unavailable in default mode, the other still runs an independent fresh-context critique and names the missing provider as a limitation.

*Try:* "Red-team this product idea before I build it" · "Run a full critic panel on this architecture proposal" · "Ask GPT to poke holes in this plan"

*Good to know:* Triggers only on explicit critique requests — not brainstorming or ordinary code review. Needs `claude` CLI across runtimes, plus `x9-codex-delegation` in Claude Code (or native subagents in Codex/OpenCode) for the GPT critic. For validating ideas with real customers, use [`x9-better-questions`](#x9-better-questions).

<a id="x9-better-questions"></a>
#### Customer conversations · [`x9-better-questions`](skills/x9-better-questions/SKILL.md)

Ask people whether they like your idea and they will politely say yes — which tells you nothing. Grounded in Rob Fitzpatrick's *The Mom Test*, this skill keeps every question anchored in what people actually did, paid, or hacked together in the past, and treats warm deferrals ("keep me posted") as polite refusals.

It covers the whole interview loop: preparing a plan and one-page cheat sheet tied to your riskiest assumptions, fixing your draft questions, role-playing a polite customer so you can rehearse (~10 exchanges with quoted feedback afterwards), debriefing call notes into facts, polite noise, and real commitments, and synthesizing a series into a clear call to continue, narrow the segment, or stop. For multi-interview series, it can maintain a tidy folder (`plan.md`, `interviews/`, `synthesis.md`) after asking where to put it.

*Try:* "Prepare customer interview questions for this idea" · "Review my draft custdev questions" · "Debrief this customer call transcript" · "Play a polite customer so I can practice"

*Good to know:* Not for meeting minutes, surveys, prototype usability tests, or job interviews.

<a id="x9-decision-map"></a>
#### Decision map · [`x9-decision-map`](skills/x9-decision-map/SKILL.md)

Big initiatives stall when settled decisions, answerable questions, vague uncertainty, and implementation tasks pile into one document. This skill keeps one durable Markdown map (`docs/decision-maps/<slug>.md`) that separates four things cleanly: settled decisions (with who owns them), sharp open questions, unformed fog, and the nearest discovery step that unblocks a choice.

When new evidence arrives later, it marks dependent records for review and keeps visible invalidation history instead of silently rewriting the past, so another session can look up the map by ID or former name and pick up without starting over.

*Try:* "Map the decisions and open unknowns for this initiative before we plan" · "Find our decision map for checkout reliability and update it with these new facts"

*Good to know:* Pre-plan only — once decisions settle, it hands off to `ce-plan` or a portable brief. For turning an approved plan into tickets, use [`x9-task-graph`](#x9-task-graph); for repeated multi-stage agent workflows, use [`x9-loop-engineering`](#x9-loop-engineering).

<a id="x9-explain-again"></a>
#### Explain it again · [`x9-explain-again`](skills/x9-explain-again/SKILL.md)

When you say you didn't understand the agent's last answer, most models repeat the same explanation in fewer words. This skill targets the unclear part of the immediately previous answer and comes at it from a genuinely different angle — an analogy, a concrete example, a causal breakdown, or plainer language — without creating files or derailing the thread.

*Try:* "I didn't get that, explain it another way" · "That second part about caching lost me — give me a concrete example"

*Good to know:* Works only on the immediately previous substantive answer in the current chat; not for new standalone topics or diagrams.

---

### Your notes, documents, and recordings

<a id="x9-video-transcripts"></a>
#### Video and audio transcripts · [`x9-video-transcripts`](skills/x9-video-transcripts/SKILL.md)

Once you've recorded enough videos or voice notes, you stop remembering which file covers what. This skill transcribes your local video and audio files completely offline with `whisper.cpp` and Silero VAD — from a single file to a nested folder tree — saving `.transcript.srt` subtitles and `.transcript.txt` timestamped lines right next to each recording. Your own `.srt` files are left untouched, source recordings are never deleted, moved, or re-encoded, and interrupted runs resume where they stopped.

Later you can ask where a topic came up and get exact file paths and timestamps (search ignores case, treats `ё` as `е`, and matches inflected word forms). Honest limits: rare proper names, brand terms, and anglicisms carry the most errors, and speech over loud music can drop out.

*Try:* "Transcribe all the videos in this folder with timestamps" · "Where in my recordings did I talk about pricing?"

*Good to know:* Requires `python3`, `ffmpeg`, `ffprobe`, and `whisper-cli` (with `--vad`), plus ~875 MB of disk space for the one-time default model download. Not for online video links, summaries, live dictation, or translation.

<a id="x9-personal-vault"></a>
#### Personal vault · [`x9-personal-vault`](skills/x9-personal-vault/SKILL.md)

When your notes and documents are scattered across folders, asking an agent to "clean them up" usually creates a fragile one-off taxonomy. This skill consolidates everything into one predictable personal vault — an Inbox, one topic folder per matter grouped by `area`, staged streams inside topics, Archive, System, and agent memory — and writes the daily rules into the vault's `AGENTS.md` so ordinary agent sessions keep it tidy afterwards.

Before touching a single file, it shows a full move plan and waits for your approval; file moves and copies are verified with SHA-256 checksums and recorded in an undo journal. It also handles structural updates later (adding areas or staged streams, merging or renaming topics) and read-only drift checks against your vault rules.

*Try:* "Organize my scattered notes folders into one personal vault" · "Add a new staged stream for videos to my vault" · "Check my vault for drift"

*Good to know:* Requires `python3` (the verified file-move script supports macOS and Linux only), `x9-okf-docs`, and `x9-agent-instructions`; optionally pairs with `x9-obsidian` and `x9-context-files-generator`. For everyday link, Bases, or Canvas work inside Obsidian, use [`x9-obsidian`](#x9-obsidian).

<a id="x9-obsidian"></a>
#### Obsidian · [`x9-obsidian`](skills/x9-obsidian/SKILL.md)

Editing an Obsidian vault with plain text tools makes it easy to break wikilinks, corrupt frontmatter, or mangle `.base` and `.canvas` files. This skill finds notes across aliases and properties, makes surgical edits that preserve your link style and folder layout, renames or moves notes while keeping links intact, and builds or fixes `.base` views and `.canvas` scenes.

Audits stay strictly read-only — reporting broken links, missing heading or block anchors, duplicate basenames, and invalid Bases or Canvas files separately from any authorized fixes. When the `obsidian` CLI is connected to the desktop app, link resolution and moves are app-verified; without it, filesystem-only edits still work and clearly note that live Obsidian index verification did not run.

*Try:* "Find broken links and missing headings in my Obsidian vault" · "Rename this note and keep all links working" · "Fix the filter in this .base view"

*Good to know:* Needs local access to your vault; optional `obsidian` CLI + Obsidian desktop app unlocks app-verified link resolution, moves, and Bases queries.

<a id="x9-okf-docs"></a>
#### Markdown headers · [`x9-okf-docs`](skills/x9-okf-docs/SKILL.md)

Once a repository or vault fills with Markdown files, agents waste context opening the wrong ones. This skill maintains a compact four-field [OKF](https://github.com/GoogleCloudPlatform/open-knowledge-format) YAML header (`type`, `title`, `description`, `tags`) so agents can decide whether to open a document from its top lines alone.

It adds headers as you write, migrates an entire folder with a dry-run preview and pre/post body-hash verification so no prose changes by a single byte, validates existing headers, removes retired OKF fields on request, and installs or updates the OKF rule block in `AGENTS.md`. Instruction files (`AGENTS.md`, `CLAUDE.md`) and reserved OKF files stay untouched.

*Try:* "Migrate this docs folder to OKF metadata without touching the text" · "Check OKF headers across this repo" · "Remove retired OKF fields and add the OKF block to AGENTS.md"

*Good to know:* Scripts require `python3` 3.9+ and `ruby` with `Psych`; `x9-agent-instructions` is required when writing or updating the local `AGENTS.md` rule block.

---

### Pictures, diagrams, and maps

<a id="x9-diagrams"></a>
#### Diagrams · [`x9-diagrams`](skills/x9-diagrams/SKILL.md)

Agents happily dump tangled box-and-arrow Mermaid without ever looking at what it renders into. This skill helps pick the right view and format first (telling you honestly if a table or prose would explain it better), creates or revises native editable Excalidraw, Mermaid, draw.io, or standalone SVG diagrams under a readability budget, and inspects the actual rendered output before replacing any existing source.

It also runs read-only reviews separating source-structure issues from visual-layout defects, and converts diagrams between formats with an explicit loss ledger listing every merged, dropped, or approximated element instead of pretending conversion is lossless.

*Try:* "Draw an architecture diagram of how these services cross the auth boundary" · "Which diagram format fits a team-edited flow?" · "Convert this Mermaid diagram to editable draw.io"

*Good to know:* Optional `python3` 3.9+ runs the bundled Excalidraw/SVG structural checks, and visual verification uses a renderer or editor for the chosen format (otherwise the output is labeled `DEGRADED`). Not for geographic maps ([`x9-maps`](#x9-maps)), data charts, or illustrations.

<a id="x9-maps"></a>
#### Interactive maps · [`x9-maps`](skills/x9-maps/SKILL.md)

Instead of guessing coordinates from memory or shipping broken map tiles, this skill builds and refines interactive geographic maps — neighborhoods, travel bases, search or exclusion zones, routes, and points of interest — as a single `.html` file on Leaflet. Every place is geocoded via Nominatim (with district boundaries and optional OSRM street routes), paired with clickable zone chips and detail cards, and visually checked before delivery.

*Try:* "Draw an interactive map of these neighborhoods and metro walking radii" · "Show our trip bases, day-trip routes, and areas to avoid on one map"

*Good to know:* Delivered as one `.html` file with no build step, but viewing it requires internet access (`unpkg.com` for Leaflet and Esri/OSM France tile servers; Nominatim/OSRM during creation). Optional inline HTML preview or browser engine enables visual verification.

<a id="x9-codex-imagegen"></a>
#### Images through Codex · [`x9-codex-imagegen`](skills/x9-codex-imagegen/SKILL.md)

When you're working in Claude Code, OpenCode, or another non-Codex agent and need a raster image, this skill generates or edits it through your existing Codex ChatGPT login — no separate image API key required. Codex crafts the image prompt itself (unless you pass a verbatim prompt), supports reference images, transparent backgrounds, and parallel batches, and verifies a real PNG on disk before reporting success.

*Try:* "Generate a header illustration for this article with Codex" · "Edit this photo with Codex to give it a transparent background"

*Good to know:* **For agents other than Codex** (inside Codex, use Codex's built-in `imagegen`). Requires `codex` CLI with ChatGPT login and `python3`; optional `X9_CODEX_IMAGE_PROXY` helps on networks that drop idle connections during long renders.

---

## Software and agents

### Faster, safer, sturdier software

<a id="x9-performance"></a>
#### Speed and waste · [`x9-performance`](skills/x9-performance/SKILL.md)

"It's slow" is a symptom, not a measurement. This skill pins down what you actually notice — which wait, load, memory growth, or cloud/LLM bill, in which scenario — and measures where resources really go instead of guessing from code. It works on any stack, from slow pages and database queries to background jobs, cold starts, and sluggish local dev loops.

When you don't know what's wrong, an audit ranks the causes in plain words without touching code; asking "why is this slow?" likewise stops after locating the bottleneck. When you ask for a fix, a change stays only when repeated alternating before-and-after runs beat baseline noise without weakening tests, timeouts, isolation, or data freshness. Findings live in project performance notes so the next run knows what was fixed and what you declined. Paid runs, non-local profiling, and heavy queries like `EXPLAIN ANALYZE` on remote databases always wait for your approval.

*Try:* "Why does the catalog page take 4 seconds to load?" · "Run a performance audit" · "Our worker memory keeps growing under load — find out why and fix it"

*Good to know:* Needs nothing extra for core work; `x9-browser-session` helps measure real browser loads and `x9-context-files-generator` creates a missing `AGENTS.md` for performance notes. Slow tests and CI belong to [`x9-test-quality`](#x9-test-quality); multi-deploy live metric campaigns belong to [`x9-metric-loop`](#x9-metric-loop).

<a id="x9-metric-loop"></a>
#### Live metric campaigns · [`x9-metric-loop`](skills/x9-metric-loop/SKILL.md)

Some bottlenecks — production latency, queue wait times, release pipelines, or real LLM bills — can't be settled in a five-minute local benchmark. This skill runs an optimization headquarters across real deploys and comparable observation windows (hours, days, or weeks), starting either from a metric you name or by surveying live telemetry to help you pick the top bottleneck first.

It never edits product code directly. Instead, it measures a primary-log baseline, pits competing approaches against real code and telemetry with independent judging, asks for your sign-off in terms of expected gain, risk, and rollback, hands implementation out cleanly, and compares before and after once the post-deploy window closes (using scheduled wake-ups where supported, or a clean manual resume checkpoint otherwise). Campaign state and rejected dead ends are kept in the repo so nothing gets retried blindly.

*Try:* "Run a live metric optimization loop on our queue wait time across deploys" · "Survey our telemetry and pick one live bottleneck metric to optimize" · "Resume the latency campaign and check the post-deploy window"

*Good to know:* Works standalone, though independent competing proposals use `ce-bakeoff` or native subagents (without independent judging, an iteration is marked `DEGRADED`). Optional companions: `x9-agent-instructions` for handoff specs, plus `x9-performance` and `x9-test-quality` for diagnosis.

<a id="x9-test-quality"></a>
#### Tests that catch bugs · [`x9-test-quality`](skills/x9-test-quality/SKILL.md)

Left to themselves, agents write brittle tests that mirror implementation details, duplicate existing coverage, or silently weaken assertions to go green. This skill acts as a silent quality gate whenever you write or change tests — checking real boundaries, realistic mutations, and flake risks — and also runs three deeper modes on any stack: auditing existing tests for junk and duplicates, auditing a project's whole test and CI setup (with an optional `TESTING.md`), and systematically pruning one subsystem's test surface.

Audits stay read-only (aside from project testing notes), and high-impact changes — quarantining tests, changing retry/timeout policies, or altering required CI checks — wait for your approval one by one.

*Try:* "Review our test suite and flag junk or duplicate tests" · "Our tests are flaky and CI is too slow — audit our testing setup" · "Clean up the tests in the billing module"

*Good to know:* Optional `x9-context-files-generator` creates a missing `AGENTS.md` for audit notes. Not for simply running tests or debugging a single failing test without changing the suite.

<a id="x9-appsec"></a>
#### Web security · [`x9-appsec`](skills/x9-appsec/SKILL.md)

Generic security checklists miss how an app actually breaks. This skill traces real trust boundaries from untrusted input to effect across the browser, API, workers, queues, data stores, dependencies, and deployment configuration — whether you are implementing a security-sensitive feature, reviewing a diff, or running a pre-release audit.

Confirmed evidence-backed findings (with possible impact, priority, and the smallest sound fix) are kept strictly separate from unverified hypotheses, and source review never claims a deployed system is "safe" or proves hosting/gateway controls it cannot see. Any active testing against a running target — even localhost or staging — requires separate explicit authorization with exact scope and limits. Security notes are written only with your consent.

*Try:* "Help me implement webhook signature verification safely" · "Check this auth PR for security issues" · "Run a pre-release security audit on our API and workers"

*Good to know:* Optional `x9-context-files-generator` creates a missing `AGENTS.md` for audit notes.

---

### Understand and steer a project

<a id="x9-architecture-scout"></a>
#### Architecture scout · [`x9-architecture-scout`](skills/x9-architecture-scout/SKILL.md)

When a codebase or subsystem gets hard to reason about, plain agents skim a few files and either hand-wave or start refactoring. This skill runs a strictly read-only, static-evidence architecture audit of a repository or named subsystem — mapping component boundaries, dependency direction, ownership, coupling, duplication, change hotspots, and seams — and compares plausible directions on shared criteria.

The deliverable is a self-contained HTML report (under `docs/architecture-reviews/`) with separated facts and inferences, embedded Mermaid diagrams (plus visible source and text fallback), three explicit check statuses (`Method`, `Structure`, `Render`), risks, and a planning handoff.

*Try:* "Audit this codebase's architecture and show the main coupling hotspots" · "Compare two ways to split the billing subsystem before we plan a refactor"

*Good to know:* Requires `python3` (for HTML validation) and `x9-diagrams`. Enriches the audit with `codebase-design` when installed (otherwise runs a baseline audit marked `Method: DEGRADED`).

<a id="x9-project-health"></a>
#### Project health · [`x9-project-health`](skills/x9-project-health/SKILL.md)

Projects rarely rot in just one file — dev friction and live-service pain pile up together, and typical fixes add yet another script or layer of rules on top. This skill runs a cross-model checkup across both the repository and the running service, verifies claims against live reality, and — if serious problems remain — builds a remediation program under a strict anti-bloat rule: prefer removal, require net complexity reduction, and allow a new addition only inside an existing mechanism when it names what it replaces.

It works in three modes: a lighter **Checkup** (which stops cleanly with a short report if no critical or high problems remain), a **Deep** audit for larger projects, and a **Re-measure** run two weeks later to check whether the fixes actually held on `main` and in production. Code and trackers stay untouched until you approve the program.

*Try:* "Run a project health audit on this repo and live service" · "Do a deep project health checkup and build a remediation program" · "Run the two-week re-measure for our last health audit"

*Good to know:* Full method uses Compound Engineering (`ce-bakeoff`, `ce-pov`) and native subagents (runs without them are marked `DEGRADED`). Optional `x9-task-graph` converts an approved program into work items.

<a id="x9-web-stack"></a>
#### Web stack · [`x9-web-stack`](skills/x9-web-stack/SKILL.md)

Starting a TypeScript web app from scratch means making dozens of plumbing choices, and letting a repo grow without enforced boundaries turns it into a tangle. This skill gives you three clean paths: bootstrap a modular app on Bun, React, Hono, and PostgreSQL (with Drizzle, TanStack, Tailwind 4 + shadcn/ui, Biome, Vitest, and linter-enforced module boundaries), run a read-only-first audit of structure and engineering rules on any existing web project regardless of stack, or write/refresh the durable development-rules block in `AGENTS.md`.

*Try:* "Bootstrap a new TypeScript web app on the x9 stack" · "Audit this existing web project's structure and rules" · "Add the web-stack rules block to AGENTS.md"

*Good to know:* Bootstrapping a new project requires `python3`, `bun`, `node` (LTS for Vitest), and `git`, with optional `docker` (dev DB and container builds). Optional companions: `x9-context-files-generator` (creating `AGENTS.md`/`README.md`) and `x9-agent-instructions` (rules block).

<a id="x9-cto"></a>
#### CTO · [`x9-cto`](skills/x9-cto/SKILL.md)

Sometimes you don't need another code generator — you need a technical partner who reads your codebase and existing decisions first, pushes back on scope creep, and translates open tradeoffs into product, cost, risk, and authority terms. This skill scales from a two-sentence sanity check or interactive brainstorm to formal decisions with architecture and feasibility checks, refusing to reopen settled decisions without new evidence.

Beyond advice, it can review diffs or screenshots hands-on, judge another agent's report against real code, freeze drifting work (`ground`) to re-anchor it in the minimum user path, prepare executor handoffs (`prompt`), lead delivery end-to-end with an independent final audit, run hands-off `auto` delivery or a standing `pilot` loop (when a repo declares a pilot owner), configure the CTO block in `AGENTS.md`, and produce freshly verified period status reports.

*Try:* "Look at this as CTO — should we migrate to X?" · "Judge this executor's report against the actual diff" · "Ground this work, we're drifting from the user path" · "Give me a CTO status report for the last 24 hours"

*Good to know:* Consultations need nothing extra. `x9-cto auto` requires Compound Engineering (`ce-plan`, `ce-work`, `ce-simplify-code`, `ce-code-review`); independent reviews and delivery audits use native subagents; optional companions are `x9-agent-instructions` (handoffs) and `x9-context-files-generator` (creating a missing `AGENTS.md`). Skip it for routine debugging or implementing an already-settled plan.

<a id="x9-task-graph"></a>
#### Task graph · [`x9-task-graph`](skills/x9-task-graph/SKILL.md)

Turning an approved plan into tickets often drops requirements silently or slices work by technical layer instead of user outcome. This skill compiles an approved, implementation-ready plan into vertical ("tracer-bullet") work items with explicit dependencies, a ready-to-start frontier, and a 100% requirement coverage matrix — refusing drafts, unapproved plans, or contradictory inputs and never reopening settled decisions.

*Try:* "Turn this approved plan into vertical work items with dependencies" · "Build a tracker-ready task graph from docs/plans/checkout.md and verify full coverage"

*Good to know:* Outputs a copyable draft in chat by default; saving to a local file or publishing to an external tracker happens only on explicit request, behind a fresh-read preview and approval gate.

---

### Set up and tune your agents

<a id="x9-onboarding"></a>
#### Onboarding · [`x9-onboarding`](skills/x9-onboarding/SKILL.md)

After installing or updating skills, it's hard to tell which binaries, companion skills, or logins are still missing. This skill reads each skill's machine-readable `onboarding.json` contract to report exact readiness without guessing, printing secrets, installing tools, or authorizing accounts.

As an optional second step, it compares your OpenCode, Claude Code, or Codex settings against the author's public profile, flags any permission-lowering settings explicitly, and merges only the differences you approve after creating a timestamped backup.

*Try:* "Check whether my installed x9 skills are ready to use" · "Compare my Codex settings with the bundled x9 profile"

*Good to know:* Requires `python3` 3.11 or newer. Bundled adapters and config profiles cover **OpenCode, Claude Code, and Codex**; other runtimes return partial/blocked readiness.

<a id="x9-agent-instructions"></a>
#### Prompts and instructions · [`x9-agent-instructions`](skills/x9-agent-instructions/SKILL.md)

Instructions fail when they micromanage the path, bloat always-loaded context with duplicates and old incidents, or leave scope and completion vague. This skill turns a rough description into a finished, self-contained prompt without executing the task, audits existing prompts or standing rules (explaining which real behavior each rule changes, checking for duplicates, and keeping dates and incidents out), and keeps personal global instruction files (`AGENTS.md` / `CLAUDE.md`) synchronized around a shared core.

*Try:* "Write a self-contained task brief I can hand to another agent" · "Review my agent instructions and cut anything that doesn't change behavior" · "Audit my global instruction files and sync the shared core"

*Good to know:* Optional `python3` validates shared global instruction blocks. For repo onboarding files use [`x9-context-files-generator`](#x9-context-files-generator); for building skills use [`x9-skill-creator`](#x9-skill-creator).

<a id="x9-context-files-generator"></a>
#### Repository context files · [`x9-context-files-generator`](skills/x9-context-files-generator/SKILL.md)

Auto-generated `AGENTS.md` and `README.md` files usually dump derivable file trees and overwrite hard-won local rules. This skill reads your real manifests, scripts, CI, and code to create, surgically update, or audit `AGENTS.md`, `CLAUDE.md`, and `README.md` — verifying safe local commands, preserving your existing rules and other skills' blocks, and normalizing `CLAUDE.md` to `@AGENTS.md` when requested. It can also insert, check, and refresh six portable development rule blocks in `AGENTS.md`.

*Try:* "Create AGENTS.md and normalize CLAUDE.md to @AGENTS.md" · "Audit our README.md and AGENTS.md against real scripts and CI" · "Insert or refresh the portable rule blocks in AGENTS.md"

*Good to know:* Requires `x9-agent-instructions` for agent-facing prose in `AGENTS.md`/`CLAUDE.md` (not needed for README-only work); optional `python3` checks and refreshes the portable rule blocks.

<a id="x9-skill-creator"></a>
#### Skill creator · [`x9-skill-creator`](skills/x9-skill-creator/SKILL.md)

Turning a workflow into an Agent Skill is easy to get wrong — overlapping triggers, missing safety boundaries, or bloat that degrades agent compliance. This skill builds new skills, fixes existing ones, and runs read-only single or batch audits across a repository, checking structure for portable, Claude Code, and Codex formats and actively proposing what can be removed. It keeps static validation clearly separate from optional clean-context behavioral evals so nothing untested is claimed as proven.

*Try:* "Turn this recurring release checklist into a portable Agent Skill" · "Audit this skill for trigger overlap and bloat" · "Batch-audit all skills in ./skills"

*Good to know:* Requires `python3`, `ruby` with `Psych` (for structural validation), and `x9-agent-instructions` (for instruction review).

<a id="x9-loop-engineering"></a>
#### Agent loops · [`x9-loop-engineering`](skills/x9-loop-engineering/SKILL.md)

Ad-hoc multi-step or multi-agent prompt chains loop forever, lose state on crashes, or self-certify broken work. This skill first checks whether a workflow even justifies a loop (or should stay a linear script or bounded delegation), then designs the smallest sufficient topology — single agent, linear pipeline, or static/dynamic graph — with explicit handoff checks, human gates, single-writer state, crash recovery, retry budgets, and honest terminal statuses. When you want a reusable skill, it hands the validated contract to [`x9-skill-creator`](#x9-skill-creator).

*Try:* "Design a bounded agent loop for our recurring triage-fix-verify workflow" · "Architect a multi-agent workflow with checkpoints and retry budgets"

*Good to know:* Optional `x9-skill-creator` packages the designed loop into a reusable skill.

---

### Spread work across agents

<a id="x9-codex-delegation"></a>
#### Codex from Claude Code · [`x9-codex-delegation`](skills/x9-codex-delegation/SKILL.md)

When you're in Claude Code and want Codex to take a well-scoped implementation, fix, read-only review, or logged-in browser check — for example to spread work across separate subscriptions — this skill sends a self-contained brief via the native Codex plugin (`codex:codex-rescue`) or `codex exec` fallback and treats any write-capable report as advisory until Claude inspects `git status`, the full diff, and local verification itself.

*Try:* "Delegate this module refactor to Codex and verify its diff locally" · "Send this PR diff to Codex for a second-opinion review"

*Good to know:* **Claude Code only** (never use inside a Codex session). Requires either the `codex:codex-rescue` plugin agent or the `codex` CLI; optional `x9-agent-instructions` (briefs) and `x9-browser-session` (delegated logged-in browser work).

<a id="x9-opencode-sessions"></a>
#### OpenCode chats · [`x9-opencode-sessions`](skills/x9-opencode-sessions/SKILL.md)

When work in OpenCode V2 spreads across several chats, guessing session IDs or retrying timed-out messages risks sending prompts to the wrong thread or duplicating them. This skill searches and reads other sessions cleanly (text parts only, no noisy tool dumps), sends follow-up prompts idempotently once a single target is unambiguous (pausing to ask only if the target match is ambiguous), and waits on or polls running sessions to collect their output — without ever deleting or renaming a session.

*Try:* "Find the OpenCode session about the billing migration and summarize its result" · "Wait for that OpenCode chat to finish and collect its output"

*Good to know:* **OpenCode V2 only.** Requires `opencode2` CLI connected to the Sessions API and `python3`. Not for the current session's own child subagents.

---

## Compatibility

The skills follow the open Agent Skills format and are checked in OpenCode, Claude Code, and Codex. Skills with runtime, model, or platform restrictions state them directly:

- `x9-codex-delegation` — Claude Code only.
- `x9-codex-imagegen` — agents other than Codex (inside Codex, use its built-in `imagegen`).
- `x9-opencode-sessions` — OpenCode V2 only.
- `x9-wb-product-search` — in Claude Code, requires the current session to run on Opus (Codex and OpenCode have no model lock).
- `x9-onboarding` — bundled readiness adapters and config profiles cover OpenCode, Claude Code, and Codex only.
- `x9-personal-vault` — the verified file-move script supports macOS and Linux.

## Global instruction files

The repository also includes example global instructions for [OpenCode](global-files/opencode/AGENTS.md), [Codex](global-files/codex/AGENTS.md), [Claude Code](global-files/claude/CLAUDE.md), [Pi](global-files/pi/AGENTS.md), and [Antigravity](global-files/antigravity/AGENTS.md): language, what the agent may do on its own, preserving your changes, verifiable completion, browser routing, and subagent use. For Compound Engineering (`ce-*`), `ce-bakeoff` (including `big`), and multi-model delegation, there is also an optional global model config example ([models.json](global-files/models.json) and [models.md](global-files/models.md), installed in `~/.agents/` and overridden key-by-key by `.x9-models.json` or `.x9-cto.json` in a project root). Do not overwrite your own file with them. Back it up and ask the agent:

```text
Use x9-agent-instructions to review these examples and merge only the rules that fit my setup
```

## Updates

```bash
npx skills update -g              # all globally installed skills
npx skills update x9-research -g  # one skill
```

Plugins update through your agent's marketplace. What changed in each release, and what to do when upgrading, is in [CHANGELOG.md](CHANGELOG.md).

## Contributing and security

Bug reports, focused skill improvements, and reproducible compatibility findings are welcome; read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Report vulnerabilities through [SECURITY.md](SECURITY.md), not a public issue. Community conduct is covered by the [Code of Conduct](CODE_OF_CONDUCT.md).

If this package saves you time, [star the repository](https://github.com/xonika9/agent-skills) so more people can find it. For new experiments and practical notes, follow [Контролируемые галлюцинации](https://t.me/+DOZWlhI4r4EyYjgy).

## License

[MIT](LICENSE). Use individual skills, adapt them, or assemble your own package.
