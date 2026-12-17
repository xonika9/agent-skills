# Change and check a vault

Every change keeps the block, the folders, the templates, and the how-to note describing the same vault. A request that names the change and leaves no real choice, such as "add a Recipes group", authorizes it. When the shape is still open (a new topic or part of an existing one, name, stages, what moves), propose it and wait.

## Change the structure

- **New `area` value:** add it to the block's list and set it on the topics the user named.
- **New stream:** the folder inside its topic and a template in `<System>/<Templates>/` with `stage` and the ordered stage list; add it to the block's stream list and, with Obsidian, a board view grouped by `stage`.
- **Rename a topic, stream, or `area` value:** move through `x9-obsidian` when Obsidian is in use, so links update; update `aliases` on renamed READMEs, `area` on the affected topics, pointers in `memory/`, the block, and the how-to note.
- **Merge or remove:** move the contents to their new place first; before removing the old folder, search `memory/USER.md`, `memory/MEMORY.md`, and other topics' `README.md` and notes (skipping off-limits paths) for references to the old path and update them; an emptied folder is removed only after the user confirms it.
- **Bring in another folder:** establish [access limits before inspection](setup.md#inspect) and use the [setup manifest](setup.md#plan).
- **Change the vault's rules:** merge the agreed edits inside the markers, then align the affected templates and how-to note. For a general upgrade or memory change use [the update path](memory.md#update-an-existing-vault).

Record the change in the `log.md` of each touched topic.

## Check

Read-only. Start with the deterministic helper to collect mechanical drift without guessing:

```bash
python3 <skill-directory>/scripts/inspect_vault.py check <vault>
```

Skip any private off-limits paths declared in `AGENTS.md`. Merge the script's `rule_drift`, `hygiene`, and `not_checked` output with the judgment checks below. Group all findings into two tiers with counts — **Rule drift** and **Hygiene / review** — with the path and fix for each, flagging uncertain guesses so the user can approve a tier or veto individual items.

**Rule drift (judgment):**

- stream folders not declared in the block;
- topic or stream item folders named with a transliterated slug;
- notes that fail `x9-okf-docs` validation outside the exclusions;
- `memory/` facts duplicated from a topic note, `USER.md` facts contradicted by a newer topic note or `log.md` entry, or preferences conflicting with the vault block;
- conflicts between installed rules, the chosen memory mode and the how-to note, including a missing parent trigger. Compare with [the template](agents-block.md#template) while respecting local choices. Manual memory, older installations and disabled options do not require an upgrade during a check.

**Hygiene / review (judgment):**

- topics that repeat one matter instead of being episodes of one topic;
- entries listed in a topic's `README.md` whose folder no longer exists (structural index only; general wikilink audits belong to `x9-obsidian`);
- stalled non-terminal stream items with no updates for about 1–2 months.

Report any check that could not run (for example, `x9-okf-docs` validation when its checker is unavailable, or contents behind a disconnected external link) explicitly as `not checked` with the reason; never omit it as passing. Optional layers not enabled in the vault (Obsidian views, Git, parent pointer) are not drift.

Apply only the fixes the user selects, then rerun the helper read-only and report which selected mechanical findings cleared; for judgment fixes, show the changed lines.

## Done

- Change: the diff touches only the paths in the agreed change, and the [block's Done](agents-block.md#done) holds.
- Check: every finding names a path and a fix, unrunnable checks are listed as `not checked`, nothing changed before the user's selection, and when fixes were applied, the rerun confirms the selected mechanical findings cleared.
