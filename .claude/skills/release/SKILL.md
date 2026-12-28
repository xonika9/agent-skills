---
name: release
description: Use for this repository when the maintainer asks to prepare or publish a release — «подготовь релиз», «выпусти релиз», "prepare a release", "publish the release". Do not use for ordinary changelog edits, package validation, commits, pushes, or pull requests that are not explicitly a release.
metadata:
  internal: true
---

# Release

Prepare or publish a version of `x9-agent-skills` from the complete repository state. The latest public tag, the diff to the release candidate, `CHANGELOG.md`, both plugin manifests, the validation workflow, and the release workflow are the sources of truth; do not infer release scope from the current conversation or recent commits alone.

This is a private repository-local skill. Its canonical source is `.claude/skills/release`; `.agents/skills` exposes that source through a repository-relative symlink. Do not add it to the public `skills/` package or its manifests and READMEs.

## Select the mode

- **Prepare** applies when the request is to prepare a release. Determine the calendar version, update release files, and run the release gate. Stop before commit, push, tag, or GitHub Release.
- **Publish** applies only when the maintainer explicitly asks to publish or release. It includes preparation, a release commit, a push to `main`, and monitoring until the matching GitHub Release is visible or a concrete failure is reported.

An ordinary request to commit, push, merge, edit the changelog, or validate the package is not release authority. Never create or move a tag manually; `.github/workflows/release.yml` owns tag and GitHub Release creation after the pushed `main` commit passes validation.

## Establish the candidate

Resolve the repository root from this skill's location, fetch remote tags so local tag state cannot lag CI, and inspect the candidate:

```bash
git fetch origin --tags
```

Then inspect:

- the worktree, current branch, remotes, and latest public `v*` tag;
- the complete diff and commit range from that tag to the candidate, including uncommitted and untracked files;
- `CHANGELOG.md`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and the README sections affected by the diff;
- `scripts/prepare_release.py`, `.github/workflows/validate.yml`, and `.github/workflows/release.yml`.

Preserve unrelated and user-owned changes. If the candidate cannot be separated from unrelated work, the current branch cannot safely produce the intended `main` release, or the remote state conflicts with the local history, stop and report the exact blocker instead of rewriting history, discarding files, merging, or force-pushing.

Reconcile every user-visible change since the latest public tag with the release notes. Treat the `AUDIT` file list from `python3 scripts/prepare_release.py --check` as a backstop, not a substitute for reading the semantic diff.

## Review onboarding contracts

From the diff since the latest public tag, identify every changed public `skills/*/SKILL.md`, every changed resource reachable from a public skill, and every added, modified, or deleted `skills/*/references/onboarding.json`.

- For each existing affected skill, read its `SKILL.md` and changed reachable references to determine semantically whether an external operating prerequisite or a by-design runtime restriction was added, changed, or removed, and compare against its `references/onboarding.json` (validating with `x9-onboarding`). Do not infer requirements with a heuristic parser, central registry, or hash gate.
- For a deleted `references/onboarding.json` whose owning skill still exists, confirm from the owner that it has no external prerequisites and runs in every runtime. For a deleted skill directory, inspect its prior version from the tag and confirm no remaining skill declaration or README still references it.

Report the onboarding review concisely: group clean/unchanged skills by result (`MATCHED`, `NO_REQUIREMENTS`), and detail only modified contracts or `BLOCKED` mismatches with changed surfaces and evidence. A `BLOCKED` verdict stops preparation until the contract or candidate is corrected.

## Prevent README drift

Scope README verification to the sections affected by the tag-to-candidate diff: every added, renamed, or deleted skill, changed trigger, installation route, compatibility claim, or removed behavior (including searching both READMEs for any renamed or removed skill names). Read both READMEs completely only when the candidate changes installation flow, overall structure, or the catalog broadly.

Keep `README.md` as the canonical English presentation and `README.ru.md` materially equivalent. Update the English structure and facts first, then synchronize the Russian localization. Preserve verified commands, identifiers, links, and claims. Do not document this private release skill in either README.

