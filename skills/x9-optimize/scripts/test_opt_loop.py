#!/usr/bin/env python3
"""Regression test suite for skills/x9-optimize/scripts/opt_loop.py."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCRIPT_PATH = Path(__file__).resolve().parent / "opt_loop.py"
TEST_EMAIL = "opt-test@users.noreply.github.com"


def run_cli(
    args: Sequence[str], *, cwd: Optional[Path] = None
) -> Tuple[int, str, str, Optional[Dict[str, Any]]]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    parsed: Optional[Dict[str, Any]] = None
    if proc.stdout.strip().startswith("{"):
        try:
            parsed = json.loads(proc.stdout)
        except json.JSONDecodeError:
            parsed = None
    return proc.returncode, proc.stdout, proc.stderr, parsed


def git_run(repo: Path, args: Sequence[str]) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def make_git_repo(root: Path, files: Dict[str, str]) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    git_run(root, ["init", "-q"])
    git_run(root, ["config", "user.name", "Opt Test"])
    git_run(root, ["config", "user.email", TEST_EMAIL])
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    git_run(root, ["add", "-A"])
    git_run(root, ["commit", "-q", "-m", "initial commit"])
    return root


# Harness that reads numeric metric from <target_dir>/metric_val.txt (supports
# comma-separated sequence for deterministic spread) and logs invocation order.
TIMING_HARNESS_PY = """import json, os, sys
from pathlib import Path

target = Path(os.environ["X9_OPT_TARGET_DIR"])
side = os.environ["X9_OPT_SIDE"]
state_dir = Path(os.environ["X9_OPT_STATE_DIR"])
attempt = os.environ["X9_OPT_ATTEMPT"]

order_log = state_dir / "side_order.log"
with order_log.open("a", encoding="utf-8") as fh:
    fh.write(f"{attempt}:{side}\\n")

raw = (target / "metric_val.txt").read_text(encoding="utf-8").strip()
vals = [float(x.strip()) for x in raw.split(",") if x.strip()]
counter_file = state_dir / f"counter_{attempt}_{side}.txt"
idx = int(counter_file.read_text(encoding="utf-8")) if counter_file.exists() else 0
counter_file.write_text(str(idx + 1), encoding="utf-8")
val = vals[idx % len(vals)]
print(json.dumps({"metrics": {"latency_ms": val}, "side": side}))
"""


EVAL_HARNESS_PY = """import os
from pathlib import Path

target = Path(os.environ["X9_OPT_TARGET_DIR"])
side = os.environ["X9_OPT_SIDE"]
fname = "holdout_score.txt" if side == "holdout" else "dev_score.txt"
val = float((target / fname).read_text(encoding="utf-8").strip())
print(f"RESULT score={val:.4f}")
"""


class TestOptLoop(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="x9-opt-test-")
        self.tmp_path = Path(self._tmp.name).resolve()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _create_timing_repo(
        self,
        *,
        baseline_vals: str = "100.0,101.0,99.0,100.5,99.5",
        extra_files: Optional[Dict[str, str]] = None,
    ) -> Path:
        files: Dict[str, str] = {
            "metric_val.txt": baseline_vals + "\n",
            "src/app.py": "VALUE = 1\n",
            "tests/test_app.py": "def test_ok():\n    assert True\n",
            "bench.py": TIMING_HARNESS_PY,
        }
        if extra_files:
            files.update(extra_files)
        return make_git_repo(self.tmp_path / "repo", files)

    # ------------------------------------------------------------------
    # 1. Init safety, frozen hashes, detached baseline worktree
    # ------------------------------------------------------------------

    def test_init_state_dir_safety_frozen_hashes_and_worktree(self) -> None:
        repo = self._create_timing_repo()

        # Refuses state dir inside tracked repo when NOT gitignored.
        unsafe_state = repo / ".opt-state"
        rc, _, _, data = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(unsafe_state),
                "--slug",
                "unsafe-test",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
            ]
        )
        self.assertEqual(rc, 2)
        self.assertIsNotNone(data)
        self.assertEqual(data["error"], "unsafe_state_dir")

        # Refuses missing frozen file.
        outside_state = self.tmp_path / "state-missing-freeze"
        rc, _, _, data = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(outside_state),
                "--slug",
                "missing-freeze",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--freeze",
                "does_not_exist.py",
            ]
        )
        self.assertEqual(rc, 2)
        self.assertEqual(data["error"], "missing_frozen_file")

        # Succeeds in a gitignored dir inside repo.
        (repo / ".gitignore").write_text(".opt-state/\n", encoding="utf-8")
        git_run(repo, ["add", ".gitignore"])
        git_run(repo, ["commit", "-q", "-m", "ignore opt state"])

        rc, _, _, data = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(unsafe_state),
                "--slug",
                "ignored-state-ok",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--unit",
                "ms",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--freeze",
                "bench.py",
            ]
        )
        self.assertEqual(rc, 0, f"Expected init success, got: {data}")
        self.assertTrue(data["ok"])
        self.assertTrue(data["managed_by_tool"])
        self.assertIn("bench.py", data["frozen_files"])

        run_json = json.loads((unsafe_state / "run.json").read_text(encoding="utf-8"))
        self.assertEqual(len(run_json["frozen_hashes"]["bench.py"]["sha256"]), 64)
        bt_path = Path(run_json["baseline"]["path"])
        self.assertTrue(bt_path.is_dir())
        self.assertTrue((bt_path / "bench.py").is_file())

    def test_init_refuses_dirty_tree_unless_allowed(self) -> None:
        repo = self._create_timing_repo()
        (repo / "src" / "app.py").write_text("VALUE = 2\n", encoding="utf-8")
        state_dir = self.tmp_path / "state-dirty"

        rc, _, _, data = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "dirty-check",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
            ]
        )
        self.assertEqual(rc, 2)
        self.assertEqual(data["error"], "dirty_working_tree")

        rc, _, _, data = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "dirty-check",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--allow-dirty-init",
            ]
        )
        self.assertEqual(rc, 0)
        self.assertTrue(data["ok"])

    # ------------------------------------------------------------------
    # 2. Baseline A/A calibration
    # ------------------------------------------------------------------

    def test_baseline_aa_calibration_stats_and_threshold(self) -> None:
        # Samples after 1 discarded warmup (100.0): 101.0, 99.0, 100.5, 99.5, 100.0
        # Spread = 101.0 - 99.0 = 2.0; noise_multiplier=2.5 -> noise_th=5.0
        repo = self._create_timing_repo(baseline_vals="100.0,101.0,99.0,100.5,99.5")
        state_dir = self.tmp_path / "state-baseline"

        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "cal-run",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--unit",
                "ms",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "1",
                "--pairs",
                "5",
                "--noise-multiplier",
                "2.5",
                "--min-delta-pct",
                "2.0",
            ]
        )
        self.assertEqual(rc, 0)

        rc, _, _, base = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0, f"baseline failed: {base}")
        self.assertEqual(base["runs"], 5)
        self.assertAlmostEqual(base["median"], 100.0, places=4)
        self.assertAlmostEqual(base["min_val"], 99.0, places=4)
        self.assertAlmostEqual(base["max_val"], 101.0, places=4)
        self.assertAlmostEqual(base["spread_abs"], 2.0, places=4)
        # max(min_delta_abs=0, 2% of 100=2.0, 2.5 * 2.0 = 5.0) = 5.0
        self.assertAlmostEqual(base["effective_threshold"], 5.0, places=4)
        self.assertTrue((state_dir / "logs" / "baseline.log").is_file())

    # ------------------------------------------------------------------
    # 3. Timing mode evaluation verdicts, rollback, recovery SHA, tests
    # ------------------------------------------------------------------

    def test_timing_mode_verdicts_rollback_recovery_and_touched_tests(self) -> None:
        # Baseline is ~100.0 with spread 2.0 (99..101). noise_multiplier=2.0 -> threshold=4.0.
        repo = self._create_timing_repo(baseline_vals="100.0,101.0,99.0,100.5,99.5")
        state_dir = self.tmp_path / "state-timing"

        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "timing-core",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--unit",
                "ms",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "1",
                "--pairs",
                "5",
                "--auto-commit",
                "--noise-multiplier",
                "2.0",
                "--max-plausible-gain-pct",
                "60.0",
                "--freeze",
                "bench.py",
                "--forbid-glob",
                "forbidden/*",
                "--guard-cmd",
                f"check={sys.executable} -c \"import pathlib, sys; sys.exit(1 if pathlib.Path('FAIL_GUARD').exists() else 0)\"",
                "--max-consecutive-non-keeps",
                "10",
            ]
        )
        self.assertEqual(rc, 0)

        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        # Create a pre-existing untracked file that MUST survive all rollbacks.
        pre_untracked = repo / "user_notes.tmp"
        pre_untracked.write_text("keep my notes\n", encoding="utf-8")

        # --- Attempt 1: Small improvement within noise -> neutral -> auto-reverts ---
        rc, _, _, b1 = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "tiny tweak"]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(b1["attempt_id"], 1)

        (repo / "metric_val.txt").write_text("98.5,99.0,98.0,98.5,98.5\n", encoding="utf-8")
        (repo / "src" / "app.py").write_text("VALUE = 99\n", encoding="utf-8")
        new_untracked = repo / "scratch" / "gen_file.txt"
        new_untracked.parent.mkdir(parents=True, exist_ok=True)
        new_untracked.write_text("temporary artifact\n", encoding="utf-8")

        rc, _, _, e1 = run_cli(
            [
                "evaluate",
                "--state-dir",
                str(state_dir),
                "--reopen-condition",
                "retest after reducing variance",
            ]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(e1["verdict"], "neutral")
        self.assertTrue(e1["rollback_verified"])
        self.assertEqual((repo / "src" / "app.py").read_text(encoding="utf-8"), "VALUE = 1\n")
        self.assertFalse(new_untracked.exists())
        self.assertFalse(new_untracked.parent.exists())
        self.assertTrue(pre_untracked.exists())
        self.assertEqual(pre_untracked.read_text(encoding="utf-8"), "keep my notes\n")
        # Verify recovery_sha actually captures both tracked edit and new untracked file!
        rec_sha = e1["recovery_sha"]
        self.assertIsNotNone(rec_sha)
        shown = git_run(repo, ["show", f"{rec_sha}:scratch/gen_file.txt"])
        self.assertEqual(shown, "temporary artifact")
        shown_app = git_run(repo, ["show", f"{rec_sha}:src/app.py"])
        self.assertEqual(shown_app, "VALUE = 99")
        # Verify balanced BC, CB, BC, CB, BC pair ordering.
        self.assertEqual(e1["metrics"]["pair_orders"], ["BC", "CB", "BC", "CB", "BC"])

        # --- Attempt 2: Regression -> discard -> auto-reverts ---
        rc, _, _, _ = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "slower path"]
        )
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("120.0\n", encoding="utf-8")
        rc, _, _, e2 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e2["verdict"], "discard")
        self.assertTrue(e2["rollback_verified"])
        self.assertTrue(pre_untracked.exists())

        # --- Attempt 3: Suspicious gain (>60%) -> inconclusive + suspicious_gain + reverts ---
        rc, _, _, _ = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "suspicious shortcut"]
        )
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("10.0\n", encoding="utf-8")
        rc, _, _, e3 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e3["verdict"], "inconclusive")
        self.assertTrue(e3["suspicious_gain"])
        self.assertTrue(e3["rollback_verified"])

        # --- Attempt 4: Frozen harness tampered -> harness_tampered + reverts ---
        rc, _, _, _ = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "cheat bench"]
        )
        self.assertEqual(rc, 0)
        orig_bench = (repo / "bench.py").read_text(encoding="utf-8")
        (repo / "bench.py").write_text(orig_bench + "# tampered\n", encoding="utf-8")
        rc, _, _, e4 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e4["verdict"], "harness_tampered")
        self.assertTrue(e4["rollback_verified"])
        self.assertEqual((repo / "bench.py").read_text(encoding="utf-8"), orig_bench)

        # --- Attempt 5: Guard failure -> guard_fail + reverts ---
        rc, _, _, _ = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "breaks guard"]
        )
        self.assertEqual(rc, 0)
        (repo / "FAIL_GUARD").write_text("boom\n", encoding="utf-8")
        (repo / "metric_val.txt").write_text("70.0\n", encoding="utf-8")
        rc, _, _, e5 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e5["verdict"], "guard_fail")
        self.assertTrue(e5["rollback_verified"])
        self.assertFalse((repo / "FAIL_GUARD").exists())

        # --- Attempt 6: Forbidden glob violation -> scope_fail + reverts ---
        rc, _, _, _ = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "edit forbidden"]
        )
        self.assertEqual(rc, 0)
        (repo / "forbidden").mkdir(exist_ok=True)
        (repo / "forbidden" / "lock.txt").write_text("nope\n", encoding="utf-8")
        rc, _, _, e6 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e6["verdict"], "scope_fail")
        self.assertTrue(e6["rollback_verified"])
        self.assertFalse((repo / "forbidden" / "lock.txt").exists())

        # --- Attempt 7: Real improvement + test file edited -> keep, test NOT blocked, surfaced ---
        rc, _, _, _ = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "fast cache + test update"]
        )
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("75.0\n", encoding="utf-8")
        (repo / "src" / "app.py").write_text("VALUE = 42\n", encoding="utf-8")
        (repo / "tests" / "test_app.py").write_text(
            "def test_ok():\n    assert 42 == 42\n", encoding="utf-8"
        )
        rc, _, _, e7 = run_cli(
            ["evaluate", "--state-dir", str(state_dir)]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(e7["verdict"], "keep")
        self.assertEqual(e7["touched_tests"], ["tests/test_app.py"])
        self.assertEqual(e7["consecutive_non_keeps"], 0)
        self.assertTrue((state_dir / "logs" / "attempt-007.log").is_file())
        # Auto-commit must NOT have committed the pre-existing untracked file!
        committed_files = git_run(repo, ["show", "--name-only", "--pretty=format:", "HEAD"]).splitlines()
        self.assertNotIn("user_notes.tmp", committed_files)
        self.assertIn("src/app.py", committed_files)
        self.assertIn("tests/test_app.py", committed_files)

        # Verify status and report surface touched tests and rejected hypotheses.
        rc, _, _, st = run_cli(["status", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(st["kept_count"], 1)
        self.assertEqual(st["reverted_count"], 6)
        self.assertEqual(st["kept_touched_tests"], ["tests/test_app.py"])
        self.assertAlmostEqual(st["best_metric"], 75.0, places=4)
        self.assertTrue(
            any(
                r["reopen_condition"] == "retest after reducing variance"
                for r in st["rejected_hypotheses"]
            )
        )

        rc, _, _, proof = run_cli(["confirm", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0, proof)
        self.assertTrue(proof["confirmed"])
        report_out = state_dir / "report.md"
        rc, _, _, rep_meta = run_cli(
            [
                "report",
                "--state-dir",
                str(state_dir),
                "--out",
                str(report_out),
                "--terminal-status",
                "COMPLETE",
            ]
        )
        self.assertEqual(rc, 0)
        self.assertTrue(rep_meta["ok"])
        md = report_out.read_text(encoding="utf-8")
        self.assertIn("## Touched tests", md)
        self.assertIn("`tests/test_app.py`", md)
        self.assertIn("attempt #7 (fast cache + test update)", md)
        self.assertIn("## Journal entry", md)
        self.assertIn("retest after reducing variance", md)
        self.assertIn("Latest kept A/B", md)

    # ------------------------------------------------------------------
    # 4. runner_prefix + INFRA_ABORT retry recovery & exhaustion
    # ------------------------------------------------------------------

    def test_runner_prefix_and_infra_abort_handling(self) -> None:
        # Wrapper script simulates host contention via exit code 75 or INFRA_ABORT regex.
        wrapper_py = """import os, subprocess, sys
