# The OKF block in AGENTS.md

The block gives every agent in the repository the same OKF rules, word for word, so documentation stays consistent whether or not this skill is invoked. This skill owns the content between the markers; preserve unrelated repository instructions.

## Template

Copy the shared part exactly. Fill only the Local part, and drop a Local line with nothing to say.

```markdown
<!-- x9-okf-docs:start -->
## Document metadata (OKF)

Markdown documents in scope start with a YAML header so an agent can pick the right document without opening it. Local rules take precedence over the shared rules. Edit only the Local part; the rest is replaced when the x9-okf-docs template changes.

- The header holds four required fields: `type` (a value from Local), `title`, `description` (one plain-text line, ≤200 chars: what the document holds and what it is for, without restating `title`), and `tags` (1–5 unique English kebab-case tags containing letters, reuse existing repository tags before minting synonyms). Quote string values.
- Write the header when you create a document. After a substantive edit, verify `description`, `title`, and `tags` against the current body and update any field that drifted.
- On substantive edits, add a missing header and delete the retired fields `generated`, `timestamp`, `verified`, `status`, `stale_after`, `sources`, `usage_window`, `resource`, and `superseded_by` unless kept locally. Preserve all other fields. Leave documents you are not working on as they are: a repository-wide pass runs only on request, through `x9-okf-docs`.
- Reading, fixing links, and formatting never change a header.
- Use `.x9-okf.json` for scope. Defaults skip links, hidden entries, README, raw material, archives, dependency and build folders. Never add document headers to `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `index.md` or `log.md`. Preserve bundle metadata in root `index.md`. A `log.md` uses `## YYYY-MM-DD` headings (optional summary after the date), newest first.
- After writing a header, run the `x9-okf-docs` check when that skill is available.

### Local

- `type` values: <the list, or where it lives, such as each area's README>.
- Language of `title` and `description`: <language>.
- <fields this repository keeps or owns, such as OKF `status` (`draft`, `stable`, `deprecated`) or its own fields (`x-<producer>-<name>` avoids future OKF collisions); an own field never reuses an OKF field name>
- <files another tool owns, excluded in `.x9-okf.json`, such as Compound Engineering plans and brainstorms>
- <another local convention about these documents, such as which folders keep a log.md>
<!-- x9-okf-docs:end -->
```

The scope itself lives only in `.x9-okf.json` (see [the contract](../SKILL.md#files-and-policy)), because the scripts read it there.

## Writing and updating

Install or refresh only during adoption or an explicit block task. Report noticed drift during ordinary edits without changing instructions.

- **Block present.** If its shared part differs from the template, replace the shared part and keep Local unchanged. Otherwise leave it.
- **An older OKF section outside the markers.** Show the exact migration and replace only with approval. Move its folder scope and exemptions into `.x9-okf.json`, and its local conventions about these documents into Local. Rules about other workflows stay where they are, outside the block.
- **Fields and files with another owner.** Before writing Local, look at the headers in scope. A retired OKF field the repository still relies on, such as `status` marking deprecated decisions, is kept through a Local line and `keep_fields`. A tool that writes its own header with OKF field names, such as Compound Engineering with `type: feat`, owns those files: exclude their folders or files in `.x9-okf.json` and name the tool in Local.
- **Nothing about OKF.** Propose the block and install it only after the user agrees; an explicit request to adopt OKF or to put the block into `AGENTS.md` is that agreement. Once agreed, insert the block after the repository's own rules, among the other skills' marked blocks. With no `AGENTS.md`, create one holding a one-line title and the block, plus a `CLAUDE.md` containing `@AGENTS.md` when none exists.
- **`CLAUDE.md` that does not import `AGENTS.md`.** Claude Code does not load the block from `AGENTS.md`. Say so, offer to add `@AGENTS.md` to that `CLAUDE.md`, and do not report the block as in force until it does. A `CLAUDE.md` symlink resolving to `AGENTS.md` already loads the block; never write through it.
- **The repository says it does not use OKF.** Change nothing and stop; that decision is the user's.

Never change text between another skill's markers. A rule outside the block that conflicts with one inside is the user's decision: report it and keep both until they choose.

## Done

The shared part matches the template exactly, `CLAUDE.md` imports or symlinks to `AGENTS.md` or the gap was reported, every Local line states a fact of this repository, `.x9-okf.json` holds the scope the old section described, and no other repository instruction text changed beyond the replaced OKF section, the agreed insertion point, or creation of the missing `AGENTS.md` and `CLAUDE.md` specified above.
