# Research delivery and update modes

Use this guide when a request may create, save, or update research files, or verify a supplied external report. Keep format intent separate from topic: HTML mentioned as a subject is not an HTML-output request. Root classifies the mode here and owns all Markdown discovery and writes; when HTML is in scope, Writer reads the saved `.md` file from disk and builds only `<same-basename>.html` per [orchestration.md](orchestration.md) and [html-reports.md](html-reports.md).

## Decision table

Classify semantic intent, not one exact phrase.

| User intent | Markdown | HTML | Research action |
|---|---:|---:|---|
| «сделай ресерч», «изучи тему», "research this" | no | no | Research and answer in chat |
| «сохрани ресерч», «создай ресерч в папке», "save this research" | create or update | no | Research, then persist the Markdown file |
| «сделай ресерч + html», «сохрани ресерч как HTML» | create or update | create or update | Research, persist Markdown, then build HTML from it |
| «добавь HTML к этому ресерчу» | keep current | create | Build HTML from current Markdown |
| «обнови HTML-версию», «пересобери отчёт» | keep current | update | Rebuild presentation only; state Markdown freshness date |
| «обнови ресерч» | update | update only if already present | Re-research evidence and sync existing representations |
| «обнови ресерч + HTML» | update | create or update | Re-research evidence and ensure both formats exist |
| «обнови только Markdown», «HTML не трогай» | update | leave unchanged | Re-research, warn that existing HTML may now be stale |
| «проверь этот отчёт», «сохрани/переделай в HTML этот ресерч» (supplied external report) | if save or HTML requested | if HTML requested | Treat report as unverified secondary input; verify load-bearing claims against primary sources first |

«Создай ресерч» without a folder, file, save, update, or output-format cue stays chat-only when context does not make persistence explicit.

## Resolve the research area

Resolve the destination in order:

1. an explicit file path, basename, or currently referenced research file;
2. the current conversation's clearly identified research pair;
3. OKF frontmatter in curated Markdown (only in OKF-enabled repos/vaults);
4. folder names, entry-point headings, and close terms in existing research folders (e.g., `docs/research/`);
5. a new descriptive file (or dated dossier folder in OKF repos, unless local vault/repository naming rules specify otherwise) when no existing area fits.

One clear match authorizes proceeding. Multiple plausible matches require one short choice from the user. No match on an update request never authorizes creating a new file: report `NOT_FOUND` and ask whether to create it.

### OKF vs non-OKF workspaces

Apply OKF discovery, dossier entry points, local index/log updates, and `x9-okf-docs` validation **only** in OKF-enabled repositories or vaults where `x9-okf-docs` is installed. In non-OKF workspaces (or when the user gives an explicit plain path like `notes/esim.md` outside an OKF tree), write or update plain Markdown directly without creating OKF dossier folders or forcing `x9-okf-docs`.

When operating inside an OKF repository:

- Read complete YAML frontmatter of candidate curated Markdown files, prioritizing `title`, `description`, `tags`, `type`, and local extensions (an exact path/basename beats semantic match; frontmatter beats body mentions; a broad dossier match selects the folder, not an existing note).
- Follow local `type` values without inventing types or rewriting valid metadata for style; keep headers valid through `x9-okf-docs` (do not duplicate its field rules here). If `x9-okf-docs` is unavailable in an OKF repo, still deliver verified conclusions and explicitly name the skipped OKF validation.

## Create durable research

Before writing, check repository or vault naming conventions (local naming rules always win over defaults) and whether an existing file already covers the same question (update it instead of duplicating). Otherwise, for a new question, use a stable kebab-case basename (inside the resolved dossier folder with its OKF entry point when in an OKF repo).

Preserve the information needed to continue in Markdown:

- question, scope, status, and freshness date;
- current conclusion and calibrated confidence;
- claim evidence with opened source URLs, dates, units, and conditions (plus disconfirming searches, conflicts, and Verifier disposition when contested, high-stakes, or formally verified);
- open questions and next useful retrieval step.

Strip non-load-bearing auth/session/signature query tokens and redact accidental secrets per `SKILL.md` before writing. When HTML is requested, dispatch Writer (or build inline when no subagents exist) to create `<same-basename>.html` from the saved `.md` file per [html-reports.md](html-reports.md).

## Update existing research

«Обнови ресерч» refreshes underlying evidence, not merely prose.

1. Resolve one existing Markdown target (if a broad dossier entry point contains multiple notes, identify the specific question from context or ask once).
2. Read the full `.md` file, related index/log (if any), and note whether a same-basename `.html` exists.
3. Re-open volatile or load-bearing sources and search for changed or disconfirming evidence. Classify every re-checked load-bearing claim as:
   - `Current` — verified anew with updated access date (never mark `Current` without re-checking);
   - `Changed` — superseded, with new value and source;
   - `Unverifiable` — prior source gone or no current confirmation (soften or remove);
   - `Overclaimed` — prior version lacked sufficient backing (narrow to supported scope or remove).
4. Update the `.md` conclusion, evidence, freshness date, and metadata (via `x9-okf-docs` in OKF repos), and record material changes in a short `## Update log` / `## История обновлений` section (superseded URLs in that log are excluded from required active HTML links).
5. If same-basename `.html` already exists and was not excluded («только Markdown», «HTML не трогай»), rebuild it from the updated `.md` file per [html-reports.md](html-reports.md); if excluded, leave HTML untouched and warn it may be stale. If HTML does not exist and was not requested, stop after Markdown.

## Update only the HTML presentation

- Require a current Markdown work file as the evidence base; if only a legacy HTML file exists with no Markdown basis, do not invent evidence — ask whether to reconstruct Markdown from fresh research.
- Do not browse for new facts or change Markdown claims to fit layout.
- Rebuild `<same-basename>.html` per [html-reports.md](html-reports.md) and state the Markdown freshness date explicitly so presentation work is not mistaken for refreshed research.

## Process an external research report

When the user supplies a finished external report (external Deep Research export, consultant PDF, third-party write-up) to fact-check, save, or convert to HTML:

- Treat it as unverified secondary input (merely summarizing a supplied document is out of scope).
- Extract its load-bearing claims and verify cited primary sources (flag dead links, citation mismatches, stale figures, and unsupported leaps; a matching citation proves attribution, not truth when the cited source is itself secondary).
- Deliver the requested chat answer, Markdown file, or HTML report from verified evidence, reporting premise-breaking errors before minor errata and distinguishing misleading framing from false claims.

## Authority and ambiguity

- Chat-only research never creates local files; save/folder/update wording authorizes necessary local Markdown (and OKF index/log) edits; HTML wording additionally authorizes `<same-basename>.html`.
- None of these modes authorize publishing, uploading, sending, or unrelated repository edits. Preserve user-authored files and inspect before overwriting.
- Surface explicit conflicts with repository rules instead of silently violating either contract. Stop without writing and ask one short question whenever destination or update target remains ambiguous.