from pathlib import Path

state_dir = Path(os.environ["X9_OPT_STATE_DIR"])
budget_file = state_dir / "infra_fail_remaining.txt"
mode_file = state_dir / "infra_mode.txt"

if budget_file.exists():
    rem = int(budget_file.read_text(encoding="utf-8").strip())
    if rem > 0:
        budget_file.write_text(str(rem - 1), encoding="utf-8")
        mode = mode_file.read_text(encoding="utf-8").strip() if mode_file.exists() else "code"
        if mode == "regex":
            print("INFRA_ABORT: runner queue saturated", file=sys.stderr)
            sys.exit(1)
        else:
            sys.exit(75)

proc = subprocess.run(sys.argv[1:])
sys.exit(proc.returncode)
"""
        repo = self._create_timing_repo(
            baseline_vals="100.0",
            extra_files={"runner_wrap.py": wrapper_py},
        )
        state_dir = self.tmp_path / "state-infra"
        wrapper_path = (repo / "runner_wrap.py").resolve()
        # Put a copy outside repo so it stays reachable from baseline worktree too.
        ext_wrapper = self.tmp_path / "runner_wrap.py"
        ext_wrapper.write_text(wrapper_py, encoding="utf-8")

        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "infra-test",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "3",
                "--runner-prefix",
                f"{sys.executable} {ext_wrapper}",
                "--infra-abort-code",
                "75",
                "--infra-abort-regex",
                "INFRA_ABORT:",
                "--infra-retries",
                "2",
                "--min-delta-abs",
                "5.0",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        # Begin attempt 1 with a winning change.
        rc, _, _, _ = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "infra resilient win"]
        )
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("80.0\n", encoding="utf-8")
        (repo / "src" / "app.py").write_text("VALUE = 7\n", encoding="utf-8")

        # Exhaust retries (fail 10 times with exit code 75) -> infra_abort, NOT counted, NO rollback!
        (state_dir / "infra_fail_remaining.txt").write_text("10\n", encoding="utf-8")
        (state_dir / "infra_mode.txt").write_text("code\n", encoding="utf-8")
        rc, _, _, e_abort = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e_abort["verdict"], "infra_abort")
        self.assertFalse(e_abort["counted"])
        self.assertFalse(e_abort["rolled_back"])
        self.assertTrue(e_abort["pre_attempt_preserved"])
        # Working tree edits and pre_attempt.json must still be intact!
        self.assertTrue((state_dir / "pre_attempt.json").is_file())
        self.assertEqual((repo / "src" / "app.py").read_text(encoding="utf-8"), "VALUE = 7\n")

        rc, _, _, st_mid = run_cli(["status", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(st_mid["attempts_used"], 0)
        self.assertEqual(st_mid["consecutive_non_keeps"], 0)
        self.assertEqual(st_mid["infra_abort_count"], 1)

        # Now simulate a transient regex INFRA_ABORT (fails once, retry succeeds!) -> keep!
        (state_dir / "infra_fail_remaining.txt").write_text("1\n", encoding="utf-8")
        (state_dir / "infra_mode.txt").write_text("regex\n", encoding="utf-8")
        rc, _, _, e_retry_ok = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e_retry_ok["verdict"], "keep")
        self.assertEqual(e_retry_ok["attempt_id"], 1)
        self.assertEqual(e_retry_ok["attempts_used"], 1)
        self.assertFalse((state_dir / "pre_attempt.json").exists())

    # ------------------------------------------------------------------
    # 5. Plateau & Fork-and-Flush signaling + winning streak reset
    # ------------------------------------------------------------------

    def test_plateau_and_fork_and_flush_signaling(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-plateau"

        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "plateau-run",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "3",
                "--min-delta-abs",
                "5.0",
                "--fork-flush-after",
                "2",
                "--max-consecutive-non-keeps",
                "3",
                "--max-attempts",
                "10",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        # 2 consecutive non-keeps trigger fork_and_flush_recommended=True.
        for i in range(1, 3):
            rc, _, _, b = run_cli(
                ["begin", "--state-dir", str(state_dir), "--hypothesis", f"miss-{i}"]
            )
            self.assertEqual(rc, 0)
            self.assertFalse(b["fork_and_flush_recommended"])
            (repo / "metric_val.txt").write_text("105.0\n", encoding="utf-8")
            rc, _, _, ev = run_cli(["evaluate", "--state-dir", str(state_dir)])
            self.assertEqual(rc, 0)
            self.assertEqual(ev["verdict"], "discard")

        # Next begin sees fork_and_flush_recommended=True!
        rc, _, _, b3 = run_cli(
            [
                "begin",
                "--state-dir",
                str(state_dir),
                "--hypothesis",
                "breakthrough",
                "--worker-mode",
                "fork_and_flush",
            ]
        )
        self.assertEqual(rc, 0)
        self.assertTrue(b3["fork_and_flush_recommended"])

        # A kept attempt resets consecutive_non_keeps to 0 (clears fork_and_flush_recommended).
        (repo / "metric_val.txt").write_text("80.0\n", encoding="utf-8")
        rc, _, _, e3 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e3["verdict"], "keep")
        self.assertEqual(e3["consecutive_non_keeps"], 0)
        self.assertFalse(e3["fork_and_flush_recommended"])

        # A second consecutive win keeps fork_and_flush_recommended False.
        rc, _, _, b4 = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "win-2"]
        )
        self.assertEqual(rc, 0)
        self.assertFalse(b4["fork_and_flush_recommended"])
        (repo / "metric_val.txt").write_text("65.0\n", encoding="utf-8")
        rc, _, _, e4 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e4["verdict"], "keep")
        self.assertEqual(e4["consecutive_non_keeps"], 0)

        # Now 3 consecutive non-keeps (note: keeping value at 65.0 is a no-op vs best=65.0 -> discard!).
        for i in range(1, 4):
            rc, _, _, _ = run_cli(
                ["begin", "--state-dir", str(state_dir), "--hypothesis", f"stall-{i}"]
            )
            self.assertEqual(rc, 0)
            (repo / "src" / "app.py").write_text(f"VALUE = {100 + i}\n", encoding="utf-8")
            # metric_val.txt stays 65.0 -> 0 step improvement over already-kept 65.0 -> discard!
            rc, _, _, ev = run_cli(["evaluate", "--state-dir", str(state_dir)])
            self.assertEqual(rc, 0)
            self.assertEqual(ev["verdict"], "discard")
            self.assertTrue(ev["rollback_verified"])
            # Prior uncommitted kept value (65.0) must still be preserved!
            self.assertEqual((repo / "metric_val.txt").read_text(encoding="utf-8"), "65.0\n")

        # Next begin MUST fail with exit code 2 and stop_reason == "plateau".
        rc, _, _, b_stop = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "after plateau"]
        )
        self.assertEqual(rc, 2)
        self.assertFalse(b_stop["can_proceed"])
        self.assertEqual(b_stop["stop_reason"], "plateau")

    def test_budget_attempts_and_wall_time_stops(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-budget"

        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "budget-run",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "2",
                "--max-attempts",
                "1",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "only-1"])
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("80.0\n", encoding="utf-8")
        rc, _, _, e1 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e1["verdict"], "keep")

        rc, _, _, b2 = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "over-budget"])
        self.assertEqual(rc, 2)
        self.assertFalse(b2["can_proceed"])
        self.assertEqual(b2["stop_reason"], "budget_attempts")

        # Simulate elapsed wall time exceeding budget by shifting loop_started_epoch.
        run_path = state_dir / "run.json"
        rd = json.loads(run_path.read_text(encoding="utf-8"))
        rd["budgets"]["max_attempts"] = 10
        rd["state"]["loop_started_epoch"] = time.time() - 600.0
        rd["budgets"]["max_wall_minutes"] = 5.0
        run_path.write_text(json.dumps(rd, indent=2), encoding="utf-8")

        rc, _, _, b3 = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "over-wall"])
        self.assertEqual(rc, 2)
        self.assertFalse(b3["can_proceed"])
        self.assertEqual(b3["stop_reason"], "budget_wall_time")

    # ------------------------------------------------------------------
    # 6. Eval mode with parser-regex + holdout_cmd regression demotion
    # ------------------------------------------------------------------

    def test_eval_mode_with_holdout_regression_and_pass(self) -> None:
        repo = make_git_repo(
            self.tmp_path / "eval-repo",
            {
                "dev_score.txt": "0.70\n",
                "holdout_score.txt": "0.68\n",
                "prompt.txt": "v1\n",
                "eval_runner.py": EVAL_HARNESS_PY,
            },
        )
        state_dir = self.tmp_path / "state-eval"

        rc, _, _, init_data = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "eval-prompt",
                "--mode",
                "eval",
                "--metric-name",
                "accuracy",
                "--direction",
                "higher",
                "--cmd",
                f"{sys.executable} eval_runner.py",
                "--holdout-cmd",
                f"{sys.executable} eval_runner.py",
                "--parser-regex",
                r"RESULT score=([0-9.]+)",
                "--min-delta-abs",
                "0.02",
            ]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(init_data["baseline_mode"], "none")

        rc, _, _, base = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertAlmostEqual(base["median"], 0.70, places=4)
        self.assertAlmostEqual(base["holdout_metric"], 0.68, places=4)

        # Attempt 1 (NO --holdout): dev improves (0.70 -> 0.75) -> keep, holdout_cmd NOT run!
        rc, _, _, _ = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "dev step without holdout"]
        )
        self.assertEqual(rc, 0)
        (repo / "prompt.txt").write_text("v1.5-dev\n", encoding="utf-8")
        (repo / "dev_score.txt").write_text("0.75\n", encoding="utf-8")
        (repo / "holdout_score.txt").write_text("0.50\n", encoding="utf-8")

        rc, _, _, e0 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e0["verdict"], "keep")
        self.assertIsNone(e0["holdout_metric"])
        self.assertFalse(e0["holdout_regression"])
        self.assertFalse((state_dir / "logs" / "holdout-001.log").exists())

        # Attempt 2 (WITH --holdout): Dev improves (0.75 -> 0.80) but holdout regresses (0.68 -> 0.60) -> discard!
        rc, _, _, _ = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "overfit dev"]
        )
        self.assertEqual(rc, 0)
        (repo / "prompt.txt").write_text("v2-overfit\n", encoding="utf-8")
        (repo / "dev_score.txt").write_text("0.80\n", encoding="utf-8")
        (repo / "holdout_score.txt").write_text("0.60\n", encoding="utf-8")

        rc, _, _, e1 = run_cli(["evaluate", "--state-dir", str(state_dir), "--holdout"])
        self.assertEqual(rc, 0)
        self.assertEqual(e1["verdict"], "discard")
        self.assertTrue(e1["holdout_regression"])
        self.assertEqual(e1["reason"], "holdout_regression")
        self.assertTrue(e1["rollback_verified"])
        self.assertEqual((repo / "prompt.txt").read_text(encoding="utf-8"), "v1.5-dev\n")
        self.assertTrue((state_dir / "logs" / "holdout-002.log").is_file())

        # Attempt 3 (WITH --holdout): Dev improves (0.75 -> 0.82) AND holdout improves (0.68 -> 0.74) -> keep!
        rc, _, _, _ = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "generalizable prompt"]
        )
        self.assertEqual(rc, 0)
        (repo / "prompt.txt").write_text("v3-general\n", encoding="utf-8")
        (repo / "dev_score.txt").write_text("0.82\n", encoding="utf-8")
        (repo / "holdout_score.txt").write_text("0.74\n", encoding="utf-8")

        rc, _, _, e2 = run_cli(["evaluate", "--state-dir", str(state_dir), "--holdout"])
        self.assertEqual(rc, 0)
        self.assertEqual(e2["verdict"], "keep")
        self.assertFalse(e2["holdout_regression"])
        self.assertAlmostEqual(e2["holdout_metric"], 0.74, places=4)
        rc, _, _, proof = run_cli(["confirm", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0, proof)
        self.assertTrue(proof["confirmed"])
        self.assertAlmostEqual(proof["metrics"]["holdout_gain"], 0.06)
        self.assertEqual((repo / "prompt.txt").read_text(encoding="utf-8"), "v3-general\n")

    # ------------------------------------------------------------------
    # 7. cleanup-baseline managed vs unmanaged refusal + stdout report
    # ------------------------------------------------------------------

    def test_cleanup_baseline_managed_and_unmanaged(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")

        # Case A: managed worktree -> cleanup succeeds and removes worktree.
        state_managed = self.tmp_path / "state-managed"
        rc, _, _, init_m = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_managed),
                "--slug",
                "cleanup-ok",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
            ]
        )
        self.assertEqual(rc, 0)
        bt_dir = Path(init_m["baseline_path"])
        self.assertTrue(bt_dir.is_dir())

        rc, _, _, clean_res = run_cli(["cleanup-baseline", "--state-dir", str(state_managed)])
        self.assertEqual(rc, 0)
        self.assertTrue(clean_res["removed"])
        self.assertFalse(bt_dir.exists())

        # Case B: unmanaged user-supplied dir -> cleanup-baseline MUST refuse!
        ext_baseline = self.tmp_path / "external-baseline-dir"
        ext_baseline.mkdir()
        (ext_baseline / "sentinel.txt").write_text("do not delete\n", encoding="utf-8")
        state_unmanaged = self.tmp_path / "state-unmanaged"
        rc, _, _, init_u = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_unmanaged),
                "--slug",
                "cleanup-refuse",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--baseline-mode",
                "dir",
                "--baseline-dir",
                str(ext_baseline),
            ]
        )
        self.assertEqual(rc, 0)
        self.assertFalse(init_u["managed_by_tool"])

        rc, _, _, refuse_res = run_cli(["cleanup-baseline", "--state-dir", str(state_unmanaged)])
        self.assertEqual(rc, 2)
        self.assertEqual(refuse_res["error"], "unmanaged_baseline")
        self.assertTrue((ext_baseline / "sentinel.txt").is_file())

        # Stdout report works even with zero kept attempts (shows "None" under Touched tests).
        rc, stdout_md, _, _ = run_cli(
            [
                "report",
                "--state-dir",
                str(state_unmanaged),
                "--terminal-status",
                "BLOCKED",
                "--qualifier",
                "NOT_PROVEN",
            ]
        )
        self.assertEqual(rc, 0)
        self.assertIn("BLOCKED (NOT_PROVEN)", stdout_md)
        self.assertIn("## Touched tests\n\nNone", stdout_md)

    # ------------------------------------------------------------------
    # 8. Strict dominance, allow-glob, empty diff, branch commit rollback
    # ------------------------------------------------------------------

    def test_strict_dominance_allow_glob_empty_diff_and_branch_rollback(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-edge"

        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "edge-cases",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "5",
                "--min-delta-abs",
                "5.0",
                "--allow-glob",
                "metric_val.txt",
                "--allow-glob",
                "src/*",
                "--isolation",
                "branch",
                "--no-auto-commit",
                "--max-consecutive-non-keeps",
                "10",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        # Empty diff -> discard with reason empty_diff.
        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "no changes"])
        self.assertEqual(rc, 0)
        rc, _, _, e_empty = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e_empty["verdict"], "discard")
        self.assertEqual(e_empty["reason"], "empty_diff")

        # Edit outside allow-glob -> scope_fail + rollback.
        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "outside allow"])
        self.assertEqual(rc, 0)
        (repo / "outside.txt").write_text("bad\n", encoding="utf-8")
        rc, _, _, e_scope = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e_scope["verdict"], "scope_fail")
        self.assertFalse((repo / "outside.txt").exists())

        # 4/5 pairs win (4 wins at 80.0, 1 loss at 105.0):
        # Default (non-strict) mode -> keep (4 >= ceil(0.8 * 5) = 4)!
        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "4-of-5 default"])
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("80.0,80.0,80.0,80.0,105.0\n", encoding="utf-8")
        rc, _, _, e_default = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e_default["verdict"], "keep")
        self.assertEqual(e_default["metrics"]["pairs_won"], 4)
        self.assertEqual(e_default["metrics"]["min_pairs_needed"], 4)

        # Branch isolation: worker commits a regressed change + creates untracked file -> rollback resets HEAD!
        base_head = git_run(repo, ["rev-parse", "HEAD"])
        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "committed regression"])
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("125.0\n", encoding="utf-8")
        git_run(repo, ["add", "metric_val.txt"])
        git_run(repo, ["commit", "-q", "-m", "worker temp commit"])
        (repo / "src" / "temp_extra.py").write_text("x = 1\n", encoding="utf-8")

        rc, _, _, e_branch = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e_branch["verdict"], "discard")
        self.assertTrue(e_branch["rollback_verified"])
        self.assertEqual(git_run(repo, ["rev-parse", "HEAD"]), base_head)
        self.assertFalse((repo / "src" / "temp_extra.py").exists())

        # Separate strict-dominance run (init --strict-dominance): 4/5 wins -> inconclusive (needs 5/5)!
        strict_repo = make_git_repo(
            self.tmp_path / "strict-repo",
            {"metric_val.txt": "100.0\n", "bench.py": TIMING_HARNESS_PY},
        )
        strict_state = self.tmp_path / "state-strict"
        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(strict_repo),
                "--state-dir",
                str(strict_state),
                "--slug",
                "strict-dom",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "5",
                "--min-delta-abs",
                "5.0",
                "--strict-dominance",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(strict_state)])
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["begin", "--state-dir", str(strict_state), "--hypothesis", "4-of-5 strict"])
        self.assertEqual(rc, 0)
        (strict_repo / "metric_val.txt").write_text("80.0,80.0,80.0,80.0,105.0\n", encoding="utf-8")
        rc, _, _, e_strict = run_cli(["evaluate", "--state-dir", str(strict_state)])
        self.assertEqual(rc, 0)
        self.assertEqual(e_strict["verdict"], "inconclusive")
        self.assertEqual(e_strict["metrics"]["pairs_won"], 4)
        self.assertEqual(e_strict["metrics"]["min_pairs_needed"], 5)

    # ------------------------------------------------------------------
    # 9. baseline-setup-cmd + begin frozen hash fail-fast
    # ------------------------------------------------------------------

    def test_baseline_setup_cmd_and_begin_tamper_guard(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-setup"

        rc, _, _, init_res = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "setup-check",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "2",
                "--freeze",
                "bench.py",
                "--baseline-setup-cmd",
                f"{sys.executable} -c \"import pathlib; pathlib.Path('built.marker').write_text('ok')\"",
            ]
        )
        self.assertEqual(rc, 0)
        bt_path = Path(init_res["baseline_path"])
        self.assertTrue((bt_path / "built.marker").is_file())
        self.assertFalse((repo / "built.marker").exists())

        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        # Modify frozen file BEFORE begin -> begin must fail fast with exit 2 and harness_tampered!
        (repo / "bench.py").write_text("# altered\n", encoding="utf-8")
        rc, _, _, b_tamper = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "should block"]
        )
        self.assertEqual(rc, 2)
        self.assertFalse(b_tamper["can_proceed"])
        self.assertEqual(b_tamper["stop_reason"], "harness_tampered")

    # ------------------------------------------------------------------
    # 10. --force-rollback & --rollback-reason precedence
    # ------------------------------------------------------------------

    def test_force_rollback_and_rollback_reason_precedence(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-force-rb"

        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "force-rb",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "2",
                "--min-delta-abs",
                "5.0",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        # Worker makes a winning edit but crashes mid-flight -> --force-rollback must abort without running bench.
        rc, _, _, b1 = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "interrupted worker"]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(b1["attempt_id"], 1)
        (repo / "metric_val.txt").write_text("70.0\n", encoding="utf-8")
        (repo / "src" / "app.py").write_text("VALUE = 777\n", encoding="utf-8")

        rc, _, _, e_abort = run_cli(
            [
                "evaluate",
                "--state-dir",
                str(state_dir),
                "--force-rollback",
                "--rollback-reason",
                "worker_crashed_mid_edit",
            ]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(e_abort["status"], "aborted")
        self.assertEqual(e_abort["verdict"], "aborted")
        self.assertEqual(e_abort["reason"], "forced_rollback")
        self.assertEqual(e_abort["rollback_reason"], "worker_crashed_mid_edit")
        self.assertFalse(e_abort["counted"])
        self.assertTrue(e_abort["rollback_verified"])
        self.assertIsNotNone(e_abort["recovery_sha"])
        self.assertEqual(
            git_run(repo, ["show", f"{e_abort['recovery_sha']}:src/app.py"]),
            "VALUE = 777",
        )
        self.assertEqual((repo / "src" / "app.py").read_text(encoding="utf-8"), "VALUE = 1\n")
        self.assertFalse((state_dir / "pre_attempt.json").exists())
        self.assertEqual(e_abort["attempts_used"], 0)
        self.assertEqual(e_abort["consecutive_non_keeps"], 0)

        # Next attempt gets attempt_id == 2 (next_attempt_id incremented), and caller --rollback-reason wins on discard.
        rc, _, _, b2 = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "regressed attempt"]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(b2["attempt_id"], 2)
        (repo / "metric_val.txt").write_text("120.0\n", encoding="utf-8")
        rc, _, _, e_disc = run_cli(
            [
                "evaluate",
                "--state-dir",
                str(state_dir),
                "--rollback-reason",
                "caller_supplied_reason",
            ]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(e_disc["verdict"], "discard")
        self.assertEqual(e_disc["rollback_reason"], "caller_supplied_reason")
        self.assertEqual(e_disc["attempts_used"], 1)

    # ------------------------------------------------------------------
    # 11. Pre-existing untracked edits, pre-staged new files, branch-mode uncommitted keeps
    # ------------------------------------------------------------------

    def test_rollback_pre_untracked_pre_staged_and_branch_commits(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-full-rb"

        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "full-rb",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "2",
                "--min-delta-abs",
                "5.0",
                "--isolation",
                "branch",
                "--no-auto-commit",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        # Attempt 1: creates a new untracked file + edits tracked file, KEPT without --auto-commit.
        rc, _, _, _ = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "keep new helper"]
        )
        self.assertEqual(rc, 0)
        kept_helper = repo / "src" / "kept_helper.py"
        kept_helper.write_text("HELPER = 'v1'\n", encoding="utf-8")
        (repo / "src" / "app.py").write_text("VALUE = 10\n", encoding="utf-8")
        (repo / "metric_val.txt").write_text("80.0\n", encoding="utf-8")
        rc, _, _, e1 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e1["verdict"], "keep")

        # Also add a pre-existing staged new file and another pre-existing untracked file before Attempt 2.
        pre_staged = repo / "src" / "pre_staged.py"
        pre_staged.write_text("STAGED = 'orig'\n", encoding="utf-8")
        git_run(repo, ["add", "src/pre_staged.py"])
        pre_notes = repo / "notes.tmp"
        pre_notes.write_text("important note\n", encoding="utf-8")

        # Attempt 2: modifies kept_helper.py (pre_untracked), modifies pre_staged.py, deletes notes.tmp,
        # and commits a separate file on the branch -> regresses -> MUST restore everything cleanly!
        base_head = git_run(repo, ["rev-parse", "HEAD"])
        rc, _, _, _ = run_cli(
            ["begin", "--state-dir", str(state_dir), "--hypothesis", "mutates all states"]
        )
        self.assertEqual(rc, 0)
        kept_helper.write_text("HELPER = 'corrupted_v2'\n", encoding="utf-8")
        pre_staged.write_text("STAGED = 'mutated'\n", encoding="utf-8")
        pre_notes.unlink()
        (repo / "metric_val.txt").write_text("95.0\n", encoding="utf-8")
        (repo / "worker_committed.txt").write_text("bad commit\n", encoding="utf-8")
        git_run(repo, ["add", "worker_committed.txt"])
        git_run(repo, ["commit", "-q", "-m", "worker accidental commit"])

        rc, _, _, e2 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e2["verdict"], "discard")
        self.assertTrue(e2["rollback_verified"])
        self.assertIn("src/kept_helper.py", e2["changed_files"])
        self.assertIn("notes.tmp", e2["changed_files"])
        # Recovery SHA must capture the modified pre-existing untracked file too.
        self.assertEqual(
            git_run(repo, ["show", f"{e2['recovery_sha']}:src/kept_helper.py"]),
            "HELPER = 'corrupted_v2'",
        )
        # Verify exact restoration of every file + HEAD + staged status!
        self.assertEqual(git_run(repo, ["rev-parse", "HEAD"]), base_head)
        self.assertEqual(kept_helper.read_text(encoding="utf-8"), "HELPER = 'v1'\n")
        self.assertEqual((repo / "src" / "app.py").read_text(encoding="utf-8"), "VALUE = 10\n")
        self.assertEqual((repo / "metric_val.txt").read_text(encoding="utf-8"), "80.0\n")
        self.assertEqual(pre_notes.read_text(encoding="utf-8"), "important note\n")
        self.assertEqual(pre_staged.read_text(encoding="utf-8"), "STAGED = 'orig'\n")
        self.assertFalse((repo / "worker_committed.txt").exists())
        staged_new_after = git_run(
            repo, ["diff", "--cached", "--name-only", "--diff-filter=A"]
        ).splitlines()
        self.assertIn("src/pre_staged.py", staged_new_after)

    # ------------------------------------------------------------------
    # 12. Exact --infra-retries count in timing pairs (no quadratic nesting)
    # ------------------------------------------------------------------

    def test_exact_infra_retries_in_timing_pairs(self) -> None:
        counter_wrapper = """import os, subprocess, sys
