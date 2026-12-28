from __future__ import annotations

import json
import pathlib
import re
import unittest


SKILL_ROOT = pathlib.Path(__file__).resolve().parents[1]
REFS = SKILL_ROOT / "references"


def read_text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


def flat(path: pathlib.Path) -> str:
    return " ".join(read_text(path).split())


class X9CtoContractTests(unittest.TestCase):
    def test_no_environment_leaks_or_legacy_tokens(self):
        runtime = read_text(REFS / "runtime.md")
        self.assertIsNone(re.search(r"opencode-go/", runtime))
        self.assertIsNone(re.search(r"claude-[a-z]+-\d", runtime))

        self.assertNotIn("cr-reviewed-plan", read_text(REFS / "automatic-judge.md"))
        self.assertNotIn("submodule", read_text(REFS / "execution-mode.md").lower())

        for ref_name in ("feasibility-gate.md", "execution-mode.md"):
            text = read_text(REFS / ref_name)
            for forbidden in ("Work" " Contract", "v18_" "policy", "preplanning_feasibility_probe"):
                with self.subTest(ref=ref_name, forbidden=forbidden):
                    self.assertNotIn(forbidden, text)

    def test_minimal_ownership_ladder_order(self):
        gate = flat(REFS / "architecture-decision-gate.md")
        rungs = [
            "do not build or defer the capability",
            "use an existing project capability",
            "use the standard library or native platform",
            "use an already-installed dependency",
            "consume a maintained component through a thin integration",
            "add the smallest bounded custom component",
            "own a custom infrastructure subsystem",
        ]
        positions = [gate.index(rung) for rung in rungs]
        self.assertEqual(positions, sorted(positions))

    def test_runtime_invocation_table(self):
        runtime = read_text(REFS / "runtime.md")
        for row in (
            "| OpenCode | — | — | `/x9-cto ground` | `/x9-cto auto` | `/x9-cto prompt` | `/x9-cto report` |",
            "| Codex | `$x9-cto judge` | `$x9-cto auto-judge` | `$x9-cto ground` | `$x9-cto auto` | `$x9-cto prompt` | `$x9-cto report` |",
            "| Claude Code | `/x9-cto judge` | `/x9-cto auto-judge` | `/x9-cto ground` | `/x9-cto auto` | `/x9-cto prompt` | `/x9-cto report` |",
        ):
            with self.subTest(row=row):
                self.assertIn(row, runtime)

    def test_pilot_removed_and_cto_separation_invariants_present(self):
        self.assertFalse((REFS / "pilot.md").exists())
        leadership = flat(REFS / "leadership.md")
        self.assertIn("separate from any long-running repository dispatcher or conveyor loop", leadership)
        self.assertIn("Never silently expand CTO or dispatcher authority", leadership)
        self.assertIn("Cap the loop at **two** revision rounds", leadership)
        self.assertIn("available once per decision and does not use a round", leadership)
        self.assertIn("purely technical inside CTO decision rights, do not escalate it to the owner", leadership)

    def test_delivery_requires_independent_tail_audit(self):
        execution = flat(REFS / "execution-mode.md")
        audit, gate = execution.split("## Tail audit", 1)[1].split("## Completion gate", 1)
        requirements = json.loads(read_text(REFS / "onboarding.json"))["requirements"]
        dependency = next(item for item in requirements if item["id"] == "tail-audit")
        name = dependency["check"]["target_skill"]
        self.assertEqual(name, "x9-tail-audit")
        for term in (name, "NOT_PROVEN", "OWNER-ACCEPTED", "reopen bar", "non-convergence"):
            self.assertIn(term, audit)
        self.assertIn(f"`{name}` returned `PASS` on the integrated result", gate)

        method = flat(SKILL_ROOT.parent / name / "SKILL.md")
        self.assertIn("fresh read-only auditor", method)
        self.assertIn("Prefer a different model family", method)
        self.assertIn("A fresh agent of the same family qualifies", method)

    def test_mode_guides_and_artifact_contracts(self):
        skill = flat(SKILL_ROOT / "SKILL.md")
        for guide, contracts in {
            "leadership": ("execution-mode.md", "judge.md"),
            "decision-map": ("map-format.md",),
            "task-graph": ("work-item-contract.md", "publication-boundary.md"),
        }.items():
            with self.subTest(guide=guide):
                self.assertIn(f"(references/{guide}.md)", skill)
                body = flat(REFS / f"{guide}.md")
                for contract in contracts:
                    self.assertIn(f"({contract})", body)

    def test_task_graph_local_file_default_and_publication_boundary(self):
        skill = flat(SKILL_ROOT / "SKILL.md")
        self.assertIn("local Markdown file by default", skill)
        self.assertIn("chat-only or read-only", skill)

        task_graph = flat(REFS / "task-graph.md")
        self.assertIn("Write the full draft to a local Markdown file by default", task_graph)
        self.assertIn("`docs/task-graphs/<stable-slug>.md`", task_graph)
        self.assertIn("chat-only or strictly read-only", task_graph)
        self.assertIn("when local file writes are unavailable", task_graph)

        publication = read_text(REFS / "publication-boundary.md")
        self.assertNotIn("## Local save", publication)
        self.assertIn("[task-graph.md](task-graph.md)", publication)

    def test_owner_brief_fields_and_cross_links(self):
        brief = flat(REFS / "owner-brief.md")
        for field in (
            "**Recommendation**",
            "**Evidence**",
            "**Why**",
            "**Allowed now**",
            "**Owner action**",
            "**Next**",
        ):
            with self.subTest(field=field):
                self.assertIn(field, brief)

        leadership = flat(REFS / "leadership.md")
        self.assertIn("[owner brief](owner-brief.md)", leadership)
        self.assertIn("(prompt-mode.md#shared-prompt-rules)", leadership)
        self.assertIn("(prompt-mode.md#shared-prompt-rules)", flat(REFS / "judge.md"))

        for ref_name in ("judge.md", "grounding.md", "execution-mode.md"):
            with self.subTest(ref=ref_name):
                self.assertIn("[owner brief](owner-brief.md)", flat(REFS / ref_name))

    def test_gate_recommendation_enum_and_automatic_judge_yaml_contract(self):
        gate = read_text(REFS / "architecture-decision-gate.md")
        for value in (
            "`NOT_APPLICABLE`",
            "`IMPLEMENTATION_READY`",
            "`EXPERIMENT_ONLY`",
            "`DO_NOT_IMPLEMENT`",
            "`AWAITING_CRITIQUE`",
            "`AWAITING_USER_DECISION`",
        ):
            with self.subTest(enum=value):
                self.assertIn(value, gate)

        automatic = read_text(REFS / "automatic-judge.md")
        self.assertIn("status: PASS | UPDATED | NEEDS_HUMAN_DECISION | NOT_PROVEN", automatic)
        for key in (
            "target_document:",
            "changed_paths:",
            "applied_finding_ids:",
            "decision_items:",
            "evidence_checked:",
            "verification:",
            "summary:",
        ):
            with self.subTest(key=key):
                self.assertIn(key, automatic)


if __name__ == "__main__":
    unittest.main()
