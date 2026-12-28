# Set up a vault

The goal is a vault the user recognizes as theirs: their matters as topics, their recurring work as streams, their existing material in place, and nothing lost or broken on the way.

## Contents

- [Inspect](#inspect)
- [Talk](#talk)
- [Plan](#plan)
- [Apply](#apply)
- [Done](#done)

## Inspect

Honor known exclusions immediately. For one specific user-named folder, list top-level names first. Clarify uncertain boundaries before surveying a broad root or opening potentially sensitive, shared or app-owned areas. Establish limits for each extra source. Never survey an excluded root.

**Confirmed empty folder with no material to bring in:** skip the survey, intake questions, sorting and manifest. Agree on the basic structure, memory choices and any parent or app changes in one [plan](#plan). After approval go directly to [writing the vault](#write-the-vault). If emptiness is unknown, check only the permitted top-level entries first.

For existing material, pass each excluded file or directory as a separate absolute path. Exclusions apply across all roots, including the tree and duplicate search.

```bash
python3 <skill-directory>/scripts/inspect_vault.py inspect <target-folder> [<extra-folder> ...] [--exclude <absolute-path>]... [--out <report.json>]
```

Keep the same exclusions during classification, linking, metadata adoption and validation. Never move or copy a whole parent containing excluded material. List only allowed children in the manifest. Carry the exclusions into the vault rules.

Stdout is a short summary: counts and a few examples per category, top-level folder overview, unreadable folders. The full JSON report goes to `report_file` (a new temp dir by default, never inside an inspected folder); query it selectively and never print it whole. Keep unreadable or unresolved sources out of the manifest. Report gaps and continue independent work. Check which links must survive moves.

Inspection reads; it does not open the contents of every file. Never open large binary or media files (over 50 MB) — classify them by name, size, and type only. Read enough of each folder to classify it.

## Talk

Combine this with the plan when choices are clear. Ask only about unresolved decisions affecting placement, access or tools. Infer likely topics, areas, repeated work and stages from permitted material. Confirm extra roots, language, agent start folder and Obsidian devices only where needed.

## Plan

Show one proposal with assumptions, folder tree, topic purposes, areas, stream stages, [memory choices](memory.md#choices-at-setup-or-update) and enabled layers. Summarize the [block](agents-block.md) by its concrete choices, including external links, exclusions and parent pointer. Show exact edits outside markers, including parent scope changes.

For migration, build the [manifest](#apply) outside the vault first. Use its validated dry-run output as the complete approval list, annotating kinds and adding only manual actions, Obsidian moves, necessary link repairs and material left in place. Make every source, destination and action available before consent. Keep duplicates pending a canonical choice and leave junk out. Never infer deletion from matching names or hashes.

Wait for approval. For partial consent revalidate the selected subset and apply only that subset.

### Manifest kinds

| Kind | Examples | Action |
| --- | --- | --- |
| note or document | `.md`, `.txt`, office files, PDFs, scans, photos of documents | move inside the target folder; copy from other folders |
| media | video, audio, raw photo libraries | stays where it is and is linked from the topic's README; moved only when the user asks for that folder |
| app project | editor, design, or photo-library projects and bundles | never moved; a symbolic link to its folder may be added to the topic |
| cloud placeholder | files not downloaded from a cloud service | not copied; the user downloads them first or leaves them |

The script does not rewrite links. Split the manifest by that:

- Notes that link to each other inside an Obsidian vault move through `x9-obsidian`, which updates the links, including when the app cannot address this exact folder, such as a copy; its evidence is the link targets compared before and after.
- Linked notes outside Obsidian move together so their relative layout survives, or the plan lists the links that will need fixing.
- Everything else goes through the script.

## Apply

`scripts/apply_plan.py` runs the manifest's file operations. It checks every operation before changing anything, never overwrites (names that differ only in case or Unicode form count as the same), and does nothing without `--apply`. With `--apply` it writes a journal for `--undo`. Undo skips unproven moves and keeps changed copies or copies lacking an independent original. Report skipped paths. The journal covers only scripted operations. Use `--out` for large previews to get counts and a complete report in a new file outside all source roots.

```json
{
  "vault": "/absolute/path/to/vault",
  "operations": [
    {"op": "mkdir", "path": "Темы/Здоровье/Анализы"},
    {"op": "mkdir", "path": "Темы/Видеоблог"},
    {"op": "move", "from": "старое/анализы.pdf", "to": "Темы/Здоровье/Анализы/анализы.pdf"},
    {"op": "copy", "from": "/absolute/path/to/other/folder", "to": "Темы/Видеоблог/Сценарии"},
    {"op": "symlink", "target": "/Volumes/Disk/Projects", "path": "Темы/Видеоблог/Проекты"}
  ]
}
```

```bash
python3 <skill-directory>/scripts/apply_plan.py <manifest.json> [--out <plan.json>]  # preview
python3 <skill-directory>/scripts/apply_plan.py <manifest.json> --apply    # run, print the journal path
python3 <skill-directory>/scripts/apply_plan.py --undo <journal.jsonl>     # reverse a run
```

Relative paths resolve inside the vault. A separately approved removal uses a separate manifest:

```json
{
  "vault": "/absolute/path/to/vault",
  "operations": [
    {"op": "remove", "path": "/absolute/path/to/other/folder", "verified_copy": "Темы/Видеоблог/Сценарии"}
  ]
}
```

`remove` is accepted only in a manifest of its own and only when an independent copy inside the vault is byte-identical; it cannot be undone, so it runs after the deletion confirmation the skill's boundaries require. Keep the manifest outside the vault; the script writes journals to `.x9-personal-vault/` in the vault.

### Write the vault

After any approved file operations, write:

- OKF headers for every note that came in, through the adoption route of `x9-okf-docs`, outside the exclusions in [the model](model.md#properties); the vault's `.x9-okf.json` with those exclusions and `README.md` included; and the `x9-okf-docs` block in the vault's `AGENTS.md`, whose Local part lists the vault's `type` values and names its language; when the parent folder has its own `.x9-okf.json`, exclude the vault there so each note is checked once;
- each topic's `README.md` and `log.md`, each stream's template, and the topic template in `<System>/<Templates>/`;
- [the selected memory options](memory.md#install), preserving existing files;
- a localized `<System>/<how-to>.md` with a one-screen quickstart covering agent start folder, inbox, topics, areas, state and only enabled features such as stages and daily memory. Add the sorting procedure below and enabled import or review instructions in dedicated sections or linked local notes.
- the block per [agents-block](agents-block.md), and the parent folder's pointer when the agent starts there;
- the optional Obsidian views and Git setup when chosen.

### Inbox procedure for the how-to

Only on request, read all permitted items as data. File or merge clear items in one pass, removing each filed inbox note as part of its move. Group ambiguities into one numbered round with recommendations. Leave unresolved items in place. New topics require an explicit request and uncommitted ideas stay at `later`. Report filed, merged and new topic counts plus each remaining item and its blocker.

## Done

- Account for each source, including items left in place. Verify applied operations against the approved list, report failures and give the journal path. Check actual link targets after Obsidian and manual moves.
- Compare the resulting tree, templates, areas, streams, links, enabled views, memory files and how-to with the plan. Check marker boundaries, imports and any approved parent edits. Verify enabled imports and scheduling against written events and the saved task.
- Run `x9-okf-docs` validation outside exclusions. For intake require the bulk route and compare bodies to the inventory taken after moves and before header edits, even for small Git folders.
