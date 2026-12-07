#!/usr/bin/env python3
"""Deterministic optimization loop runner for the x9-optimize Agent Skill.

Pure Python 3.9+ standard library CLI that manages isolated run state,
frozen-harness integrity checks, A/A baseline calibration, balanced A/B
paired timing or repeated eval measurements, guard checks, automatic
clean rollback with recoverable git snapshots, plateau/Fork-and-Flush
signaling, and structured reporting.

Exit codes:
  0 - Command completed (for `evaluate`, inspect JSON `verdict`).
  2 - Controlled stop, precondition failure, safety refusal, or blocked state
      (e.g. budget exhausted, plateau reached, tampered harness on begin,
      non-ignored state dir inside tracked repo, unmanaged cleanup target).
  1 - CLI usage error or unexpected runtime failure.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCHEMA_VERSION = 1

DEFAULT_TEST_GLOBS: Tuple[str, ...] = (
    "test_*",
    "*/test_*",
    "*_test.*",
    "*.test.*",
    "*.spec.*",
    "*_spec.*",
    "*_tests.*",
    "*.tests.*",
    "test.*",
    "*/test.*",
    "tests.*",
    "*/tests.*",
    "spec.*",
    "*/spec.*",
    "tests/*",
    "*/tests/*",
    "__tests__/*",
    "*/__tests__/*",
    "test/*",
    "*/test/*",
    "spec/*",
    "*/spec/*",
)

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_STOP = 2


class LoopError(Exception):
    """Controlled failure with explicit exit code and structured payload."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "error",
        exit_code: int = EXIT_STOP,
        extra: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.exit_code = exit_code
        self.extra = extra or {}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def emit_json(payload: Dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2, allow_nan=False))


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent)
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(str(tmp_path), str(path))
    except Exception:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise


def atomic_write_json(path: Path, data: Any) -> None:
    serialized = json.dumps(data, indent=2, allow_nan=False) + "\n"
    atomic_write_text(path, serialized)


def append_jsonl(path: Path, record: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, separators=(",", ":"), allow_nan=False) + "\n"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line)
        handle.flush()
        os.fsync(handle.fileno())


def read_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise LoopError(f"Expected JSON object in {path}", code="invalid_state")
    return data


def read_events(state_dir: Path) -> List[Dict[str, Any]]:
    events_path = state_dir / "events.jsonl"
    if not events_path.exists():
        return []
    events: List[Dict[str, Any]] = []
    with events_path.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue
            events.append(json.loads(line))
    return events


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_git(
    repo_root: Path,
    args: Sequence[str],
    *,
    env: Optional[Dict[str, str]] = None,
    check: bool = True,
    text: bool = True,
) -> subprocess.CompletedProcess:
    full_env = os.environ.copy()
    if env:
        full_env.update(env)
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo_root),
        env=full_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=text,
    )
    if check and proc.returncode != 0:
        err = proc.stderr if isinstance(proc.stderr, str) else proc.stderr.decode("utf-8", "replace")
        raise LoopError(
            f"git {' '.join(args)} failed (exit {proc.returncode}): {err.strip()}",
            code="git_error",
            exit_code=EXIT_ERROR,
        )
    return proc


def resolve_repo_root(repo_arg: str) -> Path:
    candidate = Path(repo_arg).resolve()
    if not candidate.exists():
        raise LoopError(f"Repository path does not exist: {candidate}", code="missing_repo")
    proc = run_git(candidate, ["rev-parse", "--show-toplevel"], check=False)
    if proc.returncode != 0:
        raise LoopError(
            f"Not inside a git repository: {candidate}",
            code="not_a_git_repo",
        )
    return Path(proc.stdout.strip()).resolve()


def git_head_sha(repo_root: Path) -> str:
    return run_git(repo_root, ["rev-parse", "HEAD"]).stdout.strip()


def git_status_entries(repo_root: Path) -> Tuple[List[str], List[str]]:
    """Return (tracked_changed_paths, untracked_paths) as sorted POSIX paths."""
    proc = run_git(repo_root, ["status", "--porcelain", "-z", "-uall"], text=False)
    raw = proc.stdout
    tokens = raw.split(b"\0")
    tracked: List[str] = []
    untracked: List[str] = []
    idx = 0
    while idx < len(tokens):
        entry = tokens[idx]
        idx += 1
        if not entry:
            continue
        decoded = entry.decode("utf-8", "surrogateescape")
        status_xy = decoded[:2]
        path_str = decoded[3:]
        if status_xy == "??":
            untracked.append(path_str)
        else:
            tracked.append(path_str)
            # Renames and copies in -z porcelain format emit an extra source path token.
            if status_xy[0] in ("R", "C") or status_xy[1] in ("R", "C"):
                if idx < len(tokens):
                    src_path = tokens[idx].decode("utf-8", "surrogateescape")
                    idx += 1
                    if src_path:
                        tracked.append(src_path)
    return sorted(set(tracked)), sorted(set(untracked))


def git_newly_staged_paths(repo_root: Path) -> List[str]:
    proc = run_git(
        repo_root,
        ["diff", "--cached", "--name-only", "--diff-filter=A", "-z"],
        text=False,
    )
    return sorted(
        item.decode("utf-8", "surrogateescape")
        for item in proc.stdout.split(b"\0")
        if item
    )


def create_tree_snapshot(
    repo_root: Path,
    *,
    include_untracked: Optional[Sequence[str]] = None,
) -> str:
    """Create a git tree SHA matching HEAD + tracked working-tree changes (+ optional untracked).

    Uses a temporary GIT_INDEX_FILE so the real repository index and working tree
    are never modified.
    """
    newly_staged = git_newly_staged_paths(repo_root)
    with tempfile.TemporaryDirectory(prefix="x9-opt-idx-") as tmp_dir:
        tmp_index = os.path.join(tmp_dir, "index")
        env = {"GIT_INDEX_FILE": tmp_index}
        run_git(repo_root, ["read-tree", "HEAD"], env=env)
        run_git(repo_root, ["add", "-u"], env=env)
        if newly_staged:
            existing_staged = [p for p in newly_staged if (repo_root / p).exists() or (repo_root / p).is_symlink()]
            if existing_staged:
                run_git(repo_root, ["add", "-f", "--", *existing_staged], env=env)
        if include_untracked:
            existing_untracked = [
                p for p in include_untracked if (repo_root / p).exists() or (repo_root / p).is_symlink()
            ]
            if existing_untracked:
                run_git(repo_root, ["add", "-f", "--", *existing_untracked], env=env)
        return run_git(repo_root, ["write-tree"], env=env).stdout.strip()


def create_commit_snapshot(
    repo_root: Path, tree_sha: str, parent_sha: str, message: str
) -> str:
    env = {
        "GIT_AUTHOR_NAME": os.environ.get("GIT_AUTHOR_NAME", "x9-opt"),
        "GIT_AUTHOR_EMAIL": os.environ.get(
            "GIT_AUTHOR_EMAIL", "x9-opt@users.noreply.github.com"
        ),
        "GIT_COMMITTER_NAME": os.environ.get("GIT_COMMITTER_NAME", "x9-opt"),
        "GIT_COMMITTER_EMAIL": os.environ.get(
            "GIT_COMMITTER_EMAIL", "x9-opt@users.noreply.github.com"
        ),
    }
    return run_git(
        repo_root,
        ["commit-tree", tree_sha, "-p", parent_sha, "-m", message],
        env=env,
    ).stdout.strip()


def diff_trees_paths(repo_root: Path, tree_a: str, tree_b: str) -> List[str]:
    if tree_a == tree_b:
        return []
    proc = run_git(
        repo_root,
        ["diff-tree", "-r", "--name-only", "-z", tree_a, tree_b],
        text=False,
    )
    return sorted(
        item.decode("utf-8", "surrogateescape")
        for item in proc.stdout.split(b"\0")
        if item
    )


def path_in_tree(repo_root: Path, tree_sha: str, rel_path: str) -> bool:
    proc = run_git(repo_root, ["ls-tree", "-z", tree_sha, "--", rel_path], text=False)
    return bool(proc.stdout.strip(b"\0\n"))


def check_state_dir_safe(repo_root: Path, state_dir: Path) -> None:
    """Refuse a state directory inside the tracked git tree unless git-ignored."""
    if state_dir == repo_root:
        raise LoopError(
            "Refusing --state-dir equal to the git repository root.",
            code="unsafe_state_dir",
        )
    try:
        rel = state_dir.relative_to(repo_root)
    except ValueError:
        return  # Outside the repository tree: always safe.

    rel_posix = rel.as_posix()
    tracked_inside = run_git(
        repo_root, ["ls-files", "--", rel_posix], check=False
    ).stdout.strip()
    if tracked_inside:
        raise LoopError(
            f"Refusing --state-dir inside repo with tracked files: {rel_posix}",
            code="unsafe_state_dir",
        )
    ignored_dir = (
        run_git(repo_root, ["check-ignore", "-q", rel_posix], check=False).returncode
        == 0
    )
    ignored_child = (
        run_git(
            repo_root, ["check-ignore", "-q", f"{rel_posix}/run.json"], check=False
        ).returncode
        == 0
    )
    if not (ignored_dir or ignored_child):
        raise LoopError(
            f"Refusing --state-dir inside tracked git repository without .gitignore coverage: {rel_posix}. "
            "Place --state-dir outside the repository or add it to .gitignore.",
            code="unsafe_state_dir",
        )


def normalize_glob(pattern: str) -> str:
    pat = pattern.replace("\\", "/")
    while pat.startswith("./"):
        pat = pat[2:]
    return pat


def match_glob(rel_path: str, pattern: str) -> bool:
    rel = normalize_glob(rel_path)
    pat = normalize_glob(pattern)
    candidates = [pat]
    if pat.startswith("**/"):
        candidates.append(pat[3:])
    if "/**/" in pat:
        candidates.append(pat.replace("/**/", "/"))
    for cand in candidates:
        if fnmatch.fnmatchcase(rel, cand):
            return True
    return False


def matches_any_glob(rel_path: str, patterns: Sequence[str]) -> bool:
    return any(match_glob(rel_path, pat) for pat in patterns)


def parse_guard_spec(raw: str, index: int) -> Dict[str, str]:
    first_space = raw.find(" ")
    first_eq = raw.find("=")
    if first_eq > 0 and (first_space == -1 or first_eq < first_space):
        candidate_name = raw[:first_eq]
        candidate_cmd = raw[first_eq + 1 :].strip()
        if candidate_cmd and re.match(r"^[a-z][a-z0-9_.-]*$", candidate_name):
            return {"name": candidate_name, "cmd": candidate_cmd}
    return {"name": f"guard-{index}", "cmd": raw.strip()}


def resolve_frozen_entries(
    repo_root: Path, freeze_paths: Sequence[str]
) -> Dict[str, Dict[str, Optional[str]]]:
    frozen: Dict[str, Dict[str, Optional[str]]] = {}
    for raw in freeze_paths:
        p = Path(raw)
        resolved = p.resolve() if p.is_absolute() else (repo_root / p).resolve()
        if not resolved.is_file():
            raise LoopError(
                f"Frozen file does not exist or is not a regular file: {raw} ({resolved})",
                code="missing_frozen_file",
            )
        rel_str: Optional[str] = None
        try:
            rel_str = resolved.relative_to(repo_root).as_posix()
            key = rel_str
        except ValueError:
            key = str(resolved)
        frozen[key] = {
            "path": str(resolved),
            "rel_path": rel_str,
            "sha256": sha256_file(resolved),
        }
    return frozen


def verify_frozen_hashes(run_data: Dict[str, Any]) -> List[Dict[str, str]]:
    violations: List[Dict[str, str]] = []
    frozen = run_data.get("frozen_hashes", {})
    for key, info in frozen.items():
        target = Path(info["path"])
        if not target.is_file():
            violations.append(
                {
                    "file": key,
                    "reason": "missing",
                    "expected": info["sha256"],
                    "actual": "",
                }
            )
            continue
        actual = sha256_file(target)
        if actual != info["sha256"]:
            violations.append(
                {
                    "file": key,
                    "reason": "modified",
                    "expected": info["sha256"],
                    "actual": actual,
                }
            )
    return violations


