# Release checks

Run the block as a standalone Bash script from the repository root. The block covers every command in `.github/workflows/validate.yml`; update it in the same change as that workflow. A failed command stops the gate before later successful commands can hide its exit status:

```bash
set -e
for skill in skills/*; do
  python3 skills/x9-skill-creator/scripts/validate.py \
    --runtime portable --runtime claude --runtime codex "$skill"
done
python3 skills/x9-skill-creator/scripts/validate.py \
  --runtime claude --runtime codex .claude/skills/release

python3 skills/x9-skill-creator/scripts/test_validate.py
python3 -m unittest discover -s skills/x9-cto/tests -p 'test_*.py'
python3 skills/x9-onboarding/scripts/test_validate_onboarding.py
python3 skills/x9-onboarding/scripts/validate_onboarding.py skills
python3 skills/x9-onboarding/scripts/test_validate_profiles.py
python3 skills/x9-onboarding/scripts/validate_profiles.py
python3 skills/x9-onboarding/scripts/test_aggregate_status.py
python3 skills/x9-agent-instructions/scripts/test_check_globals.py
python3 skills/x9-agent-instructions/scripts/test_rule_blocks.py
python3 skills/x9-diagrams/scripts/test_check_drawio.py
python3 skills/x9-diagrams/scripts/test_check_scene.py
python3 skills/x9-diagrams/scripts/test_check_svg.py
python3 skills/x9-diagrams/scripts/test_summarize_source.py
python3 skills/x9-okf-docs/scripts/test_okf.py
python3 skills/x9-optimize/scripts/test_opt_loop.py
python3 skills/x9-personal-vault/scripts/test_apply_plan.py
python3 skills/x9-personal-vault/scripts/test_inspect_vault.py
python3 skills/x9-research/scripts/test_validate_html.py
python3 skills/x9-research/scripts/test_deep.py
node --test skills/x9-research/scripts/test_deep_workflow.mjs
python3 skills/x9-project-health/scripts/test_validate_report.py
python3 skills/x9-codex-imagegen/scripts/test_codex_image.py
python3 skills/x9-trello/scripts/test_request.py
python3 skills/x9-video-edit/scripts/test_video_edit.py
python3 skills/x9-video-transcripts/scripts/test_transcripts.py
python3 skills/x9-web-stack/scripts/test_bootstrap.py
python3 .claude/skills/release/scripts/check_global_files.py
python3 .claude/skills/release/scripts/check_skill_links.py --fix
ssh x9-fedora python3 - --fix --names $(cd skills && ls -d x9-*) \
  < .claude/skills/release/scripts/check_skill_links.py
python3 scripts/test_check_package.py
python3 scripts/check_package.py
python3 scripts/test_check_public.py
python3 scripts/check_public.py
python3 scripts/test_prepare_release.py
python3 scripts/prepare_release.py --check
claude plugin validate .claude-plugin/marketplace.json
claude plugin validate .claude-plugin/plugin.json
npx skills add . --list
git diff --check
```

Confirm that root `CLAUDE.md` contains exactly `@AGENTS.md` plus a final newline.

## Russian documentation

Resolve the installed `humanizer-ru` skill and its bundled `scripts/scan.py` from the live runtime, apply the skill to the final Russian documentation at documentation-level intensity, and run:

```bash
python3 <resolved-humanizer-ru-scan.py> README.ru.md
```

Run the scanner against the complete file even when `README.ru.md` is unchanged in the candidate. Review every result against the documentation genre and correct genuine findings without altering facts, commands, identifiers, links, or supported-behavior claims. If scanner dependencies are unavailable, install them only in an ephemeral environment and run the scanner there.

Record the exact commands and outcomes. If a required executable, dependency, credential, network route, or GitHub permission is unavailable, mark the gate blocked and name the missing prerequisite; do not silently skip the check.
