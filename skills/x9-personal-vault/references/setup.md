# Set up a vault

The goal is a vault the user recognizes as theirs: their matters as topics, their recurring work as streams, their existing material in place, and nothing lost or broken on the way.

## Contents

- [Inspect](#inspect)
- [Talk](#talk)
- [Plan](#plan)
- [Apply](#apply)
- [Done](#done)

## Inspect

Establish the allowed roots and exclusions before inspecting contents. Use known boundaries first. If unclear, ask which folders or files are shared, app-owned or private and must stay out. Apply this to each extra source too. Never survey an excluded root.

**Confirmed empty folder with no material to bring in:** skip the survey, intake questions, sorting and manifest. Agree on the basic structure, memory choices and any parent or app changes in one [plan](#plan). After approval go directly to [writing the vault](#write-the-vault). If emptiness is unknown, check only the permitted top-level entries first.

For existing material, pass each excluded file or directory as a separate absolute path. Exclusions apply across all roots, including the tree and duplicate search.

```bash
python3 <skill-directory>/scripts/inspect_vault.py inspect <target-folder> [<extra-folder> ...] [--exclude <absolute-path>]... [--out <report.json>]
```

Keep the same exclusions during classification, linking, metadata adoption and validation. Never move or copy a whole parent containing excluded material. List only allowed children in the manifest. Carry the exclusions into the vault rules.

Stdout is a short summary: counts and a few examples per category, top-level folder overview, unreadable folders. The full JSON report goes to `report_file` (a new temp dir by default, never inside an inspected folder); query it selectively and never print it whole. Resolve unreadable folders before planning, and check links between notes and material that must not be moved (see the manifest kinds below).

Inspection reads; it does not open the contents of every file. Never open large binary or media files (over 50 MB) — classify them by name, size, and type only. Read enough of each folder to classify it.

## Talk

Ask only what inspection could not answer, offering your best reading of the folder for the user to confirm or correct. Cover:

- what keeps accumulating in their life and what they are working through right now: the topics;
- how they would group those topics: the `area` values, a handful at most;
- what they produce again and again in the same shape, and the stages each item goes through: the candidate streams;
- other folders anywhere else that belong in this vault, by path; apply the [same access limits](#inspect) before surveying each one;
- what lives on external disks or in cloud folders and should stay there;
- whether they use Obsidian, and on which devices;
- where they start the agent: in this folder, or in a parent folder that also holds other material;
- the language for folder names when it is not obvious from the conversation.

Several answers can come from one message. Stop asking once the plan can be written; a missing detail with a reasonable default becomes a stated assumption in the plan.

## Plan

Present one plan in the conversation, omitting inapplicable items:

- the folder tree with agreed topics and streams, and the `area` values;
- [personal memory](memory.md#choices-at-setup-or-update), including the choice to start today;
- for each long-lived topic, what its README will say it holds and how it is laid out; for each stream, its stages;
- for a folder that already has its own structure, how each existing folder maps onto the model, including renames of topic folders whose names carry a date or a slug;
- a manifest table: source, destination, kind, action;
- duplicate groups found during inspection (proposing one canonical copy and leaving extras in place or flagging them for separate user-confirmed removal, never auto-deleting) and temp/lock junk excluded from the manifest;
- what stays where it is and is linked instead;
- the optional layers chosen (Obsidian views, Git), the block that will be written, and every edit outside the vault: the parent folder's pointer and its `.x9-okf.json` exclusion;
- assumptions the user should correct.

An approval of part of the plan applies only that part.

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

`scripts/apply_plan.py` runs the manifest's file operations. It checks every operation before changing anything, never overwrites (names that differ only in case or Unicode form count as the same), and does nothing without `--apply`. With `--apply` it writes a journal for `--undo`. Undo keeps any copy that changed since the run; give those paths to the user.

```json
{
  "vault": "/absolute/path/to/vault",
  "operations": [
    {"op": "mkdir", "path": "Темы/Здоровье/Визиты"},
    {"op": "mkdir", "path": "Темы/Здоровье/Анализы"},
    {"op": "mkdir", "path": "Темы/Видеоблог"},
    {"op": "move", "from": "старое/анализы.pdf", "to": "Темы/Здоровье/Анализы/анализы.pdf"},
    {"op": "copy", "from": "/absolute/path/to/other/folder", "to": "Темы/Видеоблог/Сценарии"},
    {"op": "symlink", "target": "/Volumes/Disk/Projects", "path": "Темы/Видеоблог/Проекты"}
  ]
}
```

```bash
python3 <skill-directory>/scripts/apply_plan.py <manifest.json>            # report only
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
- the how-to note in `<System>/`, one screen in the user's language: where to open the agent; drop notes and files into the inbox and ask the agent to sort it; the agent itself never writes there; when to ask for a new topic, how topics are grouped by `area` and how to use streams; how to change a topic's `state` or an item's `stage`;
- the block per [agents-block](agents-block.md), and the parent folder's pointer when the agent starts there;
- the optional Obsidian views and Git setup when chosen.

## Done

- [Memory checks](memory.md#done) pass for the agreed options.
- When a manifest was needed, the script's report shows every scripted operation applied and verified, with no failures, and its journal path is given to the user; moves made through `x9-obsidian` have their link check.
- Every source in the manifest is accounted for: moved, copied, linked, or listed as left in place.
- The tree matches the approved plan, `x9-okf-docs` validation passes outside the exclusions with the pre-edit body inventory, and the [block's Done](agents-block.md#done) holds.
