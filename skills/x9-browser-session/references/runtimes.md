# Runtime-specific browser routing

- **OpenCode:** use the live `browse` and `chrome-devtools` entries in the current
  tool catalog; do not infer configuration paths, flags, or an in-app browser from
  another runtime.
- **Claude Code:** Browse and `chrome-devtools` are configured in `~/.claude.json`.
  For the Browser pane, read its current tool instructions before acting.
- **Codex:** Browse and `chrome-devtools` are configured in `~/.codex/config.toml`;
  the lazily discoverable catalog is `ALL_TOOLS` inside `functions.exec`. If Browse
  calls are rejected because they require approval, report the missing
  `default_tools_approval_mode` from
  [setup](setup.md#3-install-browse-and-pair-the-extension). For the in-app branch, the
  current desktop surface is `mcp__cua_repl.js`: read its entry-point contract, then
  select the explicit `iab` binding (currently `cua.createBrowserTab` with that
  browser identifier). If that surface is absent, discover the installed browser
  controller rather than assuming one from another Codex version. The in-app browser
  host pipe exists only in the Codex desktop app; outside that app (for example, as a
  delegated child in T3 Code), use Browse or the host runtime's browser.
