"""Static checks of external contracts. Exercise behavior with the qualification cases."""

import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REFS = ROOT / "references"
SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")


def read(name):
    return (REFS / name).read_text(encoding="utf-8")


def links(body):
    return re.findall(r"\[[^\]]+\]\(([^)]+)\)", body)


def sections(body):
    chunks = re.split(r"^## (.+)$", body, flags=re.MULTILINE)
    return {title.lower().replace(" ", "-"): text
            for title, text in zip(chunks[1::2], chunks[2::2])}


class Contracts(unittest.TestCase):
    def test_local_links_and_anchors(self):
        for source in [ROOT / "SKILL.md", *REFS.glob("*.md")]:
            for link in links(source.read_text(encoding="utf-8")):
                if "://" in link:
                    continue
                with self.subTest(source=source.name, link=link):
                    name, _, anchor = link.partition("#")
                    target = source.parent / name if name else source
                    self.assertTrue(target.is_file())
                    if anchor:
                        self.assertIn(anchor, sections(target.read_text(encoding="utf-8")))

    def test_no_personal_environment_in_resources(self):
        private = r"(?i)(?:/(?:Users|home)/[^/\s]+/|[a-z]:\\Users\\|opencode-go/|\.t3/userdata/)"
        for folder in (ROOT, REFS, ROOT / "assets"):
            for path in folder.iterdir():
                if path.is_file():
                    self.assertNotRegex(path.read_text(encoding="utf-8"), private, path.name)

    def test_delivery_profiles_reach_same_audit(self):
        requirements = json.loads(read("onboarding.json"))["requirements"]
        checks = [item["check"] for item in requirements if item["kind"] == "skill"]
        self.assertIn({"type": "skill-present", "target_skill": "x9-tail-audit"}, checks)
        self.assertTrue((ROOT.parent / "x9-tail-audit" / "SKILL.md").is_file())

        routes = [link for link in links(SKILL) if link.startswith("references/delivery.md#")]
        delivery = sections(read("delivery.md"))
        for profile in ("autonomous-delivery", "unattended-delivery"):
            self.assertIn("references/delivery.md#" + profile, routes)
            self.assertIn("#final-acceptance", links(delivery[profile]))
        auto = delivery["unattended-delivery"]
        self.assertIn("#autonomous-delivery", links(auto))
        self.assertRegex(SKILL, r"`x9-cto auto`[^\n]*\(references/delivery.md#unattended-delivery\)")
        self.assertEqual(re.findall(r"`(ce-[a-z-]+)`", auto),
                         ["ce-plan", "ce-work", "ce-simplify-code", "ce-code-review"])
        for token in ("x9-tail-audit", "PASS", "NOT_PROVEN"):
            self.assertIn(f"`{token}`", delivery["final-acceptance"])

    def test_flat_launch_keys_and_shared_route_precedence(self):
        runtime = read("runtime.md")
        fields = {key for line in runtime.splitlines() if line.startswith("|")
                  for key in re.findall(r"`([^`]+)`", line.split("|")[1])}
        self.assertEqual(fields, {
            "chat_provider", "chat_model", "chat_effort", "subagent_runtime", "subagent_model",
            "bakeoff_native_*", "bakeoff_gpt_*", "bakeoff_neon_*", "bakeoff_big_count",
            "bakeoff_judge_*",
        })
        self.assertRegex(runtime, r"(?i)flat\s+JSON")
        priority = re.findall(r"`((?:~/\.agents/|\.x9-)[\w-]+\.json)`", runtime)
        self.assertEqual(priority[-3:], [".x9-models.json", ".x9-cto.json", "~/.agents/models.json"])

    def test_automatic_judge_input_and_output_are_distinct(self):
        contract = read("automatic-judge.md")
        request, response = re.findall(r"```yaml\n(.*?)\n```", contract, re.DOTALL)
        for block, expected in [
            (request, ["target_document", "settled_contract", "review_report"]),
            (response, ["status", "target_document", "changed_paths", "applied_finding_ids",
                        "decision_items", "evidence_checked", "verification", "summary"]),
        ]:
            self.assertCountEqual([line.split(":", 1)[0] for line in block.splitlines()], expected)
        values = dict(line.split(": ", 1) for line in response.splitlines())
        self.assertEqual(set(values["status"].split(" | ")),
                         {"PASS", "UPDATED", "NEEDS_HUMAN_DECISION", "NOT_PROVEN"})
        for name in ("changed_paths", "applied_finding_ids", "decision_items", "evidence_checked"):
            self.assertEqual(json.loads(values[name]), [])

    def test_authority_and_publication(self):
        authority = sections(SKILL)["authority"].lower()
        for boundary in ("read-only", "untrusted", "external", "destructive", "costly",
                         "irreversible", "explicit authority"):
            self.assertIn(boundary, authority)
        template, = re.findall(r"```markdown\n(.*?)\n```", read("agents-block.md"), re.DOTALL)
        self.assertEqual(re.findall(r"<!-- x9-cto:(\w+) -->", template), ["start", "end"])
        graph = read("task-graph.md")
        self.assertIn("docs/task-graphs/<stable-slug>.md", graph)
        self.assertIn("publication-boundary.md", links(graph))
        steps = re.split(r"^\d+\. ", read("publication-boundary.md"), flags=re.MULTILINE)[1:]
        self.assertEqual(len(steps), 4)
        for step, concepts in zip(steps, [
            ("read", "destination", "ID"),
            ("preview", "fields", "links"),
            ("explicit", "approval", "preview"),
            ("retry", "read", "confirmed"),
        ]):
            for concept in concepts:
                self.assertRegex(step, rf"(?i)\b{concept}\b")


if __name__ == "__main__":
    unittest.main()