from pathlib import Path

state_dir = Path(os.environ["X9_OPT_STATE_DIR"])
count_file = state_dir / "wrapper_calls.txt"
n = int(count_file.read_text(encoding="utf-8")) if count_file.exists() else 0
count_file.write_text(str(n + 1), encoding="utf-8")

if (state_dir / "always_abort").exists():
    sys.exit(75)

proc = subprocess.run(sys.argv[1:])
sys.exit(proc.returncode)
"""
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-exact-retries"
        wrapper_path = self.tmp_path / "count_wrapper.py"
        wrapper_path.write_text(counter_wrapper, encoding="utf-8")

        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "exact-retries",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "3",
                "--runner-prefix",
                f"{sys.executable} {wrapper_path}",
                "--infra-abort-code",
                "75",
                "--infra-retries",
                "2",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "count retries"])
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("80.0\n", encoding="utf-8")
        # Reset wrapper call counter right before evaluate and trigger continuous INFRA_ABORT.
        (state_dir / "wrapper_calls.txt").write_text("0", encoding="utf-8")
        (state_dir / "always_abort").write_text("1", encoding="utf-8")

        rc, _, _, e_abort = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e_abort["verdict"], "infra_abort")
        calls = int((state_dir / "wrapper_calls.txt").read_text(encoding="utf-8"))
        # Must be exactly infra_retries + 1 = 3 invocations (first side of pair 1 fails each try).
        self.assertEqual(calls, 3)

    # ------------------------------------------------------------------
    # 13. Repeatable --qualifier on report (deduplicated in order)
    # ------------------------------------------------------------------

    def test_report_repeatable_qualifier_deduplicated(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-qualifiers"

        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "multi-qual",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
            ]
        )
        self.assertEqual(rc, 0)

        out_md = state_dir / "multi_qual.md"
        rc, _, _, meta = run_cli(
            [
                "report",
                "--state-dir",
                str(state_dir),
                "--out",
                str(out_md),
                "--terminal-status",
                "BLOCKED",
                "--qualifier",
                "DEGRADED",
                "--qualifier",
                "NOT_PROVEN",
                "--qualifier",
                "DEGRADED",
            ]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(meta["qualifiers"], ["DEGRADED", "NOT_PROVEN"])
        md = out_md.read_text(encoding="utf-8")
        self.assertIn("BLOCKED (DEGRADED, NOT_PROVEN)", md)

    # ------------------------------------------------------------------
    # 14. Timing threshold scaling on current_best_est + thermal wave_spread
    # ------------------------------------------------------------------

    def test_timing_threshold_scaling_and_thermal_drift_noisy_env(self) -> None:
        # Calibration has small spread (99.5..100.5 -> spread=1.0), min_delta_pct=10.0.
        # On attempt 1: candidate drops 100 -> 50 (-50%). Kept!
        # On attempt 2: thermal drift pushes BOTH baseline and candidate up across pairs
        # (wave_spread = 20.0 > 2*1.0 -> noisy_environment=True), while candidate beats
        # current_best_est (~50) by 12% (6.0ms, which clears 10% of 50 = 5.0ms, whereas
        # 10% of 100 = 10.0ms or 2.0*wave_spread = 40.0ms would have caused false neutral!).
        thermal_bench = """import json, os
