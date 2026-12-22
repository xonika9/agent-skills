# Audit procedures

Apply these checks during an explicit audit or a read-only bare invocation.

## Mechanical drift triage

On a full git-repo audit or bare invocation, run a lightweight mechanical drift triage first (skip in non-git directories or shallow clones):

- Check referenced relative paths against tracked files.
- Check backticked `<pm> [run] <script>` and `make <target>` references against the nearest manifest or `Makefile`.
- Scan for stale `TBD`/`DEPRECATED`/`Superseded` markers.
- List docs that state agent rules or procedures but are not linked from the root instruction chain; for each, propose a pointer from the trigger where it applies, or removal.
- Flag bare links in root `AGENTS.md` to deeper docs or nested `AGENTS.md` files that omit when to open them or what scope they cover.
- For existing nested `AGENTS.md` files, check for contradictions with or duplication of root rules, missing root routing links (invisible to Codex from repo root), and missing sibling `CLAUDE.md` shims when root `CLAUDE.md` or `CLAUDE.local.md` suppresses native `AGENTS.md` loading.
- Check commits since each context file's last commit (`git log <last-commit>..HEAD --oneline -- ...`) touching manifests, CI, and entrypoints.

## Undocumented items and generated files

- Before reporting a command, environment variable, or rule as undocumented, check all plausible locations (`.env.example`, `docs/`, linked profiles, manifests).
- When a file or section is generated, identify its generator, source file, and generation command instead of recommending direct edits.

## Resolving doc-vs-code contradictions

- In both full and diff-scoped audits, when code contradicts a documented behavioral claim or invariant, cite `doc:line` and `code:line` and leave fix-code vs fix-doc to the owner; commands, paths, and flags follow the code.

## Diff-scoped drift check

When the user asks to check context against recent changes, a PR, or a git range, run a diff-scoped drift check over `git diff <range>`:

- Flag only stated rules or commands made false by the diff, moved/renamed/deleted paths, and new durable invariants as one-liners.
- Do not re-audit untouched sections or add feature changelog notes.
- Rule-block offers in this mode follow [rule-blocks.md](rule-blocks.md#offer).