def extract_json_key(payload: Any, dotted_key: str) -> Any:
    current = payload
    for segment in dotted_key.split("."):
        if isinstance(current, dict) and segment in current:
            current = current[segment]
        elif isinstance(current, list) and segment.isdigit():
            idx = int(segment)
            if 0 <= idx < len(current):
                current = current[idx]
            else:
                raise KeyError(f"Index {idx} out of range for key {dotted_key}")
        else:
            raise KeyError(f"Missing segment '{segment}' in key '{dotted_key}'")
    return current


def parse_metric_value(
    stdout: str,
    stderr: str,
    *,
    metric_json_key: Optional[str],
    parser_regex: Optional[str],
) -> Tuple[Optional[float], Optional[str]]:
    if metric_json_key:
        candidates: List[Any] = []
        stripped = stdout.strip()
        if stripped:
            try:
                candidates.append(json.loads(stripped))
            except json.JSONDecodeError:
                pass
            for line in reversed(stripped.splitlines()):
                line_s = line.strip()
                if not line_s:
                    continue
                try:
                    candidates.append(json.loads(line_s))
                    break
                except json.JSONDecodeError:
                    continue
        if not candidates:
            return None, "no_json_in_stdout"
        last_err = "missing_json_key"
        for obj in candidates:
            try:
                raw_val = extract_json_key(obj, metric_json_key)
            except KeyError as exc:
                last_err = str(exc)
                continue
            if isinstance(raw_val, bool) or not isinstance(raw_val, (int, float)):
                return None, f"non_numeric_json_value:{type(raw_val).__name__}"
            val = float(raw_val)
            if math.isnan(val) or math.isinf(val):
                return None, "nan_or_inf_metric"
            return val, None
        return None, last_err

    if parser_regex:
        pattern = re.compile(parser_regex, re.MULTILINE)
        matches = list(pattern.finditer(stdout))
        if not matches:
            matches = list(pattern.finditer(stdout + "\n" + stderr))
        if not matches:
            return None, "regex_no_match"
        raw_str = matches[-1].group(1)
        try:
            val = float(raw_str)
        except (TypeError, ValueError):
            return None, f"non_numeric_regex_capture:{raw_str!r}"
        if math.isnan(val) or math.isinf(val):
            return None, "nan_or_inf_metric"
        return val, None

    return None, "no_metric_parser_configured"


def is_infra_abort(
    returncode: Optional[int],
    stdout: str,
    stderr: str,
    abort_codes: Sequence[int],
    abort_regex: Optional[str],
) -> Tuple[bool, str]:
    if returncode is not None and returncode in abort_codes:
        return True, f"exit_code:{returncode}"
    if abort_regex:
        combined = stdout + "\n" + stderr
        if re.search(abort_regex, combined, re.MULTILINE):
            return True, f"regex:{abort_regex}"
    return False, ""


def append_log_block(
    log_path: Path,
    header: str,
    *,
    cmd: str,
    cwd: Path,
    returncode: Optional[int],
    timed_out: bool,
    elapsed_ms: float,
    stdout: str,
    stderr: str,
    extra: Optional[str] = None,
) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"=== {header} ({utc_now_iso()}) ===",
        f"cmd: {cmd}",
        f"cwd: {cwd}",
        f"returncode: {returncode} timed_out: {timed_out} elapsed_ms: {elapsed_ms:.1f}",
    ]
    if extra:
        lines.append(extra)
    lines.append("--- stdout ---")
    lines.append(stdout.rstrip("\n"))
    if stderr.strip():
        lines.append("--- stderr ---")
        lines.append(stderr.rstrip("\n"))
    lines.append("")
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def execute_command(
    cmd: str,
    *,
    target_dir: Path,
    cwd_rel: str,
    side: str,
    state_dir: Path,
    attempt_num: int,
    timeout_sec: float,
    runner_prefix: Optional[str],
    use_runner_prefix: bool = True,
) -> Dict[str, Any]:
    effective_cmd = (
        f"{runner_prefix} {cmd}" if (use_runner_prefix and runner_prefix) else cmd
    )
    run_cwd = (target_dir / cwd_rel).resolve()
    env = os.environ.copy()
    env["X9_OPT_TARGET_DIR"] = str(target_dir.resolve())
    env["X9_OPT_SIDE"] = side
    env["X9_OPT_STATE_DIR"] = str(state_dir.resolve())
    env["X9_OPT_ATTEMPT"] = str(attempt_num)

    t0 = time.monotonic()
    timed_out = False
    returncode: Optional[int] = None
    try:
        proc = subprocess.run(
            effective_cmd,
            shell=True,
            cwd=str(run_cwd),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout_sec,
        )
        returncode = proc.returncode
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        stdout = (
            exc.stdout.decode("utf-8", "replace")
            if isinstance(exc.stdout, bytes)
            else (exc.stdout or "")
        )
        stderr = (
            exc.stderr.decode("utf-8", "replace")
            if isinstance(exc.stderr, bytes)
            else (exc.stderr or "")
        )
    elapsed_ms = (time.monotonic() - t0) * 1000.0
    return {
        "cmd": effective_cmd,
        "cwd": run_cwd,
        "returncode": returncode,
        "timed_out": timed_out,
        "elapsed_ms": elapsed_ms,
        "stdout": stdout,
        "stderr": stderr,
    }


def compute_stop_state(run_data: Dict[str, Any]) -> Tuple[Optional[str], bool, float]:
    budgets = run_data["budgets"]
    state = run_data["state"]
    elapsed_min = max(0.0, (time.time() - run_data["created_at_epoch"]) / 60.0)
    stop_reason: Optional[str] = None
    if state["attempts_used"] >= budgets["max_attempts"]:
        stop_reason = "budget_attempts"
    elif elapsed_min >= budgets["max_wall_minutes"]:
        stop_reason = "budget_wall_time"
    elif state["consecutive_non_keeps"] >= budgets["max_consecutive_non_keeps"]:
        stop_reason = "plateau"
    fork_flush = state["consecutive_non_keeps"] >= budgets["fork_flush_after"]
    return stop_reason, fork_flush, round(elapsed_min, 3)


def safe_pct(delta: float, ref: float) -> float:
    if abs(ref) < 1e-12:
        return 0.0
    return (delta / abs(ref)) * 100.0


def improvement_delta(direction: str, ref_val: float, cand_val: float) -> float:
    return (ref_val - cand_val) if direction == "lower" else (cand_val - ref_val)


def is_regression(direction: str, ref_val: float, cand_val: float) -> bool:
    return improvement_delta(direction, ref_val, cand_val) < -1e-12


def compute_effective_threshold(
    run_data: Dict[str, Any],
    ref_value: float,
    spread_abs: float,
) -> float:
    th = run_data["thresholds"]
    return max(
        float(th["min_delta_abs"]),
        abs(ref_value) * (float(th["min_delta_pct"]) / 100.0),
        float(th["noise_multiplier"]) * spread_abs,
    )


def _restore_file_from_tree(
    repo_root: Path, tree_sha: str, rel_path: str
) -> None:
    """Write a file directly from a git tree object to disk without touching .git/index."""
    ls_proc = run_git(repo_root, ["ls-tree", tree_sha, "--", rel_path])
    line = ls_proc.stdout.strip()
    if not line:
        return
    mode = line.split()[0]
    blob_proc = run_git(
        repo_root, ["cat-file", "-p", f"{tree_sha}:{rel_path}"], text=False
    )
    disk_path = repo_root / rel_path
    disk_path.parent.mkdir(parents=True, exist_ok=True)
    if disk_path.is_symlink() or disk_path.is_file():
        disk_path.unlink()
    elif disk_path.is_dir():
        shutil.rmtree(disk_path)
    if mode == "120000":
        os.symlink(blob_proc.stdout.decode("utf-8", "surrogateescape"), str(disk_path))
    else:
        disk_path.write_bytes(blob_proc.stdout)
        if mode == "100755":
            os.chmod(str(disk_path), 0o755)


def perform_rollback(
    repo_root: Path,
    run_data: Dict[str, Any],
    pre_attempt: Dict[str, Any],
    changed_tracked: Sequence[str],
    new_untracked: Sequence[str],
) -> bool:
    base_sha = pre_attempt["base_sha"]
    pre_tree_sha = pre_attempt["pre_tree_sha"]
    pre_full_tree_sha = pre_attempt.get("pre_full_tree_sha", pre_tree_sha)
    pre_untracked = list(pre_attempt["pre_untracked"])
    pre_untracked_set = set(pre_untracked)
    pre_staged_new = set(pre_attempt.get("pre_staged_new", []))

    current_head = git_head_sha(repo_root)
    if current_head != base_sha:
        # Always use --mixed so uncommitted kept edits in the working tree are never wiped.
        run_git(repo_root, ["reset", "--mixed", base_sha])

    post_reset_tree = create_tree_snapshot(repo_root)
    tracked_to_restore = sorted(
        set(changed_tracked)
        | set(diff_trees_paths(repo_root, pre_tree_sha, post_reset_tree))
        | pre_staged_new
    )

    for rel_path in tracked_to_restore:
        if path_in_tree(repo_root, pre_tree_sha, rel_path):
            run_git(repo_root, ["checkout", pre_tree_sha, "--", rel_path])
            # Unstage only when the path exists in HEAD (preserves pre_staged_new staged files).
            if path_in_tree(repo_root, base_sha, rel_path):
                run_git(repo_root, ["reset", "-q", "HEAD", "--", rel_path], check=False)
        else:
            run_git(
                repo_root,
                ["rm", "-f", "--cached", "--ignore-unmatch", "--", rel_path],
                check=False,
            )
            if rel_path not in pre_untracked_set:
                disk_path = repo_root / rel_path
                if disk_path.is_symlink() or disk_path.is_file():
                    disk_path.unlink()
                elif disk_path.is_dir():
                    shutil.rmtree(disk_path)
                _prune_empty_parents(disk_path.parent, repo_root)

    # Restore any modified, deleted, or accidentally staged pre-existing untracked files
    # directly from pre_full_tree_sha without mutating the real git index.
    if pre_untracked:
        existing_pre_u = [
            p
            for p in pre_untracked
            if (repo_root / p).exists() or (repo_root / p).is_symlink()
        ]
        cur_pre_u_tree = create_tree_snapshot(
            repo_root, include_untracked=existing_pre_u
        )
        dirty_pre_u = sorted(
            set(diff_trees_paths(repo_root, pre_full_tree_sha, cur_pre_u_tree))
            & pre_untracked_set
        )
        for rel_path in dirty_pre_u:
            run_git(
                repo_root,
                ["rm", "-f", "--cached", "--ignore-unmatch", "--", rel_path],
                check=False,
            )
            if path_in_tree(repo_root, pre_full_tree_sha, rel_path):
                _restore_file_from_tree(repo_root, pre_full_tree_sha, rel_path)

    _, cur_untracked = git_status_entries(repo_root)
    untracked_to_delete = sorted(
        (set(new_untracked) | (set(cur_untracked) - pre_untracked_set))
        - pre_untracked_set
    )
    for rel_path in untracked_to_delete:
        disk_path = repo_root / rel_path
        if disk_path.is_symlink() or disk_path.is_file():
            disk_path.unlink()
        elif disk_path.is_dir():
            shutil.rmtree(disk_path)
        _prune_empty_parents(disk_path.parent, repo_root)

    after_tree = create_tree_snapshot(repo_root)
    _, after_untracked = git_status_entries(repo_root)
    after_full_tree = create_tree_snapshot(
        repo_root, include_untracked=after_untracked
    )
    after_head = git_head_sha(repo_root)
    return (
        after_tree == pre_tree_sha
        and after_full_tree == pre_full_tree_sha
        and sorted(after_untracked) == sorted(pre_untracked)
        and after_head == base_sha
    )


def _prune_empty_parents(start_dir: Path, stop_root: Path) -> None:
    current = start_dir.resolve()
    root = stop_root.resolve()
    while current != root:
        try:
            current.relative_to(root)
        except ValueError:
            break
        if not current.exists():
            current = current.parent
            continue
        try:
            next(current.iterdir())
            break
        except StopIteration:
            try:
                current.rmdir()
            except OSError:
                break
            current = current.parent


