# Release checks

Run the candidate block as a standalone Bash script from the repository root. The shared `scripts/validate_all.sh` runner owns every deterministic check in `.github/workflows/validate.yml`; add local release checks alongside it. A failed command stops the gate before later successful commands can hide its exit status:

```bash
set -e
bash scripts/validate_all.sh
python3 .claude/skills/release/scripts/check_global_files.py
claude plugin validate .claude-plugin/marketplace.json
claude plugin validate .claude-plugin/plugin.json
npx skills add . --list
git diff --check
```

## Personal skill links

Run after the candidate checks pass. Check the local Mac first (blocking); then check `x9-fedora` as a non-blocking warning (report any unreachability or unsynced links as a post-push follow-up instead of halting the release):

```bash
set -e
python3 .claude/skills/release/scripts/check_skill_links.py
```

Optional remote check on `x9-fedora` (non-blocking):

```bash
REMOTE_ARGS=$(python3 .claude/skills/release/scripts/check_skill_links.py --print-remote-args)
ssh x9-fedora "python3 - $REMOTE_ARGS" < .claude/skills/release/scripts/check_skill_links.py || echo "WARN: x9-fedora link check failed or host unreachable (non-blocking follow-up)"
```

If only missing links are reported (and no wrong target or broken/stale link), add the missing links with `--fix` locally (and on `x9-fedora` when reachable) and re-verify.

## Russian documentation

Run only when `README.ru.md` changed since the latest public tag or was edited during preparation. Apply the `humanizer-ru` skill to the final Russian documentation at documentation-level intensity and run:

```bash
ru-humanizer README.ru.md
```

If `ru-humanizer` is not installed globally, use `uvx ru-humanizer README.ru.md` (keeping global Python state unchanged). Review every result against the documentation genre and correct genuine findings without altering facts, commands, identifiers, links, or supported-behavior claims.

Record the exact commands and outcomes. If a required executable, dependency, credential, network route, or GitHub permission is unavailable, mark the gate blocked and name the missing prerequisite; do not silently skip the check.
