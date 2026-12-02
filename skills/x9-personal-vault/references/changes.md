# Change and check a vault

Every change keeps the block, the folders, the templates, and the how-to note describing the same vault. A request that names the change and leaves no real choice, such as "add a Recipes group", authorizes it. When the shape is still open (a new topic or part of an existing one, name, stages, what moves), propose it and wait.

## Change the structure

- **New `area` value:** add it to the block's list and set it on the topics the user named.
- **New stream:** the folder inside its topic and a template in `<System>/<Templates>/` with `stage` and the ordered stage list; add it to the block's stream list and, with Obsidian, a board view grouped by `stage`.
- **Rename a topic, stream, or `area` value:** move through `x9-obsidian` when Obsidian is in use, so links update; update `aliases` on renamed READMEs, `area` on the affected topics, pointers in `memory/`, the block, and the how-to note.
- **Merge or remove:** move the contents to their new place first; before removing the old folder, search `memory/USER.md`, `memory/MEMORY.md`, and other topics' `README.md` and notes (skipping off-limits paths) for references to the old path and update them; an emptied folder is removed only after the user confirms it.
- **Bring in another folder:** inspect it and apply a manifest as in [setup](setup.md#plan).
- **Change the vault's rules:** rewrite only the content between the block's markers, then the templates and the how-to note to match.

Record the change in the `log.md` of each touched topic.

## Check

Read-only. Start with the deterministic helper to collect mechanical drift without guessing:

```bash
python3 <skill-directory>/scripts/inspect_vault.py check <vault>
```

Skip any private off-limits paths declared in `AGENTS.md`. Combine the script output with judgment checks (`x9-okf-docs` validation, suspected repeat topics, `memory/` fact duplication or preference conflicts, and block template drift). Group findings into two tiers with counts — **Rule drift** and **Hygiene / review** — with the path and fix for each, flagging uncertain guesses so the user can approve a tier or veto individual items:

**Rule drift:**

- streams that exist as folders but are missing from the block, or named in the block but missing;
- topics without a `README.md`, with an `area` outside the block's list, an unknown `state`, or `active`/`waiting` without a concrete `step` (including unfilled placeholders), and entry READMEs whose `aliases` does not hold their folder's name;
- stream items whose `stage` is not in their template's list;
- topic or stream item folders named with a date, a transliterated slug, or a character the [block template](agents-block.md#template) avoids;
- parallel copies of one note, such as `<note>-codex.md` or backup files;
- folders or notes in the vault root outside the model;
- `log.md` files with properties, and notes that fail `x9-okf-docs` validation outside the exclusions;
- `memory/USER.md` or `memory/MEMORY.md` pointers to missing or renamed topics/files, facts duplicated from a topic note, `USER.md` facts contradicted by a newer topic note or `log.md` entry, or preferences conflicting with the vault block;
- a block that differs from [the template](agents-block.md#template) in more than its filled slots, or a parent folder that starts the agent without the pointer.

**Hygiene / review:**

- topics that repeat one matter instead of being episodes of one topic;
- topic `README.md` layout drift: episodes or subfolders missing from their topic's `README.md`, or entries listed there whose folder no longer exists (structural index only; general wikilink audits belong to `x9-obsidian`);
- stalled `active` or `waiting` topics (and non-terminal stream items) with no updates in `log.md` or topic files for about 1–2 months, suggesting a refreshed `step`, `state: later`, or `state: done`;
- crowded topic roots and inbox notes older than about a month;
- external links that are unreachable, reported as disconnected rather than broken.

Report any check that could not run (for example, `x9-okf-docs` validation when its checker is unavailable, or contents behind a disconnected external link) explicitly as `not checked` with the reason; never omit it as passing. Optional layers not enabled in the vault (Obsidian views, Git, parent pointer) are not drift.

Apply only the fixes the user selects, then rerun the helper read-only and report which selected mechanical findings cleared; for judgment fixes, show the changed lines.

## Done

- Change: the diff touches only the paths in the agreed change, and the [block's Done](agents-block.md#done) holds.
- Check: every finding names a path and a fix, unrunnable checks are listed as `not checked`, nothing changed before the user's selection, and when fixes were applied, the rerun confirms the selected mechanical findings cleared.