def load_run_data(state_dir: Path) -> Dict[str, Any]:
    run_path = state_dir / "run.json"
    if not run_path.is_file():
        raise LoopError(
            f"No run.json found in state directory: {state_dir}. Run `init` first.",
            code="missing_run_state",
        )
    return read_json(run_path)


# ---------------------------------------------------------------------------
# Subcommand: init
# ---------------------------------------------------------------------------


def cmd_init(args: argparse.Namespace) -> int:
    if bool(args.metric_json_key) == bool(args.parser_regex):
        raise LoopError(
            "Specify exactly one of --metric-json-key or --parser-regex.",
            code="invalid_parser_config",
            exit_code=EXIT_ERROR,
        )
    if args.parser_regex:
        try:
            compiled = re.compile(args.parser_regex)
        except re.error as exc:
            raise LoopError(
                f"Invalid --parser-regex: {exc}",
                code="invalid_regex",
                exit_code=EXIT_ERROR,
            )
        if compiled.groups < 1:
            raise LoopError(
                "--parser-regex must contain at least one capture group for the numeric metric.",
                code="invalid_regex",
                exit_code=EXIT_ERROR,
            )
    if args.infra_abort_regex:
        try:
            re.compile(args.infra_abort_regex)
        except re.error as exc:
            raise LoopError(
                f"Invalid --infra-abort-regex: {exc}",
                code="invalid_regex",
                exit_code=EXIT_ERROR,
            )

    repo_root = resolve_repo_root(args.repo)
    state_dir = Path(args.state_dir).resolve()
    check_state_dir_safe(repo_root, state_dir)

    if (state_dir / "run.json").exists() and not args.force:
        raise LoopError(
            f"State directory already initialized: {state_dir} (use a new --state-dir or --force).",
            code="already_initialized",
        )

    if not args.allow_dirty_init:
        tracked_dirty, untracked_dirty = git_status_entries(repo_root)
        if tracked_dirty or untracked_dirty:
            raise LoopError(
                "Working tree is not clean. Commit/stash changes or pass --allow-dirty-init.",
                code="dirty_working_tree",
                extra={
                    "tracked_dirty": tracked_dirty,
                    "untracked_dirty": untracked_dirty,
                },
            )

    mode = args.mode
    warmup = args.warmup if args.warmup is not None else (1 if mode == "timing" else 0)
    pairs = args.pairs if args.pairs is not None else (5 if mode == "timing" else 3)
    if warmup < 0 or pairs < 1:
        raise LoopError(
            "--warmup must be >= 0 and --pairs must be >= 1.",
            code="invalid_args",
            exit_code=EXIT_ERROR,
        )

    baseline_mode = (
        args.baseline_mode
        if args.baseline_mode is not None
        else ("worktree" if mode == "timing" else "none")
    )

    head_sha = git_head_sha(repo_root)
    frozen_hashes = resolve_frozen_entries(repo_root, args.freeze or [])

    test_globs: List[str] = []
    if not args.no_default_test_globs:
        test_globs.extend(DEFAULT_TEST_GLOBS)
    for g in args.test_glob or []:
        if g not in test_globs:
            test_globs.append(g)

    guards = [
        parse_guard_spec(raw, i + 1) for i, raw in enumerate(args.guard_cmd or [])
    ]

    state_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "logs").mkdir(parents=True, exist_ok=True)

    baseline_path: Optional[Path] = None
    managed_by_tool = False
    created_worktree = False

    if baseline_mode == "worktree":
        baseline_path = (
            Path(args.baseline_dir).resolve()
            if args.baseline_dir
            else (state_dir / "baseline-worktree").resolve()
        )
        if baseline_path.exists():
            raise LoopError(
                f"Baseline worktree destination already exists: {baseline_path}",
                code="baseline_dir_exists",
            )
        run_git(
            repo_root,
            ["worktree", "add", "--detach", str(baseline_path), head_sha],
        )
        managed_by_tool = True
        created_worktree = True
    elif baseline_mode == "dir":
        if not args.baseline_dir:
            raise LoopError(
                "--baseline-dir is required when --baseline-mode=dir.",
                code="missing_baseline_dir",
                exit_code=EXIT_ERROR,
            )
        baseline_path = Path(args.baseline_dir).resolve()
        if not baseline_path.is_dir():
            raise LoopError(
                f"--baseline-dir does not exist or is not a directory: {baseline_path}",
                code="missing_baseline_dir",
            )
        managed_by_tool = False
    else:
        baseline_path = None
        managed_by_tool = False

    if args.baseline_setup_cmd:
        setup_target = baseline_path if baseline_path is not None else repo_root
        setup_res = execute_command(
            args.baseline_setup_cmd,
            target_dir=setup_target,
            cwd_rel=args.cwd,
            side="baseline_setup",
            state_dir=state_dir,
            attempt_num=0,
            timeout_sec=args.timeout_sec,
            runner_prefix=args.runner_prefix,
            use_runner_prefix=False,
        )
        append_log_block(
            state_dir / "logs" / "baseline-setup.log",
            "baseline-setup",
            cmd=setup_res["cmd"],
            cwd=setup_res["cwd"],
            returncode=setup_res["returncode"],
            timed_out=setup_res["timed_out"],
            elapsed_ms=setup_res["elapsed_ms"],
            stdout=setup_res["stdout"],
            stderr=setup_res["stderr"],
        )
        if setup_res["timed_out"] or setup_res["returncode"] != 0:
            if created_worktree and baseline_path is not None:
                run_git(
                    repo_root,
                    ["worktree", "remove", "--force", str(baseline_path)],
                    check=False,
                )
            raise LoopError(
                f"--baseline-setup-cmd failed (exit {setup_res['returncode']}, timed_out={setup_res['timed_out']}).",
                code="baseline_setup_failed",
                extra={"log_file": str(state_dir / "logs" / "baseline-setup.log")},
            )

    run_data: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "slug": args.slug,
        "created_at": utc_now_iso(),
        "created_at_epoch": time.time(),
        "repo_root": str(repo_root),
        "state_dir": str(state_dir),
        "base_sha": head_sha,
        "mode": mode,
        "isolation": args.isolation,
        "metric": {
            "name": args.metric_name,
            "direction": args.direction,
            "unit": args.unit,
            "json_key": args.metric_json_key,
            "parser_regex": args.parser_regex,
        },
        "harness": {
            "cmd": args.cmd,
            "baseline_cmd": args.baseline_cmd or args.cmd,
            "holdout_cmd": args.holdout_cmd,
            "cwd": args.cwd,
            "timeout_sec": float(args.timeout_sec),
            "warmup": int(warmup),
            "pairs": int(pairs),
            "order": args.order,
            "runner_prefix": args.runner_prefix,
            "infra_abort_codes": [int(c) for c in (args.infra_abort_code or [])],
            "infra_abort_regex": args.infra_abort_regex,
            "infra_retries": int(args.infra_retries),
        },
        "thresholds": {
            "min_delta_abs": float(args.min_delta_abs),
            "min_delta_pct": float(args.min_delta_pct),
            "noise_multiplier": float(args.noise_multiplier),
            "max_plausible_gain_pct": (
                float(args.max_plausible_gain_pct)
                if args.max_plausible_gain_pct is not None
                else None
            ),
        },
        "guards": guards,
        "frozen_hashes": frozen_hashes,
        "scope": {
            "allow_globs": list(args.allow_glob or []),
            "forbid_globs": list(args.forbid_glob or []),
            "test_globs": test_globs,
        },
        "baseline": {
            "mode": baseline_mode,
            "path": str(baseline_path) if baseline_path is not None else None,
            "managed_by_tool": managed_by_tool,
            "cleaned_up": False,
            "calibrated": False,
            "samples": [],
            "median": None,
            "min_val": None,
            "max_val": None,
            "spread_abs": None,
            "spread_pct": None,
            "effective_threshold": None,
            "holdout_metric": None,
        },
        "budgets": {
            "max_attempts": int(args.max_attempts),
            "max_consecutive_non_keeps": int(args.max_consecutive_non_keeps),
            "fork_flush_after": int(args.fork_flush_after),
            "max_wall_minutes": float(args.max_wall_minutes),
        },
        "state": {
            "attempts_used": 0,
            "next_attempt_id": 1,
            "consecutive_non_keeps": 0,
            "kept_count": 0,
            "reverted_count": 0,
            "infra_abort_count": 0,
            "best_sha": head_sha,
            "best_metric": None,
            "best_paired_delta": 0.0,
            "best_paired_pct": 0.0,
            "best_holdout_metric": None,
        },
    }

    atomic_write_json(state_dir / "run.json", run_data)
    events_path = state_dir / "events.jsonl"
    if args.force and events_path.exists():
        events_path.unlink()
    append_jsonl(
        events_path,
        {
            "event": "init",
            "timestamp": utc_now_iso(),
            "slug": args.slug,
            "base_sha": head_sha,
            "mode": mode,
            "baseline_mode": baseline_mode,
            "frozen_count": len(frozen_hashes),
        },
    )

    emit_json(
        {
            "ok": True,
            "command": "init",
            "slug": args.slug,
            "repo_root": str(repo_root),
            "state_dir": str(state_dir),
            "base_sha": head_sha,
            "mode": mode,
            "baseline_mode": baseline_mode,
            "baseline_path": run_data["baseline"]["path"],
            "managed_by_tool": managed_by_tool,
            "frozen_files": sorted(frozen_hashes.keys()),
        }
    )
    return EXIT_OK


# ---------------------------------------------------------------------------
# Subcommand: baseline
# ---------------------------------------------------------------------------


def _run_single_measurement(
    run_data: Dict[str, Any],
    *,
    cmd: str,
    target_dir: Path,
    side: str,
    attempt_num: int,
    log_path: Path,
    label: str,
    max_retries: Optional[int] = None,
) -> Dict[str, Any]:
    """Run one measurement command with INFRA_ABORT retries."""
    harness = run_data["harness"]
    metric = run_data["metric"]
    retries = int(harness["infra_retries"]) if max_retries is None else int(max_retries)
    abort_codes = harness["infra_abort_codes"]
    abort_regex = harness["infra_abort_regex"]
    state_dir = Path(run_data["state_dir"])

    for try_idx in range(retries + 1):
        res = execute_command(
            cmd,
            target_dir=target_dir,
            cwd_rel=harness["cwd"],
            side=side,
            state_dir=state_dir,
            attempt_num=attempt_num,
            timeout_sec=float(harness["timeout_sec"]),
            runner_prefix=harness["runner_prefix"],
            use_runner_prefix=True,
        )
        infra, infra_reason = is_infra_abort(
            res["returncode"], res["stdout"], res["stderr"], abort_codes, abort_regex
        )
        if infra:
            append_log_block(
                log_path,
                f"{label} try {try_idx + 1}/{retries + 1} [INFRA_ABORT:{infra_reason}]",
                cmd=res["cmd"],
                cwd=res["cwd"],
                returncode=res["returncode"],
                timed_out=res["timed_out"],
                elapsed_ms=res["elapsed_ms"],
                stdout=res["stdout"],
                stderr=res["stderr"],
            )
            if try_idx < retries:
                continue
            return {
                "status": "infra_abort",
                "reason": infra_reason,
                "value": None,
                "returncode": res["returncode"],
                "timed_out": res["timed_out"],
            }

        if res["timed_out"] or res["returncode"] != 0:
            append_log_block(
                log_path,
                f"{label} [ERROR]",
                cmd=res["cmd"],
                cwd=res["cwd"],
                returncode=res["returncode"],
                timed_out=res["timed_out"],
                elapsed_ms=res["elapsed_ms"],
                stdout=res["stdout"],
                stderr=res["stderr"],
            )
            return {
                "status": "crash",
                "reason": "timeout" if res["timed_out"] else f"exit_code:{res['returncode']}",
                "value": None,
                "returncode": res["returncode"],
                "timed_out": res["timed_out"],
            }

        val, parse_err = parse_metric_value(
            res["stdout"],
            res["stderr"],
            metric_json_key=metric["json_key"],
            parser_regex=metric["parser_regex"],
        )
        append_log_block(
            log_path,
            f"{label} [metric={val if parse_err is None else f'PARSE_ERROR:{parse_err}'}]",
            cmd=res["cmd"],
            cwd=res["cwd"],
            returncode=res["returncode"],
            timed_out=res["timed_out"],
            elapsed_ms=res["elapsed_ms"],
            stdout=res["stdout"],
            stderr=res["stderr"],
        )
        if parse_err is not None or val is None:
            return {
                "status": "parse_error",
                "reason": parse_err or "parse_error",
                "value": None,
                "returncode": res["returncode"],
                "timed_out": False,
            }
        return {
            "status": "ok",
            "reason": "",
            "value": val,
            "returncode": res["returncode"],
            "timed_out": False,
        }

    return {"status": "infra_abort", "reason": "retries_exhausted", "value": None}


