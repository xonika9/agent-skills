# Agent-file contract

Use for repository `AGENTS.md` and `CLAUDE.md`, not global personal files.

## Include

- Commands verified from manifests, scripts, CI, or a successful local run. Prefer file-scoped or targeted test, lint, and typecheck commands (such as a single-file test or workspace `--filter`) when the repository supports them; document full-repo builds or suites only when no narrower command exists or as a required final gate. Take runtime and tool versions from repository declarations (`.nvmrc`, `engines`, `pyproject.toml`, CI matrix), never from the session environment, and read the script, `Makefile` target, or CI job body before stating what a command runs or covers.
- Constraints an agent cannot infer cheaply from code: destructive commands, mutable linters, production-data risks, generated-file rules, branch/release requirements, and misleading code (such as live legacy directories whose patterns must not be copied, or files that appear unused locally but are imported by CI or release jobs).
- Nonstandard architecture boundaries or rationale only when they materially affect implementation choices.
- Observable verification required after common changes.
- Links to canonical deeper documents instead of copied explanations, each paired with the trigger condition or task scope for opening it (avoid bare links without scope).

`AGENTS.md` and `CLAUDE.md` are advisory context, not deterministic enforcement. When a hard invariant must hold without exception (formatting, blocking dangerous commands, secret guards), recommend enforcing it via a linter, pre-commit hook, CI check, or harness permission/hook rule instead of relying solely on prose.

## Preserve

Read the live file immediately before editing. Existing rules may encode incidents that are invisible in code. Merge surgically; a full replacement requires explicit user intent and a before/after review.

