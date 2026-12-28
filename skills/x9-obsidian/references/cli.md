# CLI adapter

The [official CLI documentation](https://obsidian.md/help/cli) is the reference; live `obsidian help` and command-specific help decide which commands and parameters are available in the installed version.

## Discovery and invocation

- The `obsidian` CLI ships with the desktop installer; never install the unrelated third-party npm package `obsidian-cli` when missing.
- Distinguish a missing executable from a disabled/unregistered CLI, an app connection failure, a sandboxed shell blocking the local IPC socket, and a command absent in this version.
- On Windows, WSL, or Git Bash, invoke `Obsidian.com` rather than `Obsidian.exe`.
- Do not install, enable, restart, or change settings merely to make a read route work. CLI calls depend on the desktop app and may launch it; if that exceeds authority, use local files and report the limitation.
- Always select the verified vault explicitly: **`vault=<name-or-id>` must be the first parameter** (anywhere else it is silently ignored). Match the target directory to a registered vault via `obsidian vaults` rather than inferring from folder basename, and confirm it corresponds to the intended directory rather than trusting focus or CWD.
- Target files with `path=<exact-vault-relative-path>` rather than `file=<basename>` or an implicit active file, and avoid targeting or creating notes inside hidden dot-folders via CLI/URI paths. Example:

```text
obsidian vault="Notes" read path="Projects/Example.md"
```

## Command traps and safety

- Check only the command help needed (`obsidian help` / `obsidian commands`). Place double-dash output flags (`--json`, `--tsv`, `--md`, `--csv`, `--copy`) after the command name, and prefer `format=json` when live help confirms support.
- Scope-sensitive queries (`tags`, `tasks`) default to the active file unless `all`, `daily`, or `path=` is given.
- `create ... template=` replaces `content=`. Before using `template=`, inspect the template for interactive Templater calls (`tp.system.prompt`, `tp.system.suggester`) that block waiting for human input in the app; supply those values on disk or ask the user.
- Prefer Obsidian move/rename for app-aware link updates only after checking the auto-update setting in [moves.md](moves.md).
- Require explicit user authorization before high-impact primitives: never use `eval` or `dev:cdp` as a workaround for note/metadata edits; pass `permanent` to `delete` only on explicit request; pass `overwrite` to `create` only when replacement is explicitly intended.
- **Content & path escaping:** pass note text as structured process arguments or properly quoted shell arguments (JSON stringification is not shell escaping). In `content=`, Obsidian CLI unconditionally converts `\n` to a newline and `\t` to a tab with no escape mechanism — write backslashes (LaTeX, Windows paths), payloads `> 4 KB`, or `.canvas` JSON directly to disk instead. Include `.md` explicitly for dotted filenames and destinations under dotted folders (`Meeting 2026.11.06.md`, `Archive 2026.10/Note.md`) in every path parameter (`path=`, `name=`, `to=`). For YAML array properties, edit frontmatter directly rather than assuming `property:set` preserves list types.
- **Verification & index lag:** the CLI exits `0` even on failure — inspect command output and target state before claiming success (empty output or a launched window is not proof). Empty results from index-backed queries (`search`, `tags`, `backlinks`, unresolved links) right after app start or bulk external edits may reflect an index catching up; retry once after a short wait or cross-check on disk before reporting zero or an orphan. Filesystem fallback does not prove Obsidian indexing, link resolution, rendering, or sync.

## Obsidian Headless (`ob`)

`ob` is a separate CLI for Sync and Publish without the desktop app; it does not read/edit notes or resolve links.

- Never run desktop Sync and `ob sync` for the same vault on the same device.
- Require explicit authorization before `ob sync`, `ob sync-config`, and `ob publish` (run `--dry-run` first; never pass `--all` unless requested).
- Before `ob sync`, read the saved mode with `ob sync-config --path <vault>` (no other options); if it is `pull-only` or `mirror-remote`, state in the approval request that local changes can be overwritten or deleted. Confirm a recoverable copy exists before the first `ob sync` of a vault.
- Always pass the canonicalized `--path <vault>` (otherwise `ob` acts on CWD) and confirm binding via live read-only status/list commands before syncing or publishing.
- Never ask for or pass credentials via `--password`; have the user run interactive login or E2EE password entry.
- `ob publish` prompts interactively; pass `--yes` only for the exact set approved after `--dry-run`. `ob sync --continuous` does not exit — run it in the background only when a long-running sync was requested, and report how to stop it.