def cmd_baseline(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)

    violations = verify_frozen_hashes(run_data)
    if violations:
        raise LoopError(
            "Frozen harness files changed before baseline calibration.",
            code="harness_tampered",
            extra={"violations": violations},
        )

    harness = run_data["harness"]
    mode = run_data["mode"]
    default_runs = max(5, int(harness["pairs"])) if mode == "timing" else int(harness["pairs"])
    runs = int(args.runs) if args.runs is not None else default_runs
    warmup = int(args.warmup) if args.warmup is not None else int(harness["warmup"])
    if runs < 1 or warmup < 0:
        raise LoopError("--runs must be >= 1 and --warmup must be >= 0.", code="invalid_args", exit_code=EXIT_ERROR)

    repo_root = Path(run_data["repo_root"])
    baseline_target = (
        Path(run_data["baseline"]["path"])
        if run_data["baseline"]["path"]
        else repo_root
    )
    log_path = state_dir / "logs" / "baseline.log"
    if log_path.exists():
        log_path.unlink()

    for w in range(warmup):
        w_res = _run_single_measurement(
            run_data,
            cmd=harness["baseline_cmd"],
            target_dir=baseline_target,
            side="baseline",
            attempt_num=0,
            log_path=log_path,
            label=f"warmup-{w + 1}",
        )
        if w_res["status"] != "ok":
            raise LoopError(
                f"Baseline warmup {w + 1} failed: {w_res['status']} ({w_res['reason']})",
                code=w_res["status"],
                extra={"log_file": str(log_path)},
            )

    samples: List[float] = []
    for idx in range(runs):
        m_res = _run_single_measurement(
            run_data,
            cmd=harness["baseline_cmd"],
            target_dir=baseline_target,
            side="baseline",
            attempt_num=0,
            log_path=log_path,
            label=f"baseline-{idx + 1}",
        )
        if m_res["status"] != "ok":
            raise LoopError(
                f"Baseline run {idx + 1} failed: {m_res['status']} ({m_res['reason']})",
                code=m_res["status"],
                extra={"log_file": str(log_path)},
            )
        samples.append(float(m_res["value"]))

    median_val = float(statistics.median(samples))
    min_val = min(samples)
    max_val = max(samples)
    spread_abs = max_val - min_val
    spread_pct = safe_pct(spread_abs, median_val)
    eff_threshold = compute_effective_threshold(run_data, median_val, spread_abs)

    holdout_val: Optional[float] = None
    if harness.get("holdout_cmd"):
        h_log = state_dir / "logs" / "baseline-holdout.log"
        if h_log.exists():
            h_log.unlink()
        h_res = _run_single_measurement(
            run_data,
            cmd=harness["holdout_cmd"],
            target_dir=baseline_target,
            side="holdout",
            attempt_num=0,
            log_path=h_log,
            label="baseline-holdout",
        )
        if h_res["status"] != "ok":
            raise LoopError(
                f"Baseline holdout run failed: {h_res['status']} ({h_res['reason']})",
                code=h_res["status"],
                extra={"log_file": str(h_log)},
            )
        holdout_val = float(h_res["value"])

    run_data["baseline"].update(
        {
            "calibrated": True,
            "calibrated_at": utc_now_iso(),
            "runs": runs,
            "warmup": warmup,
            "samples": samples,
            "median": median_val,
            "min_val": min_val,
            "max_val": max_val,
            "spread_abs": spread_abs,
            "spread_pct": spread_pct,
            "effective_threshold": eff_threshold,
            "holdout_metric": holdout_val,
        }
    )
    run_data["state"]["best_metric"] = median_val
    if holdout_val is not None:
        run_data["state"]["best_holdout_metric"] = holdout_val
    atomic_write_json(state_dir / "run.json", run_data)

    append_jsonl(
        state_dir / "events.jsonl",
        {
            "event": "baseline",
            "timestamp": utc_now_iso(),
            "runs": runs,
            "samples": samples,
            "median": median_val,
            "min_val": min_val,
            "max_val": max_val,
            "spread_abs": spread_abs,
            "spread_pct": round(spread_pct, 4),
            "effective_threshold": eff_threshold,
            "holdout_metric": holdout_val,
            "log_file": str(log_path),
        },
    )

    emit_json(
        {
            "ok": True,
            "command": "baseline",
            "slug": run_data["slug"],
            "metric_name": run_data["metric"]["name"],
            "unit": run_data["metric"]["unit"],
            "runs": runs,
            "samples": samples,
            "median": median_val,
            "min_val": min_val,
            "max_val": max_val,
            "spread_abs": spread_abs,
            "spread_pct": round(spread_pct, 4),
            "effective_threshold": eff_threshold,
            "holdout_metric": holdout_val,
            "log_file": str(log_path),
        }
    )
    return EXIT_OK


# ---------------------------------------------------------------------------
# Subcommand: begin
# ---------------------------------------------------------------------------


def cmd_begin(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)

    if not run_data["baseline"].get("calibrated"):
        raise LoopError(
            "Baseline calibration has not been run yet. Run `baseline` first.",
            code="missing_baseline",
            extra={"can_proceed": False},
        )

    pre_path = state_dir / "pre_attempt.json"
    if pre_path.exists() and not args.force_resume_attempt:
        existing = read_json(pre_path)
        raise LoopError(
            "An attempt is already in progress (pre_attempt.json exists). "
            "Run `evaluate` or pass --force-resume-attempt.",
            code="attempt_in_progress",
            extra={
                "can_proceed": False,
                "active_attempt_id": existing.get("attempt_id"),
            },
        )

    violations = verify_frozen_hashes(run_data)
    if violations:
        emit_json(
            {
                "ok": False,
                "command": "begin",
                "can_proceed": False,
                "stop_reason": "harness_tampered",
                "violations": violations,
            }
        )
        return EXIT_STOP

    stop_reason, fork_flush, elapsed_min = compute_stop_state(run_data)
    if stop_reason is not None:
        emit_json(
            {
                "ok": False,
                "command": "begin",
                "can_proceed": False,
                "stop_reason": stop_reason,
                "attempts_used": run_data["state"]["attempts_used"],
                "max_attempts": run_data["budgets"]["max_attempts"],
                "consecutive_non_keeps": run_data["state"]["consecutive_non_keeps"],
                "max_consecutive_non_keeps": run_data["budgets"]["max_consecutive_non_keeps"],
                "elapsed_wall_minutes": elapsed_min,
                "max_wall_minutes": run_data["budgets"]["max_wall_minutes"],
                "fork_and_flush_recommended": fork_flush,
            }
        )
        return EXIT_STOP

    if pre_path.exists() and args.force_resume_attempt:
        pre_data = read_json(pre_path)
        if args.hypothesis:
            pre_data["hypothesis"] = args.hypothesis
        pre_data["worker_mode"] = args.worker_mode
        atomic_write_json(pre_path, pre_data)
        emit_json(
            {
                "ok": True,
                "command": "begin",
                "resumed": True,
                "attempt_id": pre_data["attempt_id"],
                "can_proceed": True,
                "stop_reason": None,
                "fork_and_flush_recommended": fork_flush,
                "base_sha": pre_data["base_sha"],
                "hypothesis": pre_data["hypothesis"],
                "worker_mode": pre_data["worker_mode"],
            }
        )
        return EXIT_OK

    repo_root = Path(run_data["repo_root"])
    base_sha = git_head_sha(repo_root)
    pre_tracked_dirty, pre_untracked = git_status_entries(repo_root)
    pre_staged_new = git_newly_staged_paths(repo_root)
    pre_tree_sha = create_tree_snapshot(repo_root)
    pre_full_tree_sha = create_tree_snapshot(
        repo_root, include_untracked=pre_untracked
    )
    attempt_id = int(run_data["state"]["next_attempt_id"])

    pre_data = {
        "attempt_id": attempt_id,
        "started_at": utc_now_iso(),
        "started_at_epoch": time.time(),
        "hypothesis": args.hypothesis,
        "worker_mode": args.worker_mode,
        "base_sha": base_sha,
        "pre_tree_sha": pre_tree_sha,
        "pre_full_tree_sha": pre_full_tree_sha,
        "pre_tracked_dirty": pre_tracked_dirty,
        "pre_staged_new": pre_staged_new,
        "pre_untracked": pre_untracked,
    }
    atomic_write_json(pre_path, pre_data)

    emit_json(
        {
            "ok": True,
            "command": "begin",
            "attempt_id": attempt_id,
            "can_proceed": True,
            "stop_reason": None,
            "fork_and_flush_recommended": fork_flush,
            "base_sha": base_sha,
            "hypothesis": args.hypothesis,
            "worker_mode": args.worker_mode,
            "attempts_used": run_data["state"]["attempts_used"],
            "consecutive_non_keeps": run_data["state"]["consecutive_non_keeps"],
        }
    )
    return EXIT_OK


# ---------------------------------------------------------------------------
# Subcommand: evaluate
# ---------------------------------------------------------------------------


def _run_guards(
    run_data: Dict[str, Any],
    *,
    repo_root: Path,
    attempt_id: int,
    log_path: Path,
) -> Dict[str, Any]:
    harness = run_data["harness"]
    retries = int(harness["infra_retries"])
    abort_codes = harness["infra_abort_codes"]
    abort_regex = harness["infra_abort_regex"]
    state_dir = Path(run_data["state_dir"])
    results: List[Dict[str, Any]] = []

    for guard in run_data.get("guards", []):
        name = guard["name"]
        cmd = guard["cmd"]
        final_status = "ok"
        reason = ""
        for try_idx in range(retries + 1):
            res = execute_command(
                cmd,
                target_dir=repo_root,
                cwd_rel=harness["cwd"],
                side="guard",
                state_dir=state_dir,
                attempt_num=attempt_id,
                timeout_sec=float(harness["timeout_sec"]),
                runner_prefix=harness["runner_prefix"],
                use_runner_prefix=True,
            )
            infra, infra_reason = is_infra_abort(
                res["returncode"], res["stdout"], res["stderr"], abort_codes, abort_regex
            )
            if infra:
                append_log_block(
                    log_path,
                    f"guard:{name} try {try_idx + 1}/{retries + 1} [INFRA_ABORT:{infra_reason}]",
                    cmd=res["cmd"],
                    cwd=res["cwd"],
                    returncode=res["returncode"],
                    timed_out=res["timed_out"],
                    elapsed_ms=res["elapsed_ms"],
                    stdout=res["stdout"],
                    stderr=res["stderr"],
                )
                if try_idx < retries:
                    continue
                return {
                    "status": "infra_abort",
                    "failed_guard": name,
                    "reason": infra_reason,
                    "guards": results,
                }

            ok = (not res["timed_out"]) and (res["returncode"] == 0)
            append_log_block(
                log_path,
                f"guard:{name} [{'PASS' if ok else 'FAIL'}]",
                cmd=res["cmd"],
                cwd=res["cwd"],
                returncode=res["returncode"],
                timed_out=res["timed_out"],
                elapsed_ms=res["elapsed_ms"],
                stdout=res["stdout"],
                stderr=res["stderr"],
            )
            results.append(
                {
                    "name": name,
                    "passed": ok,
                    "returncode": res["returncode"],
                    "timed_out": res["timed_out"],
                }
            )
            if not ok:
                final_status = "guard_fail"
                reason = f"guard_failed:{name}"
                return {
                    "status": final_status,
                    "failed_guard": name,
                    "reason": reason,
                    "guards": results,
                }
            break

    return {"status": "ok", "failed_guard": None, "reason": "", "guards": results}


