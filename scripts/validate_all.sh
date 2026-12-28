#!/usr/bin/env bash
set -euo pipefail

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
python3 skills/x9-browser-session/scripts/test_agent_edge.py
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
python3 .claude/skills/release/scripts/check_global_files.py --published-only
python3 .claude/skills/release/scripts/test_check_skill_links.py

printf '@AGENTS.md\n' | cmp - CLAUDE.md

python3 scripts/test_check_package.py
python3 scripts/check_package.py
python3 scripts/test_check_public.py
python3 scripts/check_public.py
python3 scripts/test_prepare_release.py
python3 scripts/prepare_release.py --check
