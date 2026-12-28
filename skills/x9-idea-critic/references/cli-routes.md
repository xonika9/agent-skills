# CLI and native routes

Outside T3 Code use a permitted route matching the selected provider for
each active role. For a code proposal work from the repository root. Otherwise
use an empty disposable directory and restrict input to the brief. Send the
sanitized brief via stdin, keeping it out of arguments, logs and repository
files. Use the resolved role's model and effort, including for a panel judge.

## Claude CLI

```sh
claude --print --model "$model" --effort "$effort" --no-session-persistence \
  --restricted --strict-mcp-config --permission-prompts none --tools "$tools" \
  --settings "$settings"
```

Set `tools` to `Read,Grep,Glob` for repository inspection or the empty string
otherwise. Supply JSON settings with `permissions.deny` entries of the form
`Read(**/<pattern>)` for each credential pattern in the common brief.

## GPT routes

```sh
codex exec --model "$model" --effort "$effort" --sandbox read-only \
  --ephemeral --disable hooks --skip-git-repo-check -
```

OpenCode can call this directly or use a fresh native agent whose effective
OpenAI model and effort variant match the route. Check the assignment rather
than inferring it from a name. Change agent configuration only for an explicit
setup request and preserve unrelated settings. Codex may use a permitted fresh
native worker when it can apply both settings. Carry the same read scope and
no-delegation boundary into every native brief.

## Failure

Treat non-zero exit, empty result, rejected controls or conflicting startup
settings as a failed route. Consult the affected command's `--help` only on
a flag error. Use an equivalent supported spelling only if it preserves the
selected model, effort and isolation. Never relax controls to force a run.