from pathlib import Path

target = Path(os.environ["X9_OPT_TARGET_DIR"])
side = os.environ["X9_OPT_SIDE"]
state_dir = Path(os.environ["X9_OPT_STATE_DIR"])
attempt = int(os.environ["X9_OPT_ATTEMPT"])
mult = float((target / "mult.txt").read_text(encoding="utf-8").strip())
cfile = state_dir / f"tidx_{attempt}_{side}.txt"
idx = int(cfile.read_text(encoding="utf-8")) if cfile.exists() else 0
cfile.write_text(str(idx + 1), encoding="utf-8")
if attempt == 0:
    base_seq = [100.0, 100.5, 99.5, 100.0, 100.2]
elif attempt == 1:
    base_seq = [100.0, 100.0, 100.0, 100.0, 100.0]
else:
    # Thermal drift across pairs: wave_spread = 20.0 while paired ratio stays clean.
    base_seq = [90.0, 95.0, 100.0, 105.0, 110.0]
val = base_seq[idx % len(base_seq)] * mult
print(json.dumps({"latency": val}))
"""
        repo = make_git_repo(
            self.tmp_path / "thermal-repo",
            {"mult.txt": "1.0\n", "bench.py": thermal_bench},
        )
        state_dir = self.tmp_path / "state-thermal"
        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "thermal",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "latency",
                "--warmup",
                "0",
                "--pairs",
                "5",
                "--min-delta-pct",
                "10.0",
                "--noise-multiplier",
                "2.0",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, base = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertAlmostEqual(base["spread_abs"], 1.0, places=4)

        # Attempt 1: mult 1.0 -> 0.50 (50% faster).
        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "halve latency"])
        self.assertEqual(rc, 0)
        (repo / "mult.txt").write_text("0.50\n", encoding="utf-8")
        rc, _, _, e1 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e1["verdict"], "keep")

        # Attempt 2: mult 0.50 -> 0.44 (12% faster than current best 0.50) under 20ms wave drift.
        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "another 12pct under drift"])
        self.assertEqual(rc, 0)
        (repo / "mult.txt").write_text("0.44\n", encoding="utf-8")
        rc, _, _, e2 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e2["verdict"], "keep", f"Expected keep, got: {e2}")
        self.assertTrue(e2["metrics"]["noisy_environment"])
        self.assertAlmostEqual(e2["metrics"]["wave_spread_abs"], 20.0, places=4)
        self.assertAlmostEqual(e2["metrics"]["current_best_est"], 50.0, places=4)
        self.assertAlmostEqual(e2["metrics"]["effective_threshold"], 5.0, places=4)

    # ------------------------------------------------------------------
    # 15. Process-group timeout kill + safe non-UTF-8 stdout decoding
    # ------------------------------------------------------------------

    def test_process_group_timeout_kills_child_and_safe_non_utf8_decoding(self) -> None:
        if os.name == "nt":
            self.skipTest("POSIX process group test")
        pid_file = self.tmp_path / "spawned_child.pid"
        # Spawns a detached-looking child sleep process and emits invalid UTF-8 bytes before hanging.
        hang_script = (
            "import os, subprocess, sys, time; "
            f"p = subprocess.Popen([{sys.executable!r}, '-c', 'import time; time.sleep(60)']); "
            f"open({str(pid_file)!r}, 'w').write(str(p.pid)); "
            "sys.stdout.buffer.write(b'partial\\xff\\xfeoutput\\n'); sys.stdout.buffer.flush(); "
            "time.sleep(60)"
        )
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-pgkill"
        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "pgkill",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "2",
                "--timeout-sec",
                "0.6",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        # Swap candidate command in run.json for a non-UTF-8 + child-spawning timeout test.
        run_path = state_dir / "run.json"
        rd = json.loads(run_path.read_text(encoding="utf-8"))
        rd["harness"]["cmd"] = f"{sys.executable} -c {json.dumps(hang_script)}"
        run_path.write_text(json.dumps(rd, indent=2), encoding="utf-8")

        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "hang child"])
        self.assertEqual(rc, 0)
        (repo / "src" / "app.py").write_text("VALUE = 2\n", encoding="utf-8")
        rc, _, _, ev = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(ev["verdict"], "crash")
        self.assertIn("timeout", ev["reason"])
        self.assertTrue(pid_file.is_file())
        child_pid = int(pid_file.read_text(encoding="utf-8").strip())
        # Verify the spawned child process was terminated with the process group!
        alive = True
        for _ in range(20):
            try:
                os.kill(child_pid, 0)
                time.sleep(0.05)
            except ProcessLookupError:
                alive = False
                break
        self.assertFalse(alive, f"Spawned child PID {child_pid} survived timeout killpg!")
        log_text = (state_dir / "logs" / "attempt-001.log").read_text(encoding="utf-8")
        self.assertIn("partial", log_text)

    # ------------------------------------------------------------------
    # 16. runner_prefix sh -c wrapping with compound cmd && cmd2 + INFRA_ABORT
    # ------------------------------------------------------------------

    def test_runner_prefix_compound_command_and_infra_abort(self) -> None:
        if os.name == "nt":
            self.skipTest("POSIX sh -c wrapper test")
        wrapper = self.tmp_path / "prefix_check.py"
        wrapper.write_text(
            """import os, subprocess, sys