def _run_timing_pairs(
    run_data: Dict[str, Any],
    *,
    repo_root: Path,
    attempt_id: int,
    log_path: Path,
) -> Dict[str, Any]:
    harness = run_data["harness"]
    warmup = int(harness["warmup"])
    pairs = int(harness["pairs"])
    order_mode = harness["order"]
    retries = int(harness["infra_retries"])
    baseline_path_str = run_data["baseline"].get("path")
    baseline_target = Path(baseline_path_str) if baseline_path_str else repo_root

    # Warmup runs (discarded)
    for w in range(warmup):
        if baseline_path_str:
            wb = _run_single_measurement(
                run_data,
                cmd=harness["baseline_cmd"],
                target_dir=baseline_target,
                side="baseline",
                attempt_num=attempt_id,
                log_path=log_path,
                label=f"warmup-baseline-{w + 1}",
            )
            if wb["status"] != "ok":
                return {"status": wb["status"], "reason": f"warmup_baseline:{wb['reason']}"}
        wc = _run_single_measurement(
            run_data,
            cmd=harness["cmd"],
            target_dir=repo_root,
            side="candidate",
            attempt_num=attempt_id,
            log_path=log_path,
            label=f"warmup-candidate-{w + 1}",
        )
        if wc["status"] != "ok":
            return {"status": wc["status"], "reason": f"warmup_candidate:{wc['reason']}"}

    baseline_samples: List[float] = []
    candidate_samples: List[float] = []
    pair_orders: List[str] = []

    for pair_idx in range(pairs):
        seq = ("B", "C") if (order_mode == "interleaved" or pair_idx % 2 == 0) else ("C", "B")
        seq_str = "".join(seq)
        pair_b: Optional[float] = None
        pair_c: Optional[float] = None
        pair_done = False

        for pair_try in range(retries + 1):
            pair_b = None
            pair_c = None
            pair_infra = False
            infra_reason = ""
            for side_code in seq:
                if side_code == "B":
                    r = _run_single_measurement(
                        run_data,
                        cmd=harness["baseline_cmd"],
                        target_dir=baseline_target,
                        side="baseline",
                        attempt_num=attempt_id,
                        log_path=log_path,
                        label=f"pair-{pair_idx + 1}({seq_str})-baseline",
                        max_retries=0,
                    )
                else:
                    r = _run_single_measurement(
                        run_data,
                        cmd=harness["cmd"],
                        target_dir=repo_root,
                        side="candidate",
                        attempt_num=attempt_id,
                        log_path=log_path,
                        label=f"pair-{pair_idx + 1}({seq_str})-candidate",
                        max_retries=0,
                    )
                if r["status"] == "infra_abort":
                    pair_infra = True
                    infra_reason = r["reason"]
                    break
                if r["status"] != "ok":
                    return {
                        "status": "crash",
                        "reason": f"pair_{pair_idx + 1}_{side_code}:{r['status']}:{r['reason']}",
                    }
                if side_code == "B":
                    pair_b = float(r["value"])
                else:
                    pair_c = float(r["value"])

            if not pair_infra:
                pair_done = True
                break
            if pair_try >= retries:
                return {"status": "infra_abort", "reason": infra_reason}

        if not pair_done or pair_b is None or pair_c is None:
            return {"status": "infra_abort", "reason": "pair_retries_exhausted"}

        baseline_samples.append(pair_b)
        candidate_samples.append(pair_c)
        pair_orders.append(seq_str)

    return {
        "status": "ok",
        "baseline_samples": baseline_samples,
        "candidate_samples": candidate_samples,
        "pair_orders": pair_orders,
    }


def _run_eval_repeats(
    run_data: Dict[str, Any],
    *,
    repo_root: Path,
    attempt_id: int,
    log_path: Path,
) -> Dict[str, Any]:
    harness = run_data["harness"]
    warmup = int(harness["warmup"])
    repeats = int(harness["pairs"])

    for w in range(warmup):
        wc = _run_single_measurement(
            run_data,
            cmd=harness["cmd"],
            target_dir=repo_root,
            side="candidate",
            attempt_num=attempt_id,
            log_path=log_path,
            label=f"warmup-candidate-{w + 1}",
        )
        if wc["status"] != "ok":
            return {"status": wc["status"], "reason": f"warmup_candidate:{wc['reason']}"}

    samples: List[float] = []
    for idx in range(repeats):
        r = _run_single_measurement(
            run_data,
            cmd=harness["cmd"],
            target_dir=repo_root,
            side="candidate",
            attempt_num=attempt_id,
            log_path=log_path,
            label=f"eval-{idx + 1}",
        )
        if r["status"] == "infra_abort":
            return {"status": "infra_abort", "reason": r["reason"]}
        if r["status"] != "ok":
            return {"status": "crash", "reason": f"eval_{idx + 1}:{r['status']}:{r['reason']}"}
        samples.append(float(r["value"]))

    return {"status": "ok", "candidate_samples": samples}


