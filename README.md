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

Practical [Agent Skills](https://agentskills.io/) for Claude Code, Codex, OpenCode, and other agents. Built to solve recurring problems in everyday work and software engineering: grounding web research in real sources, keeping agent-written codebases healthy, curbing redundant tests, running tasks end-to-end, and turning scattered notes into one personal assistant vault.

The `x9-` prefix keeps these skills easy to find and avoids collisions with similarly named packages. In Claude Code or Codex, type `/x9` to see the installed plugin skills.

> I share field notes on AI models and developer tools in [Контролируемые галлюцинации](https://t.me/+DOZWlhI4r4EyYjgy), a Russian-language Telegram channel.

## What it looks like

Talk to your agent in your own words; the matching skill steps in.

| You say | You get |
| --- | --- |
| "Compare the best options under my budget and check real reviews" | An answer built from sources opened during the run, with key claims verified, counter-evidence checked, and gaps named plainly. |
| "Find me a good kettle on Wildberries under 3,000 ₽" | A shortlist built in your logged-in session after checking the exact variant, seller, unit price, recent low ratings, and buyer photos. |
| "Agents have been writing code here for months — run a health check" | A cross-model checkup of code and live service, a subtraction-first cleanup program, tighter project rules, and a two-week re-measure. |

Across the package, the skills share four habits: they verify facts instead of guessing, ask before anything destructive, costly, or external, leave project notes across audits (security notes only with your consent) so past decisions aren't lost, and state runtime or setup limits openly in [Compatibility](#compatibility).

## Find the right skill

You don't need to remember skill names — describe what you need and the right one takes over. Use this map to browse.

### Research, ideas, and your own files

**Find out and choose**
- [Research](#x9-research) — reliable web research for work and everyday decisions (prices, travel, purchases, Reddit/X opinions) backed by opened sources.
- [Browser Session](#x9-browser-session) — lets the agent work reliably in your own logged-in browser using background tabs, with guided one-time setup.
- [WB Product Search](#x9-wb-product-search) — turnkey Wildberries shopping that clarifies requirements and returns variant-verified picks ready to order. *Opus in Claude Code.*

**Think it through**
- [Idea Critic](#x9-idea-critic) — sends your idea to three independent models (Claude, GPT, and Neon) to stress-test it, then runs an independent judge to filter the findings and deliver concrete fixes.
- [Better Questions](#x9-better-questions) — customer interviews grounded in *The Mom Test*: prep, question reviews, call debriefs, series verdicts, and role-play practice.
- [Decision Map](#x9-decision-map) — creates and maintains a map of early project decisions so agents read and follow what was already decided.
- [Explain Again](#x9-explain-again) — turns an overly technical or unclear previous answer into a plain human explanation.

**Your notes, documents, and recordings**
- [Video Transcripts](#x9-video-transcripts) — offline, timestamped transcripts of local video and audio files, plus phrase search to find where a topic came up.
- [Personal Vault](#x9-personal-vault) — turns scattered personal folders into one assistant vault (great with Obsidian and OKF) where one agent keeps your context.
- [Obsidian](#x9-obsidian) — searches, audits, and edits an Obsidian vault cleanly without breaking links, properties, Bases, or Canvas.
- [OKF Docs](#x9-okf-docs) — adds and maintains Google OKF metadata on Markdown docs so agents find the right file among hundreds without manual path copying.
- [Trello](#x9-trello) — reads and updates your Trello boards and cards, confirming every write so a failed request never leaves a duplicate card or comment.

**Pictures, diagrams, and maps**
- [Diagrams](#x9-diagrams) — universal diagram skill for docs and presentations (Mermaid, Excalidraw, draw.io, SVG), verified by actual rendering.
- [Maps](#x9-maps) — turns locations, neighborhoods, zones, and routes into one interactive HTML map instead of a list of names in chat.
- [Codex Imagegen](#x9-codex-imagegen) — generates and edits verified PNG images (including parallel batches) through your Codex subscription from other agents. *Agents other than Codex.*

### Software and agents

**Faster, safer, sturdier software**
- [Performance](#x9-performance) — finds why something is slow or expensive (or audits the whole repo) and keeps fixes only when before-and-after measurements prove a gain.
- [Optimize](#x9-optimize) — runs an autonomous keep/revert loop over any locally or staging-measurable metric (page load, cold start, build/CI speed, bundle size, search quality, or prompt/eval score) using a deterministic Python runner with SHA-256 frozen harnesses, balanced A/B pairs, and clean rollback.
- [Metric Loop](#x9-metric-loop) — improves live system metrics (like slow merge/deploy pipelines, production queues, or LLM bills) across real observation windows.
- [Test Quality](#x9-test-quality) — curbs excessive low-value tests during everyday coding, audits flaky or duplicate suites, and records testing rules in the repo.
- [Code Prune](#x9-code-prune) — audits and removes cross-file dead code, unused exports/dependencies, test-only seams, retired scripts, and copy-paste clones in small waves while locking in CI ratchets.
- [AppSec](#x9-appsec) — security across your app, API, workers, and deployment: catch leaks and vulnerabilities early or fix them safely.

**Understand and steer a project**
- [CTO](#x9-cto) — autonomous orchestrator that takes a task end-to-end through the Compound Engineering cycle (plan, review, build, simplify, code review), plus scope calls and status reports.
- [Project Health](#x9-project-health) — periodic cleanup for agent-written codebases where new code keeps piling up while old code is left behind.
- [Web Stack](#x9-web-stack) — avoids copying boilerplate between projects on the same stack; scaffolds a modular TypeScript app or audits any existing web project.
- [Architecture Scout](#x9-architecture-scout) — read-only HTML architecture audit mapping boundaries, coupling hotspots, and competing directions.
- [Task Graph](#x9-task-graph) — compiles an approved, implementation-ready plan into vertical work items with dependencies and full requirement coverage.

**Set up and tune your agents**
- [Onboarding](#x9-onboarding) — companion for this skill pack that checks what's ready, lists missing tools or settings, and helps configure your harness.
- [Agent Instructions](#x9-agent-instructions) — foundational skill encoding model-maker best practices for writing and reviewing prompts, skills, and any rules an agent reads.
- [Context Files Generator](#x9-context-files-generator) — creates `AGENTS.md`, `CLAUDE.md`, and `README.md` in a new repo or tidies them in an existing one so harnesses work cleanly.
- [Skill Creator](#x9-skill-creator) — the skill used to build every skill in this repo: packages workflows into proper Agent Skills and audits existing ones.
- [Loop Engineering](#x9-loop-engineering) — designs bounded multi-step or multi-agent workflows with saved state, checkpoints, and stop conditions.

**Spread work across agents**
- [Codex Delegation](#x9-codex-delegation) — delegates bounded coding, review, or browser tasks from Claude Code to Codex and verifies the actual diff locally. *Claude Code only.*
- [OpenCode Sessions](#x9-opencode-sessions) — finds, reads, continues, and waits on other OpenCode V2 chats without duplicate sends. *OpenCode V2 only.*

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
| `x9-performance` | `x9-browser-session` (optional, for browser timing), `x9-optimize` (optional, for multi-hypothesis local or staging loops), `x9-context-files-generator` (optional, if the repo has no `AGENTS.md`) |
| `x9-optimize` | `x9-performance` (optional, for upfront profiling), `x9-browser-session` (optional, for browser metrics), `x9-agent-instructions` (optional, when optimizing prompts), `x9-context-files-generator` (optional, if creating a missing `AGENTS.md`) |
| `x9-appsec`, `x9-test-quality` | `x9-context-files-generator` (optional, if the repo has no `AGENTS.md`) |
| `x9-code-prune` | `x9-test-quality` (optional, when pruning automated test suites alongside dead production code) |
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

The go-to research skill whenever you need reliable information from the web and want confidence that the agent didn't fill gaps from memory. It works equally well for everyday decisions and technical work — comparing flights or electronics, checking current prices and rules, verifying a claim, or gathering lived opinions from X/Twitter and Reddit.

Every answer is built from sources actually opened during the run, with disconfirming evidence checked and source disagreements shown openly. When your runtime exposes subagents, the main chat stays a thin orchestrator — delegating source collection, independent verification, and HTML report building to dedicated subagents so raw web pages and formatting passes never clutter your conversation; saved Markdown notes are written in the main chat so verified details survive. For a purchase or offer, you get the specific option, an opened link, and the price with conditions so you can act right away. If key sources can't be reached, it returns `BLOCKED/NOT_PROVEN` instead of guessing. By default it replies in chat; on request it saves or updates Markdown research and can build a standalone HTML report, with independent verification for high-stakes conclusions.

*Try:* "Compare the best options under my budget and check current prices" · "Check what people on X and Reddit actually say about X" · "Research Y, save it, and build an HTML report"

*Good to know:* Works out of the box for web research in chat, using native subagents by default (with optional per-role routing via `~/.agents/models.json` and inline fallback when a runtime has no subagents). Add `x9-browser-session` for X/Twitter (needs a logged-in X session) and browser-gated sites, `x9-okf-docs` for saved Markdown research, `python3` for HTML validation, and `humanizer-ru` for Russian HTML editing. Skips library API docs and store-specific flows owned by other skills.

<a id="x9-browser-session"></a>
#### Browser Session · [`x9-browser-session`](skills/x9-browser-session/SKILL.md)

Teaches the agent how to use *your* browser reliably. Without it, asking an agent to check something in your logged-in browser usually ends in refusal or brittle ad-hoc scripts. This skill defines clear routes by priority — an API or CLI first, your runtime's in-app browser for local dev, or your own Ardia through its `ardia` CLI, with a dedicated logged-in Edge automation profile as the fallback — and guides you through the one-time setup so the agent can work inside your real accounts.

It opens only task-owned background tabs, closes them when done, and hands you the tab whenever a site asks for a login, 2FA code, passkey, or payment confirmation. It never solves CAPTCHAs, never silently falls back to a clean browser when your session is needed, applies strict sequential rules on `avito.ru`, and uses Ardia's built-in DevTools commands for traces, console, and network debugging.

*Try:* "Open this page in my logged-in browser and check my order status" · "Check my cart and delivery date in my browser" · "Set up the Edge automation profile for browser tasks"

*Good to know:* Logged-in Edge work requires a one-time setup from the [setup guide](skills/x9-browser-session/references/setup.md) (`browse` CLI/MCP, one-click Chrome Web Store extension paired with a one-time code, and `chrome-devtools` MCP; verified on macOS and Fedora Linux, with optional `python3` on Linux).

<a id="x9-wb-product-search"></a>
#### WB Product Search · [`x9-wb-product-search`](skills/x9-wb-product-search/SKILL.md)

A dedicated skill for shopping on Wildberries, separate from general research. Give it a turnkey request — it asks the clarifying questions that matter, searches inside your logged-in Wildberries session (real regional prices, stock, and delivery), sorts by rating, isolates reviews for the exact variant instead of merged cards, and checks sellers, unit prices, recent low ratings, and buyer photos to return a verified shortlist ready to order.

Handles both open shortlists and comparing specific Wildberries links you already found, with category-specific checks and independent finalist verification for higher-risk items (food, pet food, OTC medicine, kids). Adds to cart or favorites only on explicit command and never places an order without showing the exact total and getting separate confirmation.

*Try:* "Find a good electric kettle on Wildberries under 3,000 ₽" · "Compare these three Wildberries listings and check if the reviews match the exact variant"

*Good to know:* Wildberries only. Requires `x9-browser-session` and a logged-in Wildberries session (or explicit permission for sessionless fallback); optional native subagents enable independent finalist verification. **In Claude Code, the current session must run on Opus.**

---

### Think it through

<a id="x9-idea-critic"></a>
#### Idea Critic · [`x9-idea-critic`](skills/x9-idea-critic/SKILL.md)

Useful in both software development and everyday life. When you're brainstorming an idea and want genuine pushback instead of polite agreement, this skill packages one neutral brief (facts separated from assumptions) and sends it to three independent models — Claude, GPT, and Neon — that can inspect the repository read-only for code ideas, then passes their anonymized critiques to an independent judge (Fable at `medium` effort) to filter out noise and synthesize concrete fixes.

You get a compact response: a one-sentence verdict, what is wrong and why, and a revised version of the idea. Runs Claude + GPT + Neon with the independent judge by default, or a single critic (`claude` / `gpt` / `neon`), or a `full` multi-lens panel. If a provider is unavailable in default mode, the remaining providers still run independent fresh-context critiques and note the missing route.

*Try:* "Red-team this idea before I spend time on it" · "Run a full critic panel on this architecture proposal" · "Ask GPT to poke holes in this plan"

*Good to know:* Triggers only on explicit critique requests — not brainstorming or ordinary code review. In T3 Code, runs all three critics and the independent judge via `delegate_task`. Outside T3 Code, needs `claude` CLI for Claude and the judge, plus `x9-codex-delegation` in Claude Code (or native subagents in Codex/OpenCode) for GPT; if Neon is unavailable in that runtime, the remaining providers still run. For validating ideas with real customers, use [Better Questions](#x9-better-questions).

<a id="x9-better-questions"></a>
#### Better Questions · [`x9-better-questions`](skills/x9-better-questions/SKILL.md)

Helps you ask customers the right questions using Rob Fitzpatrick's *The Mom Test*, so you get facts about what people actually did and paid for instead of polite compliments.

Covers the full loop: preparing a plan and one-page cheat sheet around your riskiest assumptions, fixing draft questions, rehearsing with the agent playing a polite customer (~10 exchanges with quoted feedback), debriefing call notes into facts, noise, and real commitments, and synthesizing a series into a clear call to continue, narrow the segment, or stop. For multi-interview series, it can maintain a folder (`plan.md`, `interviews/`, `synthesis.md`) after asking where to put it.

*Try:* "Prepare customer interview questions for this idea" · "Review my draft custdev questions" · "Debrief this customer call transcript" · "Play a polite customer so I can practice"

*Good to know:* Not for meeting minutes, surveys, prototype usability tests, or job interviews.

<a id="x9-decision-map"></a>
#### Decision Map · [`x9-decision-map`](skills/x9-decision-map/SKILL.md)

Used early in a project to create one durable map of decisions (`docs/decision-maps/<slug>.md`) and maintain it as the project evolves, so agents actually read what was decided and follow it instead of revisiting settled choices.

Keeps four things strictly separated — settled decisions (with owner), sharp open questions, unformed fog, and the nearest discovery step — and records visible invalidation history when new evidence changes an earlier call. Later sessions look up the map by ID or former name and pick up without starting over.

*Try:* "Map the decisions and open unknowns for this initiative before we plan" · "Find our decision map for checkout reliability and update it with these new facts"

*Good to know:* Pre-plan only — once decisions settle, it hands off to `ce-plan` or a portable brief.

<a id="x9-explain-again"></a>
#### Explain Again · [`x9-explain-again`](skills/x9-explain-again/SKILL.md)

Helps when an agent returns a long, overly technical answer that's hard to follow. This skill takes the unclear part of the immediately previous answer and re-explains it in plain human language — using simpler wording, a concrete example, an analogy, or a causal breakdown — without creating files or derailing the thread.

*Try:* "I didn't get that, explain it another way" · "That second part about caching lost me — give me a concrete example"

*Good to know:* Works only on the immediately previous substantive answer in the current chat; not for new standalone topics or diagrams.

---

### Your notes, documents, and recordings

<a id="x9-video-transcripts"></a>
#### Video Transcripts · [`x9-video-transcripts`](skills/x9-video-transcripts/SKILL.md)

Drop in a local video or audio recording — or a nested folder of recordings — and this skill transcribes everything completely offline with `whisper.cpp` and Silero VAD, saving `.transcript.srt` subtitles and `.transcript.txt` timestamped lines right next to each file. Your own `.srt` files stay untouched, recordings are never deleted or re-encoded, and interrupted runs resume where they left off.

Afterwards you can ask where a topic came up and get exact file paths and timestamps (search ignores case, treats `ё` as `е`, and matches inflected word forms). Honest limits: rare names, brands, and anglicisms carry most errors, and speech over loud music can drop out.

*Try:* "Transcribe all the videos in this folder with timestamps" · "Where in my recordings did I talk about pricing?"

*Good to know:* Local files only (not online video links, summaries, live dictation, or translation). Requires `python3`, `ffmpeg`, `ffprobe`, and `whisper-cli` (with `--vad`), plus ~875 MB disk space for the one-time default model download.

<a id="x9-personal-vault"></a>
#### Personal Vault · [`x9-personal-vault`](skills/x9-personal-vault/SKILL.md)

Sets up the foundation for a personal AI assistant. Instead of keeping separate scattered folders for personal projects, health, learning, travel, and notes — and opening a separate agent session in each one — this skill consolidates everything into one structured vault (working seamlessly with Obsidian and OKF metadata) and keeps that structure intact over time.

You open one agent in that single vault folder and talk to it without repeating your context: update an ongoing plan, log notes from an appointment, or pick up a topic from last week while the agent files and tracks everything cleanly. Before touching files during setup, it shows a full move plan, verifies moves with SHA-256 checksums and an undo journal, and writes the daily rules into `AGENTS.md`. Also handles structural updates and read-only drift checks.

*Try:* "Organize my scattered notes folders into one personal vault" · "Add a new staged stream for videos to my vault" · "Check my vault for drift"

*Good to know:* Requires `python3` (the verified file-move script supports macOS and Linux only), `x9-okf-docs`, and `x9-agent-instructions`; optionally pairs with `x9-obsidian` and `x9-context-files-generator`.

<a id="x9-obsidian"></a>
#### Obsidian · [`x9-obsidian`](skills/x9-obsidian/SKILL.md)

Teaches the agent how to work with an Obsidian vault safely — finding notes across aliases and properties, making surgical edits without breaking wikilinks or frontmatter, renaming or moving notes while keeping links intact, and building or fixing `.base` views and `.canvas` scenes.

Audits stay read-only, reporting broken links, missing heading/block anchors, duplicate basenames, and invalid Bases or Canvas files separately from fixes. When the `obsidian` CLI is connected to the desktop app, link resolution and moves are app-verified; without it, filesystem-only edits still work and clearly note that Obsidian's live index wasn't checked.

*Try:* "Find broken links and missing headings in my Obsidian vault" · "Rename this note and keep all links working" · "Fix the filter in this .base view"

*Good to know:* Needs local access to your vault; optional `obsidian` CLI + Obsidian desktop app unlocks app-verified link resolution, moves, and Bases queries.

<a id="x9-okf-docs"></a>
#### OKF Docs · [`x9-okf-docs`](skills/x9-okf-docs/SKILL.md)

Adds and maintains compact [OKF](https://github.com/open-knowledge-format/open-knowledge-format) YAML metadata (`type`, `title`, `description`, `tags`) on Markdown documents. Once a repository or vault grows to hundreds of docs, manually finding and copying file paths before every prompt slows you down — with OKF metadata, you just ask the agent to find the relevant plan or note and it scans metadata in seconds without bloating context.

Adds metadata as documents are written, migrates whole folders with a dry-run preview and body-hash verification so prose never changes by a single byte, validates existing metadata, strips retired OKF fields on request, and maintains the OKF rule block in `AGENTS.md` (leaving instruction files like `AGENTS.md` and `CLAUDE.md` untouched).

*Try:* "Migrate this docs folder to OKF metadata without touching the text" · "Check OKF metadata across this repo" · "Remove retired OKF fields and add the OKF block to AGENTS.md"

*Good to know:* Scripts require `python3` 3.9+ and `ruby` with `Psych`; `x9-agent-instructions` is required when writing or updating the local `AGENTS.md` rule block.

<a id="x9-trello"></a>
#### Trello · [`x9-trello`](skills/x9-trello/SKILL.md)

Lets the agent read and change your Trello boards, lists, cards, and comments. Every write is checked against Trello's response; after a timeout or an ambiguous error the agent reads the board before retrying, so a flaky connection never leaves duplicate cards or comments, and an unconfirmed write is reported as unproven instead of done.

The key and token are taken from the environment or from the project's `.env`, which is read as data and never executed, and they travel in a request header, so they never appear in URLs, logs, or chat.

*Try:* "What's on my Trello board?" · "Add a card to Backlog: update the README" · "Move the release card to Done and leave a comment"

*Good to know:* Requires `bash`, `curl`, `jq`, and a Trello API key and token from [trello.com/app-key](https://trello.com/app-key). Based on the MIT-licensed OpenClaw Trello skill.

---

### Pictures, diagrams, and maps

<a id="x9-diagrams"></a>
#### Diagrams · [`x9-diagrams`](skills/x9-diagrams/SKILL.md)

A universal diagram skill for documentation and presentations. Helps pick the right view and format first (telling you if a table or prose works better), creates or revises editable Mermaid, Excalidraw, draw.io, or standalone SVG diagrams without cramming them, and inspects the actual rendered output before replacing any working file.

Also runs read-only reviews and converts diagrams between formats with an explicit loss ledger showing what was merged, simplified, or dropped.

*Try:* "Draw an architecture diagram for our docs" · "Which diagram format fits a team-edited flow?" · "Convert this Mermaid diagram to editable draw.io"

*Good to know:* Optional `python3` 3.9+ runs bundled Excalidraw/draw.io/SVG structural checks, and visual verification uses a renderer or editor for the chosen format (otherwise output is labeled `DEGRADED`). Not for geographic maps ([Maps](#x9-maps)), data charts, or illustrations.

<a id="x9-maps"></a>
#### Maps · [`x9-maps`](skills/x9-maps/SKILL.md)

When an agent suggests neighborhoods, travel bases, or points of interest as a plain text list, copying every name into a map app manually quickly gets exhausting. This skill draws and refines interactive geographic maps — neighborhoods, travel bases, search or exclusion zones, routes, and POIs — in a single `.html` file on Leaflet.

Every location is geocoded via Nominatim (with district boundaries and optional OSRM street routes), paired with clickable zone chips and detail cards, and visually checked before delivery.

*Try:* "Draw an interactive map of these neighborhoods and walking radii to the metro" · "Show our trip bases, day-trip routes, and areas to avoid on one map"

*Good to know:* Single `.html` file with no build step, but viewing it requires internet access (`unpkg.com` for Leaflet and Esri/OSM France tile servers; Nominatim/OSRM during creation). Optional inline HTML preview or browser engine enables visual verification.

<a id="x9-codex-imagegen"></a>
#### Codex Imagegen · [`x9-codex-imagegen`](skills/x9-codex-imagegen/SKILL.md)

A Codex ChatGPT subscription includes generous image generation, but when you work in Claude Code, OpenCode, or another agent you normally can't reach it. This skill bridges that gap — generating or editing raster images (including reference images, transparent backgrounds, and parallel batches) through your Codex login with no separate API key, and verifying a real PNG on disk before reporting success.

*Try:* "Generate a header illustration for this article with Codex" · "Generate 4 matching icons in parallel using Codex"

*Good to know:* **For agents other than Codex** (inside Codex, use its built-in `imagegen`). Requires `codex` CLI with ChatGPT login and `python3`; optional `X9_CODEX_IMAGE_PROXY` helps on networks that drop idle connections during long renders.

---

## Software and agents

### Faster, safer, sturdier software

<a id="x9-performance"></a>
#### Performance · [`x9-performance`](skills/x9-performance/SKILL.md)

The go-to performance skill on any stack: come in with a specific slowdown to speed up, or ask it to audit the whole repo when you don't know where time and money go. Turns vague symptoms (slow pages, DB queries, jobs, cold starts, sluggish local dev, memory growth, or rising cloud/LLM bills) into concrete metrics and measures where resources actually go.

Audits and "why is this slow?" questions locate causes without touching code. When you ask for a fix, a change stays only when repeated alternating before-and-after runs prove a real gain without weakening tests, timeouts, isolation, or data freshness. Findings live in project notes, and paid runs, non-local profiling, or remote `EXPLAIN ANALYZE` always wait for your approval.

*Try:* "Why does the catalog page take 4 seconds to load?" · "Run a performance audit on this repo" · "Our worker memory keeps growing under load — find out why and fix it"

*Good to know:* Needs nothing extra for core work; `x9-browser-session` helps measure real browser loads, `x9-optimize` takes over when a bottleneck needs a multi-hypothesis keep/revert loop, and `x9-context-files-generator` creates a missing `AGENTS.md` for performance notes. Test-suite audits and CI test setup belong to [Test Quality](#x9-test-quality); multi-deploy live metric campaigns belong to [Metric Loop](#x9-metric-loop).

<a id="x9-optimize"></a>
#### Optimize · [`x9-optimize`](skills/x9-optimize/SKILL.md)

Built for iterative measurable targets that cannot be sliced into ordinary subtasks — page open speed, cold start, query or build/CI latency, bundle size, search relevance, or prompt/eval pass rate. After locating the bottleneck, vetting the harness against benchmark gaming, and passing one pre-loop approval gate, it runs hypotheses in fresh workers while a bundled Python 3 stdlib runner enforces SHA-256 frozen harnesses, optional host queue wrappers (`runner_prefix` with `INFRA_ABORT` retries), fast alternating A/B pairs against a fixed baseline copy, `"Neutral" is a revert`, clean rollback of newly created untracked files, Fork-and-Flush only on plateaus, and an automatic list of every touched test file for final review.

*Try:* "Run an iterative optimization loop to cut cold start below 2 seconds" · "Optimize our build pipeline in a keep/revert loop under our existing test suite" · "Iterate on our RAG retrieval prompt against this dev/holdout eval set"

*Good to know:* Requires `python3` 3.9+ and `git` (no external Python packages and no harness code added to the target repo). Uses native subagents for fresh per-attempt workers (inline fallback is marked `DEGRADED`) and optional `ce-bakeoff` for upfront competing ideation. Keeps raw logs and ledgers outside git's rollback boundary and appends one compact summary entry to an existing project journal by default. Diagnostics and one-shot fixes belong to [Performance](#x9-performance), live post-deploy production metrics belong to [Metric Loop](#x9-metric-loop), test-suite audits and pruning belong to [Test Quality](#x9-test-quality), and designing reusable agent loops belongs to [Loop Engineering](#x9-loop-engineering).

<a id="x9-metric-loop"></a>
#### Metric Loop · [`x9-metric-loop`](skills/x9-metric-loop/SKILL.md)

Built for live system bottlenecks that can't be settled in a five-minute local test — slow merge and deploy pipelines under parallel agent work, production latency, queues, or real LLM bills. Reads real logs and past runs, pits competing improvements against each other with independent judging, asks for your sign-off in terms of gain, risk, and rollback, hands code edits out cleanly, and checks back across real observation windows (on a schedule where supported, or via clean manual resume) to verify the effect and propose the next move.

*Try:* "Run a live metric optimization loop on our merge and deploy pipeline across releases" · "Survey our telemetry and pick one live bottleneck metric to optimize" · "Resume the campaign and check the post-deploy window"

*Good to know:* Works standalone, though independent competing proposals use `ce-bakeoff` or native subagents (without independent judging, an iteration is marked `DEGRADED`). Optional companions: `x9-agent-instructions` (handoff specs), `x9-performance` and `x9-test-quality` (diagnosis).

<a id="x9-test-quality"></a>
#### Test Quality · [`x9-test-quality`](skills/x9-test-quality/SKILL.md)

Coding agents — especially OpenAI models — tend to generate dozens of low-value tests for every small change, quickly burying a repository in duplicates and flakes. This skill keeps that in check during everyday coding by maintaining testing rules and notes in the repo and verifying new tests against real boundaries, mutations, and flake risks.

It also runs three deeper modes on any stack: auditing existing tests for junk and duplicates, auditing a project's whole testing and CI setup (with an optional `TESTING.md`), and systematically pruning one subsystem's test surface. High-impact policy changes (quarantining tests, changing retries/timeouts, altering required CI checks) wait for your approval one by one.

*Try:* "Review our test suite and flag junk or duplicate tests" · "Our tests are flaky and CI is too slow — audit our testing setup" · "Clean up the tests in the billing module"

*Good to know:* Optional `x9-context-files-generator` creates a missing `AGENTS.md` for audit notes. Not for simply running tests or debugging one failing test without changing the suite.

<a id="x9-code-prune"></a>
#### Code Prune · [`x9-code-prune`](skills/x9-code-prune/SKILL.md)

Long-running agent-authored repos accumulate unreachable files, test-only exports, retired scripts, and cross-file copy-paste that per-PR simplification never sees. This skill runs three focused modes on any stack: a read-only **Audit** that maps dead code, script reachability, and clones into a wave plan; **Ratchet** to freeze growth in CI (`knip --max-issues`, `jscpd --fail-on-new-clones`) before deleting anything; and **Campaign** to prune top-down in small behavior-preserving waves, diffing live surfaces and tightening CI ceilings at the close of every wave.

*Try:* "Audit our repo for dead code, unused exports, and retired scripts" · "Set up a Knip ratchet in CI so dead code stops growing" · "Run a dead-code cleanup campaign on the codebase"

*Good to know:* Optional `x9-test-quality` handles broad test-suite pruning; `x9-code-prune` only removes tests tied exclusively to deleted dead code or removed test-only exports. Not for single-diff readability cleanups (`ce-simplify-code`) or measured bundle/runtime speed optimization (`x9-performance`).

<a id="x9-appsec"></a>
#### AppSec · [`x9-appsec`](skills/x9-appsec/SKILL.md)

Security for your whole application — browser, API, workers, queues, data stores, dependencies, and deployment. Works like [Performance](#x9-performance), except instead of diagnosing slowness, you use it to catch vulnerabilities and data leaks before release, implement sensitive features safely, or fix an issue you already spotted.

Traces concrete trust boundaries from untrusted input to effect, separates confirmed evidence-backed findings (with impact, priority, and smallest fix) from unverified hypotheses, and never declares a deployed system "safe" from source alone. Active testing against a running service — even localhost or staging — always requires separate explicit authorization, and security notes are written only with your consent.

*Try:* "Check this repo for security vulnerabilities before release" · "Review this auth PR for security issues" · "Help me implement webhook signature verification safely"

*Good to know:* Optional `x9-context-files-generator` creates a missing `AGENTS.md` for audit notes.

---

### Understand and steer a project

<a id="x9-cto"></a>
#### CTO · [`x9-cto`](skills/x9-cto/SKILL.md)

The main autonomous orchestrator skill: hand it a task (or a tracker card) and let it take the work end-to-end through the Compound Engineering cycle — writing a plan, reviewing the plan, implementing, simplifying, and running code review — so you get a well-checked result instead of rushing straight into unchecked code.

It also scales down to quick scope calls, interactive brainstorms, and formal architecture decisions grounded in your repo, judges other agents' reports against real diffs, freezes drifting work (`ground`) to bring it back to the minimum user path, runs a standing `pilot` loop (when a repo declares a pilot owner), configures the CTO block in `AGENTS.md`, and produces freshly verified status reports over a period.

*Try:* "Take this task end-to-end through Compound Engineering" · "Look at this as CTO — should we migrate to X?" · "Judge this executor's report against the actual diff" · "Give me a CTO status report for the last 24 hours"

*Good to know:* Consultations need nothing extra. `x9-cto auto` requires Compound Engineering (`ce-plan`, `ce-work`, `ce-simplify-code`, `ce-code-review`); independent reviews and delivery audits use native subagents; optional companions are `x9-agent-instructions` (handoffs) and `x9-context-files-generator` (creating a missing `AGENTS.md`). Skip it for routine debugging or implementing an already-settled plan.

<a id="x9-project-health"></a>
#### Project Health · [`x9-project-health`](skills/x9-project-health/SKILL.md)

When a codebase is written by agents over months, a predictable pattern sets in: agents gladly add new code, but rarely clean up or refactor the old code, so complexity and friction quietly pile up. Run this every month or two to tidy up the project and tighten your instructions so agents leave less mess behind.

Runs a cross-model diagnosis of both code and live service, verifies findings against live reality, and builds a remediation program under an anti-bloat rule (preferring removal and net complexity reduction). Works in three modes: a lighter **Checkup** (stops with a short report if no critical/high issues remain), a **Deep** audit for large projects, and a **Re-measure** pass two weeks later to verify fixes actually held on `main` and in production. Code and trackers stay untouched until you approve the program.

*Try:* "Run a project health audit on this repo and live service" · "Do a deep project health checkup and build a cleanup program" · "Run the two-week re-measure for our last health audit"

*Good to know:* Full method uses Compound Engineering (`ce-bakeoff`) and native subagents (runs without them are marked `DEGRADED`). Optional `x9-task-graph` converts an approved program into work items.

<a id="x9-web-stack"></a>
#### Web Stack · [`x9-web-stack`](skills/x9-web-stack/SKILL.md)

Built so you don't have to copy boilerplate and rules between projects on the same stack. Scaffolds a modular TypeScript web app on Bun, React, Hono, and PostgreSQL (with Drizzle, TanStack, Tailwind 4 + shadcn/ui, Biome, knip, Vitest, and linter-enforced module boundaries), audits structure and engineering rules on any existing web project regardless of stack (read-only first pass), or writes and refreshes the development-rules block in `AGENTS.md`.

*Try:* "Bootstrap a new TypeScript web app on the x9 stack" · "Audit this existing web project's structure and rules" · "Add the web-stack rules block to AGENTS.md"

*Good to know:* Bootstrapping a new project requires `python3`, `bun`, `node` (LTS for Vitest), `git`, and `docker` (dev DB and container builds). Optional companions: `x9-context-files-generator` (creating `AGENTS.md`/`README.md`) and `x9-agent-instructions` (rules block).

<a id="x9-architecture-scout"></a>
#### Architecture Scout · [`x9-architecture-scout`](skills/x9-architecture-scout/SKILL.md)

Runs a strictly read-only, static-evidence architecture audit of a repository or named subsystem — mapping component boundaries, dependency direction, ownership, coupling, duplication, change hotspots, and seams — and compares plausible directions on shared criteria. Outputs a self-contained HTML report (`docs/architecture-reviews/`) with separated facts and inferences, embedded Mermaid diagrams (with visible source and text fallback), and a planning handoff.

*Try:* "Audit this codebase's architecture and show the main coupling hotspots" · "Compare two ways to split the billing subsystem before we plan a refactor"

*Good to know:* Requires `python3` (for HTML validation) and `x9-diagrams`. Enriches the audit with `codebase-design` when installed (otherwise runs a baseline audit marked `Method: DEGRADED`).

<a id="x9-task-graph"></a>
#### Task Graph · [`x9-task-graph`](skills/x9-task-graph/SKILL.md)

Compiles an already-approved, implementation-ready plan into vertical ("tracer-bullet") work items with explicit dependencies, a ready-to-start frontier, and a 100% requirement coverage matrix — refusing drafts, unapproved plans, or contradictory inputs and never reopening settled decisions.

*Try:* "Turn this approved plan into vertical work items with dependencies" · "Build a tracker-ready task graph from docs/plans/checkout.md and verify full coverage"

*Good to know:* Outputs a copyable draft in chat by default; saving to a local file or publishing to an external tracker happens only on explicit request, behind a fresh-read preview and approval gate.

---

### Set up and tune your agents

<a id="x9-onboarding"></a>
#### Onboarding · [`x9-onboarding`](skills/x9-onboarding/SKILL.md)

A setup companion built specifically for this skill pack. When you install a package with many skills, dependencies, and harness settings, it's hard to tell what's missing — this skill reads each skill's `onboarding.json` contract and reports exact readiness without guessing, printing secrets, installing tools behind your back, or authorizing accounts.

As an optional second step, it compares your OpenCode, Claude Code, or Codex settings against the author's public profile, flags any permission-lowering settings explicitly, and merges only the differences you approve after creating a timestamped backup.

*Try:* "Check whether my installed x9 skills are ready to use" · "Compare my Codex settings with the bundled x9 profile"

*Good to know:* Requires `python3` 3.11 or newer. Bundled adapters and config profiles cover **OpenCode, Claude Code, and Codex**; other runtimes return partial/blocked readiness.

<a id="x9-agent-instructions"></a>
#### Agent Instructions · [`x9-agent-instructions`](skills/x9-agent-instructions/SKILL.md)

One of the foundational skills in the repository, combining official best practices from model makers into one practical rubric for anything an agent reads. Turns vague requests into clear, self-contained prompts and task briefs (without executing the task), audits existing instructions and standing rules to cut dead weight and duplicates, and keeps personal global instruction files (`AGENTS.md` / `CLAUDE.md`) synchronized around a shared core. Other skills in this pack load it under the hood whenever they write agent-facing prose.

*Try:* "Write a self-contained task brief I can hand to another agent" · "Review my agent instructions and cut anything that doesn't change behavior" · "Audit my global instruction files and sync the shared core"

*Good to know:* Optional `python3` validates shared global instruction blocks. For repo onboarding files use [Context Files Generator](#x9-context-files-generator); for building skills use [Skill Creator](#x9-skill-creator).

<a id="x9-context-files-generator"></a>
#### Context Files Generator · [`x9-context-files-generator`](skills/x9-context-files-generator/SKILL.md)

For a brand-new repository, creates clean `AGENTS.md`, `CLAUDE.md`, and `README.md` files that agent harnesses read. In an existing repo, inspects your real manifests, scripts, CI, and code to audit and tidy those files — preserving your own rules and other skills' blocks, normalizing `CLAUDE.md` to `@AGENTS.md`, and optionally inserting or refreshing six portable development rule blocks in `AGENTS.md`.

*Try:* "Create AGENTS.md and normalize CLAUDE.md to @AGENTS.md" · "Audit our README.md and AGENTS.md against real scripts and CI" · "Insert or refresh the portable rule blocks in AGENTS.md"

*Good to know:* Requires `x9-agent-instructions` for agent-facing prose in `AGENTS.md`/`CLAUDE.md` (not needed for README-only work); optional `python3` checks and refreshes the portable rule blocks.

<a id="x9-skill-creator"></a>
#### Skill Creator · [`x9-skill-creator`](skills/x9-skill-creator/SKILL.md)

The skill used to build every skill in this repository. Where [Agent Instructions](#x9-agent-instructions) handles individual prompts and rules, this skill packages whole multi-part workflows into proper Agent Skills following model-maker and harness conventions — even if you've never written a skill before. Builds new skills, fixes existing ones, runs single or batch read-only audits across portable, Claude Code, and Codex formats, and separates static structural checks from optional clean-context behavioral evals.

*Try:* "Turn this recurring process into a portable Agent Skill" · "Audit this skill for trigger overlap and bloat" · "Batch-audit all skills in ./skills"

*Good to know:* Requires `python3`, `ruby` with `Psych` (for structural validation), and `x9-agent-instructions` (for instruction review).

<a id="x9-loop-engineering"></a>
#### Loop Engineering · [`x9-loop-engineering`](skills/x9-loop-engineering/SKILL.md)

Designs bounded multi-step or multi-agent workflows when ad-hoc prompt chains loop forever or lose state on crashes. First checks whether a workflow even justifies a loop, then chooses the smallest sufficient topology (single agent, linear pipeline, or static/dynamic graph) with handoff checks, human gates, single-writer state, crash recovery, retry budgets, and honest terminal statuses. Hands validated contracts to [Skill Creator](#x9-skill-creator) when packaging as a skill.

*Try:* "Design a bounded agent loop for our recurring triage-fix-verify workflow" · "Architect a multi-agent workflow with checkpoints and retry budgets"

*Good to know:* Optional `x9-skill-creator` packages the designed loop into a reusable skill.

---

### Spread work across agents

<a id="x9-codex-delegation"></a>
#### Codex Delegation · [`x9-codex-delegation`](skills/x9-codex-delegation/SKILL.md)

When you're in Claude Code and want Codex to take a well-scoped implementation, fix, read-only review, or logged-in browser task — for example to spread work across separate subscriptions — this skill sends a self-contained brief via the native Codex plugin (`codex:codex-rescue`) or `codex exec` fallback and treats any write-capable report as advisory until Claude inspects `git status`, the full diff, and local verification itself.

*Try:* "Delegate this module refactor to Codex and verify its diff locally" · "Send this PR diff to Codex for a second-opinion review"

*Good to know:* **Claude Code only** (never use inside a Codex session). Requires either the `codex:codex-rescue` plugin agent or the `codex` CLI; optional `x9-agent-instructions` (briefs) and `x9-browser-session` (delegated logged-in browser work).

<a id="x9-opencode-sessions"></a>
#### OpenCode Sessions · [`x9-opencode-sessions`](skills/x9-opencode-sessions/SKILL.md)

When work in OpenCode V2 spreads across several chats, this skill searches and reads other sessions cleanly (text parts only, no noisy tool dumps), sends follow-up prompts idempotently once a single target is unambiguous (pausing to ask only if the target match is ambiguous), and waits on or polls running sessions to collect their output — without ever deleting or renaming a session.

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

The repository also includes example global instructions for [OpenCode](global-files/opencode/AGENTS.md), [Codex](global-files/codex/AGENTS.md), [Claude Code](global-files/claude/CLAUDE.md), [Pi](global-files/pi/AGENTS.md), and [Antigravity](global-files/antigravity/AGENTS.md): language, what the agent may do on its own, preserving your changes, verifiable completion, browser routing, and subagent use, along with conditional policy files ([delegation.md](global-files/policies/delegation.md), [delegation-claude.md](global-files/policies/delegation-claude.md), and [codex-ops.md](global-files/policies/codex-ops.md), installed in `~/.agents/policies/`). For Compound Engineering (`ce-*`), `ce-bakeoff` (including `big`), and multi-model delegation, there is also an optional global model config example ([models.json](global-files/models.json) and [models.md](global-files/models.md), installed in `~/.agents/` and overridden key-by-key by `.x9-models.json` or `.x9-cto.json` in a project root). Do not overwrite your own file with them. Back it up and ask the agent:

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

Bug reports, focused skill improvements, and reproducible compatibility findings are welcome; read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Repository rules for coding agents live in [AGENTS.md](AGENTS.md). Report vulnerabilities through [SECURITY.md](SECURITY.md), not a public issue. Community conduct is covered by the [Code of Conduct](CODE_OF_CONDUCT.md).

If this package saves you time, [star the repository](https://github.com/xonika9/agent-skills) so more people can find it. For new experiments and practical notes, follow [Контролируемые галлюцинации](https://t.me/+DOZWlhI4r4EyYjgy).

## License

[MIT](LICENSE). Use individual skills, adapt them, or assemble your own package.