from pathlib import Path
state_dir = Path(os.environ["X9_OPT_STATE_DIR"])
if (state_dir / "abort_now").exists():
    sys.exit(75)
env = os.environ.copy()
env["PREFIX_ACTIVE"] = "yes"
proc = subprocess.run(sys.argv[1:], env=env)
sys.exit(proc.returncode)
""",
            encoding="utf-8",
        )
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-compound"
        # Compound command with && where BOTH commands require PREFIX_ACTIVE=yes!
        compound_cmd = (
            f"{sys.executable} -c \"import os, sys; sys.exit(0 if os.environ.get('PREFIX_ACTIVE')=='yes' else 3)\" "
            f"&& {sys.executable} -c \"import os, sys; sys.exit(0 if os.environ.get('PREFIX_ACTIVE')=='yes' else 4)\" "
            f"&& {sys.executable} bench.py"
        )
        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "compound",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                compound_cmd,
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "2",
                "--runner-prefix",
                f"{sys.executable} {wrapper}",
                "--infra-abort-code",
                "75",
                "--infra-retries",
                "0",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, base = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0, f"Compound cmd should run inside prefix: {base}")

        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "abort compound"])
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("80.0\n", encoding="utf-8")
        (state_dir / "abort_now").write_text("1", encoding="utf-8")
        rc, _, _, ev = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(ev["verdict"], "infra_abort")

    # ------------------------------------------------------------------
    # 17. --candidate-setup-cmd once per evaluate + --setup-timeout-sec guard_timeout
    # ------------------------------------------------------------------

    def test_candidate_setup_cmd_and_guard_timeout(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-cand-setup"
        setup_counter = self.tmp_path / "cand_setup_count.txt"
        cand_setup = (
            f"{sys.executable} -c \"import os, pathlib; "
            f"p = pathlib.Path({str(setup_counter)!r}); "
            "n = int(p.read_text()) if p.exists() else 0; p.write_text(str(n+1)); "
            "pathlib.Path('built_cand.flag').write_text(os.environ['X9_OPT_SIDE'])\""
        )
        # Guard checks built_cand.flag exists (proving candidate_setup ran BEFORE guard!),
        # and sleeps if SLOW_GUARD file exists (testing --setup-timeout-sec -> guard_timeout:<name>).
        guard_cmd = (
            f"verify={sys.executable} -c \"import pathlib, sys, time; "
            "time.sleep(5) if pathlib.Path('SLOW_GUARD').exists() else None; "
            "sys.exit(0 if pathlib.Path('built_cand.flag').exists() else 1)\""
        )
        # Create built_cand.flag before init so baseline preflight guard passes.
        (repo / "built_cand.flag").write_text("init", encoding="utf-8")
        (repo / ".gitignore").write_text("built_cand.flag\n", encoding="utf-8")
        git_run(repo, ["add", ".gitignore"])
        git_run(repo, ["commit", "-q", "-m", "add built flag"])

        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "cand-setup",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "3",
                "--min-delta-abs",
                "5.0",
                "--candidate-setup-cmd",
                cand_setup,
                "--setup-timeout-sec",
                "0.7",
                "--guard-cmd",
                guard_cmd,
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        # Attempt 1: candidate_setup runs ONCE before guard & measurement -> keep!
        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "with cand setup"])
        self.assertEqual(rc, 0)
        (repo / "built_cand.flag").unlink()
        (repo / "metric_val.txt").write_text("80.0\n", encoding="utf-8")
        rc, _, _, e1 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e1["verdict"], "keep")
        self.assertEqual(int(setup_counter.read_text(encoding="utf-8")), 1)
        self.assertEqual((repo / "built_cand.flag").read_text(encoding="utf-8"), "candidate_setup")

        # Attempt 2: guard exceeds --setup-timeout-sec -> guard_fail with reason guard_timeout:verify!
        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "slow guard"])
        self.assertEqual(rc, 0)
        (repo / "SLOW_GUARD").write_text("1", encoding="utf-8")
        rc, _, _, e2 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e2["verdict"], "guard_fail")
        self.assertEqual(e2["reason"], "guard_timeout:verify")
        self.assertTrue(e2["rollback_verified"])

    # ------------------------------------------------------------------
    # 18. Preflight guard fail, paired A/A side_bias, dirty snapshot, timing+none refusal
    # ------------------------------------------------------------------

    def test_baseline_preflight_guard_side_bias_dirty_snapshot_and_none_refusal(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")

        # (a) Refuse --mode timing --baseline-mode none without explicit --baseline-cmd.
        rc, _, _, bad_none = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(self.tmp_path / "state-none-refuse"),
                "--slug",
                "none-bad",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--baseline-mode",
                "none",
            ]
        )
        self.assertEqual(rc, 2)
        self.assertEqual(bad_none["error"], "invalid_baseline_config")

        # (b) Baseline preflight guard failure stops calibration cleanly.
        state_gfail = self.tmp_path / "state-base-guard"
        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_gfail),
                "--slug",
                "base-guard",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--guard-cmd",
                f"preflight={sys.executable} -c \"import sys; sys.exit(1)\"",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, bg = run_cli(["baseline", "--state-dir", str(state_gfail)])
        self.assertEqual(rc, 2)
        self.assertEqual(bg["error"], "baseline_guard_failed")
        self.assertEqual(bg["failed_guard"], "preflight")

        # (c) Paired A/A calibration catches systematic side_bias!
        biased_bench = (
            "import json, os; "
            "val = 100.0 if os.environ['X9_OPT_SIDE']=='baseline' else 80.0; "
            "print(json.dumps({'v': val}))"
        )
        state_bias = self.tmp_path / "state-bias"
        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_bias),
                "--slug",
                "bias-check",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} -c {json.dumps(biased_bench)}",
                "--metric-json-key",
                "v",
                "--warmup",
                "0",
                "--pairs",
                "5",
                "--min-delta-abs",
                "5.0",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, b_bias = run_cli(["baseline", "--state-dir", str(state_bias)])
        self.assertEqual(rc, 2)
        self.assertEqual(b_bias["error"], "side_bias")
        self.assertAlmostEqual(b_bias["aa_paired_median"], 20.0, places=4)

        # (d) --allow-dirty-init snapshots dirty tracked + untracked files into baseline worktree!
        (repo / "src" / "app.py").write_text("VALUE = 999\n", encoding="utf-8")
        (repo / "dirty_extra.txt").write_text("dirty untracked\n", encoding="utf-8")
        state_dirty_snap = self.tmp_path / "state-dirty-snap"
        rc, _, _, init_d = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dirty_snap),
                "--slug",
                "dirty-snap",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--allow-dirty-init",
            ]
        )
        self.assertEqual(rc, 0)
        bt_path = Path(init_d["baseline_path"])
        self.assertEqual((bt_path / "src" / "app.py").read_text(encoding="utf-8"), "VALUE = 999\n")
        self.assertEqual((bt_path / "dirty_extra.txt").read_text(encoding="utf-8"), "dirty untracked\n")

    # ------------------------------------------------------------------
    # 19. Wall-clock budget starts on first begin (ignores idle wait after init)
    # ------------------------------------------------------------------

    def test_wall_clock_budget_starts_on_first_begin(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-wall-start"
        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "wall-start",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "2",
                "--max-wall-minutes",
                "5.0",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        # Simulate 60 minutes of idle time between init and first begin -> must STILL proceed!
        run_path = state_dir / "run.json"
        rd = json.loads(run_path.read_text(encoding="utf-8"))
        rd["created_at_epoch"] = time.time() - 3600.0
        run_path.write_text(json.dumps(rd, indent=2), encoding="utf-8")

        rc, _, _, b1 = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "first begin after idle"])
        self.assertEqual(rc, 0)
        self.assertTrue(b1["can_proceed"])
        self.assertEqual(b1["elapsed_wall_minutes"], 0.0)
        self.assertGreaterEqual(b1["calendar_elapsed_minutes"], 59.0)

        rd_after = json.loads(run_path.read_text(encoding="utf-8"))
        self.assertIsNotNone(rd_after["state"]["loop_started_epoch"])

    # ------------------------------------------------------------------
    # 20. --isolation branch, auto-commit pathspec isolation, pre-commit hook fail,
    #     head/branch drift detection, and init --force cleanup
    # ------------------------------------------------------------------

    def test_branch_isolation_auto_commit_hook_failure_drift_and_force_reinit(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")
        git_run(repo, ["checkout", "-B", "main"])
        state_dir = self.tmp_path / "state-branch-iso"

        rc, _, _, init_res = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "speed-wave",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "2",
                "--min-delta-abs",
                "5.0",
                "--isolation",
                "branch",
            ]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(init_res["branch_name"], "x9-opt/speed-wave")
        self.assertTrue(init_res["auto_commit"])
        self.assertEqual(git_run(repo, ["symbolic-ref", "--short", "HEAD"]), "x9-opt/speed-wave")

        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        # Stage an unrelated file BEFORE begin — auto-commit MUST NOT sweep it into the commit!
        (repo / "unrelated_staged.txt").write_text("do not commit me\n", encoding="utf-8")
        git_run(repo, ["add", "unrelated_staged.txt"])

        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "isolated commit"])
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("80.0\n", encoding="utf-8")
        (repo / "src" / "new_opt.py").write_text("FAST = True\n", encoding="utf-8")
        rc, _, _, e1 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e1["verdict"], "keep")
        committed = git_run(repo, ["show", "--name-only", "--pretty=format:", "HEAD"]).splitlines()
        self.assertIn("metric_val.txt", committed)
        self.assertIn("src/new_opt.py", committed)
        self.assertNotIn("unrelated_staged.txt", committed)
        staged_still = git_run(repo, ["diff", "--cached", "--name-only"]).splitlines()
        self.assertIn("unrelated_staged.txt", staged_still)

        # Failing pre-commit hook -> exit 2 with code=commit_failed, pre_attempt preserved!
        hook_path = repo / ".git" / "hooks" / "pre-commit"
        hook_path.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook_path.chmod(0o755)
        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "hook fail"])
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("60.0\n", encoding="utf-8")
        rc, _, _, e_hook = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 2)
        self.assertEqual(e_hook["error"], "commit_failed")
        self.assertTrue(e_hook["pre_attempt_preserved"])
        self.assertTrue((state_dir / "pre_attempt.json").is_file())
        hook_path.unlink()
        # Cleanly abort the stuck attempt.
        rc, _, _, _ = run_cli(["evaluate", "--state-dir", str(state_dir), "--force-rollback"])
        self.assertEqual(rc, 0)

        # Unstage unrelated file and simulate HEAD drift -> begin detects head_drifted!
        git_run(repo, ["rm", "-f", "--cached", "unrelated_staged.txt"])
        (repo / "unrelated_staged.txt").unlink()
        (repo / "stray.txt").write_text("external commit\n", encoding="utf-8")
        git_run(repo, ["add", "stray.txt"])
        git_run(repo, ["commit", "-q", "-m", "external commit"])
        rc, _, _, b_drift = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "after drift"])
        self.assertEqual(rc, 2)
        self.assertEqual(b_drift["stop_reason"], "head_drifted")

        # Switch back to main -> begin detects wrong_branch!
        git_run(repo, ["checkout", "-q", "main"])
        rc, _, _, b_branch = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "wrong branch"])
        self.assertEqual(rc, 2)
        self.assertEqual(b_branch["stop_reason"], "wrong_branch")

        # init --force cleans stale pre_attempt.json and previous managed baseline-worktree!
        (state_dir / "pre_attempt.json").write_text('{"attempt_id": 99}\n', encoding="utf-8")
        old_bt = Path(init_res["baseline_path"])
        self.assertTrue(old_bt.is_dir())
        rc, _, _, reinit = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "speed-wave-2",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--force",
            ]
        )
        self.assertEqual(rc, 0, f"init --force failed: {reinit}")
        self.assertFalse((state_dir / "pre_attempt.json").exists())

    # ------------------------------------------------------------------
    # 21. confirm subcommand + report integration
    # ------------------------------------------------------------------

    def test_confirm_subcommand_and_report_integration(self) -> None:
        repo = make_git_repo(
            self.tmp_path / "confirm-repo",
            {
                "metric_val.txt": "100.0\n",
                "bench.py": TIMING_HARNESS_PY,
                "holdout.py": (
                    "import json, os; from pathlib import Path; "
                    "v = float((Path(os.environ['X9_OPT_STATE_DIR'])/'holdout_val.txt').read_text().strip()); "
                    "print(json.dumps({'metrics': {'latency_ms': v}}))"
                ),
            },
        )
        state_dir = self.tmp_path / "state-confirm"
        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "confirm-run",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--unit",
                "ms",
                "--cmd",
                f"{sys.executable} bench.py",
                "--holdout-cmd",
                f"{sys.executable} holdout.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "3",
                "--min-delta-abs",
                "5.0",
            ]
        )
        self.assertEqual(rc, 0)
        (state_dir / "holdout_val.txt").write_text("100.0\n", encoding="utf-8")
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "real gain"])
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("70.0\n", encoding="utf-8")
        (state_dir / "holdout_val.txt").write_text("75.0\n", encoding="utf-8")
        rc, _, _, e1 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e1["verdict"], "keep")

        rc, _, _, conf = run_cli(["confirm", "--state-dir", str(state_dir), "--pairs", "5"])
        self.assertEqual(rc, 0, f"confirm failed: {conf}")
        self.assertTrue(conf["confirmed"])
        self.assertEqual(conf["metrics"]["pairs_total"], 5)
        self.assertAlmostEqual(conf["metrics"]["paired_median"], 30.0, places=4)
        self.assertAlmostEqual(conf["holdout_metric"], 75.0, places=4)
        self.assertFalse(conf["holdout_regression"])

        out_md = state_dir / "confirm_report.md"
        rc, _, _, rep_meta = run_cli(["report", "--state-dir", str(state_dir), "--out", str(out_md)])
        self.assertEqual(rc, 0)
        self.assertTrue(rep_meta["baseline_cleanup_needed"])
        md = out_md.read_text(encoding="utf-8")
        self.assertIn("**Confirmed:** yes", md)
        self.assertIn("| Confirmed |", md)

        # Holdout regression during confirm sets confirmed=False!
        (state_dir / "holdout_val.txt").write_text("130.0\n", encoding="utf-8")
        rc, _, _, conf_bad = run_cli(["confirm", "--state-dir", str(state_dir), "--pairs", "3"])
        self.assertEqual(rc, 0)
        self.assertFalse(conf_bad["confirmed"])
        self.assertTrue(conf_bad["holdout_regression"])
        rc, _, _, rejected = run_cli(["report", "--state-dir", str(state_dir), "--terminal-status", "COMPLETE"])
        self.assertEqual(rc, 2)
        self.assertEqual(rejected["error"], "unconfirmed_candidate")

    # ------------------------------------------------------------------
    # 22. Touched tests mechanical triage (+N/-M, A/M/D) & expanded globs
    # ------------------------------------------------------------------

    def test_touched_tests_numstat_triage_and_expanded_globs(self) -> None:
        repo = self._create_timing_repo(
            baseline_vals="100.0",
            extra_files={"conftest.py": "FIXTURE = 1\nOLD_LINE = 2\n"},
        )
        state_dir = self.tmp_path / "state-test-triage"
        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "triage",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "2",
                "--min-delta-abs",
                "5.0",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "update tests"])
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("80.0\n", encoding="utf-8")
        # Modify conftest.py (+1/-2), add FooTest.java (+3/-0), delete tests/test_app.py (+0/-2).
        (repo / "conftest.py").write_text("FIXTURE = 2\n", encoding="utf-8")
        (repo / "FooTest.java").write_text("class FooTest {\n  int x = 1;\n}\n", encoding="utf-8")
        (repo / "tests" / "test_app.py").unlink()

        rc, _, _, e1 = run_cli(["evaluate", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(e1["verdict"], "keep")
        stats = {s["file"]: s for s in e1["touched_test_stats"]}
        self.assertEqual(stats["conftest.py"], {"file": "conftest.py", "change_type": "M", "added": 1, "deleted": 2})
        self.assertEqual(stats["FooTest.java"], {"file": "FooTest.java", "change_type": "A", "added": 3, "deleted": 0})
        self.assertEqual(stats["tests/test_app.py"], {"file": "tests/test_app.py", "change_type": "D", "added": 0, "deleted": 2})

        rc, md, _, _ = run_cli(["report", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertIn("`conftest.py` (`M`, `+1/-2`)", md)
        self.assertIn("`FooTest.java` (`A`, `+3/-0`)", md)
        self.assertIn("`tests/test_app.py` (`D`, `+0/-2`)", md)

    # ------------------------------------------------------------------
    # 23. evaluate --max-plausible-gain-pct override + status completeness
    # ------------------------------------------------------------------

    def test_evaluate_max_plausible_override_and_status_completeness(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-override"
        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "override-run",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "2",
                "--min-delta-abs",
                "5.0",
                "--max-plausible-gain-pct",
                "50.0",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        # 80% gain exceeds default 50% bound -> override with --max-plausible-gain-pct 90 allows keep + logs bound_override!
        rc, _, _, _ = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "verified algorithmic win"])
        self.assertEqual(rc, 0)
        (repo / "metric_val.txt").write_text("20.0\n", encoding="utf-8")
        (repo / "src" / "app.py").write_text("VALUE = 80\n", encoding="utf-8")
        rc, _, _, e1 = run_cli(
            ["evaluate", "--state-dir", str(state_dir), "--max-plausible-gain-pct", "90.0"]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(e1["verdict"], "keep")
        self.assertEqual(e1["bound_override"], {"max_plausible_gain_pct": 90.0})

        rc, _, _, st = run_cli(["status", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertFalse(st["head_drifted"])
        self.assertFalse(st["branch_drifted"])
        self.assertTrue(st["baseline_cleanup_needed"])
        self.assertEqual(len(st["kept_hypotheses"]), 1)
        self.assertEqual(st["kept_hypotheses"][0]["hypothesis"], "verified algorithmic win")
        self.assertIn("src/app.py", st["kept_hypotheses"][0]["changed_files"])
        self.assertIsNotNone(st["current_head_sha"])

    def test_remaining_wall_minutes_and_friction_reporting(self) -> None:
        repo = self._create_timing_repo(baseline_vals="100.0")
        state_dir = self.tmp_path / "state-friction"

        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state_dir),
                "--slug",
                "friction-run",
                "--metric-name",
                "latency",
                "--direction",
                "lower",
                "--cmd",
                f"{sys.executable} bench.py",
                "--metric-json-key",
                "metrics.latency_ms",
                "--warmup",
                "0",
                "--pairs",
                "2",
                "--max-wall-minutes",
                "30",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, _ = run_cli(["baseline", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)

        rc, _, _, b1 = run_cli(["begin", "--state-dir", str(state_dir), "--hypothesis", "check clock"])
        self.assertEqual(rc, 0)
        self.assertEqual(b1["max_wall_minutes"], 30.0)
        self.assertEqual(b1["max_attempts"], 20)
        self.assertGreater(b1["remaining_wall_minutes"], 29.0)
        self.assertLessEqual(b1["remaining_wall_minutes"], 30.0)

        rc, _, _, f1 = run_cli(
            [
                "friction",
                "--state-dir",
                str(state_dir),
                "--category",
                "tool",
                "--attempt-id",
                "1",
                "--summary",
                "local profiler exited 0 with empty stdout",
            ]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(f1["friction_count"], 1)

        rc, _, _, st = run_cli(["status", "--state-dir", str(state_dir)])
        self.assertEqual(rc, 0)
        self.assertEqual(st["friction_count"], 1)
        self.assertGreater(st["remaining_wall_minutes"], 29.0)

        rc, report_md, _, _ = run_cli(
            ["report", "--state-dir", str(state_dir), "--terminal-status", "BLOCKED"]
        )
        self.assertEqual(rc, 0)
        self.assertIn("## Environment friction", report_md)
        self.assertIn("`tool` (attempt #1): local profiler exited 0 with empty stdout", report_md)


    def _loop(self, command, *args, expected=0):
        rc, stdout, stderr, data = run_cli([command, "--state-dir", str(self.tmp_path / "state"), *args])
        self.assertEqual(rc, expected, (stdout, stderr))
        return data if data is not None else stdout

    def _start_wave(self, *args):
        repo = self._create_timing_repo(baseline_vals="100")
        self._loop("init", "--repo", str(repo), "--slug", "audit", "--metric-name", "latency",
                   "--direction", "lower", "--cmd", f"{sys.executable} bench.py",
                   "--metric-json-key", "metrics.latency_ms", "--warmup", "0", "--pairs", "2",
                   "--min-delta-abs", "5", *args)
        self._loop("baseline")
        return repo

    def test_preserves_distinct_index_worktree_and_head(self):
        repo = self._start_wave("--auto-commit")
        source = repo / "src/app.py"
        source.write_text("staged\n", encoding="utf-8")
        git_run(repo, ["add", "src/app.py"])
        source.write_text("unstaged\n", encoding="utf-8")
        original_index = git_run(repo, ["write-tree"])
        self._loop("begin", "--hypothesis", "touch partial stage")
        source.write_text("attempt\n", encoding="utf-8")
        (repo / "metric_val.txt").write_text("80", encoding="utf-8")
        self.assertEqual(self._loop("evaluate", expected=2)["error"], "staged_overlap")
        self.assertTrue(self._loop("evaluate", "--force-rollback")["rollback_verified"])
        self.assertEqual(git_run(repo, ["write-tree"]), original_index)
        self.assertEqual(git_run(repo, ["show", ":src/app.py"]), "staged")
        self.assertEqual(source.read_text(encoding="utf-8"), "unstaged\n")
        self.assertEqual(git_run(repo, ["show", "HEAD:src/app.py"]), "VALUE = 1")
        self._loop("begin", "--hypothesis", "index-only edit")
        git_run(repo, ["add", "src/app.py"])
        self.assertTrue(self._loop("evaluate")["rollback_verified"])
        self.assertEqual(git_run(repo, ["write-tree"]), original_index)

    def test_rollback_restores_renames_and_unstaged_additions(self):
        repo = self._start_wave()
        git_run(repo, ["mv", "src/app.py", "src/moved.py"])
        moved = repo / "src/moved.py"
        moved.write_text("before\n", encoding="utf-8")
        extra = repo / "extra"
        extra.write_text("staged", encoding="utf-8")
        git_run(repo, ["add", "-N", "extra"])
        self.assertEqual(self._loop("begin", "--hypothesis", "intent", expected=2)["error"], "intent_to_add")
        git_run(repo, ["add", "extra"])
        extra.write_text("working", encoding="utf-8")
        initial = git_run(repo, ["write-tree"])
        self._loop("begin", "--hypothesis", "rename")
        moved.write_text("attempt\n", encoding="utf-8")
        git_run(repo, ["add", "src/moved.py"])
        git_run(repo, ["restore", "--staged", "extra"])
        extra.write_text("different", encoding="utf-8")
        result = self._loop("evaluate", "--force-rollback")
        self.assertTrue(result["rollback_verified"])
        self.assertEqual(git_run(repo, ["write-tree"]), initial)
        self.assertEqual(moved.read_text(encoding="utf-8"), "before\n")
        self.assertEqual(extra.read_text(encoding="utf-8"), "working")

    def test_rollback_file_directory_conflicts_preserve_ignored_contents(self):
        repo = self._start_wave()
        source = repo / "src/app.py"
        (repo / ".git/info/exclude").write_text("private.txt\n", encoding="utf-8")
        self._loop("begin", "--hypothesis", "file becomes directory")
        source.unlink()
        source.mkdir()
        private = source / "private.txt"
        private.write_text("keep", encoding="utf-8")
        (source / "attempt").write_text("temporary", encoding="utf-8")
        conflict = self._loop("evaluate", "--force-rollback", expected=2)
        self.assertEqual(conflict["error"], "rollback_conflict")
        self.assertEqual(private.read_text(encoding="utf-8"), "keep")
        self.assertTrue((self.tmp_path / "state/pre_attempt.json").exists())
        private.rename(self.tmp_path / "private.txt")
        source.rmdir()
        self.assertTrue(self._loop("evaluate", "--force-rollback")["rollback_verified"])
        self._loop("begin", "--hypothesis", "directory becomes file")
        source.unlink()
        source.parent.rmdir()
        source.parent.write_text("temporary", encoding="utf-8")
        self.assertTrue(self._loop("evaluate", "--force-rollback")["rollback_verified"])
        self.assertEqual(source.read_text(encoding="utf-8"), "VALUE = 1\n")

    def test_eval_uses_the_holdout_baseline_for_percent_gain(self):
        cmd = f"""{sys.executable} -c "import json,os; print(json.dumps(dict(metrics=dict(latency_ms=980 if int(os.environ['X9_OPT_ATTEMPT']) else 1000))))" """
        repo = self._start_wave("--mode", "eval", "--holdout-cmd", cmd, "--min-delta-pct", "10")
        self._loop("begin", "--hypothesis", "dev gain exceeds holdout gain")
        (repo / "metric_val.txt").write_text("80", encoding="utf-8")
        self.assertEqual(self._loop("evaluate")["verdict"], "keep")
        proof = self._loop("confirm")
        self.assertFalse(proof["confirmed"])
        self.assertEqual(proof["metrics"]["holdout_threshold"], 100)
        self.assertEqual(proof["metrics"]["holdout_gain"], 20)

    def test_setup_cannot_smuggle_extra_changes_into_winner(self):
        setup = f"""{sys.executable} -c "from pathlib import Path; Path('src/app.py').write_text('changed')" """
        repo = self._start_wave("--candidate-setup-cmd", setup, "--freeze", "src/app.py",
                                "--allow-glob", "metric_val.txt")
        self._loop("begin", "--hypothesis", "unexpected build output")
        (repo / "metric_val.txt").write_text("80", encoding="utf-8")
        result = self._loop("evaluate", expected=2)
        self.assertEqual(result["error"], "candidate_drift")
        self.assertEqual(result["changed_files"], ["src/app.py"])
        self.assertEqual(result["violations"][0]["file"], "src/app.py")
        self.assertEqual(self._loop("status")["kept_count"], 0)
        self.assertTrue(self._loop("evaluate", "--force-rollback")["rollback_verified"])

    def test_confirmation_is_specific_to_the_measured_winner(self):
        repo = self._start_wave("--max-attempts", "2")
        for score in ("80", "60"):
            self._loop("begin", "--hypothesis", "improve")
            (repo / "metric_val.txt").write_text(score, encoding="utf-8")
            attempt = self._loop("evaluate")
            self.assertEqual(attempt["verdict"], "keep")
            self.assertIsNone(self._loop("status")["confirmed"])
            verdict = self._loop("report", "--terminal-status", "COMPLETE", expected=2)
            self.assertEqual(verdict["error"], "unconfirmed_candidate")
            self.assertNotIn("**Status:** COMPLETE", self._loop("report"))
            proof = self._loop("confirm")
            self.assertTrue(proof["confirmed"])
            self.assertEqual(proof["best_ref"], attempt["best_ref"])
        self.assertIn("**Status:** COMPLETE", self._loop("report"))
        (repo / "metric_val.txt").write_text("50", encoding="utf-8")
        self.assertNotIn("**Status:** COMPLETE", self._loop("report"))
        self.assertEqual(self._loop("confirm", expected=2)["error"], "candidate_drift")
        self.assertNotIn("**Status:** COMPLETE", self._loop("report"))

    def test_dev_repeat_is_not_independent_confirmation(self):
        repo = self._start_wave("--mode", "eval", "--max-attempts", "1")
        self._loop("begin", "--hypothesis", "dev only")
        (repo / "metric_val.txt").write_text("80", encoding="utf-8")
        self.assertEqual(self._loop("evaluate")["verdict"], "keep")
        proof = self._loop("confirm")
        self.assertTrue(proof["metrics"]["dev_repeat_passed"])
        self.assertFalse(proof["confirmed"])
        self.assertIn("NOT_PROVEN", self._loop("report"))
        self.assertEqual(self._loop("report", "--terminal-status", "COMPLETE", expected=2)["error"],
                         "unconfirmed_candidate")

    def test_evaluate_refuses_a_switched_branch(self):
        repo = self._start_wave()
        git_run(repo, ["branch", "feature"])
        self._loop("begin", "--hypothesis", "branch switched mid-attempt")
        git_run(repo, ["checkout", "-q", "feature"])
        git_run(repo, ["commit", "-q", "--allow-empty", "-m", "user work"])
        head = git_run(repo, ["rev-parse", "feature"])
        for flags in ((), ("--force-rollback",)):
            self.assertEqual(self._loop("evaluate", *flags, expected=2)["error"], "wrong_branch")
        self.assertEqual(git_run(repo, ["rev-parse", "feature"]), head)

    def test_evaluate_holdout_requires_a_configured_command(self):
        repo = self._start_wave()
        self._loop("begin", "--hypothesis", "missing holdout")
        (repo / "metric_val.txt").write_text("80", encoding="utf-8")
        self.assertEqual(self._loop("evaluate", "--holdout", expected=2)["error"], "missing_holdout_cmd")
        self.assertEqual(self._loop("evaluate")["verdict"], "keep")

    def test_expired_budget_stops_before_setup_and_allows_rollback(self):
        setup = f"""{sys.executable} -c "from pathlib import Path; Path('unexpected').touch()" """
        repo = self._start_wave("--candidate-setup-cmd", setup)
        self._loop("begin", "--hypothesis", "delayed edit")
        (repo / "metric_val.txt").write_text("80", encoding="utf-8")
        state = self.tmp_path / "state/run.json"
        data = json.loads(state.read_text(encoding="utf-8"))
        data["state"]["loop_started_epoch"] = time.time() - 86400
        state.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self._loop("evaluate", expected=2)["error"], "budget_wall_time")
        self.assertFalse((repo / "unexpected").exists())
        self.assertTrue(self._loop("evaluate", "--force-rollback")["rollback_verified"])
        self.assertIn("**Status:** PLATEAU", self._loop("report"))

    def test_baseline_refuses_duplicate_calibration_without_recalibrate(self):
        self._start_wave()
        dup = self._loop("baseline", expected=2)
        self.assertEqual(dup["error"], "already_calibrated")
        recal = self._loop("baseline", "--recalibrate")
        self.assertTrue(recal["ok"])

    def test_failed_guard_includes_stderr_tail_in_baseline_and_evaluate(self):
        guard_cmd = f"""{sys.executable} -c "import sys; from pathlib import Path; sys.stderr.write('boom-guard-detail\\n'); sys.exit(0 if Path('metric_val.txt').read_text().strip() == '100' else 1)" """
        repo = self._start_wave("--guard-cmd", f"check={guard_cmd}")
        self._loop("begin", "--hypothesis", "break guard")
        (repo / "metric_val.txt").write_text("80", encoding="utf-8")
        ev = self._loop("evaluate")
        self.assertEqual(ev["verdict"], "guard_fail")
        self.assertIn("boom-guard-detail", ev["guards"][0]["stderr_tail"])

        fail_guard = f"""{sys.executable} -c "import sys; sys.stderr.write('baseline-boom-detail\\n'); sys.exit(1)" """
        state2 = self.tmp_path / "state-guard-fail"
        rc, _, _, _ = run_cli(
            [
                "init",
                "--repo",
                str(repo),
                "--state-dir",
                str(state2),
                "--slug",
                "guard-fail-stderr",
                "--mode",
                "eval",
                "--metric-name",
                "score",
                "--direction",
                "lower",
                "--cmd",
                f"""{sys.executable} -c "import json; print(json.dumps({{'score': 100}}))" """,
                "--metric-json-key",
                "score",
                "--guard-cmd",
                f"check={fail_guard}",
            ]
        )
        self.assertEqual(rc, 0)
        rc, _, _, bg = run_cli(["baseline", "--state-dir", str(state2)])
        self.assertEqual(rc, 2)
        self.assertEqual(bg["error"], "baseline_guard_failed")
        self.assertIn("baseline-boom-detail", bg["stderr_tail"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