def cmd_evaluate(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)
    pre_path = state_dir / "pre_attempt.json"
    if not pre_path.is_file():
        raise LoopError(
            "No active attempt (pre_attempt.json missing). Run `begin` first.",
            code="missing_pre_attempt",
        )
    pre_attempt = read_json(pre_path)

    repo_root = Path(run_data["repo_root"])
    attempt_id = int(pre_attempt["attempt_id"])
    hypothesis = args.hypothesis or pre_attempt.get("hypothesis", "")
    worker_mode = pre_attempt.get("worker_mode", "standard")
    log_path = state_dir / "logs" / f"attempt-{attempt_id:03d}.log"
    holdout_log_path = state_dir / "logs" / f"holdout-{attempt_id:03d}.log"

    # Compute diff relative to pre_attempt snapshot across tracked, pre-existing
    # untracked, and newly created untracked files.
    pre_tree_sha = pre_attempt["pre_tree_sha"]
    pre_full_tree_sha = pre_attempt.get("pre_full_tree_sha", pre_tree_sha)
    pre_untracked = list(pre_attempt["pre_untracked"])
    _, current_untracked = git_status_entries(repo_root)
    new_untracked = sorted(set(current_untracked) - set(pre_untracked))
    post_tracked_tree = create_tree_snapshot(repo_root)
    changed_tracked = diff_trees_paths(repo_root, pre_tree_sha, post_tracked_tree)

    existing_pre_untracked = [
        p
        for p in pre_untracked
        if (repo_root / p).exists() or (repo_root / p).is_symlink()
    ]
    post_pre_untracked_tree = create_tree_snapshot(
        repo_root, include_untracked=existing_pre_untracked
    )
    changed_pre_untracked = sorted(
        set(diff_trees_paths(repo_root, pre_full_tree_sha, post_pre_untracked_tree))
        & set(pre_untracked)
    )
    changed_files = sorted(
        set(changed_tracked) | set(changed_pre_untracked) | set(new_untracked)
    )

    scope = run_data["scope"]
    touched_tests = [
        p for p in changed_files if matches_any_glob(p, scope["test_globs"])
    ]

    recovery_sha: Optional[str] = None
    if changed_files:
        recovery_untracked = sorted(
            set(new_untracked) | set(changed_pre_untracked)
        )
        recovery_tree = create_tree_snapshot(
            repo_root, include_untracked=recovery_untracked
        )
        recovery_sha = create_commit_snapshot(
            repo_root,
            recovery_tree,
            pre_attempt["base_sha"],
            f"x9-opt recovery attempt {attempt_id}: {hypothesis}",
        )

    def finalize(
        verdict: str,
        *,
        reason: str = "",
        rollback_reason: Optional[str] = None,
        metrics: Optional[Dict[str, Any]] = None,
        guards_summary: Optional[List[Dict[str, Any]]] = None,
        suspicious_gain: bool = False,
        holdout_metric: Optional[float] = None,
        holdout_regression: bool = False,
        violations: Optional[List[Any]] = None,
        skip_rollback: bool = False,
    ) -> int:
        final_rollback_reason = args.rollback_reason or rollback_reason or reason
        rollback_verified: Optional[bool] = None
        commit_sha: Optional[str] = None

        if verdict == "aborted":
            if (not args.no_rollback) and (not skip_rollback) and changed_files:
                rollback_verified = perform_rollback(
                    repo_root, run_data, pre_attempt, changed_tracked, new_untracked
                )
            elif not changed_files:
                rollback_verified = True
            # Do NOT increment attempts_used or consecutive_non_keeps; advance next_attempt_id.
            run_data["state"]["next_attempt_id"] = attempt_id + 1
            atomic_write_json(state_dir / "run.json", run_data)
            if pre_path.exists():
                pre_path.unlink()
            stop_reason, fork_flush, elapsed_min = compute_stop_state(run_data)
            abort_reason = args.rollback_reason or "forced_rollback"
            record = {
                "event": "attempt",
                "attempt_id": attempt_id,
                "timestamp": utc_now_iso(),
                "status": "aborted",
                "verdict": "aborted",
                "hypothesis": hypothesis,
                "worker_mode": worker_mode,
                "reason": "forced_rollback",
                "rollback_reason": abort_reason,
                "next_action_hint": args.next_action_hint,
                "reopen_condition": args.reopen_condition,
                "changed_files": changed_files,
                "touched_tests": touched_tests,
                "recovery_sha": recovery_sha,
                "rollback_verified": rollback_verified,
                "log_file": str(log_path),
            }
            append_jsonl(state_dir / "events.jsonl", record)
            emit_json(
                {
                    "ok": True,
                    "command": "evaluate",
                    "attempt_id": attempt_id,
                    "status": "aborted",
                    "verdict": "aborted",
                    "reason": "forced_rollback",
                    "rollback_reason": abort_reason,
                    "counted": False,
                    "hypothesis": hypothesis,
                    "changed_files": changed_files,
                    "touched_tests": touched_tests,
                    "recovery_sha": recovery_sha,
                    "rollback_verified": rollback_verified,
                    "attempts_used": run_data["state"]["attempts_used"],
                    "consecutive_non_keeps": run_data["state"]["consecutive_non_keeps"],
                    "fork_and_flush_recommended": fork_flush,
                    "stop_reason": stop_reason,
                    "elapsed_wall_minutes": elapsed_min,
                    "log_file": str(log_path),
                }
            )
            return EXIT_OK

        if verdict == "infra_abort":
            # Do NOT increment attempts_used or consecutive_non_keeps; do NOT rollback;
            # keep pre_attempt.json intact so the caller can re-run evaluate.
            run_data["state"]["infra_abort_count"] += 1
            atomic_write_json(state_dir / "run.json", run_data)
            record: Dict[str, Any] = {
                "event": "attempt",
                "attempt_id": attempt_id,
                "timestamp": utc_now_iso(),
                "status": "infra_abort",
                "verdict": "infra_abort",
                "hypothesis": hypothesis,
                "worker_mode": worker_mode,
                "reason": reason,
                "changed_files": changed_files,
                "touched_tests": touched_tests,
                "recovery_sha": recovery_sha,
                "log_file": str(log_path),
            }
            append_jsonl(state_dir / "events.jsonl", record)
            emit_json(
                {
                    "ok": True,
                    "command": "evaluate",
                    "attempt_id": attempt_id,
                    "status": "infra_abort",
                    "verdict": "infra_abort",
                    "reason": reason,
                    "counted": False,
                    "rolled_back": False,
                    "pre_attempt_preserved": True,
                    "changed_files": changed_files,
                    "touched_tests": touched_tests,
                    "recovery_sha": recovery_sha,
                    "log_file": str(log_path),
                }
            )
            return EXIT_OK

        if verdict == "keep":
            if args.auto_commit and changed_files:
                run_git(repo_root, ["add", "-A", "--", *changed_files])
                run_git(
                    repo_root,
                    ["commit", "-m", f"opt({run_data['slug']}): {hypothesis}"],
                )
                commit_sha = git_head_sha(repo_root)
            else:
                commit_sha = git_head_sha(repo_root)

            run_data["state"]["best_sha"] = commit_sha
            if metrics and metrics.get("candidate_median") is not None:
                run_data["state"]["best_metric"] = metrics["candidate_median"]
            if metrics and metrics.get("paired_median") is not None:
                run_data["state"]["best_paired_delta"] = metrics["paired_median"]
            if metrics and metrics.get("cumulative_delta_pct") is not None:
                run_data["state"]["best_paired_pct"] = metrics["cumulative_delta_pct"]
            if holdout_metric is not None:
                prev_h = run_data["state"].get("best_holdout_metric")
                if prev_h is None or not is_regression(
                    run_data["metric"]["direction"], prev_h, holdout_metric
                ):
                    run_data["state"]["best_holdout_metric"] = holdout_metric
            run_data["state"]["consecutive_non_keeps"] = 0
            run_data["state"]["kept_count"] += 1
        else:
            if (not args.no_rollback) and (not skip_rollback) and changed_files:
                rollback_verified = perform_rollback(
                    repo_root, run_data, pre_attempt, changed_tracked, new_untracked
                )
            elif not changed_files:
                rollback_verified = True
            run_data["state"]["consecutive_non_keeps"] += 1
            run_data["state"]["reverted_count"] += 1

        run_data["state"]["attempts_used"] += 1
        run_data["state"]["next_attempt_id"] = attempt_id + 1
        atomic_write_json(state_dir / "run.json", run_data)
        if pre_path.exists():
            pre_path.unlink()

        stop_reason, fork_flush, elapsed_min = compute_stop_state(run_data)

        record = {
            "event": "attempt",
            "attempt_id": attempt_id,
            "timestamp": utc_now_iso(),
            "status": verdict,
            "verdict": verdict,
            "hypothesis": hypothesis,
            "worker_mode": worker_mode,
            "reason": reason,
            "rollback_reason": final_rollback_reason if verdict != "keep" else None,
            "next_action_hint": args.next_action_hint,
            "reopen_condition": args.reopen_condition,
            "changed_files": changed_files,
            "touched_tests": touched_tests,
            "recovery_sha": recovery_sha,
            "commit_sha": commit_sha,
            "rollback_verified": rollback_verified,
            "suspicious_gain": suspicious_gain,
            "holdout_metric": holdout_metric,
            "holdout_regression": holdout_regression,
            "metrics": metrics,
            "guards": guards_summary,
            "violations": violations,
            "log_file": str(log_path),
            "holdout_log_file": str(holdout_log_path) if holdout_log_path.exists() else None,
        }
        append_jsonl(state_dir / "events.jsonl", record)

        out: Dict[str, Any] = {
            "ok": True,
            "command": "evaluate",
            "attempt_id": attempt_id,
            "verdict": verdict,
            "reason": reason,
            "rollback_reason": record["rollback_reason"],
            "hypothesis": hypothesis,
            "changed_files": changed_files,
            "touched_tests": touched_tests,
            "recovery_sha": recovery_sha,
            "commit_sha": commit_sha,
            "rollback_verified": rollback_verified,
            "suspicious_gain": suspicious_gain,
            "holdout_metric": holdout_metric,
            "holdout_regression": holdout_regression,
            "metrics": metrics,
            "violations": violations,
            "attempts_used": run_data["state"]["attempts_used"],
            "consecutive_non_keeps": run_data["state"]["consecutive_non_keeps"],
            "fork_and_flush_recommended": fork_flush,
            "stop_reason": stop_reason,
            "elapsed_wall_minutes": elapsed_min,
            "log_file": str(log_path),
        }
        emit_json(out)
        return EXIT_OK

    # Forced rollback for interrupted/crashed workers (uncounted, immediate clean rollback).
    if args.force_rollback:
        return finalize("aborted", reason="forced_rollback")

    # Step (b): Frozen hash check (before running anything!).
    frozen_violations = verify_frozen_hashes(run_data)
    if frozen_violations:
        return finalize(
            "harness_tampered",
            reason="frozen_file_modified",
            rollback_reason="harness_tampered",
            violations=frozen_violations,
        )

    # Step (c): Empty diff & scope checks.
    if not changed_files:
        return finalize(
            "discard",
            reason="empty_diff",
            rollback_reason="empty_diff",
            skip_rollback=True,
        )

    forbid_globs = scope.get("forbid_globs", [])
    allow_globs = scope.get("allow_globs", [])
    scope_violations: List[Dict[str, str]] = []
    for rel_path in changed_files:
        if forbid_globs and matches_any_glob(rel_path, forbid_globs):
            scope_violations.append({"file": rel_path, "rule": "forbid_glob"})
        elif allow_globs and not matches_any_glob(rel_path, allow_globs):
            scope_violations.append({"file": rel_path, "rule": "outside_allow_glob"})
    if scope_violations:
        return finalize(
            "scope_fail",
            reason="scope_violation",
            rollback_reason="scope_violation",
            violations=scope_violations,
        )

    # Step (e): Guards.
    guard_res = _run_guards(
        run_data, repo_root=repo_root, attempt_id=attempt_id, log_path=log_path
    )
    if guard_res["status"] == "infra_abort":
        return finalize(
            "infra_abort",
            reason=f"guard_infra_abort:{guard_res['failed_guard']}:{guard_res['reason']}",
            guards_summary=guard_res["guards"],
        )
    if guard_res["status"] == "guard_fail":
        return finalize(
            "guard_fail",
            reason=guard_res["reason"],
            rollback_reason=guard_res["reason"],
            guards_summary=guard_res["guards"],
        )

    # Step (f): Measurements.
    mode = run_data["mode"]
    direction = run_data["metric"]["direction"]
    max_plausible = run_data["thresholds"].get("max_plausible_gain_pct")
    baseline_init_spread = float(run_data["baseline"].get("spread_abs") or 0.0)
    baseline_init_median = float(run_data["baseline"]["median"])

    if mode == "timing":
        t_res = _run_timing_pairs(
            run_data, repo_root=repo_root, attempt_id=attempt_id, log_path=log_path
        )
        if t_res["status"] == "infra_abort":
            return finalize(
                "infra_abort",
                reason=f"measurement_infra_abort:{t_res['reason']}",
                guards_summary=guard_res["guards"],
            )
        if t_res["status"] != "ok":
            return finalize(
                "crash",
                reason=t_res["reason"],
                rollback_reason=t_res["reason"],
                guards_summary=guard_res["guards"],
            )

        b_samples: List[float] = t_res["baseline_samples"]
        c_samples: List[float] = t_res["candidate_samples"]
        pairs_count = len(b_samples)
        raw_diffs = [
            improvement_delta(direction, b_i, c_i)
            for b_i, c_i in zip(b_samples, c_samples)
        ]

        # Account for already-kept gains when comparing against a fixed baseline dir.
        prior_best_pct = float(run_data["state"].get("best_paired_pct") or 0.0)
        prior_best_delta = float(run_data["state"].get("best_paired_delta") or 0.0)
        if run_data["state"]["kept_count"] > 0:
            if abs(baseline_init_median) > 1e-12:
                step_diffs = [
                    d_i - (abs(b_i) * (prior_best_pct / 100.0))
                    for d_i, b_i in zip(raw_diffs, b_samples)
                ]
            else:
                step_diffs = [d_i - prior_best_delta for d_i in raw_diffs]
        else:
            step_diffs = list(raw_diffs)

        baseline_median = float(statistics.median(b_samples))
        candidate_median = float(statistics.median(c_samples))
        paired_median = float(statistics.median(raw_diffs))
        step_median = float(statistics.median(step_diffs))

        wave_spread = max(b_samples) - min(b_samples)
        baseline_spread_abs = max(baseline_init_spread, wave_spread)
        effective_threshold = compute_effective_threshold(
            run_data, baseline_median, baseline_spread_abs
        )

        # Current best estimate in this wave's scale for step percentage.
        if run_data["state"]["kept_count"] > 0 and abs(baseline_init_median) > 1e-12:
            sign = -1.0 if direction == "lower" else 1.0
            current_best_est = baseline_median + sign * abs(baseline_median) * (prior_best_pct / 100.0)
        else:
            current_best_est = baseline_median

        delta_abs = step_median
        delta_pct = safe_pct(delta_abs, current_best_est)
        cumulative_delta_abs = paired_median
        cumulative_delta_pct = safe_pct(paired_median, baseline_median)

        pairs_won = sum(1 for d_i in step_diffs if d_i > 0)
        min_pairs_needed = (
            pairs_count
            if (args.strict_dominance or pairs_count <= 4)
            else math.ceil(0.8 * pairs_count)
        )

        metrics_summary: Dict[str, Any] = {
            "mode": "timing",
            "pair_orders": t_res["pair_orders"],
            "baseline_samples": b_samples,
            "candidate_samples": c_samples,
            "paired_diffs": raw_diffs,
            "step_diffs": step_diffs,
            "baseline_median": baseline_median,
            "candidate_median": candidate_median,
            "paired_median": paired_median,
            "delta_abs": delta_abs,
            "delta_pct": round(delta_pct, 4),
            "cumulative_delta_abs": cumulative_delta_abs,
            "cumulative_delta_pct": round(cumulative_delta_pct, 4),
            "baseline_spread_abs": baseline_spread_abs,
            "effective_threshold": effective_threshold,
            "pairs_won": pairs_won,
            "pairs_total": pairs_count,
            "min_pairs_needed": min_pairs_needed,
        }

        if max_plausible is not None and delta_pct > float(max_plausible):
            return finalize(
                "inconclusive",
                reason="suspicious_gain",
                rollback_reason="suspicious_gain_exceeds_max_plausible_pct",
                metrics=metrics_summary,
                guards_summary=guard_res["guards"],
                suspicious_gain=True,
            )

        if (
            delta_abs > 0
            and delta_abs >= effective_threshold
            and pairs_won >= min_pairs_needed
        ):
            verdict = "keep"
            reason = "cleared_threshold_and_dominance"
        elif delta_abs > 0 and pairs_won >= min_pairs_needed:
            verdict = "neutral"
            reason = "below_effective_threshold"
        elif delta_abs > 0 and pairs_won < min_pairs_needed:
            verdict = "inconclusive"
            reason = "insufficient_pair_dominance"
        else:
            verdict = "discard"
            reason = "no_improvement_or_regression"

    else:
        # Eval mode
        e_res = _run_eval_repeats(
            run_data, repo_root=repo_root, attempt_id=attempt_id, log_path=log_path
        )
        if e_res["status"] == "infra_abort":
            return finalize(
                "infra_abort",
                reason=f"measurement_infra_abort:{e_res['reason']}",
                guards_summary=guard_res["guards"],
            )
        if e_res["status"] != "ok":
            return finalize(
                "crash",
                reason=e_res["reason"],
                rollback_reason=e_res["reason"],
                guards_summary=guard_res["guards"],
            )

        c_samples = e_res["candidate_samples"]
        candidate_median = float(statistics.median(c_samples))
        ref_metric = float(run_data["state"]["best_metric"])
        delta_abs = improvement_delta(direction, ref_metric, candidate_median)
        delta_pct = safe_pct(delta_abs, ref_metric)
        cumulative_delta_abs = improvement_delta(
            direction, baseline_init_median, candidate_median
        )
        cumulative_delta_pct = safe_pct(cumulative_delta_abs, baseline_init_median)
        effective_threshold = compute_effective_threshold(
            run_data, ref_metric, baseline_init_spread
        )

        metrics_summary = {
            "mode": "eval",
            "candidate_samples": c_samples,
            "reference_metric": ref_metric,
            "candidate_median": candidate_median,
            "delta_abs": delta_abs,
            "delta_pct": round(delta_pct, 4),
            "cumulative_delta_abs": cumulative_delta_abs,
            "cumulative_delta_pct": round(cumulative_delta_pct, 4),
            "baseline_spread_abs": baseline_init_spread,
            "effective_threshold": effective_threshold,
        }

        if max_plausible is not None and delta_pct > float(max_plausible):
            return finalize(
                "inconclusive",
                reason="suspicious_gain",
                rollback_reason="suspicious_gain_exceeds_max_plausible_pct",
                metrics=metrics_summary,
                guards_summary=guard_res["guards"],
                suspicious_gain=True,
            )

        if delta_abs > 0 and delta_abs >= effective_threshold:
            verdict = "keep"
            reason = "cleared_threshold"
        elif delta_abs > 0:
            verdict = "neutral"
            reason = "below_effective_threshold"
        else:
            verdict = "discard"
            reason = "no_improvement_or_regression"

    # Optional holdout check when explicitly requested with --holdout and dev passes keep.
    holdout_metric: Optional[float] = None
    holdout_regression = False
    should_run_holdout = bool(run_data["harness"].get("holdout_cmd")) and bool(
        args.holdout
    )
    if verdict == "keep" and should_run_holdout:
        h_res = _run_single_measurement(
            run_data,
            cmd=run_data["harness"]["holdout_cmd"],
            target_dir=repo_root,
            side="holdout",
            attempt_num=attempt_id,
            log_path=holdout_log_path,
            label=f"holdout-{attempt_id}",
        )
        if h_res["status"] == "infra_abort":
            return finalize(
                "infra_abort",
                reason=f"holdout_infra_abort:{h_res['reason']}",
                metrics=metrics_summary,
                guards_summary=guard_res["guards"],
            )
        if h_res["status"] != "ok":
            return finalize(
                "crash",
                reason=f"holdout_failed:{h_res['reason']}",
                rollback_reason=f"holdout_failed:{h_res['reason']}",
                metrics=metrics_summary,
                guards_summary=guard_res["guards"],
            )
        holdout_metric = float(h_res["value"])
        ref_holdout = run_data["state"].get("best_holdout_metric")
        if ref_holdout is None:
            ref_holdout = run_data["baseline"].get("holdout_metric")
        if ref_holdout is not None and is_regression(
            direction, float(ref_holdout), holdout_metric
        ):
            holdout_regression = True
            verdict = "discard"
            reason = "holdout_regression"

    return finalize(
        verdict,
        reason=reason,
        rollback_reason=reason if verdict != "keep" else None,
        metrics=metrics_summary,
        guards_summary=guard_res["guards"],
        holdout_metric=holdout_metric,
        holdout_regression=holdout_regression,
    )


