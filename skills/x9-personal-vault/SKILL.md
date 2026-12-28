---
name: x9-personal-vault
description: Set up, update, check, or reorganize a personal vault, memory, Chronicle, and streams («обнови хранилище», «проверь хранилище»). Not Obsidian links/Bases/Canvas (x9-obsidian).
---

# Personal vault

The scripts support macOS and Linux.

It turns a folder, plus any other folders the user names, into a personal vault built on [the vault model](references/model.md), and leaves the daily rules inside the vault. Ordinary agent sessions then keep the vault in order without this skill; use the skill again for updates, checks or structural changes.

## Select the action

Resolve the vault first. A parent block pointing to a child vault is a signpost. Follow it and read the child's rules. If the target or marker boundaries are ambiguous, clarify before writing.

- **Update** («обнови хранилище»): for an installed vault or damaged installation, use [update](references/changes.md#update-an-existing-vault). Installing a newer skill alone changes no vault.
- **Set up:** use for a new vault without signs of an earlier installation. Confirm setup if an update was requested and no installation was found. Follow [setup](references/setup.md).
- **Change structure:** add an `area` value or a stream, rename, merge, or remove a topic or stream, or change the vault's rules outside a general update. Follow [changes](references/changes.md).
- **Check:** report where the vault drifted from its rules. Follow [changes](references/changes.md#check).
- **Configure memory, import history or set up reviews:** use [memory](references/memory.md) for just the requested operation. Ask separately about reading past chats and creating a recurring task unless already authorized. Keep private and shared material out of personal imports. A request to update a specific note or profile is everyday work.

## Ownership

- This skill owns the vault model, the vault's templates and how-to note, and the block between `<!-- x9-personal-vault:start -->` and `<!-- x9-personal-vault:end -->` in the vault's `AGENTS.md` and, when the agent starts in a parent folder, in that folder's `AGENTS.md`, written per [agents-block](references/agents-block.md). Text outside the markers belongs to the user. An ownership handoff requires approval of the exact edits in the [update plan](references/changes.md#update-an-existing-vault).
- `x9-obsidian` owns link-preserving moves inside an Obsidian vault and Bases files; use it for those when Obsidian is in use.
- `x9-okf-docs` owns the OKF header of every note outside the vault's [exclusions](references/model.md#properties) and its own block in the vault's `AGENTS.md`.
- A file that the vault's `AGENTS.md` assigns to another skill, or that belongs to another app, is placed or linked, never rewritten.

## Boundaries

- Inspection, the conversation, and the plan change nothing. Changes start only after the user approves the plan or names the exact change.
- Read only the target folder and named paths. When starting in its parent, limit parent access to `AGENTS.md`, `CLAUDE.md` and `.x9-okf.json` unless explicitly extended. Honor exclusions [before any setup survey](references/setup.md#inspect). For imports and scheduled work, only use the sources and task scope agreed in [memory](references/memory.md).
- Deleting a user's file needs its own confirmation naming that file or folder, after the user has seen its verified copy. Merging an inbox note into its place is a move, not a deletion.
- Offer Git as local-only. A remote, sync service, or sharing setup is the user's separate decision; a vault with health or financial records stays private.
- Human-facing files are written in the user's language; the `AGENTS.md` block is written in English.

Verify the affected objects as specified in the chosen action. Reserve a full vault check for a requested audit. Report any unchecked scope or unavailable tools.

The [onboarding declaration](references/onboarding.json) lists external prerequisites.