When `README.ru.md` changed since the latest public tag or was edited during preparation, follow the [Russian documentation check](references/checks.md#russian-documentation).

## Synchronize global instruction files

Run `python3 .claude/skills/release/scripts/check_global_files.py` first. When it passes, do not read personal global files or load `x9-agent-instructions`.

When it reports drift, inspect only the differing pair(s) and load `x9-agent-instructions` before proposing or applying edits. Preserve the byte-identical shared core and keep harness-only behavior in its own file. Never copy credentials, personal paths, machine-specific state, private project names, or unverified runtime observations into `global-files/`.

Release authority permits reading installed global files and updating their matching repository files; it does not permit replacing an independently managed file under a harness home directory. If the shared cores disagree or an installed file differs from its matching repository file unexpectedly, mark preparation `BLOCKED` instead of choosing a source.

## Check personal skill links

Run after the local candidate checks pass. On the local Mac, every skill under `skills/` (backed by `SKILL.md`) must be linked from `~/.agents/skills`, and from `~/.claude/skills` unless the candidate's `references/onboarding.json` excludes Claude Code. Always derive both skill names and Claude exclusions from the verified candidate via `scripts/check_skill_links.py --print-remote-args`.

Run the read-only check first (see [Personal skill links](references/checks.md#personal-skill-links)). Release authority covers re-running with `--fix` only to add missing links in each machine's established style (never replacing existing entries). On the local Mac, a wrong, broken, or stale entry keeps the gate `BLOCKED` until resolved. On `x9-fedora`, treat an unreachable host, unsynced repo, or link drift as a **non-blocking warning** and report the follow-up sync/check command for after the push rather than blocking the public release.

## Determine the version

Use `YY.M.D.N` (UTC date in 2000–2099 without leading zeros in month, day, or daily sequence starting at 1; GitHub tags keep the `v` prefix). After `git fetch origin --tags`, compute today's next version:

```bash
python3 scripts/prepare_release.py --next-version
```

Announce the computed number and continue within the requested Prepare or Publish authority; no separate version confirmation is needed. Compatibility changes belong in the release notes, not in a semantic bump decision.

- An explicit owner-supplied version takes precedence when it has a valid UTC date, is newer than the latest public release, and has no public tag or GitHub Release; never silently replace an invalid or already-published number — report the conflict and resolve only that decision.
- Historical semantic-version releases remain immutable and do not participate in the daily sequence; never change an existing published version or tag.
- If UTC midnight passes before publication, keep an explicitly selected date, but recompute an automatically selected version before committing and align the changelog heading date.

## Prepare release files

With the selected calendar version:

- move the populated `Unreleased` content into `## YY.M.D.N - YYYY-MM-DD`, using the same date in the version and heading;
- leave a new empty `Unreleased` template with `Highlights`, `Install / update`, `Compatibility`, and `Breaking changes`;
- make the release notes concise and outcome-oriented, cover the complete candidate, and write `None.` explicitly when there are no breaking changes;
- apply the identified README corrections, keeping the English and Russian versions materially equivalent;
- synchronize any differing harness-specific files in `global-files/` with the current personal global contracts;
- set the same `YY.M.D.N` in both plugin manifests.

Do not include private paths, credentials, tokens, cookies, fabricated evidence, or changes outside the release candidate.

## Release gate

Run the complete command set in [checks.md](references/checks.md). A failed command blocks preparation and publication until it is fixed or the maintainer explicitly changes scope; never present a partial gate as a successful release.

Preparation is complete when the release diff contains the selected version and date, both manifests agree, `Unreleased` is reset, the notes cover the tag-to-candidate diff, every affected public change is accurately represented in both READMEs or has a justified no-impact determination, global files pass `check_global_files.py`, every public skill is linked locally (with any `x9-fedora` drift or unreachability reported as a non-blocking follow-up), and every required check passes.

## Publish

Publication requires all preparation conditions plus explicit publish authority. Commit the coherent release candidate without absorbing unrelated changes, push the release commit to `main` without force, and monitor the two-stage GitHub Actions chain (`Validate` -> `Release`, triggered asynchronously via `workflow_run`) with `gh run watch` and `gh release view vYY.M.D.N`.

Publication is complete only when the GitHub Release for `vYY.M.D.N` is visible and points to the released commit. If a workflow fails, the tag points elsewhere, GitHub is unreachable, or the release does not appear after the workflows terminate, report the concrete state and stop without manufacturing or moving the tag.