# ---------------------------------------------------------------------------
# Subcommand: status
# ---------------------------------------------------------------------------


def _summarize_events(events: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    kept_attempts: List[Dict[str, Any]] = []
    reverted_attempts: List[Dict[str, Any]] = []
    kept_tests_map: Dict[str, List[Dict[str, Any]]] = {}

    for ev in events:
        if ev.get("event") != "attempt":
            continue
        verdict = ev.get("verdict")
        if verdict in ("infra_abort", "aborted"):
            continue
        if verdict == "keep":
            kept_attempts.append(ev)
            for test_file in ev.get("touched_tests") or []:
                kept_tests_map.setdefault(test_file, []).append(
                    {
                        "attempt_id": ev.get("attempt_id"),
                        "hypothesis": ev.get("hypothesis", ""),
                    }
                )
        else:
            reverted_attempts.append(ev)

    return {
        "kept_attempts": kept_attempts,
        "reverted_attempts": reverted_attempts,
        "kept_tests_map": kept_tests_map,
    }


def _compute_cumulative(run_data: Dict[str, Any]) -> Tuple[Optional[float], Optional[float]]:
    baseline_med = run_data["baseline"].get("median")
    best_med = run_data["state"].get("best_metric")
    if baseline_med is None or best_med is None:
        return None, None
    if run_data["mode"] == "timing" and run_data["state"]["kept_count"] > 0:
        cum_abs = float(run_data["state"].get("best_paired_delta") or 0.0)
        cum_pct = float(run_data["state"].get("best_paired_pct") or 0.0)
        return cum_abs, round(cum_pct, 4)
    direction = run_data["metric"]["direction"]
    cum_abs = improvement_delta(direction, float(baseline_med), float(best_med))
    cum_pct = safe_pct(cum_abs, float(baseline_med))
    return cum_abs, round(cum_pct, 4)


def cmd_status(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)
    events = read_events(state_dir)
    summary = _summarize_events(events)
    stop_reason, fork_flush, elapsed_min = compute_stop_state(run_data)
    cum_abs, cum_pct = _compute_cumulative(run_data)

    rejected = [
        {
            "attempt_id": ev.get("attempt_id"),
            "hypothesis": ev.get("hypothesis"),
            "verdict": ev.get("verdict"),
            "rollback_reason": ev.get("rollback_reason"),
            "reopen_condition": ev.get("reopen_condition"),
            "recovery_sha": ev.get("recovery_sha"),
        }
        for ev in summary["reverted_attempts"]
    ]

    emit_json(
        {
            "ok": True,
            "command": "status",
            "slug": run_data["slug"],
            "mode": run_data["mode"],
            "metric_name": run_data["metric"]["name"],
            "direction": run_data["metric"]["direction"],
            "unit": run_data["metric"]["unit"],
            "base_sha": run_data["base_sha"],
            "best_sha": run_data["state"]["best_sha"],
            "baseline_calibrated": bool(run_data["baseline"].get("calibrated")),
            "baseline_median": run_data["baseline"].get("median"),
            "best_metric": run_data["state"].get("best_metric"),
            "best_holdout_metric": run_data["state"].get("best_holdout_metric"),
            "cumulative_delta_abs": cum_abs,
            "cumulative_delta_pct": cum_pct,
            "attempts_used": run_data["state"]["attempts_used"],
            "max_attempts": run_data["budgets"]["max_attempts"],
            "consecutive_non_keeps": run_data["state"]["consecutive_non_keeps"],
            "max_consecutive_non_keeps": run_data["budgets"]["max_consecutive_non_keeps"],
            "elapsed_wall_minutes": elapsed_min,
            "max_wall_minutes": run_data["budgets"]["max_wall_minutes"],
            "fork_and_flush_recommended": fork_flush,
            "stop_reason": stop_reason,
            "kept_count": run_data["state"]["kept_count"],
            "reverted_count": run_data["state"]["reverted_count"],
            "infra_abort_count": run_data["state"]["infra_abort_count"],
            "active_attempt": (state_dir / "pre_attempt.json").is_file(),
            "kept_touched_tests": sorted(summary["kept_tests_map"].keys()),
            "rejected_hypotheses": rejected,
        }
    )
    return EXIT_OK


# ---------------------------------------------------------------------------
# Subcommand: report
# ---------------------------------------------------------------------------


def _fmt_num(val: Optional[float], unit: str = "") -> str:
    if val is None:
        return "n/a"
    suffix = f" {unit}" if unit else ""
    return f"{val:.4g}{suffix}"


def _md_escape(text: Optional[str]) -> str:
    if not text:
        return "-"
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def render_report(
    run_data: Dict[str, Any],
    events: Sequence[Dict[str, Any]],
    *,
    terminal_status: Optional[str],
    qualifiers: Sequence[str] = (),
) -> Tuple[str, str]:
    summary = _summarize_events(events)
    stop_reason, _, elapsed_min = compute_stop_state(run_data)
    cum_abs, cum_pct = _compute_cumulative(run_data)

    if terminal_status:
        status_label = terminal_status
    elif stop_reason == "plateau":
        status_label = "PLATEAU"
    elif stop_reason in ("budget_attempts", "budget_wall_time"):
        status_label = "COMPLETE" if run_data["state"]["kept_count"] > 0 else "PLATEAU"
    else:
        status_label = "IN_PROGRESS"

    dedup_qualifiers: List[str] = []
    for q in qualifiers:
        if q and q not in dedup_qualifiers:
            dedup_qualifiers.append(q)
    status_display = (
        f"{status_label} ({', '.join(dedup_qualifiers)})"
        if dedup_qualifiers
        else status_label
    )
    metric = run_data["metric"]
    unit = metric.get("unit") or ""
    harness = run_data["harness"]
    baseline = run_data["baseline"]
    state = run_data["state"]

    lines: List[str] = []
    lines.append(f"# Optimization Report: {run_data['slug']}")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- **Status:** {status_display}")
    lines.append(f"- **Mode:** `{run_data['mode']}` (`{metric['name']}`, `{metric['direction']}` is better)")
    lines.append(f"- **Base commit:** `{run_data['base_sha']}`")
    lines.append(f"- **Best commit:** `{state['best_sha']}`")
    lines.append(f"- **Harness command:** `{harness['cmd']}`")
    if harness.get("runner_prefix"):
        lines.append(f"- **Runner prefix:** `{harness['runner_prefix']}`")
    lines.append(
        f"- **Attempts:** {state['attempts_used']}/{run_data['budgets']['max_attempts']} "
        f"(kept: {state['kept_count']}, reverted: {state['reverted_count']}, "
        f"infra_abort: {state['infra_abort_count']}, wall: {elapsed_min:.1f}m)"
    )
    lines.append(f"- **State & raw logs:** `{run_data['state_dir']}` (`logs/`)")
    lines.append("")

    lines.append("## Before -> After")
    lines.append("")
    lines.append("| Stage | Median | Spread / Notes |")
    lines.append("| --- | --- | --- |")
    spread_pct = baseline.get("spread_pct")
    spread_pct_str = f"{spread_pct:.2f}%" if spread_pct is not None else "n/a"
    lines.append(
        f"| Baseline | {_fmt_num(baseline.get('median'), unit)} | "
        f"spread {_fmt_num(baseline.get('spread_abs'), unit)} "
        f"({spread_pct_str}), "
        f"threshold {_fmt_num(baseline.get('effective_threshold'), unit)} |"
    )
    cum_str = (
        f"+{_fmt_num(cum_abs, unit)} ({cum_pct:+.2f}%)"
        if (cum_abs is not None and cum_pct is not None)
        else "n/a"
    )
    lines.append(
        f"| Best | {_fmt_num(state.get('best_metric'), unit)} | "
        f"cumulative gain: {cum_str} |"
    )
    if run_data["mode"] == "timing" and summary["kept_attempts"]:
        last_kept = summary["kept_attempts"][-1]
        lm = last_kept.get("metrics") or {}
        if lm.get("pairs_total") is not None:
            orders = ", ".join(lm.get("pair_orders") or [])
            lines.append(
                f"| Latest kept A/B | paired {_fmt_num(lm.get('paired_median'), unit)} | "
                f"wins {lm.get('pairs_won')}/{lm.get('pairs_total')} "
                f"(order: `{orders}`, baseline wave median {_fmt_num(lm.get('baseline_median'), unit)}) |"
            )
    if state.get("best_holdout_metric") is not None or baseline.get("holdout_metric") is not None:
        lines.append(
            f"| Holdout | {_fmt_num(state.get('best_holdout_metric'), unit)} | "
            f"baseline holdout: {_fmt_num(baseline.get('holdout_metric'), unit)} |"
        )
    lines.append("")

    lines.append("## Kept attempts")
    lines.append("")
    if summary["kept_attempts"]:
        lines.append("| # | Hypothesis | Step delta | Cumulative | Commit | Touched tests |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for ev in summary["kept_attempts"]:
            m = ev.get("metrics") or {}
            d_abs = m.get("delta_abs")
            d_pct = m.get("delta_pct")
            c_pct = m.get("cumulative_delta_pct")
            step_s = (
                f"{_fmt_num(d_abs, unit)} ({d_pct:+.2f}%)"
                if (d_abs is not None and d_pct is not None)
                else "-"
            )
            cum_s = f"{c_pct:+.2f}%" if c_pct is not None else "-"
            sha_short = (ev.get("commit_sha") or "-")[:10]
            tests_s = ", ".join(f"`{t}`" for t in (ev.get("touched_tests") or [])) or "None"
            lines.append(
                f"| {ev.get('attempt_id')} | {_md_escape(ev.get('hypothesis'))} | "
                f"{step_s} | {cum_s} | `{sha_short}` | {tests_s} |"
            )
    else:
        lines.append("None.")
    lines.append("")

    lines.append("## Reverted / discarded attempts")
    lines.append("")
    if summary["reverted_attempts"]:
        lines.append(
            "| # | Hypothesis | Verdict | Step delta | Rollback reason | Reopen condition | Recovery SHA |"
        )
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
        for ev in summary["reverted_attempts"]:
            m = ev.get("metrics") or {}
            d_abs = m.get("delta_abs")
            d_pct = m.get("delta_pct")
            step_s = (
                f"{_fmt_num(d_abs, unit)} ({d_pct:+.2f}%)"
                if (d_abs is not None and d_pct is not None)
                else "-"
            )
            rec_sha = (ev.get("recovery_sha") or "-")[:10]
            lines.append(
                f"| {ev.get('attempt_id')} | {_md_escape(ev.get('hypothesis'))} | "
                f"`{ev.get('verdict')}` | {step_s} | "
                f"{_md_escape(ev.get('rollback_reason'))} | "
                f"{_md_escape(ev.get('reopen_condition'))} | `{rec_sha}` |"
            )
    else:
        lines.append("None.")
    lines.append("")

    lines.append("## Touched tests")
    lines.append("")
    if summary["kept_tests_map"]:
        for test_file in sorted(summary["kept_tests_map"].keys()):
            refs = summary["kept_tests_map"][test_file]
            ref_str = "; ".join(
                f"attempt #{r['attempt_id']} ({r['hypothesis']})" for r in refs
            )
            lines.append(f"- `{test_file}` — {ref_str}")
    else:
        lines.append("None")
    lines.append("")

    lines.append("## Journal entry")
    lines.append("")
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines.append("```markdown")
    lines.append(
        f"- **{date_str} — {run_data['slug']} [{status_display}]:** "
        f"`{metric['name']}` {_fmt_num(baseline.get('median'), unit)} -> "
        f"{_fmt_num(state.get('best_metric'), unit)} ({cum_str}); "
        f"{state['kept_count']} kept / {state['reverted_count']} reverted "
        f"(base `{run_data['base_sha'][:8]}`, best `{state['best_sha'][:8]}`)."
    )
    lines.append("```")
    lines.append("")

    return "\n".join(lines), status_label


def cmd_report(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)
    events = read_events(state_dir)
    qualifiers: List[str] = []
    for q in args.qualifier or []:
        if q not in qualifiers:
            qualifiers.append(q)
    markdown, resolved_status = render_report(
        run_data,
        events,
        terminal_status=args.terminal_status,
        qualifiers=qualifiers,
    )
    if args.out:
        out_path = Path(args.out).resolve()
        atomic_write_text(out_path, markdown)
        emit_json(
            {
                "ok": True,
                "command": "report",
                "out": str(out_path),
                "terminal_status": resolved_status,
                "qualifiers": qualifiers,
                "qualifier": ", ".join(qualifiers) if qualifiers else None,
            }
        )
    else:
        sys.stdout.write(markdown)
    return EXIT_OK


# ---------------------------------------------------------------------------
# Subcommand: cleanup-baseline
# ---------------------------------------------------------------------------


def cmd_cleanup_baseline(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)
    baseline = run_data["baseline"]

    if not baseline.get("managed_by_tool"):
        raise LoopError(
            "Refusing cleanup-baseline: baseline directory is not managed_by_tool.",
            code="unmanaged_baseline",
            extra={
                "baseline_mode": baseline.get("mode"),
                "baseline_path": baseline.get("path"),
                "managed_by_tool": False,
            },
        )

    baseline_path_str = baseline.get("path")
    if not baseline_path_str:
        raise LoopError(
            "No baseline worktree path recorded.",
            code="missing_baseline_path",
        )

    repo_root = Path(run_data["repo_root"])
    baseline_path = Path(baseline_path_str)
    existed = baseline_path.exists()
    if existed:
        run_git(repo_root, ["worktree", "remove", "--force", str(baseline_path)])
    else:
        run_git(repo_root, ["worktree", "prune"], check=False)

    run_data["baseline"]["cleaned_up"] = True
    atomic_write_json(state_dir / "run.json", run_data)
    append_jsonl(
        state_dir / "events.jsonl",
        {
            "event": "cleanup_baseline",
            "timestamp": utc_now_iso(),
            "baseline_path": baseline_path_str,
            "removed": existed,
        },
    )

    emit_json(
        {
            "ok": True,
            "command": "cleanup-baseline",
            "baseline_path": baseline_path_str,
            "removed": existed,
            "cleaned_up": True,
        }
    )
    return EXIT_OK


# ---------------------------------------------------------------------------
# CLI Argument Parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="opt_loop.py",
        description="Deterministic optimization loop runner for x9-optimize.",
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    # init
    p_init = sub.add_parser("init", help="Initialize an optimization run.")
    p_init.add_argument("--state-dir", required=True, help="Persistent state directory (outside tracked git tree or gitignored).")
    p_init.add_argument("--repo", default=".", help="Git repository path (default: .).")
    p_init.add_argument("--slug", required=True, help="Short run identifier.")
    p_init.add_argument("--metric-name", required=True, help="Metric display name.")
    p_init.add_argument("--direction", required=True, choices=["lower", "higher"], help="Whether lower or higher metric values are better.")
    p_init.add_argument("--cmd", required=True, help="Candidate measurement command.")
    p_init.add_argument("--metric-json-key", default=None, help="Dotted JSON key for metric extraction.")
    p_init.add_argument("--parser-regex", default=None, help="Regex with 1 capture group for metric extraction.")
    p_init.add_argument("--unit", default="", help="Optional metric unit.")
    p_init.add_argument("--mode", default="timing", choices=["timing", "eval"], help="Measurement mode (default: timing).")
    p_init.add_argument("--baseline-cmd", default=None, help="Baseline command (defaults to --cmd).")
    p_init.add_argument("--holdout-cmd", default=None, help="Optional holdout verification command.")
    p_init.add_argument("--cwd", default=".", help="Working directory relative to target dir (default: .).")
    p_init.add_argument("--timeout-sec", type=float, default=120.0, help="Per-command timeout in seconds (default: 120).")
    p_init.add_argument("--warmup", type=int, default=None, help="Warmup runs (default: 1 for timing, 0 for eval).")
    p_init.add_argument("--pairs", type=int, default=None, help="Paired runs for timing (default: 5) or repeats for eval (default: 3).")
    p_init.add_argument("--order", default="balanced", choices=["balanced", "interleaved"], help="A/B pair ordering (default: balanced).")
    p_init.add_argument("--min-delta-abs", type=float, default=0.0, help="Minimum absolute improvement to keep.")
    p_init.add_argument("--min-delta-pct", type=float, default=0.0, help="Minimum percent improvement to keep (e.g. 5.0 for 5%%).")
    p_init.add_argument("--noise-multiplier", type=float, default=2.0, help="Multiplier on baseline spread for effective threshold (default: 2.0).")
    p_init.add_argument("--max-plausible-gain-pct", type=float, default=None, help="Flag improvements exceeding this %% as suspicious_gain/inconclusive.")
    p_init.add_argument("--runner-prefix", default=None, help="Optional shell prefix prepended to benchmark/guard commands.")
    p_init.add_argument("--infra-abort-code", type=int, action="append", default=[], help="Repeatable exit code treated as INFRA_ABORT.")
    p_init.add_argument("--infra-abort-regex", default=None, help="Regex on combined stdout/stderr treated as INFRA_ABORT.")
    p_init.add_argument("--infra-retries", type=int, default=2, help="Max retries on INFRA_ABORT (default: 2).")
    p_init.add_argument("--guard-cmd", action="append", default=[], help="Repeatable `name=command` or plain command run before measurement.")
    p_init.add_argument("--freeze", action="append", default=[], help="Repeatable file path to SHA-256 freeze.")
    p_init.add_argument("--allow-glob", action="append", default=[], help="Repeatable glob restricting editable files.")
    p_init.add_argument("--forbid-glob", action="append", default=[], help="Repeatable glob forbidding edits.")
    p_init.add_argument("--test-glob", action="append", default=[], help="Repeatable glob classifying test files.")
    p_init.add_argument("--no-default-test-globs", action="store_true", help="Disable default test-file classification globs.")
    p_init.add_argument("--baseline-mode", default=None, choices=["worktree", "dir", "none"], help="Baseline isolation mode (default: worktree for timing, none for eval).")
    p_init.add_argument("--baseline-dir", default=None, help="Baseline directory path (required for dir, optional override for worktree).")
    p_init.add_argument("--baseline-setup-cmd", default=None, help="Optional one-time setup command run inside baseline dir during init.")
    p_init.add_argument("--isolation", default="in_place", choices=["branch", "in_place"], help="Git rollback isolation mode (default: in_place).")
    p_init.add_argument("--max-attempts", type=int, default=20, help="Maximum counted attempts (default: 20).")
    p_init.add_argument("--max-consecutive-non-keeps", type=int, default=5, help="Plateau stop threshold (default: 5).")
    p_init.add_argument("--fork-flush-after", type=int, default=3, help="Consecutive non-keeps before recommending Fork-and-Flush (default: 3).")
    p_init.add_argument("--max-wall-minutes", type=float, default=180.0, help="Wall-clock budget in minutes (default: 180).")
    p_init.add_argument("--allow-dirty-init", action="store_true", help="Allow initializing with uncommitted changes.")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing state dir initialization.")
    p_init.set_defaults(func=cmd_init)

    # baseline
    p_base = sub.add_parser("baseline", help="Run A/A baseline calibration.")
    p_base.add_argument("--state-dir", required=True, help="State directory.")
    p_base.add_argument("--runs", type=int, default=None, help="Override baseline run count.")
    p_base.add_argument("--warmup", type=int, default=None, help="Override warmup run count.")
    p_base.set_defaults(func=cmd_baseline)

    # begin
    p_begin = sub.add_parser("begin", help="Snapshot pre-attempt state and check budgets/plateau.")
    p_begin.add_argument("--state-dir", required=True, help="State directory.")
    p_begin.add_argument("--hypothesis", required=True, help="Short hypothesis for this attempt.")
    p_begin.add_argument("--worker-mode", default="standard", choices=["standard", "fork_and_flush"], help="Worker context mode.")
    p_begin.add_argument("--force-resume-attempt", action="store_true", help="Resume an existing pre_attempt.json.")
    p_begin.set_defaults(func=cmd_begin)

    # evaluate
    p_eval = sub.add_parser("evaluate", help="Verify, measure, judge, and keep or cleanly rollback.")
    p_eval.add_argument("--state-dir", required=True, help="State directory.")
    p_eval.add_argument("--hypothesis", default=None, help="Optional hypothesis override.")
    p_eval.add_argument("--rollback-reason", default=None, help="Optional caller-supplied rollback note.")
    p_eval.add_argument("--next-action-hint", default=None, help="Optional hint for next iteration.")
    p_eval.add_argument("--reopen-condition", default=None, help="Condition under which a rejected hypothesis could be revisited.")
    p_eval.add_argument("--auto-commit", action="store_true", help="Commit changed files on keep.")
    p_eval.add_argument("--no-rollback", action="store_true", help="Debug flag: skip rollback on non-keep verdicts.")
    p_eval.add_argument("--force-rollback", action="store_true", help="Abort active attempt, snapshot recovery_sha, rollback cleanly, and do not count against budgets.")
    p_eval.add_argument("--holdout", action="store_true", help="Run configured holdout command when dev passes keep.")
    p_eval.add_argument("--strict-dominance", action="store_true", help="Require 100%% of pairs to win regardless of pair count.")
    p_eval.set_defaults(func=cmd_evaluate)

    # status
    p_status = sub.add_parser("status", help="Show compact JSON run status.")
    p_status.add_argument("--state-dir", required=True, help="State directory.")
    p_status.set_defaults(func=cmd_status)

    # report
    p_report = sub.add_parser("report", help="Render Markdown optimization report.")
    p_report.add_argument("--state-dir", required=True, help="State directory.")
    p_report.add_argument("--out", default=None, help="Optional output Markdown file path.")
    p_report.add_argument(
        "--terminal-status",
        default=None,
        choices=["COMPLETE", "PLATEAU", "BLOCKED", "IN_PROGRESS"],
        help="Explicit terminal status label.",
    )
    p_report.add_argument(
        "--qualifier",
        action="append",
        default=[],
        choices=["DEGRADED", "NOT_PROVEN"],
        help="Optional evidence qualifier (repeatable).",
    )
    p_report.set_defaults(func=cmd_report)

    # cleanup-baseline
    p_clean = sub.add_parser("cleanup-baseline", help="Remove managed baseline git worktree.")
    p_clean.add_argument("--state-dir", required=True, help="State directory.")
    p_clean.set_defaults(func=cmd_cleanup_baseline)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except LoopError as exc:
        payload = {
            "ok": False,
            "error": exc.code,
            "message": exc.message,
        }
        payload.update(exc.extra)
        emit_json(payload)
        return exc.exit_code
    except Exception as exc:
        emit_json(
            {
                "ok": False,
                "error": "unexpected_error",
                "message": str(exc),
            }
        )
        return EXIT_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
