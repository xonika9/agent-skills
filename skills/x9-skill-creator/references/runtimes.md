# Runtime extensions

Portable skills need `name` and `description`. Keep shared behavior in one source. Check current official docs or the installed runtime when using platform extensions, especially invocation policy, permissions and tool dependencies.

## Claude Code

Personal skills can be exposed under `~/.claude/skills/`. Check existing installations before linking the canonical directory. Validate Claude-specific frontmatter with `--runtime claude`.

For manual-only `/<name>` invocation, [Claude Code](https://code.claude.com/docs/en/skills) supports `disable-model-invocation: true`. This removes the description from automatic selection. Do not put this extension in a portable or Codex frontmatter contract. If the same source must remain portable, use a supported runtime override or report the incompatibility.

## Codex

Codex discovers personal skills under `~/.agents/skills/`. For manual-only invocation, use [Codex policy](https://learn.chatgpt.com/docs/build-skills#optional-metadata) in `agents/openai.yaml`:

```yaml
policy:
  allow_implicit_invocation: false
```

When editing metadata, align interface labels, icon paths, default prompt and dependencies with the skill. Run `--runtime codex` and add `--runtime portable` for a shared portable source.

You can author this policy from another runtime. Report the configured intent separately from observed behavior. For [behavioral proof](evals.md), verify explicit `$<name>` invocation and a request that must stay dormant in Codex. If unavailable, leave those behaviors unverified.