Text between another skill's markers, such as `<!-- x9-okf-docs:start -->` and `<!-- x9-okf-docs:end -->`, or `<!-- x9-cto:start -->` and `<!-- x9-cto:end -->`, belongs to that skill: never independently rewrite, paraphrase, or merge it. A refresh explicitly included in the authorized scope follows that owner's block contract; otherwise report the needed owner-specific change. Move it only as a whole block under [the ordering rule](rule-blocks.md#order). Report a conflict with it instead. This skill's own `<!-- x9-context-files-generator:<block>:start -->` blocks and their hand-maintained predecessor follow [rule-blocks.md](rule-blocks.md).

Use one canonical owner per fact. A concise summary may appear in another audience file when omitting it would cause a different action.

Before moving a section to a profile document or renaming or replacing an instruction file, run `git grep` for inbound references to the moved file or section heading in live docs (`README.md`, other instruction files, skills) and include those link updates in the proposed diff. When an audit finds a wrong or stale command or fact in `AGENTS.md` that also appears in a non-instruction file (such as `README.md` or a config comment), surface that sibling contradiction as a question in the report rather than ignoring it or editing out-of-scope files unasked.

## Derivability test

Remove a block only when both conditions hold:

1. A fresh agent can recover it cheaply from stable repository evidence such as manifests, source, configuration, or `--help`.
2. Omitting it would not change the agent's next decision or action.

Dependency inventories, copied signatures, visible file layouts, and mechanically enforced defaults usually satisfy both conditions. Prune a prose rule only once a live linter, pre-commit hook, or CI check fails on that exact violation (retaining non-obvious rationale or commands if still needed); keep the prose until a proposed check is live. Keep nonstandard commands or flags, rationale, gotchas, domain vocabulary, and constraints whose absence could lead to a different action. When uncertain, preserve the user's rule.

## Avoid

- Generic advice the model already follows.
- File-tree inventories and architecture descriptions derivable from a quick search.
- Guessed commands or environment variables.
- Generic global model/browser/tool mechanics belong to global instructions and runtime adapters. Preserve explicit user-selected workflow overrides in their owning block, including cross-provider authority and runtime dispatch when that is the requested portable policy.

## Root and profile context

Classify each repository rule by the two-question placement test in the [instruction-quality rubric](instruction-rubric.md#what-the-prompt-carries): (1) must it shape behavior before any recognizable tool or branch trigger? (2) would omitting it fail unsafe (unauthorized action, data/secret leak, destructive command, push/deploy/budget violation, or silent model substitution)? Keep a rule concise in root `AGENTS.md` (T0) whenever either answer is yes. Never move pre-open constraints — rules that must hold before an agent opens or touches a target (such as directories with sensitive data, never-publish targets, or actions requiring upfront permission) — behind a pointer; keep them inline in root `AGENTS.md`.

Put a fail-safe, branch-specific procedure (generally ≥ ~600 B or ≥ 3 directives) in a canonical policy module under `.agents/policies/<topic>.md` (deliberately outside harness auto-load directories such as `.agents/rules/`; existing `docs/` profile targets remain allowed). Give each `.agents/policies/<topic>.md` file YAML frontmatter with `when:` (the observable trigger condition) and `runtimes:` (`[claude, codex, opencode, antigravity, pi]`, or the applicable subset). Leave a one-line T1 pointer in root `AGENTS.md` in fixed form:

`- Before/When <observable event>, read .agents/policies/<topic>.md (and re-read if compacted) — <one-clause why>.`

Never use an `@path` import for a policy module, which expands eagerly at launch in Claude Code (saving no context) and is plain text to Codex. Instruct executors to stop only the dependent action and report if a required policy file is missing or unreadable. Keep the procedure body in the policy module, not in both files, and separate verbatim moves from pruning so qualifiers, thresholds, decision IDs, and negations are never silently dropped mid-move. If an executor misses a T1 pointer in practice: (1) sharpen the trigger wording first; (2) only if path-scoped and still missed in Claude Code, add a thin `.claude/rules/` `paths:` pointer (not a copied body); (3) promote only the single violated invariant back to root `AGENTS.md` as a last resort.

Create or keep a nested `AGENTS.md` only at a real module or service boundary — an independent manifest or deployable unit with distinct commands, toolchain, ownership, or constraints. When a subtree needs only a few rules and is not a module boundary, keep them as path-qualified one-liners in root `AGENTS.md` (``In `src/importer/`: ...``) rather than a nested file or Claude-only `.claude/rules/`. Keep nested files strictly additive: never duplicate or contradict root rules or infer repo-wide commands from a single package in a monorepo. Account for nested-loading asymmetry across harnesses: Claude Code v2.1.277+ reads root and subdirectory `AGENTS.md` natively only when no `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` exists in the working directory or above (default `claude-md-or-agents-md`), and loads subdirectory `AGENTS.md` only on a file `Read` (unlike subdirectory `CLAUDE.md`, which also triggers on `Write`/`Edit`/read-Bash); with the root `@AGENTS.md` shim, native loading is off (and a root `@AGENTS.md` import does not reach subdirectories), so nested `AGENTS.md` still needs a sibling `CLAUDE.md` shim. Codex concatenates only `AGENTS.md` files along the directory chain from repo root to the launch directory and does not auto-load a sibling package's `AGENTS.md` when working from the root. Keep universal rules in root `AGENTS.md`; when a nested scope must be discovered from the root or auto-loaded in Claude Code, link it from root `AGENTS.md` with its trigger condition and, if Claude Code auto-loading is needed, pair it with a sibling `CLAUDE.md` (`@AGENTS.md\n`). Treat path-scoped `.claude/rules/*.md` as Claude-only (useful for cross-cutting file patterns, not only module boundaries) and never store cross-runtime rules exclusively there.

## Cross-runtime convention

Agent harnesses do not share one universal repository-context filename. This convention targets Claude Code and `AGENTS.md`-aware harnesses such as Codex; verify a harness's current discovery rules and limits, including the version-specific loading facts and `harness-limits.json` thresholds used below, before a compatibility claim or a rule move depends on them. Claude Code reads `CLAUDE.md` and supports importing another file. Keeping two complete copies makes the rules drift, so use one source of truth plus a thin compatibility import when the normalization was requested or authorized.

Apply normalization immediately when the user requested it or repository policy already requires it. Otherwise propose the additional normalization and ask once before editing. Honor an explicit repository or user exception.

Before reading, editing, or normalizing `AGENTS.md` and `CLAUDE.md`, check with `ls -la` or `readlink` whether either file or its parent directory is a symlink. Never write `@AGENTS.md\n` through an existing symlink, which overwrites the symlink target. If one file is already a symlink to the other, edit only the real target unless the user explicitly chooses to replace the symlink with a regular `@AGENTS.md\n` file — in which case unlink the symlink first before writing. If the real target resolves outside the repository, treat it as out of edit scope and report it.

When no exception applies, root `AGENTS.md` is the canonical source of root-local agent instructions; each profile document owns its branch-specific procedure. Root `CLAUDE.md` must contain exactly:

```text
@AGENTS.md
```

Keep the final newline. Add and update root-local rules only in `AGENTS.md` so Claude Code follows the import while Codex and other `AGENTS.md`-aware harnesses read the canonical file directly. When asked to audit or update a `CLAUDE.md` that is already the canonical `@AGENTS.md` shim (or a symlink to `AGENTS.md`), route the audit or edits to `AGENTS.md`, state the routing explicitly, and leave the shim untouched.

Before replacing an existing `CLAUDE.md` with the import, merge every unique local rule into `AGENTS.md` and verify the combined meaning. If a rule appears Claude-only or the runtime does not support the import, resolve the exception from existing repository or user instructions; ask only when that decision remains unresolved. Do not silently retain duplication or delete the rule.

Account for cross-runtime loading traps and byte budgets during audits and updates:

- **`AGENTS.override.md`:** Codex loads `AGENTS.override.md` instead of `AGENTS.md` in the same directory; flag a committed `AGENTS.override.md` that silently masks `AGENTS.md`.
- **`CLAUDE.local.md`:** Treat as personal, gitignored, Claude-only config — audit only for broken commands, secrets, or contradictions with shared `AGENTS.md`; never copy personal preferences into committed files or propose committing it, and flag personal preferences found in committed files, proposing `CLAUDE.local.md` or global instructions. In a repository that relies on native `AGENTS.md` loading without the shim, adding `CLAUDE.local.md` stops Claude Code from reading `AGENTS.md`; Claude Code ignores `instructionFiles` in project and local settings, so recommend the shim.
- **Unsupported lookalikes:** Flag non-loading local filenames such as `.agents.local.md`, `.claude.local.md`, or `AGENTS.local.md` during audits.
- **HTML comments:** Claude Code strips block-level `<!-- ... -->` comments (outside code blocks) from `CLAUDE.md` before the model sees them, while Codex reads them as text; flag rules or pointers inside comments, including commented-out rules that stay live in Codex. Marker comments used only as delimiters are unaffected.
- **Byte budget and silent truncation:** Measure the active global file plus the deepest root-to-working-directory instruction chain in **UTF-8 bytes** (non-ASCII text such as Cyrillic takes ~2× bytes per character) by running `python3 <skill-directory>/scripts/check_globals.py --project <repo> --budget --pointers` against the thresholds in [harness-limits.json](harness-limits.json) (Codex `project_doc_max_bytes`, default 32 KiB or the value in `.codex/config.toml`, Antigravity 24,000 B per-file cap, Claude Code launch lines and unconditional `.claude/rules/`). Only a tracked project `.codex/config.toml` raises the Codex limit for teammates; a personal `~/.codex/config.toml` or untracked override hides their truncation. Prefer the harness's own view (such as Claude Code `/context all`) when diagnosing loading. Remove stale or derivable content first, then offload fail-safe branch procedures to `.agents/policies/<topic>.md` (preserving all T0/pre-open invariants inline) before attempting lossy compression.

The [Claude Code](https://code.claude.com/docs/en/memory) estimate assumes a repository-root launch with default instruction discovery and no overriding ancestor files. `claude_project_bytes` and `claude_project_lines` count the expanded entries in `claude_project_entries` plus unconditional rules, even with no entries. The recommended line limit applies per expanded entry.

## Verification

- Run safe documented commands or mark them unverified.
- Run `python3 <skill-directory>/scripts/check_globals.py --project <repo> --budget --pointers` and, if `AGENTS.md` exists, `python3 <skill-directory>/scripts/rule_blocks.py <repo>/AGENTS.md`. Require budget margins, pointer targets, and split-block pairs to pass (or document an explicit exception).
- Run `git check-ignore` on any newly created instruction or `.agents/policies/*.md` file so an ignored file does not silently fail to reach future checkouts.
- When canonical-file normalization was authorized and no exception applies, compare `CLAUDE.md` byte-for-byte with `@AGENTS.md\n`, confirm neither file was overwritten through a symlink, and confirm unique pre-existing rules survived in `AGENTS.md`.
- For every root pointer to a policy module or profile, resolve its repository-relative target, confirm the target file actually contains the referenced procedure intact (not merely that the file exists) and appears only in the module, and confirm inbound references to moved or renamed files and headings were updated.
- Check that a fresh-context agent can locate setup, constraints, and the relevant completion command.
- On substantive edits, report the loaded chain's before/after bytes next to the rubric's net line change.
- Diff against the pre-edit file (and complete Judge #2 fidelity review whenever rules moved into `.agents/policies/`) to prove no user rule disappeared or was narrowed (qualifier, threshold, negation, scope, `Local:` item, or decision ID) without being shown as a proposed removal.
