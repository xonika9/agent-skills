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
| "Agents have been writing code here for months — run a full health checkup and cleanup program" | A cross-model checkup of code and live service, a subtraction-first cleanup program, tighter project rules, and a two-week re-measure (quick checks answer directly in chat). |

Across the package, the skills share four habits: they verify facts instead of guessing, ask before anything destructive, costly, or external, save project audit notes only with your consent so past decisions aren't lost without unasked repo edits, and state runtime or setup limits openly in [Compatibility](#compatibility).

## Find the right skill

Pick a skill by topic and describe the outcome. For example, ask `x9-optimize` why a page is slow for a diagnosis, or ask it to speed up the page for a measured fix. You do not need to name a mode.

### Research, ideas, and your own files

**Find out and choose**
- [Research](#x9-research) — reliable web research for work and everyday decisions (prices, travel, purchases, Reddit/X opinions) backed by opened sources.
- [Browser Session](#x9-browser-session) — lets the agent work reliably in your own logged-in browser using background tabs, with guided one-time setup.
- [WB Product Search](#x9-wb-product-search) — turnkey Wildberries shopping that clarifies requirements and returns variant-verified picks ready to order.

**Think it through**
- [Idea Critic](#x9-idea-critic) puts your idea to three independent critics. Your chat weighs their objections and explains what’s worth changing now.
- [Better Questions](#x9-better-questions) — customer interviews grounded in *The Mom Test*: prep, question reviews, call debriefs, series verdicts, and role-play practice.
- [Explain Again](#x9-explain-again) — turns an overly technical or unclear previous answer into a plain human explanation.

**Your notes, documents, and recordings**
- [Video Transcripts](#x9-video-transcripts) — offline, timestamped transcripts of local video and audio files, plus phrase search to find where a topic came up.
- [Video Edit](#x9-video-edit) — local horizontal 16:9 video montage from a folder of clips, background music, and intro/outro: cuts speech mistakes, ducks music under voice, and fixes white balance and color.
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
- [Optimize](#x9-optimize) — finds bottlenecks, verifies fixes, tests alternatives or measures impact across releases.
- [Hardening](#x9-hardening) — coordinates several agents in T3 Code to hunt for failures, make improvements or build competing prototypes.
- [Test Quality](#x9-test-quality) — curbs excessive low-value tests during everyday coding, audits flaky or duplicate suites, and records testing rules in the repo.
- [AppSec](#x9-appsec) — security across your app, API, workers, and deployment: catch leaks and vulnerabilities early or fix them safely.

**Understand and steer a project**
- [CTO](#x9-cto) — helps make technical decisions, tracks open questions, breaks approved plans into tasks or leads delivery.
- [Tail Audit](#x9-tail-audit) checks finished work against your request and the plan you approved, fixes omissions and verifies the result.
- [Project Health](#x9-project-health) — checks the project, compares architecture options, repeats measurements and helps remove dead code or prevent its return.
- [Web Stack](#x9-web-stack) — avoids copying boilerplate between projects on the same stack; scaffolds a modular TypeScript app or audits any existing web project.

**Set up and tune your agents**
- [Onboarding](#x9-onboarding) — companion for this skill pack that checks what's ready, lists missing tools or settings, and helps configure your harness.
- [Agent Instructions](#x9-agent-instructions) — writes and reviews prompts, agent rules and repository files (`AGENTS.md`, `CLAUDE.md`, `README.md`).
- [Skill Creator](#x9-skill-creator) — the skill used to build every skill in this repo: packages workflows into proper Agent Skills and audits existing ones.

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
| `x9-research` | `x9-browser-session` (optional, for browser-gated sites, X/Twitter, and HTML inspection), `x9-okf-docs` (optional, for saving/updating Markdown research in OKF-enabled repos) |
| `x9-wb-product-search` | `x9-browser-session` (required) |
| `x9-personal-vault` | `x9-okf-docs` (required), `x9-agent-instructions` (optional, for broader instruction rewrites), `x9-obsidian` (optional for Obsidian links and Bases) |
| `x9-skill-creator` | `x9-agent-instructions` (required for instruction and skill prose review) |
| `x9-okf-docs` | `x9-agent-instructions` (optional, for reviewing broader `AGENTS.md` updates) |
| `x9-optimize` | Optional companions include `x9-browser-session` for browser measurements, `x9-agent-instructions` for prompts, handoffs and repository rules, and `x9-test-quality` for test and CI diagnostics |
| `x9-appsec`, `x9-test-quality` | `x9-agent-instructions` (optional for creating a missing `AGENTS.md`) |
| `x9-web-stack`, `x9-cto` | `x9-agent-instructions` (optional for repository files, rules and handoff prompts) |
| `x9-cto` | `x9-tail-audit` (required for final acceptance in autonomous delivery) |
| `x9-project-health` | `x9-diagrams` (required for architecture reports only), `x9-cto` (optional for task breakdown), `x9-test-quality` (optional for broader test cleanup) |

Add `x9-onboarding` if you want the post-install readiness check. To browse the catalog without installing, run `npx skills add xonika9/agent-skills --list`.

</details>

Clone or fork the repository only if you want to maintain your own variants; you will merge upstream updates yourself.

---

## Research, ideas, and your own files

### Find out and choose

<a id="x9-research"></a>
#### Research · [`x9-research`](skills/x9-research/SKILL.md)

The go-to research skill whenever you need reliable information from the web and want confidence that the agent didn't fill gaps from memory. It works equally well for everyday decisions and technical work — comparing flights or electronics, checking current prices and rules, verifying a claim, or gathering lived opinions from X/Twitter and Reddit.

Every answer is built from sources actually opened during the run, with disconfirming evidence checked and source disagreements shown openly. Narrow 1–3 source lookups answer directly inline from the opened primary source; for larger comparisons, browser/social retrieval, independent verification, and HTML report building, the main chat delegates to dedicated subagents when available so raw web pages and formatting passes never clutter your conversation, while saved Markdown notes are written in the main chat so verified details survive. For a purchase or offer, you get the specific option, an opened link, and the price with conditions so you can act right away. If key sources can't be reached, it returns `BLOCKED/NOT_PROVEN` instead of guessing. By default it replies in chat; on request it saves or updates Markdown research and can build a standalone HTML report, with independent verification for high-stakes conclusions.

*Try:* "Compare the best options under my budget and check current prices" · "Check what people on X and Reddit actually say about X" · "Research Y, save it, and build an HTML report"

For a decision worth a second opinion, ask for `x9-research deep` in T3 Code. One agent searches without seeing your shortlist. Another checks what could change the decision. The [workflow](skills/x9-research/references/deep-t3.md) keeps a local progress page, a journal and a Markdown report. It shows which conclusions hold and what remains uncertain. Requires Python 3, the local T3 CLI and Workflows enabled. Ordinary requests keep their usual path.

*Good to know:* Works out of the box for web research in chat, using native subagents by default (with optional per-role routing via `~/.agents/models.json` and inline fallback when a runtime has no subagents). Add `x9-browser-session` for X/Twitter (needs a logged-in X session) and browser-gated sites, `x9-okf-docs` for OKF-enabled Markdown repos (plain Markdown works standalone), `python3` for HTML validation, and `humanizer-ru` for Russian HTML editing. Skips library API docs and store-specific flows owned by other skills.

<a id="x9-browser-session"></a>
#### Browser Session · [`x9-browser-session`](skills/x9-browser-session/SKILL.md)

Teaches the agent how to use *your* browser reliably. Without it, asking an agent to check something in your logged-in browser usually ends in refusal or brittle ad-hoc scripts. This skill defines clear routes by priority — an API or CLI first, your runtime's in-app browser for local dev, or your own Ardia through its `ardia` CLI, with a dedicated logged-in Edge automation profile as the fallback — and guides you through the one-time setup so the agent can work inside your real accounts.

It opens only task-owned background tabs, closes them when done, and hands you the tab whenever a site asks for a login, 2FA code, passkey, or payment confirmation. It never solves CAPTCHAs, never silently falls back to a clean browser when your session is needed, applies strict sequential rules on `avito.ru`, and uses Ardia's built-in DevTools commands for traces, console, and network debugging.

*Try:* "Open this page in my logged-in browser and check my order status" · "Check my cart and delivery date in my browser" · "Set up the Edge automation profile for browser tasks"

*Good to know:* Logged-in Edge work requires a one-time setup from the [setup guide](skills/x9-browser-session/references/setup.md) (`browse` CLI/MCP, one-click Chrome Web Store extension paired with a one-time code, `chrome-devtools` MCP, and the bundled `python3` profile verifier; verified on macOS and Fedora Linux).

<a id="x9-wb-product-search"></a>
#### WB Product Search · [`x9-wb-product-search`](skills/x9-wb-product-search/SKILL.md)

A dedicated skill for shopping on Wildberries, separate from general research. Give it a turnkey request — it asks the clarifying questions that matter, searches inside your logged-in Wildberries session (real regional prices, stock, and delivery), sorts by rating, isolates reviews for the exact variant instead of merged cards, and checks sellers, unit prices, recent low ratings, and buyer photos to return a verified shortlist ready to order.

Handles both open shortlists and comparing specific Wildberries links you already found, with category-specific checks and independent finalist verification for higher-risk items (food, pet food, OTC medicine, kids). Adds to cart or favorites only on explicit command and never places an order without showing the exact total and getting separate confirmation.

*Try:* "Find a good electric kettle on Wildberries under 3,000 ₽" · "Compare these three Wildberries listings and check if the reviews match the exact variant"

*Good to know:* Wildberries only. Requires `x9-browser-session` and a logged-in Wildberries session (or explicit permission for sessionless fallback); optional native subagents enable independent finalist verification. A strong model (such as Opus in Claude Code) is recommended for complex multi-card audits.

---

### Think it through

<a id="x9-idea-critic"></a>
#### Idea Critic · [`x9-idea-critic`](skills/x9-idea-critic/SKILL.md)

Claude, GPT, and Neon independently stress-test the same proposal. Each gets a brief separating facts from assumptions and can inspect code repositories read-only. An independent judge (Fable at `medium` effort by default, unless overridden in your model routes) checks the evidence behind the anonymized objections and weighs what each fix would cost you.

The critics first look for parts, rules, and steps you can drop without losing the benefit, and drop chains of unlikely minor conditions while keeping credible irreversible or data-loss risks. When cuts survive review, the chat shows the trimmed plan alongside what was removed; if a decision depends on a trial, it checks whether you’ll be able to tell if it worked.

Your main chat weighs their advice against your goals and project stage. It favors finishing in one pass and explains what you’d gain from splitting the work if it recommends stages. It can also recommend keeping the idea intact.

You can also choose one critic (`claude` / `gpt` / `neon`, skipping the separate judge) or a `full` panel with several perspectives. If a provider is unavailable in default mode, the remaining critics still run and the chat tells you who was missing.

*Try:* "Red-team this idea before I spend time on it" · "Run a full critic panel on this architecture proposal" · "Ask GPT to poke holes in this plan"

*Good to know:* Triggers only on explicit critique requests — not brainstorming or ordinary code review. In T3 Code, runs all three critics and the independent judge via `delegate_task`. Outside T3 Code, needs `claude` CLI for Claude and the judge, plus `codex` CLI in Claude Code (or native subagents in Codex/OpenCode) for GPT; if Neon is unavailable in that runtime, the remaining providers still run. For validating ideas with real customers, use [Better Questions](#x9-better-questions).

<a id="x9-better-questions"></a>
#### Better Questions · [`x9-better-questions`](skills/x9-better-questions/SKILL.md)

Helps you ask customers the right questions using Rob Fitzpatrick's *The Mom Test*, so you get facts about what people actually did and paid for instead of polite compliments.

Covers the full loop: preparing a plan and one-page cheat sheet around your riskiest assumptions, fixing draft questions, rehearsing with the agent playing a polite customer (~10 exchanges with quoted feedback), debriefing call notes into facts, noise, and real commitments, and synthesizing a series into a clear call to continue, narrow the segment, or stop. For multi-interview series, it can maintain a folder (`plan.md`, `interviews/`, `synthesis.md`) after asking where to put it.

*Try:* "Prepare customer interview questions for this idea" · "Review my draft custdev questions" · "Debrief this customer call transcript" · "Play a polite customer so I can practice"

*Good to know:* Not for meeting minutes, surveys, prototype usability tests, or job interviews.

<a id="x9-explain-again"></a>
#### Explain Again · [`x9-explain-again`](skills/x9-explain-again/SKILL.md)

Helps when an agent returns a long, overly technical answer that's hard to follow. This skill takes the unclear part of the immediately previous answer and re-explains it in plain human language — using simpler wording, a concrete example, an analogy, or a causal breakdown — without creating files or derailing the thread.

*Try:* "I didn't get that, explain it another way" · "That second part about caching lost me — give me a concrete example"

*Good to know:* Works only on the immediately previous substantive answer in the current chat; not for new standalone topics or diagrams.

---

### Your notes, documents, and recordings

<a id="x9-video-transcripts"></a>
#### Video Transcripts · [`x9-video-transcripts`](skills/x9-video-transcripts/SKILL.md)

Transcribe a local recording or a folder offline. GigaAM v4 handles Russian and English together by default. The skill saves `.transcript.srt` subtitles and timestamped `.transcript.txt` files beside each recording. It leaves the originals and your own subtitles untouched and skips completed files on reruns.

Afterwards you can ask where a topic came up and get exact file paths and timestamps (search ignores case, treats `ё` as `е`, and matches inflected word forms). Honest limits: rare names, brands, and anglicisms carry most errors, and speech over loud music can drop out.

*Try:* "Transcribe all the videos in this folder with timestamps" · "Where in my recordings did I talk about pricing?"

*Good to know:* Local files only. The default needs `python3`, `ffmpeg`, `ffprobe`, [`transcribe-cli`](skills/x9-video-transcripts/references/models.md#engine-setup) and about 256 MB for GigaAM and Silero VAD. Other languages, automatic language detection and vocabulary prompts use `whisper-cli` (about 875 MB of models).

<a id="x9-video-edit"></a>
#### Video Edit · [`x9-video-edit`](skills/x9-video-edit/SKILL.md)

Turns a folder of phone clips, background music, and intro/outro slates into a finished horizontal 16:9 video without opening a video editor or uploading footage to the cloud. For editorial montages, the agent inspects the folder, reads cached word-timed transcripts and 3×2 contact sheets for event clips, and proposes a plain-language edit plan before rendering; narrow explicit requests (such as white-balance fixes or audio-only remixes) run directly and skip speech recognition when no speech cuts are needed.

It trims long pauses and speech mistakes while snapping cuts to quiet audio edges so word tails stay intact, optionally covers speech jump-cuts with B-roll while the voice continues underneath, fits vertical 9:16 clips onto a blurred background, balances white balance and color on request (with a side-by-side before/after preview), and mixes music loudly over events while smoothly ducking it under speech. Before handing over the result, it checks loudness by section, builds a frame sheet of every cut, and re-runs recognition around speech cuts.

*Try:* "Edit a testimonial video from this folder: intro, discharge clips with loud music, clean patient speech with quiet background music, and outro" · "Fix the white balance on the interview clip and make the music quieter under the voice"

*Good to know:* Local files only; originals are never modified (even if `--out` points at an input file). Needs `python3`, `ffmpeg`, `ffprobe`, and — for speech cuts or ASR checks — either `transcribe-cli` (GigaAM v4) or `whisper-cli`, reusing the shared model cache from [Video Transcripts](#x9-video-transcripts). Not for transcript-only work or Remotion/motion-graphics decks.

<a id="x9-personal-vault"></a>
#### Personal Vault · [`x9-personal-vault`](skills/x9-personal-vault/SKILL.md)

Sets up the foundation for a personal AI assistant. Instead of keeping separate scattered folders for personal projects, health, learning, travel, and notes — and opening a separate agent session in each one — this skill consolidates everything into one structured vault (working seamlessly with Obsidian and OKF metadata) and keeps that structure intact over time.

You open one agent in that single vault folder and talk to it without repeating your context: update an ongoing plan, log notes from an appointment, or pick up a topic from last week while the agent files and tracks everything cleanly. Before touching files during setup, it shows a full move plan, records an undo journal (verifying cross-device moves with SHA-256 checksums and using atomic renames on the same volume), and writes the daily rules into `AGENTS.md`. Also handles structural updates and read-only drift checks.

Ask the agent to “update my vault” to see proposed changes before it edits an existing setup. With daily memory enabled, the agent saves meaningful events in a monthly Chronicle and recalls them when useful. The agent opens new topics only on request. You can start today, import selected chats or an export, and review your notes on demand. A compatible scheduler can run weekly checks, close out each month and year, and flag unresolved profile questions once a quarter.

*Try:* "Organize my scattered notes folders into one personal vault" · "Add a new staged stream for videos to my vault" · "Check my vault for drift"

*Good to know:* Requires `python3` (the verified file-move script supports macOS and Linux only) and `x9-okf-docs`; optionally pairs with `x9-obsidian` and `x9-agent-instructions`.

<a id="x9-obsidian"></a>
#### Obsidian · [`x9-obsidian`](skills/x9-obsidian/SKILL.md)

Teaches the agent how to work with an Obsidian vault safely — finding notes across aliases and properties, making surgical edits without breaking wikilinks or frontmatter, renaming or moving notes while keeping links intact, and building or fixing `.base` views and `.canvas` scenes.

Audits stay read-only, reporting broken links, missing heading/block anchors, duplicate basenames, and invalid Bases or Canvas files separately from fixes. When the `obsidian` CLI is connected to the desktop app, link resolution and moves are app-verified; without it, filesystem-only edits still work and clearly note that Obsidian's live index wasn't checked.

*Try:* "Find broken links and missing headings in my Obsidian vault" · "Rename this note and keep all links working" · "Fix the filter in this .base view"

*Good to know:* Needs local access to your vault; optional `obsidian` CLI + Obsidian desktop app unlocks app-verified link resolution, moves, and Bases queries.

<a id="x9-okf-docs"></a>
#### OKF Docs · [`x9-okf-docs`](skills/x9-okf-docs/SKILL.md)

Adds and maintains compact [OKF](https://github.com/open-knowledge-format/open-knowledge-format) YAML metadata (`type`, `title`, `description`, `tags`) on Markdown documents. Once a repository or vault grows to hundreds of docs, manually finding and copying file paths before every prompt slows you down — with OKF metadata, you just ask the agent to find the relevant plan or note and it scans metadata in seconds without bloating context.

Adds metadata as documents are written, migrates folders with a dry-run preview and body-hash verification so prose never changes by a single byte (editing small git-tracked folders directly without extra ceremony), validates existing metadata, strips retired OKF fields on request, and updates the OKF rule block in `AGENTS.md` on adoption or explicit request (leaving instruction files like `AGENTS.md` and `CLAUDE.md` untouched).

*Try:* "Migrate this docs folder to OKF metadata without touching the text" · "Check OKF metadata across this repo" · "Remove retired OKF fields and add the OKF block to AGENTS.md"

*Good to know:* Scripts require `python3` 3.9+ and `ruby` with `Psych`; `x9-agent-instructions` is optional when updating the local `AGENTS.md` rule block alongside broader instruction edits.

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

Uses verified supplied coordinates first and geocodes missing public locations via Nominatim (with district boundaries and optional OSRM street routes, never sending private addresses to public geocoders), paired with clickable zone chips and detail cards and visually checked before delivery.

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

<a id="x9-optimize"></a>
#### Optimize · [`x9-optimize`](skills/x9-optimize/SKILL.md)

Ask why a page is slow or where the cloud budget goes for a diagnosis without code changes. Ask for a fix to get a before-and-after comparison under the same conditions.

For a repeatable local or staging benchmark, approve a budget once. The runner tests hypotheses, rolls back neutral or worse attempts and confirms the cumulative gain. For a live metric, the agent compares traffic windows across releases and hands off each change for implementation only after your approval. You can also ask for a single comparison after a deploy.

*Try:* "Why did checkout get slower?" · "Try different ways to shrink the bundle" · "Did the last deploy reduce cost per request?"

*Good to know:* Only the experiment runner needs `python3` 3.9+ and `git`. Live campaigns use `ce-bakeoff` or independent subagents when the solution space is open or high-risk, and allow direct implementation of approved changes. [Test Quality](#x9-test-quality) covers test suites and CI setup.

<a id="x9-hardening"></a>
#### Hardening · [`x9-hardening`](skills/x9-hardening/SKILL.md)

In T3 Code, ask several agents to look for failure cases across the repository, try independent improvements or build prototypes from the same brief. Review the proposed tasks before the agents start. You get one report with the evidence for each result.

*Try:* "Look for failure cases overnight without editing code" · "Build three prototypes for the same feature"

*Good to know:* `stress-test` leaves the code unchanged. The `improve` and `variants` modes isolate changes in Git worktrees. For a specific slowdown or metric, use [Optimize](#x9-optimize).

<a id="x9-test-quality"></a>
#### Test Quality · [`x9-test-quality`](skills/x9-test-quality/SKILL.md)

Coding agents — especially OpenAI models — tend to generate dozens of low-value tests for every small change, quickly burying a repository in duplicates and flakes. This skill keeps that in check during everyday coding by maintaining testing rules and notes in the repo and verifying new tests against real boundaries, mutations, and flake risks.

It also runs three deeper modes on any stack: auditing existing tests for junk and duplicates, auditing a project's whole testing and CI setup (with an optional `TESTING.md`), and systematically pruning one subsystem's test surface. High-impact policy changes (quarantining tests, changing retries/timeouts, altering required CI checks) wait for your approval one by one.

*Try:* "Review our test suite and flag junk or duplicate tests" · "Our tests are flaky and CI is too slow — audit our testing setup" · "Clean up the tests in the billing module"

*Good to know:* Optional `x9-agent-instructions` creates a missing `AGENTS.md` for audit notes. Not for simply running tests or debugging one failing test without changing the suite.

<a id="x9-appsec"></a>
#### AppSec · [`x9-appsec`](skills/x9-appsec/SKILL.md)

Security for your whole application — browser, API, workers, queues, data stores, dependencies, and deployment. Works like [Optimize](#x9-optimize), except instead of diagnosing slowness, you use it to catch vulnerabilities and data leaks before release, implement sensitive features safely, or fix an issue you already spotted.

Traces concrete trust boundaries from untrusted input to effect, separates confirmed evidence-backed findings (with impact, priority, and smallest fix) from unverified hypotheses, and never declares a deployed system "safe" from source alone. Active testing against a running service — even localhost or staging — always requires separate explicit authorization, and security notes are written only with your consent.

*Try:* "Check this repo for security vulnerabilities before release" · "Review this auth PR for security issues" · "Help me implement webhook signature verification safely"

*Good to know:* Optional `x9-agent-instructions` creates a missing `AGENTS.md` for audit notes.

---

### Understand and steer a project

<a id="x9-cto"></a>
#### CTO · [`x9-cto`](skills/x9-cto/SKILL.md)

Ask for a technical decision grounded in the repository. Before planning a larger initiative, keep a decision map of agreed choices, open questions and the next evidence to gather. Once you approve a complete plan, ask for a draft task graph showing dependencies, what can start now and which tasks cover each requirement. The full draft goes to a local Markdown file with a short summary in chat (or stays in chat if you ask for chat-only or read-only output).

To lead delivery, use `x9-cto auto`. The skill can also check an executor’s report against the diff, refocus drifting work, report progress (`x9-cto report`) or configure the CTO block in `AGENTS.md`.

*Try:* "Should we migrate the billing service?" · "Update our decision map before planning" · "Split this approved plan into tasks with dependencies"

*Good to know:* Mapping decisions and drafting tasks need no CTO setup and start no implementation. The `x9-cto auto` command requires Compound Engineering (`ce-plan`, `ce-work`, `ce-simplify-code`, `ce-code-review`). Independent reviews use subagents. The CTO uses [Tail Audit](#x9-tail-audit) to close autonomous delivery.

<a id="x9-tail-audit"></a>
#### Tail Audit · [`x9-tail-audit`](skills/x9-tail-audit/SKILL.md)

The agent says the job is done. Did it leave out a requirement? Fresh subagents check the actual result against your request, corrections and the plan you approved without seeing the builder’s report. This works for code, documents, answers in chat and deployed services, where the live result is checked too.

The main chat fixes confirmed gaps and blocking regressions within the agreed scope, then gets an independent check of the changes. You see what passed, what changed, which models checked it and what remains unproven.

*Try:* "Run a tail audit" · "Check whether the finished report actually answers all my questions, without making changes"

*Good to know:* A tail audit includes local fixes by default. Ask for a report only to leave the work untouched. Without a fresh subagent, the result is `NOT_PROVEN`.

<a id="x9-project-health"></a>
#### Project Health · [`x9-project-health`](skills/x9-project-health/SKILL.md)

A checkup examines the codebase, development process and running service — answering quick checks directly in chat and scaling up to a deeper cross-model review or a two-week re-measure when needed. You approve the improvement program before any handoff.

For architecture alone, name a repository or subsystem. Focused questions get a concise review in chat or Markdown; full comparisons map dependencies, compare design options and write a self-contained HTML report with inline SVG or Mermaid diagrams. It skips live checks and leaves product code alone.

Ask what you can remove to get a list of unused files, exports, dependencies, retired scripts and duplicate code. The audit leaves the repository untouched. You can ask the agent to set CI limits without deleting anything, or to clean up a specific area in small steps, verify behavior and tighten the limits as it goes.

*Try:* "Check project health" · "Compare ways to split billing" · "What can we remove?" · "Remove dead code in billing" · "Stop the dead-code count from growing in CI" · "Repeat our last health measurements"

*Good to know:* Full cross-model checkups use `ce-bakeoff` and native subagents. Standalone HTML architecture reports require `python3` and `x9-diagrams`.

<a id="x9-web-stack"></a>
#### Web Stack · [`x9-web-stack`](skills/x9-web-stack/SKILL.md)

Built so you don't have to copy boilerplate and rules between projects on the same stack. Scaffolds a modular TypeScript web app on Bun, React, Hono, and PostgreSQL (with Drizzle, TanStack, Tailwind 4 + shadcn/ui, Biome, knip, Vitest, and linter-enforced module boundaries), audits structure and engineering rules on any existing web project regardless of stack (read-only first pass), or writes and refreshes the development-rules block in `AGENTS.md`.

*Try:* "Bootstrap a new TypeScript web app on the x9 stack" · "Audit this existing web project's structure and rules" · "Add the web-stack rules block to AGENTS.md"

*Good to know:* Bootstrapping a new project requires `python3`, `bun` 1.5+, `node` (LTS for Vitest), `git`, and `docker` (dev DB and container builds). The optional `x9-agent-instructions` skill helps with repository files and the rules block.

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

Write a prompt for another agent, review a task brief or sync shared rules across your personal instruction files. Asking for a prompt leaves the task itself untouched.

For repository files, the agent checks the actual commands, manifests and CI. It can create or update `AGENTS.md`, normalize `CLAUDE.md` to `@AGENTS.md`, refresh portable rule blocks while preserving local rules, or write a README for people. An audit alone returns findings without edits.

*Try:* "Write a handoff prompt" · "Audit our AGENTS.md against CI" · "Update the setup steps in README.md"

*Good to know:* The bundled `python3` scripts check global instructions and repository rule blocks. To package a workflow, use [Skill Creator](#x9-skill-creator).

<details>
<summary>Sources the method is based on</summary>

- [Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)
- [Prompting Claude Fable 5.2](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2)
- [Prompting Claude Opus 5.6](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6)
- [The new rules of context engineering for Claude 5 generation models](https://claude.com/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models)
- [Using GPT-6.3](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra)

</details>

<a id="x9-skill-creator"></a>
#### Skill Creator · [`x9-skill-creator`](skills/x9-skill-creator/SKILL.md)

The skill used to build every skill in this repository. Where [Agent Instructions](#x9-agent-instructions) handles individual prompts and rules, this skill packages whole multi-part workflows into proper Agent Skills following model-maker and harness conventions — even if you've never written a skill before. Builds new skills, fixes existing ones, runs single or batch read-only audits across portable, Claude Code, and Codex formats, and separates static structural checks from optional clean-context behavioral evals.

*Try:* "Turn this recurring process into a portable Agent Skill" · "Audit this skill for trigger overlap and bloat" · "Batch-audit all skills in ./skills"

*Good to know:* Requires `python3`, either `ruby` with `Psych` or `PyYAML` (for strict YAML validation), and `x9-agent-instructions` (for instruction review).

---

## Compatibility

The skills follow the open Agent Skills format and are checked in OpenCode, Claude Code, and Codex. Skills with runtime, model, or platform restrictions state them directly:

- `x9-codex-imagegen` — agents other than Codex (inside Codex, use its built-in `imagegen`).
- `x9-hardening` — T3 Code only (requires T3 Code orchestration tools, plus Git for `improve` and `variants` worktree modes).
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
