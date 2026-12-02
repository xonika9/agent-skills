# CLI adapter

The [official CLI documentation](https://obsidian.md/help/cli) is the reference; the installed `obsidian help` and command-specific help decide which commands and parameters are available. Checked against official documentation on 2026-09-09; do not use this date as a substitute for live discovery.

Discover the executable through the available shell or runtime tool catalog. The `obsidian` CLI ships with the desktop installer; never install the unrelated third-party npm package `obsidian-cli` when it is missing. Distinguish a missing executable from an installed but disabled/unregistered CLI, an app connection failure, a sandboxed shell blocking the local IPC socket, and a command absent from this version. On Windows, WSL, or Git Bash, invoke `Obsidian.com` rather than `Obsidian.exe`. Do not install, enable, restart, or change settings merely to make a read route work. CLI use depends on the desktop app and may launch it; if that exceeds the session's authority, use local files and report the app limitation.

After help confirms the syntax, select the verified vault explicitly: `vault=<name-or-id>` must be the first parameter (anywhere else it is silently ignored). Match the target path to a registered vault name via `obsidian vaults` rather than inferring it from the folder basename. Use `path=<exact-vault-relative-path>` rather than `file=<basename>` or an implicit active file, and avoid targeting or creating notes inside hidden dot-folders through CLI/URI paths. Confirm the selected vault corresponds to the intended directory through available vault information; never trust focus or current working directory alone. A read-only example after resolving both values:

```text
obsidian vault="Notes" read path="Projects/Example.md"
```

Load only the command help needed for the action (via `obsidian help` or `obsidian commands`), such as search, properties, backlinks, unresolved links, move, or Bases queries. Do not copy a complete command catalog into a plan. Place double-dash output flags (`--json`, `--tsv`, `--md`, `--csv`, `--copy`) after the command name, and prefer `format=json` when live help confirms support. Scope-sensitive queries such as `tags` and `tasks` default to the active file unless `all`, `daily`, or `path=` is specified; `create ... template=` replaces `content=`. Prefer Obsidian move/rename for app-aware link updates after checking the setting described in [moves.md](moves.md).

Require explicit user authorization before invoking high-impact CLI primitives: never use `eval` or `dev:cdp` as a workaround for note or metadata edits, pass `permanent` to `delete` only on explicit request, and pass `overwrite` to `create` only when replacing an existing file is explicitly intended.

Pass note text as data through structured process arguments or correctly quoted shell arguments. JSON stringification is not shell escaping; note content can contain backticks, substitutions, quotes, and newlines. In `content=`, Obsidian CLI unconditionally converts `\n` to a newline and `\t` to a tab with no escape mechanism: write content containing backslashes (such as LaTeX or Windows paths), payloads larger than ~4 KB, or `.canvas` JSON directly to the filesystem instead. Because a dot in a filename is parsed as an extension boundary, include `.md` explicitly for dotted names (such as `Meeting 2026.11.06.md`). For YAML array properties, edit frontmatter directly rather than assuming `property:set` preserves list types.

The CLI exits with status `0` even when a command fails; inspect command output and target state before claiming success — empty output or a launched window is not proof. Filesystem fallback does not prove Obsidian indexing, link resolution, rendering, or remote synchronization.

## Obsidian Headless

Obsidian Headless (`ob`) is a separate CLI for Sync and Publish without the desktop app; it does not read or edit notes or resolve links. Never run desktop Sync and `ob sync` for the same vault on the same device. Require explicit authorization before `ob sync` (especially destructive modes such as `--mode pull-only` or `--mode mirror-remote`) and `ob publish` (run `--dry-run` first; never pass `--all` unless requested). Never ask for or pass credentials via `--password`; have the user run interactive login or E2EE password entry.
