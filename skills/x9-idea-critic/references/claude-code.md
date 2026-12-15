# Claude Code adapter

Use this adapter only when `x9-idea-critic` runs from Claude Code. Inspect the live worker tools and supported model selectors before dispatch because model aliases and delegation schemas can change.

## Claude route and independent judge

Follow [the shared Claude CLI route](claude-cli.md): use `claude_model`/`claude_effort` for the Claude critic and `judge_model`/`judge_effort` for the independent judge. No custom Claude Code agent is required.

## GPT route

Run `codex exec` directly after confirming the live CLI surface with `codex exec --help` and confirming `gpt_model` and `gpt_effort` support against `codex debug models`. Pass `-m <gpt_model>` and `-c 'model_reasoning_effort="<gpt_effort>"'` explicitly (plain `codex exec` has no `--effort` flag, and unsupported effort values can be accepted silently). Require an ephemeral read-only run (`-s read-only --ephemeral --disable hooks --skip-git-repo-check`) with the brief delivered on stdin using the `mktemp` (`700`/`600`, cleanup trap) transport lifecycle in [the Claude CLI route](claude-cli.md). For code ideas, run with the repository root as working directory so the critic can inspect repository files read-only while keeping the brief's credential-exclusion rule; for non-code ideas, use the per-run temporary directory as working directory. Confirm both the selected model and `reasoning effort:` in the run's configuration report rather than from the critic's self-description, and fail the route if startup reports that a shell shim or wrapper re-enabled hooks. An unavailable route or rejected control remains a GPT-route failure under the core skill's degradation rules; apply the core telemetry rules to missing post-run evidence.
