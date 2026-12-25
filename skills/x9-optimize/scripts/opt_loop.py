#!/usr/bin/env python3
"""Deterministic optimization loop runner for the x9-optimize Agent Skill.

Pure Python 3.9+ standard library CLI that manages isolated run state,
frozen-harness integrity checks, preflight guards, paired A/A baseline
calibration with side-bias detection, balanced A/B paired timing or repeated
eval measurements, candidate/baseline setup commands, automatic clean rollback
with recoverable git snapshots, Phase 2 independent confirmation, plateau /
Fork-and-Flush signaling, and structured reporting.

Exit codes:
  0 - Command completed (for `evaluate`, inspect JSON `verdict`).
  2 - Controlled stop, precondition failure, safety refusal, or blocked state
      (e.g. budget exhausted, plateau, side_bias, head_drifted, wrong_branch,
      harness_tampered on begin/baseline/confirm, commit_failed, unsafe
      state dir, unmanaged cleanup target).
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
import shlex
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCHEMA_VERSION = 2

DEFAULT_TEST_GLOBS: Tuple[str, ...] = (
    "test_*",
    "*/test_*",
    "*_test.*",
    "*.test.*",
    "*.spec.*",
    "*_spec.*",
    "*_tests.*",
    "*.tests.*",
    "*Test.*",
    "*Tests.*",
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
    "conftest.py",
    "*/conftest.py",
    "jest.setup.*",
    "*/jest.setup.*",
    "vitest.setup.*",
    "*/vitest.setup.*",
    "setupTests.*",
    "*/setupTests.*",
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


# ---------------------------------------------------------------------------
# Low-level IO & JSON helpers
# ---------------------------------------------------------------------------


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def emit_json(payload: Dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2, allow_nan=False))


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(str(tmp_path), str(path))
    except Exception:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise


def atomic_write_json(path: Path, data: Any) -> None:
    atomic_write_text(path, json.dumps(data, indent=2, allow_nan=False) + "\n")


def append_jsonl(path: Path, record: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, separators=(",", ":"), allow_nan=False) + "\n"
    with path.open("a", encoding="utf-8") as fh:
        fh.write(line)
        fh.flush()
        os.fsync(fh.fileno())


def read_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise LoopError(f"Expected JSON object in {path}", code="invalid_state")
    return data


def read_events(state_dir: Path) -> List[Dict[str, Any]]:
    events_path = state_dir / "events.jsonl"
    if not events_path.exists():
        return []
    with events_path.open("r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_run_data(state_dir: Path) -> Dict[str, Any]:
    run_path = state_dir / "run.json"
    if not run_path.is_file():
        raise LoopError(f"No run.json found in state directory: {state_dir}. Run `init` first.", code="missing_run_state")
    return read_json(run_path)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ---------------------------------------------------------------------------
# Git helpers
# ---------------------------------------------------------------------------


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
        **({"encoding": "utf-8", "errors": "replace"} if text else {}),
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
        raise LoopError(f"Not inside a git repository: {candidate}", code="not_a_git_repo")
    return Path(proc.stdout.strip()).resolve()


def git_head_sha(repo_root: Path) -> str:
    return run_git(repo_root, ["rev-parse", "HEAD"]).stdout.strip()


def git_current_branch(repo_root: Path) -> Optional[str]:
    proc = run_git(repo_root, ["symbolic-ref", "--short", "HEAD"], check=False)
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout.strip()
    return None


def git_status_entries(repo_root: Path) -> Tuple[List[str], List[str]]:
    """Return (tracked_changed_paths, untracked_paths) as sorted POSIX paths."""
    raw = run_git(repo_root, ["status", "--porcelain", "-z", "-uall"], text=False).stdout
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
        xy, path_str = decoded[:2], decoded[3:]
        if xy == "??":
            untracked.append(path_str)
        else:
            tracked.append(path_str)
            if (xy[0] in ("R", "C") or xy[1] in ("R", "C")) and idx < len(tokens):
                src = tokens[idx].decode("utf-8", "surrogateescape")
                idx += 1
                if src:
                    tracked.append(src)
    return sorted(set(tracked)), sorted(set(untracked))


def git_newly_staged_paths(repo_root: Path, *, include_intent: bool = True) -> List[str]:
    visibility = "--ita-visible-in-index" if include_intent else "--ita-invisible-in-index"
    raw = run_git(repo_root, ["diff", "--cached", "--no-renames", visibility,
                              "--name-only", "--diff-filter=A", "-z"], text=False).stdout
    return sorted(item.decode("utf-8", "surrogateescape") for item in raw.split(b"\0") if item)


def index_tree(repo_root: Path) -> str:
    return run_git(repo_root, ["write-tree"]).stdout.strip()


def create_tree_snapshot(repo_root: Path, *, include_untracked: Optional[Sequence[str]] = None) -> str:
    """Create a git tree SHA matching HEAD + tracked working-tree changes (+ optional untracked)."""
    newly_staged = git_newly_staged_paths(repo_root)
    with tempfile.TemporaryDirectory(prefix="x9-opt-idx-") as tmp_dir:
        env = {"GIT_INDEX_FILE": os.path.join(tmp_dir, "index")}
        run_git(repo_root, ["read-tree", "HEAD"], env=env)
        run_git(repo_root, ["add", "-u"], env=env)
        extras = list(newly_staged) + list(include_untracked or [])
        existing = [p for p in sorted(set(extras)) if (repo_root / p).exists() or (repo_root / p).is_symlink()]
        if existing:
            run_git(repo_root, ["add", "-f", "--", *existing], env=env)
        return run_git(repo_root, ["write-tree"], env=env).stdout.strip()


def create_commit_snapshot(repo_root: Path, tree_sha: str, parent_sha: str, message: str) -> str:
    env = {
        "GIT_AUTHOR_NAME": os.environ.get("GIT_AUTHOR_NAME", "x9-opt"),
        "GIT_AUTHOR_EMAIL": os.environ.get("GIT_AUTHOR_EMAIL", "x9-opt@users.noreply.github.com"),
        "GIT_COMMITTER_NAME": os.environ.get("GIT_COMMITTER_NAME", "x9-opt"),
        "GIT_COMMITTER_EMAIL": os.environ.get("GIT_COMMITTER_EMAIL", "x9-opt@users.noreply.github.com"),
    }
    return run_git(repo_root, ["commit-tree", tree_sha, "-p", parent_sha, "-m", message], env=env).stdout.strip()


def diff_trees_paths(repo_root: Path, tree_a: str, tree_b: str, *, kinds: str = "") -> List[str]:
    if tree_a == tree_b:
        return []
    filters = [f"--diff-filter={kinds}"] if kinds else []
    raw = run_git(repo_root, ["diff-tree", "-r", "--no-renames", "--name-only", "-z", *filters, tree_a, tree_b], text=False).stdout
    return sorted(item.decode("utf-8", "surrogateescape") for item in raw.split(b"\0") if item)


def path_in_tree(repo_root: Path, tree_sha: str, rel_path: str) -> bool:
    raw = run_git(repo_root, ["ls-tree", "-z", tree_sha, "--", rel_path], text=False).stdout
    return bool(raw.strip(b"\0\n"))


def check_git_drift(repo_root: Path, run_data: Dict[str, Any]) -> Tuple[Optional[str], Dict[str, Any]]:
    current_branch = git_current_branch(repo_root)
    expected_branch = run_data.get("branch_name")
    current_head = git_head_sha(repo_root)
    expected_head = run_data["state"].get("expected_head")
    info = {
        "expected_branch": expected_branch,
        "current_branch": current_branch,
        "expected_head": expected_head,
        "current_head": current_head,
    }
    if current_branch != expected_branch:
        return "wrong_branch", info
    if expected_head and current_head != expected_head:
        return "head_drifted", info
    return None, info


def compute_touched_test_stats(
    repo_root: Path,
    pre_full_tree_sha: str,
    post_full_tree_sha: str,
    touched_tests: Sequence[str],
) -> List[Dict[str, Any]]:
    """Compute {file, change_type (A/M/D), added, deleted} for each touched test file."""
    if not touched_tests:
        return []
    ns_raw = run_git(
        repo_root,
        ["diff-tree", "-r", "--name-status", "-z", pre_full_tree_sha, post_full_tree_sha, "--", *touched_tests],
        text=False,
    ).stdout
    ns_tokens = [t.decode("utf-8", "surrogateescape") for t in ns_raw.split(b"\0") if t]
    status_map: Dict[str, str] = {}
    i = 0
    while i + 1 < len(ns_tokens):
        code, path = ns_tokens[i], ns_tokens[i + 1]
        i += 2
        status_map[path] = code[0] if code else "M"

    num_raw = run_git(
        repo_root,
        ["diff-tree", "-r", "--numstat", "-z", pre_full_tree_sha, post_full_tree_sha, "--", *touched_tests],
        text=False,
    ).stdout
    num_map: Dict[str, Tuple[int, int]] = {}
    for entry in num_raw.split(b"\0"):
        if not entry:
            continue
        parts = entry.decode("utf-8", "surrogateescape").split("\t", 2)
        if len(parts) == 3:
            add_s, del_s, path = parts
            added = int(add_s) if add_s.isdigit() else 0
            deleted = int(del_s) if del_s.isdigit() else 0
            num_map[path] = (added, deleted)

    stats: List[Dict[str, Any]] = []
    for path in touched_tests:
        added, deleted = num_map.get(path, (0, 0))
        stats.append({
            "file": path,
            "change_type": status_map.get(path, "M"),
            "added": added,
            "deleted": deleted,
        })
    return stats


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


def perform_rollback(repo_root: Path, pre_attempt: Dict[str, Any]) -> bool:
    base_sha = pre_attempt["base_sha"]
    index_sha = pre_attempt["pre_index_tree"]
    original = pre_attempt.get("pre_full_tree_sha", pre_attempt["pre_tree_sha"])
    run_git(repo_root, ["cat-file", "-e", index_sha + "^{tree}"])

    # Decide from the complete trees, before changing HEAD or the index.
    # A path that became untracked may still belong to the original snapshot.
    _, untracked = git_status_entries(repo_root)
    actual = create_tree_snapshot(repo_root, include_untracked=untracked)
    remove = diff_trees_paths(repo_root, actual, original, kinds="D")
    replace = diff_trees_paths(repo_root, actual, original, kinds="MT")
    restore = diff_trees_paths(repo_root, actual, original, kinds="A")
    with tempfile.TemporaryDirectory(prefix="x9-opt-restore-") as tmp_dir:
        env = {"GIT_INDEX_FILE": os.path.join(tmp_dir, "index")}
        run_git(repo_root, ["read-tree", original], env=env)
        for rel_path in remove:
            path = repo_root / rel_path
            if path.is_file() or path.is_symlink():
                path.unlink()
                _prune_empty_parents(path.parent, repo_root)
        # Forcing a missing file back over a directory can erase ignored contents.
        # Only overwrite files present in both snapshots.
        if restore:
            occupied = [p for p in restore if os.path.lexists(repo_root / p)]
            if occupied:
                raise LoopError("Untracked contents block rollback. Preserve them before retrying.",
                                code="rollback_conflict", extra={"paths": occupied})
            run_git(repo_root, ["checkout-index", "--", *restore], env=env)
        if replace:
            run_git(repo_root, ["checkout-index", "--force", "--", *replace], env=env)

    if git_head_sha(repo_root) != base_sha:
        run_git(repo_root, ["reset", "--mixed", base_sha])
    # The staged version can differ from both HEAD and the pre-attempt file.
    run_git(repo_root, ["read-tree", index_sha])
    _, after_untracked = git_status_entries(repo_root)
    return (
        index_tree(repo_root) == index_sha
        and create_tree_snapshot(repo_root, include_untracked=after_untracked) == original
        and sorted(after_untracked) == sorted(pre_attempt["pre_untracked"])
        and git_head_sha(repo_root) == base_sha
    )


def check_state_dir_safe(repo_root: Path, state_dir: Path) -> None:
    if state_dir == repo_root:
        raise LoopError("Refusing --state-dir equal to the git repository root.", code="unsafe_state_dir")
    try:
        rel_posix = state_dir.relative_to(repo_root).as_posix()
    except ValueError:
        return
    if run_git(repo_root, ["ls-files", "--", rel_posix], check=False).stdout.strip():
        raise LoopError(f"Refusing --state-dir inside repo with tracked files: {rel_posix}", code="unsafe_state_dir")
    ignored = (
        run_git(repo_root, ["check-ignore", "-q", rel_posix], check=False).returncode == 0
        or run_git(repo_root, ["check-ignore", "-q", f"{rel_posix}/run.json"], check=False).returncode == 0
    )
    if not ignored:
        raise LoopError(
            f"Refusing --state-dir inside tracked git repository without .gitignore coverage: {rel_posix}. "
            "Place --state-dir outside the repository or add it to .gitignore.",
            code="unsafe_state_dir",
        )


def is_baseline_cleanup_needed(run_data: Dict[str, Any]) -> bool:
    b = run_data.get("baseline") or {}
    return bool(b.get("managed_by_tool") and not b.get("cleaned_up") and b.get("path") and Path(b["path"]).exists())


# ---------------------------------------------------------------------------
# Globs, frozen hashes, parsing, command execution & unified retries
# ---------------------------------------------------------------------------


def normalize_glob(pattern: str) -> str:
    pat = pattern.replace("\\", "/")
    while pat.startswith("./"):
        pat = pat[2:]
    return pat


def match_glob(rel_path: str, pattern: str) -> bool:
    rel, pat = normalize_glob(rel_path), normalize_glob(pattern)
    candidates = [pat]
    if pat.startswith("**/"):
        candidates.append(pat[3:])
    if "/**/" in pat:
        candidates.append(pat.replace("/**/", "/"))
    return any(fnmatch.fnmatchcase(rel, cand) for cand in candidates)


def matches_any_glob(rel_path: str, patterns: Sequence[str]) -> bool:
    return any(match_glob(rel_path, pat) for pat in patterns)


def parse_guard_spec(raw: str, index: int) -> Dict[str, str]:
    first_space, first_eq = raw.find(" "), raw.find("=")
    if first_eq > 0 and (first_space == -1 or first_eq < first_space):
        name, cmd = raw[:first_eq], raw[first_eq + 1 :].strip()
        if cmd and re.match(r"^[a-z][a-z0-9_.-]*$", name):
            return {"name": name, "cmd": cmd}
    return {"name": f"guard-{index}", "cmd": raw.strip()}


def resolve_frozen_entries(repo_root: Path, freeze_paths: Sequence[str]) -> Dict[str, Dict[str, Optional[str]]]:
    frozen: Dict[str, Dict[str, Optional[str]]] = {}
    for raw in freeze_paths:
        p = Path(raw)
        resolved = p.resolve() if p.is_absolute() else (repo_root / p).resolve()
        if not resolved.is_file():
            raise LoopError(f"Frozen file does not exist or is not a regular file: {raw} ({resolved})", code="missing_frozen_file")
        try:
            rel_str: Optional[str] = resolved.relative_to(repo_root).as_posix()
            key = rel_str
        except ValueError:
            rel_str, key = None, str(resolved)
        frozen[key] = {"path": str(resolved), "rel_path": rel_str, "sha256": sha256_file(resolved)}
    return frozen


def verify_frozen_hashes(run_data: Dict[str, Any]) -> List[Dict[str, str]]:
    violations: List[Dict[str, str]] = []
    for key, info in run_data.get("frozen_hashes", {}).items():
        target = Path(info["path"])
        if not target.is_file():
            violations.append({"file": key, "reason": "missing", "expected": info["sha256"], "actual": ""})
        else:
            actual = sha256_file(target)
            if actual != info["sha256"]:
                violations.append({"file": key, "reason": "modified", "expected": info["sha256"], "actual": actual})
    return violations


def require_matching_candidate(run_data: Dict[str, Any], expected_tree: str) -> None:
    root = Path(run_data["repo_root"])
    _, untracked = git_status_entries(root)
    actual = create_tree_snapshot(root, include_untracked=untracked)
    changed = diff_trees_paths(root, expected_tree, actual)
    frozen = verify_frozen_hashes(run_data)
    if changed or frozen:
        raise LoopError("Candidate or frozen inputs changed. Inspect the paths before retrying or rolling back.",
                        code="candidate_drift", extra={"changed_files": changed, "violations": frozen})


def extract_json_key(payload: Any, dotted_key: str) -> Any:
    current = payload
    for seg in dotted_key.split("."):
        if isinstance(current, dict) and seg in current:
            current = current[seg]
        elif isinstance(current, list) and seg.isdigit() and 0 <= int(seg) < len(current):
            current = current[int(seg)]
        else:
            raise KeyError(f"Missing segment '{seg}' in key '{dotted_key}'")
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
        matches = list(pattern.finditer(stdout)) or list(pattern.finditer(stdout + "\n" + stderr))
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
    if abort_regex and re.search(abort_regex, stdout + "\n" + stderr, re.MULTILINE):
        return True, f"regex:{abort_regex}"
    return False, ""


def append_log_block(log_path: Path, header: str, res: Dict[str, Any], extra: Optional[str] = None) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"=== {header} ({utc_now_iso()}) ===",
        f"cmd: {res['cmd']}",
        f"cwd: {res['cwd']}",
        f"returncode: {res['returncode']} timed_out: {res['timed_out']} elapsed_ms: {res['elapsed_ms']:.1f}",
    ]
    if extra:
        lines.append(extra)
    lines.extend(["--- stdout ---", res["stdout"].rstrip("\n")])
    if res["stderr"].strip():
        lines.extend(["--- stderr ---", res["stderr"].rstrip("\n")])
    lines.append("")
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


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
    if use_runner_prefix and runner_prefix:
        if os.name != "nt":
            effective_cmd = f"{runner_prefix} sh -c {shlex.quote(cmd)}"
        else:
            effective_cmd = f"{runner_prefix} {cmd}"
    else:
        effective_cmd = cmd

    run_cwd = (target_dir / cwd_rel).resolve()
    env = os.environ.copy()
    env["X9_OPT_TARGET_DIR"] = str(target_dir.resolve())
    env["X9_OPT_SIDE"] = side
    env["X9_OPT_STATE_DIR"] = str(state_dir.resolve())
    env["X9_OPT_ATTEMPT"] = str(attempt_num)

    t0 = time.monotonic()
    timed_out = False
    proc = subprocess.Popen(
        effective_cmd,
        shell=True,
        cwd=str(run_cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        start_new_session=(os.name != "nt"),
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout_sec)
    except subprocess.TimeoutExpired:
        timed_out = True
        if os.name != "nt" and hasattr(os, "killpg"):
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except OSError:
                pass
            try:
                stdout, stderr = proc.communicate(timeout=2.0)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except OSError:
                    pass
                stdout, stderr = proc.communicate()
        else:
            proc.kill()
            stdout, stderr = proc.communicate()

    return {
        "cmd": effective_cmd,
        "cwd": run_cwd,
        "returncode": proc.returncode,
        "timed_out": timed_out,
        "elapsed_ms": (time.monotonic() - t0) * 1000.0,
        "stdout": stdout or "",
        "stderr": stderr or "",
    }


def wall_deadline(run_data: Dict[str, Any]) -> Optional[float]:
    start = run_data["state"].get("loop_started_epoch")
    return None if start is None else start + 60 * run_data["budgets"]["max_wall_minutes"]


def check_wall_budget(deadline: Optional[float]) -> float:
    remaining = math.inf if deadline is None else deadline - time.time()
    if remaining <= 0:
        raise LoopError("Wall budget exhausted. Inspect any open attempt before forcing rollback.",
                        code="budget_wall_time", extra={"stop_reason": "budget_wall_time"})
    return remaining


def _run_with_infra_retries(
    harness: Dict[str, Any],
    *,
    state_dir: Path,
    cmd: str,
    target_dir: Path,
    side: str,
    attempt_num: int,
    timeout_sec: float,
    log_path: Path,
    label: str,
    deadline: Optional[float],
    use_runner_prefix: bool = True,
    max_retries: Optional[int] = None,
) -> Dict[str, Any]:
    """Unified execution + INFRA_ABORT retry + raw logging helper."""
    retries = int(harness["infra_retries"]) if max_retries is None else int(max_retries)
    abort_codes = harness["infra_abort_codes"]
    abort_regex = harness["infra_abort_regex"]

    for try_idx in range(retries + 1):
        res = execute_command(
            cmd,
            target_dir=target_dir,
            cwd_rel=harness["cwd"],
            side=side,
            state_dir=state_dir,
            attempt_num=attempt_num,
            timeout_sec=min(timeout_sec, check_wall_budget(deadline)),
            runner_prefix=harness.get("runner_prefix"),
            use_runner_prefix=use_runner_prefix,
        )
        if deadline is not None and time.time() >= deadline:
            append_log_block(log_path, f"{label} [WALL BUDGET]", res)
            check_wall_budget(deadline)
        infra, infra_reason = is_infra_abort(
            res["returncode"], res["stdout"], res["stderr"], abort_codes, abort_regex
        )
        if infra:
            append_log_block(log_path, f"{label} try {try_idx + 1}/{retries + 1} [INFRA_ABORT:{infra_reason}]", res)
            if try_idx < retries:
                continue
            return {"status": "infra_abort", "reason": infra_reason, "res": res}

        if res["timed_out"]:
            append_log_block(log_path, f"{label} [TIMEOUT]", res)
            return {"status": "timeout", "reason": "timeout", "res": res}

        if res["returncode"] != 0:
            append_log_block(log_path, f"{label} [FAIL exit={res['returncode']}]", res)
            return {"status": "exit_error", "reason": f"exit_code:{res['returncode']}", "res": res}

        append_log_block(log_path, f"{label} [OK]", res)
        return {"status": "ok", "reason": "", "res": res}

    return {"status": "infra_abort", "reason": "retries_exhausted", "res": {}}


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
    harness = run_data["harness"]
    metric = run_data["metric"]
    out = _run_with_infra_retries(
        harness,
        deadline=wall_deadline(run_data),
        state_dir=Path(run_data["state_dir"]),
        cmd=cmd,
        target_dir=target_dir,
        side=side,
        attempt_num=attempt_num,
        timeout_sec=float(harness["timeout_sec"]),
        log_path=log_path,
        label=label,
        use_runner_prefix=True,
        max_retries=max_retries,
    )
    if out["status"] == "infra_abort":
        return {"status": "infra_abort", "reason": out["reason"], "value": None}
    if out["status"] != "ok":
        return {"status": "crash", "reason": out["reason"], "value": None}
    res = out["res"]
    val, parse_err = parse_metric_value(
        res["stdout"],
        res["stderr"],
        metric_json_key=metric["json_key"],
        parser_regex=metric["parser_regex"],
    )
    if parse_err is not None or val is None:
        return {"status": "parse_error", "reason": parse_err or "parse_error", "value": None}
    return {"status": "ok", "reason": "", "value": val}


def _tail_excerpt(text: str, limit: int = 800) -> str:
    cleaned = (text or "").strip()
    if len(cleaned) <= limit:
        return cleaned
    return "..." + cleaned[-(limit - 3) :]


def _run_guards(
    run_data: Dict[str, Any],
    *,
    repo_root: Path,
    attempt_id: int,
    log_path: Path,
) -> Dict[str, Any]:
    harness = run_data["harness"]
    setup_timeout = float(harness.get("setup_timeout_sec", harness["timeout_sec"]))
    state_dir = Path(run_data["state_dir"])
    results: List[Dict[str, Any]] = []

    for guard in run_data.get("guards", []):
        name, cmd = guard["name"], guard["cmd"]
        out = _run_with_infra_retries(
            harness,
            deadline=wall_deadline(run_data),
            state_dir=state_dir,
            cmd=cmd,
            target_dir=repo_root,
            side="guard",
            attempt_num=attempt_id,
            timeout_sec=setup_timeout,
            log_path=log_path,
            label=f"guard:{name}",
            use_runner_prefix=True,
        )
        if out["status"] == "infra_abort":
            return {"status": "infra_abort", "failed_guard": name, "reason": out["reason"], "guards": results}
        res = out["res"]
        passed = out["status"] == "ok"
        entry: Dict[str, Any] = {
            "name": name,
            "passed": passed,
            "returncode": res["returncode"],
            "timed_out": res["timed_out"],
        }
        if not passed:
            stderr_tail = _tail_excerpt(res.get("stderr", ""))
            stdout_tail = _tail_excerpt(res.get("stdout", ""))
            if stderr_tail:
                entry["stderr_tail"] = stderr_tail
            if stdout_tail:
                entry["stdout_tail"] = stdout_tail
        results.append(entry)
        if not passed:
            reason = f"guard_timeout:{name}" if out["status"] == "timeout" else f"guard_failed:{name}"
            fail_payload: Dict[str, Any] = {
                "status": "guard_fail",
                "failed_guard": name,
                "reason": reason,
                "guards": results,
            }
            if "stderr_tail" in entry:
                fail_payload["stderr_tail"] = entry["stderr_tail"]
            if "stdout_tail" in entry:
                fail_payload["stdout_tail"] = entry["stdout_tail"]
            return fail_payload

    return {"status": "ok", "failed_guard": None, "reason": "", "guards": results}


def _run_timing_pairs(
    run_data: Dict[str, Any],
    *,
    repo_root: Path,
    attempt_id: int,
    log_path: Path,
    pairs_override: Optional[int] = None,
    warmup_override: Optional[int] = None,
    label_prefix: str = "",
) -> Dict[str, Any]:
    """Run balanced BC, CB, BC, CB, ... pairs serially against fixed baseline vs candidate."""
    harness = run_data["harness"]
    warmup = int(harness["warmup"]) if warmup_override is None else int(warmup_override)
    pairs = int(harness["pairs"]) if pairs_override is None else int(pairs_override)
    retries = int(harness["infra_retries"])
    baseline_path_str = run_data["baseline"].get("path")
    baseline_target = Path(baseline_path_str) if baseline_path_str else repo_root
    pfx = f"{label_prefix}-" if label_prefix else ""

    for w in range(warmup):
        if baseline_path_str or harness["baseline_cmd"] != harness["cmd"]:
            wb = _run_single_measurement(
                run_data,
                cmd=harness["baseline_cmd"],
                target_dir=baseline_target,
                side="baseline",
                attempt_num=attempt_id,
                log_path=log_path,
                label=f"{pfx}warmup-baseline-{w + 1}",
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
            label=f"{pfx}warmup-candidate-{w + 1}",
        )
        if wc["status"] != "ok":
            return {"status": wc["status"], "reason": f"warmup_candidate:{wc['reason']}"}

    baseline_samples: List[float] = []
    candidate_samples: List[float] = []
    pair_orders: List[str] = []

    for pair_idx in range(pairs):
        seq = ("B", "C") if pair_idx % 2 == 0 else ("C", "B")
        seq_str = "".join(seq)
        pair_b: Optional[float] = None
        pair_c: Optional[float] = None
        pair_done = False

        for pair_try in range(retries + 1):
            pair_b, pair_c, pair_infra, infra_reason = None, None, False, ""
            for side_code in seq:
                is_base = side_code == "B"
                r = _run_single_measurement(
                    run_data,
                    cmd=harness["baseline_cmd"] if is_base else harness["cmd"],
                    target_dir=baseline_target if is_base else repo_root,
                    side="baseline" if is_base else "candidate",
                    attempt_num=attempt_id,
                    log_path=log_path,
                    label=f"{pfx}pair-{pair_idx + 1}({seq_str})-{'baseline' if is_base else 'candidate'}",
                    max_retries=0,
                )
                if r["status"] == "infra_abort":
                    pair_infra, infra_reason = True, r["reason"]
                    break
                if r["status"] != "ok":
                    return {"status": "crash", "reason": f"pair_{pair_idx + 1}_{side_code}:{r['status']}:{r['reason']}"}
                if is_base:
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
    repeats_override: Optional[int] = None,
    warmup_override: Optional[int] = None,
    label_prefix: str = "",
) -> Dict[str, Any]:
    harness = run_data["harness"]
    warmup = int(harness["warmup"]) if warmup_override is None else int(warmup_override)
    repeats = int(harness["pairs"]) if repeats_override is None else int(repeats_override)
    pfx = f"{label_prefix}-" if label_prefix else ""

    for w in range(warmup):
        wc = _run_single_measurement(
            run_data,
            cmd=harness["cmd"],
            target_dir=repo_root,
            side="candidate",
            attempt_num=attempt_id,
            log_path=log_path,
            label=f"{pfx}warmup-candidate-{w + 1}",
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
            label=f"{pfx}eval-{idx + 1}",
        )
        if r["status"] == "infra_abort":
            return {"status": "infra_abort", "reason": r["reason"]}
        if r["status"] != "ok":
            return {"status": "crash", "reason": f"eval_{idx + 1}:{r['status']}:{r['reason']}"}
        samples.append(float(r["value"]))
    return {"status": "ok", "candidate_samples": samples}


# ---------------------------------------------------------------------------
# Metric math & budget helpers
# ---------------------------------------------------------------------------


def compute_stop_state(run_data: Dict[str, Any]) -> Tuple[Optional[str], bool, float, float]:
    budgets = run_data["budgets"]
    state = run_data["state"]
    now = time.time()
    calendar_min = max(0.0, (now - run_data["created_at_epoch"]) / 60.0)
    loop_started = state.get("loop_started_epoch")
    elapsed_min = max(0.0, (now - loop_started) / 60.0) if loop_started is not None else 0.0

    stop_reason: Optional[str] = None
    if state["attempts_used"] >= budgets["max_attempts"]:
        stop_reason = "budget_attempts"
    elif loop_started is not None and elapsed_min >= budgets["max_wall_minutes"]:
        stop_reason = "budget_wall_time"
    elif state["consecutive_non_keeps"] >= budgets["max_consecutive_non_keeps"]:
        stop_reason = "plateau"
    fork_flush = state["consecutive_non_keeps"] >= budgets["fork_flush_after"]
    return stop_reason, fork_flush, round(elapsed_min, 3), round(calendar_min, 3)


def safe_pct(delta: float, ref: float) -> float:
    return 0.0 if abs(ref) < 1e-12 else (delta / abs(ref)) * 100.0


def improvement_delta(direction: str, ref_val: float, cand_val: float) -> float:
    return (ref_val - cand_val) if direction == "lower" else (cand_val - ref_val)


def is_regression(direction: str, ref_val: float, cand_val: float) -> bool:
    return improvement_delta(direction, ref_val, cand_val) < -1e-12


def compute_effective_threshold(run_data: Dict[str, Any], ref_value: float, spread_abs: float) -> float:
    th = run_data["thresholds"]
    return max(
        float(th["min_delta_abs"]),
        abs(ref_value) * (float(th["min_delta_pct"]) / 100.0),
        float(th["noise_multiplier"]) * spread_abs,
    )


def min_pairs_for_dominance(pairs_count: int, strict_dominance: bool) -> int:
    return pairs_count if (strict_dominance or pairs_count <= 4) else math.ceil(0.8 * pairs_count)


# ---------------------------------------------------------------------------
# Subcommand: init
# ---------------------------------------------------------------------------


def cmd_init(args: argparse.Namespace) -> int:
    if not math.isfinite(args.max_wall_minutes) or args.max_wall_minutes <= 0:
        raise LoopError("--max-wall-minutes must be positive and finite.", code="invalid_args", exit_code=EXIT_ERROR)
    if bool(args.metric_json_key) == bool(args.parser_regex):
        raise LoopError("Specify exactly one of --metric-json-key or --parser-regex.", code="invalid_parser_config", exit_code=EXIT_ERROR)
    if args.parser_regex:
        try:
            compiled = re.compile(args.parser_regex)
        except re.error as exc:
            raise LoopError(f"Invalid --parser-regex: {exc}", code="invalid_regex", exit_code=EXIT_ERROR)
        if compiled.groups < 1:
            raise LoopError("--parser-regex must contain at least one capture group for the numeric metric.", code="invalid_regex", exit_code=EXIT_ERROR)
    if args.infra_abort_regex:
        try:
            re.compile(args.infra_abort_regex)
        except re.error as exc:
            raise LoopError(f"Invalid --infra-abort-regex: {exc}", code="invalid_regex", exit_code=EXIT_ERROR)

    repo_root = resolve_repo_root(args.repo)
    state_dir = Path(args.state_dir).resolve()
    check_state_dir_safe(repo_root, state_dir)

    mode = args.mode
    warmup = args.warmup if args.warmup is not None else (1 if mode == "timing" else 0)
    pairs = args.pairs if args.pairs is not None else (5 if mode == "timing" else 3)
    if warmup < 0 or pairs < 1:
        raise LoopError("--warmup must be >= 0 and --pairs must be >= 1.", code="invalid_args", exit_code=EXIT_ERROR)

    baseline_mode = args.baseline_mode if args.baseline_mode is not None else ("worktree" if mode == "timing" else "none")
    if mode == "timing" and baseline_mode == "none" and not (args.baseline_cmd and args.baseline_cmd.strip()):
        raise LoopError(
            "Refusing --mode timing --baseline-mode none without an explicit --baseline-cmd (would self-compare candidate against itself).",
            code="invalid_baseline_config",
        )

    run_json_path = state_dir / "run.json"
    if run_json_path.exists() and not args.force:
        raise LoopError(f"State directory already initialized: {state_dir} (use a new --state-dir or --force).", code="already_initialized")

    tracked_dirty, untracked_dirty = git_status_entries(repo_root)
    if not args.allow_dirty_init and (tracked_dirty or untracked_dirty):
        raise LoopError(
            "Working tree is not clean. Commit/stash changes or pass --allow-dirty-init.",
            code="dirty_working_tree",
            extra={"tracked_dirty": tracked_dirty, "untracked_dirty": untracked_dirty},
        )

    # Clean stale artifacts when --force re-initializes an existing state dir.
    if args.force and state_dir.exists():
        if run_json_path.is_file():
            try:
                prev_run = read_json(run_json_path)
            except Exception:
                prev_run = {}
            prev_base = prev_run.get("baseline") or {}
            if prev_base.get("managed_by_tool") and prev_base.get("path"):
                prev_bt = Path(prev_base["path"])
                if prev_bt.exists():
                    proc = run_git(repo_root, ["worktree", "remove", "--force", str(prev_bt)], check=False)
                    if proc.returncode != 0 and prev_bt.exists():
                        shutil.rmtree(prev_bt, ignore_errors=True)
                        run_git(repo_root, ["worktree", "prune"], check=False)
        for stale_name in ("pre_attempt.json", "events.jsonl"):
            stale = state_dir / stale_name
            if stale.exists():
                stale.unlink()

    # Branch isolation: ensure dedicated branch when starting on detached HEAD or main/master.
    branch_name = git_current_branch(repo_root)
    if args.isolation == "branch" and (branch_name is None or branch_name in {"main", "master"}):
        new_branch = f"x9-opt/{args.slug}"
        if run_git(repo_root, ["show-ref", "--verify", "--quiet", f"refs/heads/{new_branch}"], check=False).returncode == 0:
            raise LoopError(f"Optimization branch already exists: {new_branch}", code="branch_exists")
        run_git(repo_root, ["checkout", "-b", new_branch])
        branch_name = new_branch

    auto_commit = (args.isolation == "branch") if args.auto_commit is None else bool(args.auto_commit)
    head_sha = git_head_sha(repo_root)
    frozen_hashes = resolve_frozen_entries(repo_root, args.freeze or [])

    test_globs: List[str] = [] if args.no_default_test_globs else list(DEFAULT_TEST_GLOBS)
    for g in args.test_glob or []:
        if g not in test_globs:
            test_globs.append(g)
    guards = [parse_guard_spec(raw, i + 1) for i, raw in enumerate(args.guard_cmd or [])]

    state_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "logs").mkdir(parents=True, exist_ok=True)

    baseline_path: Optional[Path] = None
    managed_by_tool = False
    created_worktree = False
    baseline_commit_sha = head_sha

    if baseline_mode == "worktree":
        baseline_path = Path(args.baseline_dir).resolve() if args.baseline_dir else (state_dir / "baseline-worktree").resolve()
        if baseline_path.exists():
            raise LoopError(f"Baseline worktree destination already exists: {baseline_path}", code="baseline_dir_exists")
        if args.allow_dirty_init and (tracked_dirty or untracked_dirty):
            snap_tree = create_tree_snapshot(repo_root, include_untracked=untracked_dirty)
            baseline_commit_sha = create_commit_snapshot(repo_root, snap_tree, head_sha, f"x9-opt dirty init baseline: {args.slug}")
        run_git(repo_root, ["worktree", "add", "--detach", str(baseline_path), baseline_commit_sha])
        managed_by_tool = True
        created_worktree = True
    elif baseline_mode == "dir":
        if not args.baseline_dir:
            raise LoopError("--baseline-dir is required when --baseline-mode=dir.", code="missing_baseline_dir", exit_code=EXIT_ERROR)
        baseline_path = Path(args.baseline_dir).resolve()
        if not baseline_path.is_dir():
            raise LoopError(f"--baseline-dir does not exist or is not a directory: {baseline_path}", code="missing_baseline_dir")

    harness_cfg: Dict[str, Any] = {
        "cmd": args.cmd,
        "baseline_cmd": args.baseline_cmd or args.cmd,
        "holdout_cmd": args.holdout_cmd,
        "baseline_setup_cmd": args.baseline_setup_cmd,
        "candidate_setup_cmd": args.candidate_setup_cmd,
        "cwd": args.cwd,
        "timeout_sec": float(args.timeout_sec),
        "setup_timeout_sec": float(args.setup_timeout_sec),
        "warmup": int(warmup),
        "pairs": int(pairs),
        "runner_prefix": args.runner_prefix,
        "infra_abort_codes": [int(c) for c in (args.infra_abort_code or [])],
        "infra_abort_regex": args.infra_abort_regex,
        "infra_retries": int(args.infra_retries),
    }

    if args.baseline_setup_cmd:
        setup_log = state_dir / "logs" / "baseline-setup.log"
        setup_out = _run_with_infra_retries(
            harness_cfg,
            deadline=None,
            state_dir=state_dir,
            cmd=args.baseline_setup_cmd,
            target_dir=baseline_path if baseline_path is not None else repo_root,
            side="baseline_setup",
            attempt_num=0,
            timeout_sec=float(args.setup_timeout_sec),
            log_path=setup_log,
            label="baseline-setup",
            use_runner_prefix=True,
        )
        if setup_out["status"] != "ok":
            if created_worktree and baseline_path is not None:
                run_git(repo_root, ["worktree", "remove", "--force", str(baseline_path)], check=False)
            raise LoopError(
                f"--baseline-setup-cmd failed ({setup_out['status']}: {setup_out['reason']}).",
                code="infra_abort" if setup_out["status"] == "infra_abort" else "baseline_setup_failed",
                extra={"log_file": str(setup_log)},
            )

    run_data: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "slug": args.slug,
        "created_at": utc_now_iso(),
        "created_at_epoch": time.time(),
        "repo_root": str(repo_root),
        "state_dir": str(state_dir),
        "base_sha": head_sha,
        "branch_name": branch_name,
        "mode": mode,
        "isolation": args.isolation,
        "auto_commit": auto_commit,
        "strict_dominance": bool(args.strict_dominance),
        "metric": {
            "name": args.metric_name,
            "direction": args.direction,
            "unit": args.unit,
            "json_key": args.metric_json_key,
            "parser_regex": args.parser_regex,
        },
        "harness": harness_cfg,
        "thresholds": {
            "min_delta_abs": float(args.min_delta_abs),
            "min_delta_pct": float(args.min_delta_pct),
            "noise_multiplier": float(args.noise_multiplier),
            "max_plausible_gain_pct": float(args.max_plausible_gain_pct) if args.max_plausible_gain_pct is not None else None,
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
            "baseline_commit_sha": baseline_commit_sha,
            "managed_by_tool": managed_by_tool,
            "cleaned_up": False,
            "calibrated": False,
            "samples": [],
            "median": None,
            "candidate_median": None,
            "aa_paired_median": None,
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
            "loop_started_epoch": None,
            "expected_head": head_sha,
            "best_sha": head_sha,
            "best_ref": head_sha,
            "best_metric": None,
            "best_paired_delta": 0.0,
            "best_paired_pct": 0.0,
            "best_holdout_metric": None,
            "confirm": None,
        },
    }

    atomic_write_json(run_json_path, run_data)
    append_jsonl(
        state_dir / "events.jsonl",
        {
            "event": "init",
            "timestamp": utc_now_iso(),
            "slug": args.slug,
            "base_sha": head_sha,
            "branch_name": branch_name,
            "mode": mode,
            "isolation": args.isolation,
            "auto_commit": auto_commit,
            "baseline_mode": baseline_mode,
            "frozen_count": len(frozen_hashes),
        },
    )

    emit_json({
        "ok": True,
        "command": "init",
        "slug": args.slug,
        "repo_root": str(repo_root),
        "state_dir": str(state_dir),
        "base_sha": head_sha,
        "branch_name": branch_name,
        "mode": mode,
        "isolation": args.isolation,
        "auto_commit": auto_commit,
        "strict_dominance": bool(args.strict_dominance),
        "baseline_mode": baseline_mode,
        "baseline_path": run_data["baseline"]["path"],
        "managed_by_tool": managed_by_tool,
        "frozen_files": sorted(frozen_hashes.keys()),
    })
    return EXIT_OK


# ---------------------------------------------------------------------------
# Subcommand: baseline
# ---------------------------------------------------------------------------


def cmd_baseline(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)

    violations = verify_frozen_hashes(run_data)
    if violations:
        raise LoopError("Frozen harness files changed before baseline calibration.", code="harness_tampered", extra={"violations": violations})

    if run_data["baseline"].get("calibrated") and not getattr(args, "recalibrate", False):
        raise LoopError(
            "Baseline is already calibrated; pass --recalibrate to discard the saved baseline and re-run calibration.",
            code="already_calibrated",
            extra={"calibrated_at": run_data["baseline"].get("calibrated_at")},
        )

    repo_root = Path(run_data["repo_root"])
    harness = run_data["harness"]
    mode = run_data["mode"]
    direction = run_data["metric"]["direction"]
    default_runs = max(5, int(harness["pairs"])) if mode == "timing" else int(harness["pairs"])
    runs = int(args.runs) if args.runs is not None else default_runs
    warmup = int(args.warmup) if args.warmup is not None else int(harness["warmup"])
    if runs < 1 or warmup < 0:
        raise LoopError("--runs must be >= 1 and --warmup must be >= 0.", code="invalid_args", exit_code=EXIT_ERROR)

    log_path = state_dir / "logs" / "baseline.log"
    if log_path.exists():
        log_path.unlink()

    # Preflight guards on repo_root before calibration measurements.
    guard_res = _run_guards(run_data, repo_root=repo_root, attempt_id=0, log_path=log_path)
    if guard_res["status"] == "infra_abort":
        raise LoopError(f"Baseline guard INFRA_ABORT ({guard_res['reason']}).", code="infra_abort", extra={"log_file": str(log_path)})
    if guard_res["status"] != "ok":
        guard_extra: Dict[str, Any] = {
            "failed_guard": guard_res["failed_guard"],
            "reason": guard_res["reason"],
            "guards": guard_res["guards"],
            "log_file": str(log_path),
        }
        if "stderr_tail" in guard_res:
            guard_extra["stderr_tail"] = guard_res["stderr_tail"]
        if "stdout_tail" in guard_res:
            guard_extra["stdout_tail"] = guard_res["stdout_tail"]
        raise LoopError(
            f"Baseline preflight guard failed: {guard_res['reason']}.",
            code="baseline_guard_failed",
            extra=guard_extra,
        )

    baseline_target = Path(run_data["baseline"]["path"]) if run_data["baseline"]["path"] else repo_root
    aa_paired_median: Optional[float] = None
    candidate_median_val: Optional[float] = None
    pair_orders: Optional[List[str]] = None

    if mode == "timing":
        t_res = _run_timing_pairs(
            run_data,
            repo_root=repo_root,
            attempt_id=0,
            log_path=log_path,
            pairs_override=runs,
            warmup_override=warmup,
            label_prefix="aa",
        )
        if t_res["status"] != "ok":
            raise LoopError(
                f"Baseline paired A/A calibration failed: {t_res['status']} ({t_res['reason']})",
                code=t_res["status"],
                extra={"log_file": str(log_path)},
            )
        samples: List[float] = t_res["baseline_samples"]
        c_samples: List[float] = t_res["candidate_samples"]
        pair_orders = t_res["pair_orders"]
        raw_diffs = [improvement_delta(direction, b_i, c_i) for b_i, c_i in zip(samples, c_samples)]

        median_val = float(statistics.median(samples))
        candidate_median_val = float(statistics.median(c_samples))
        min_val, max_val = min(samples), max(samples)
        spread_abs = max_val - min_val
        spread_pct = safe_pct(spread_abs, median_val)
        aa_paired_median = float(statistics.median(raw_diffs))
        eff_threshold = compute_effective_threshold(run_data, median_val, spread_abs)

        min_needed = min_pairs_for_dominance(len(raw_diffs), bool(run_data.get("strict_dominance")))
        pos_wins = sum(1 for d in raw_diffs if d > 0)
        neg_wins = sum(1 for d in raw_diffs if d < 0)
        bias_bar = eff_threshold if eff_threshold > 0 else 1e-9
        if abs(aa_paired_median) >= bias_bar and (pos_wins >= min_needed or neg_wins >= min_needed):
            raise LoopError(
                f"Systematic side bias detected during paired A/A calibration "
                f"(baseline_median={median_val:.4g}, candidate_median={candidate_median_val:.4g}, "
                f"aa_paired_median={aa_paired_median:.4g}, threshold={eff_threshold:.4g}).",
                code="side_bias",
                extra={
                    "baseline_median": median_val,
                    "candidate_median": candidate_median_val,
                    "aa_paired_median": aa_paired_median,
                    "effective_threshold": eff_threshold,
                    "log_file": str(log_path),
                },
            )
    else:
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
                raise LoopError(f"Baseline warmup {w + 1} failed: {w_res['status']} ({w_res['reason']})", code=w_res["status"], extra={"log_file": str(log_path)})
        samples = []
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
                raise LoopError(f"Baseline run {idx + 1} failed: {m_res['status']} ({m_res['reason']})", code=m_res["status"], extra={"log_file": str(log_path)})
            samples.append(float(m_res["value"]))
        median_val = float(statistics.median(samples))
        min_val, max_val = min(samples), max(samples)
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
            raise LoopError(f"Baseline holdout run failed: {h_res['status']} ({h_res['reason']})", code=h_res["status"], extra={"log_file": str(h_log)})
        holdout_val = float(h_res["value"])

    run_data["baseline"].update({
        "calibrated": True,
        "calibrated_at": utc_now_iso(),
        "runs": runs,
        "warmup": warmup,
        "samples": samples,
        "median": median_val,
        "candidate_median": candidate_median_val,
        "aa_paired_median": aa_paired_median,
        "pair_orders": pair_orders,
        "min_val": min_val,
        "max_val": max_val,
        "spread_abs": spread_abs,
        "spread_pct": spread_pct,
        "effective_threshold": eff_threshold,
        "holdout_metric": holdout_val,
    })
    run_data["state"]["best_metric"] = median_val
    run_data["state"]["confirm"] = None
    if holdout_val is not None:
        run_data["state"]["best_holdout_metric"] = holdout_val
    atomic_write_json(state_dir / "run.json", run_data)

    event_payload = {
        "event": "baseline",
        "timestamp": utc_now_iso(),
        "runs": runs,
        "samples": samples,
        "median": median_val,
        "candidate_median": candidate_median_val,
        "aa_paired_median": aa_paired_median,
        "min_val": min_val,
        "max_val": max_val,
        "spread_abs": spread_abs,
        "spread_pct": round(spread_pct, 4),
        "effective_threshold": eff_threshold,
        "holdout_metric": holdout_val,
        "log_file": str(log_path),
    }
    append_jsonl(state_dir / "events.jsonl", event_payload)

    emit_json({
        "ok": True,
        "command": "baseline",
        "slug": run_data["slug"],
        "metric_name": run_data["metric"]["name"],
        "unit": run_data["metric"]["unit"],
        **{k: v for k, v in event_payload.items() if k not in ("event", "timestamp")},
    })
    return EXIT_OK


# ---------------------------------------------------------------------------
# Subcommand: begin
# ---------------------------------------------------------------------------


def cmd_begin(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)

    if not run_data["baseline"].get("calibrated"):
        raise LoopError("Baseline calibration has not been run yet. Run `baseline` first.", code="missing_baseline", extra={"can_proceed": False})

    pre_path = state_dir / "pre_attempt.json"
    if pre_path.exists():
        existing = read_json(pre_path)
        raise LoopError(
            "An attempt is already in progress (pre_attempt.json exists). Run `evaluate` (or `evaluate --force-rollback`) first.",
            code="attempt_in_progress",
            extra={"can_proceed": False, "active_attempt_id": existing.get("attempt_id")},
        )

    violations = verify_frozen_hashes(run_data)
    if violations:
        emit_json({"ok": False, "command": "begin", "can_proceed": False, "stop_reason": "harness_tampered", "violations": violations})
        return EXIT_STOP

    repo_root = Path(run_data["repo_root"])
    drift_code, drift_info = check_git_drift(repo_root, run_data)
    if drift_code is not None:
        emit_json({"ok": False, "command": "begin", "can_proceed": False, "stop_reason": drift_code, **drift_info})
        return EXIT_STOP

    stop_reason, fork_flush, elapsed_min, calendar_min = compute_stop_state(run_data)
    remaining_min = round(max(0.0, float(run_data["budgets"]["max_wall_minutes"]) - elapsed_min), 2)
    if stop_reason is not None:
        emit_json({
            "ok": False,
            "command": "begin",
            "can_proceed": False,
            "stop_reason": stop_reason,
            "attempts_used": run_data["state"]["attempts_used"],
            "max_attempts": run_data["budgets"]["max_attempts"],
            "consecutive_non_keeps": run_data["state"]["consecutive_non_keeps"],
            "max_consecutive_non_keeps": run_data["budgets"]["max_consecutive_non_keeps"],
            "elapsed_wall_minutes": elapsed_min,
            "remaining_wall_minutes": remaining_min,
            "calendar_elapsed_minutes": calendar_min,
            "max_wall_minutes": run_data["budgets"]["max_wall_minutes"],
            "fork_and_flush_recommended": fork_flush,
        })
        return EXIT_STOP

    # Git trees cannot encode intent-to-add entries.
    if git_newly_staged_paths(repo_root) != git_newly_staged_paths(repo_root, include_intent=False):
        raise LoopError("Resolve git add -N entries before beginning an attempt.", code="intent_to_add")

    # Start wall-clock budget on the first successful begin.
    if run_data["state"].get("loop_started_epoch") is None:
        run_data["state"]["loop_started_epoch"] = time.time()
        atomic_write_json(state_dir / "run.json", run_data)

    base_sha = git_head_sha(repo_root)
    pre_tracked_dirty, pre_untracked = git_status_entries(repo_root)
    pre_index_tree = index_tree(repo_root)
    pre_tree_sha = create_tree_snapshot(repo_root)
    pre_full_tree_sha = create_tree_snapshot(repo_root, include_untracked=pre_untracked)
    attempt_id = int(run_data["state"]["next_attempt_id"])

    atomic_write_json(
        pre_path,
        {
            "attempt_id": attempt_id,
            "started_at": utc_now_iso(),
            "started_at_epoch": time.time(),
            "hypothesis": args.hypothesis,
            "worker_mode": args.worker_mode,
            "base_sha": base_sha,
            "pre_tree_sha": pre_tree_sha,
            "pre_index_tree": pre_index_tree,
            "pre_full_tree_sha": pre_full_tree_sha,
            "pre_tracked_dirty": pre_tracked_dirty,
            "pre_untracked": pre_untracked,
        },
    )

    emit_json({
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
        "max_attempts": run_data["budgets"]["max_attempts"],
        "consecutive_non_keeps": run_data["state"]["consecutive_non_keeps"],
        "elapsed_wall_minutes": elapsed_min,
        "remaining_wall_minutes": remaining_min,
        "max_wall_minutes": run_data["budgets"]["max_wall_minutes"],
        "calendar_elapsed_minutes": calendar_min,
    })
    return EXIT_OK


# ---------------------------------------------------------------------------
# Subcommand: evaluate
# ---------------------------------------------------------------------------


def _auto_commit_changed_files(
    repo_root: Path,
    run_data: Dict[str, Any],
    pre_attempt: Dict[str, Any],
    changed_files: Sequence[str],
    changed_tracked: Sequence[str],
    new_untracked: Sequence[str],
    changed_pre_untracked: Sequence[str],
    hypothesis: str,
) -> str:
    """Commit ONLY changed_files using pathspec --only without sweeping unrelated staged files."""
    base_sha = pre_attempt["base_sha"]
    if git_head_sha(repo_root) != base_sha:
        run_git(repo_root, ["reset", "--soft", base_sha])

    untracked_set = set(new_untracked) | set(changed_pre_untracked)
    intent_paths = [
        p for p in changed_files if p in untracked_set and ((repo_root / p).exists() or (repo_root / p).is_symlink())
    ]
    commit_paths = [
        p for p in changed_files if (p not in untracked_set) or (p in intent_paths)
    ]
    if not commit_paths:
        return git_head_sha(repo_root)

    if intent_paths:
        run_git(repo_root, ["add", "-N", "--", *intent_paths])
    try:
        run_git(
            repo_root,
            ["commit", "--only", "-m", f"opt({run_data['slug']}): {hypothesis}", "--", *commit_paths],
        )
    except LoopError:
        # Unstage only attempt files so unrelated pre-staged changes remain untouched.
        if intent_paths:
            run_git(repo_root, ["rm", "-f", "--cached", "--ignore-unmatch", "--", *intent_paths], check=False)
        tracked_in_head = [p for p in changed_tracked if path_in_tree(repo_root, base_sha, p)]
        if tracked_in_head:
            run_git(repo_root, ["reset", "-q", "HEAD", "--", *tracked_in_head], check=False)
        raise
    return git_head_sha(repo_root)


def cmd_evaluate(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)
    pre_path = state_dir / "pre_attempt.json"
    if not pre_path.is_file():
        raise LoopError("No active attempt (pre_attempt.json missing). Run `begin` first.", code="missing_pre_attempt")
    pre_attempt = read_json(pre_path)

    repo_root = Path(run_data["repo_root"])
    # Rollback and auto-commit move the checked-out branch, so it must still be the run's branch.
    drift_code, drift_info = check_git_drift(repo_root, run_data)
    if drift_code == "wrong_branch":
        raise LoopError("The checked-out branch changed during the attempt. Reconcile it before evaluating or rolling back.",
                        code="wrong_branch", extra=drift_info)
    if args.holdout and not run_data["harness"].get("holdout_cmd"):
        raise LoopError("--holdout was passed to evaluate, but no --holdout-cmd was configured in init.",
                        code="missing_holdout_cmd")
    if "pre_index_tree" not in pre_attempt:
        if pre_attempt.get("pre_tracked_dirty"):
            raise LoopError("Legacy attempt lacks a snapshot of the dirty index. Reconcile it manually.",
                            code="missing_index_snapshot")
        pre_attempt["pre_index_tree"] = run_git(
            repo_root, ["rev-parse", pre_attempt["base_sha"] + "^{tree}"]
        ).stdout.strip()
    attempt_id = int(pre_attempt["attempt_id"])
    hypothesis = args.hypothesis or pre_attempt.get("hypothesis", "")
    worker_mode = pre_attempt.get("worker_mode", "standard")
    log_path = state_dir / "logs" / f"attempt-{attempt_id:03d}.log"
    holdout_log_path = state_dir / "logs" / f"holdout-{attempt_id:03d}.log"

    # Diff across tracked, pre-existing untracked, and newly created untracked files.
    pre_tree_sha = pre_attempt["pre_tree_sha"]
    pre_full_tree_sha = pre_attempt.get("pre_full_tree_sha", pre_tree_sha)
    pre_untracked = list(pre_attempt["pre_untracked"])
    _, current_untracked = git_status_entries(repo_root)
    new_untracked = sorted(set(current_untracked) - set(pre_untracked))
    post_tracked_tree = create_tree_snapshot(repo_root)
    changed_tracked = diff_trees_paths(repo_root, pre_tree_sha, post_tracked_tree)

    existing_pre_u = [p for p in pre_untracked if (repo_root / p).exists() or (repo_root / p).is_symlink()]
    post_pre_u_tree = create_tree_snapshot(repo_root, include_untracked=existing_pre_u)
    changed_pre_untracked = sorted(set(diff_trees_paths(repo_root, pre_full_tree_sha, post_pre_u_tree)) & set(pre_untracked))
    changed_files = sorted(set(changed_tracked) | set(changed_pre_untracked) | set(new_untracked))

    scope = run_data["scope"]
    touched_tests = [p for p in changed_files if matches_any_glob(p, scope["test_globs"])]

    recovery_sha: Optional[str] = None
    post_full_tree = create_tree_snapshot(repo_root, include_untracked=current_untracked)
    touched_test_stats = compute_touched_test_stats(repo_root, pre_full_tree_sha, post_full_tree, touched_tests)
    if changed_files:
        recovery_tree = create_tree_snapshot(repo_root, include_untracked=sorted(set(new_untracked) | set(changed_pre_untracked)))
        recovery_sha = create_commit_snapshot(
            repo_root, recovery_tree, pre_attempt["base_sha"], f"x9-opt recovery attempt {attempt_id}: {hypothesis}"
        )

    bound_override: Optional[Dict[str, float]] = None
    if args.max_plausible_gain_pct is not None:
        bound_override = {"max_plausible_gain_pct": float(args.max_plausible_gain_pct)}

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
    ) -> int:
        final_rb_reason: Optional[str] = None
        rollback_verified: Optional[bool] = None
        commit_sha: Optional[str] = None
        best_ref: Optional[str] = None
        counted = verdict not in ("infra_abort", "aborted")
        rolled_back = False
        pre_preserved = False

        if verdict == "infra_abort":
            run_data["state"]["infra_abort_count"] += 1
            pre_preserved = True
        elif verdict == "keep":
            require_matching_candidate(run_data, post_full_tree)
            if run_data.get("auto_commit"):
                staged = diff_trees_paths(repo_root, pre_attempt["base_sha"], pre_attempt["pre_index_tree"])
                overlap = sorted(set(staged).intersection(changed_files))
                if overlap:
                    raise LoopError("Auto-commit would overwrite staged changes. Reconcile before continuing.",
                                    code="staged_overlap", extra={"changed_files": overlap})
            best_ref = create_commit_snapshot(
                repo_root, post_full_tree, pre_attempt["base_sha"], f"x9-opt keep attempt {attempt_id}: {hypothesis}"
            )
            if run_data.get("auto_commit") and changed_files:
                try:
                    commit_sha = _auto_commit_changed_files(
                        repo_root,
                        run_data,
                        pre_attempt,
                        changed_files,
                        changed_tracked,
                        new_untracked,
                        changed_pre_untracked,
                        hypothesis,
                    )
                except LoopError as exc:
                    emit_json({
                        "ok": False,
                        "error": "commit_failed",
                        "command": "evaluate",
                        "attempt_id": attempt_id,
                        "message": exc.message,
                        "pre_attempt_preserved": True,
                        "recovery_sha": recovery_sha,
                    })
                    return EXIT_STOP
                run_data["state"]["expected_head"] = commit_sha
            else:
                commit_sha = git_head_sha(repo_root)

            run_data["state"]["best_sha"] = commit_sha
            run_data["state"]["best_ref"] = best_ref
            run_data["state"]["confirm"] = None
            if metrics and metrics.get("candidate_median") is not None:
                run_data["state"]["best_metric"] = metrics["candidate_median"]
            if metrics and metrics.get("paired_median") is not None:
                run_data["state"]["best_paired_delta"] = metrics["paired_median"]
            if metrics and metrics.get("cumulative_delta_pct") is not None:
                run_data["state"]["best_paired_pct"] = metrics["cumulative_delta_pct"]
            if holdout_metric is not None:
                prev_h = run_data["state"].get("best_holdout_metric")
                if prev_h is None or not is_regression(run_data["metric"]["direction"], prev_h, holdout_metric):
                    run_data["state"]["best_holdout_metric"] = holdout_metric
            run_data["state"]["consecutive_non_keeps"] = 0
            run_data["state"]["kept_count"] += 1
            run_data["state"]["attempts_used"] += 1
            run_data["state"]["next_attempt_id"] = attempt_id + 1
            if pre_path.exists():
                pre_path.unlink()
        else:
            final_rb_reason = args.rollback_reason or rollback_reason or reason
            if (changed_files or index_tree(repo_root) != pre_attempt["pre_index_tree"]
                    or git_head_sha(repo_root) != pre_attempt["base_sha"]):
                rollback_verified = perform_rollback(repo_root, pre_attempt)
                if not rollback_verified:
                    raise LoopError("Rollback did not match the saved state. Inspect the open attempt before continuing.",
                                    code="rollback_failed", extra={"rollback_verified": False})
                rolled_back = True
            else:
                rollback_verified = True
            if counted:
                run_data["state"]["consecutive_non_keeps"] += 1
                run_data["state"]["reverted_count"] += 1
                run_data["state"]["attempts_used"] += 1
            run_data["state"]["next_attempt_id"] = attempt_id + 1
            if pre_path.exists():
                pre_path.unlink()

        atomic_write_json(state_dir / "run.json", run_data)
        stop_reason, fork_flush, elapsed_min, calendar_min = compute_stop_state(run_data)

        record: Dict[str, Any] = {
            "event": "attempt",
            "attempt_id": attempt_id,
            "timestamp": utc_now_iso(),
            "status": verdict,
            "verdict": verdict,
            "counted": counted,
            "hypothesis": hypothesis,
            "worker_mode": worker_mode,
            "reason": reason,
            "rollback_reason": final_rb_reason,
            "next_action_hint": args.next_action_hint,
            "reopen_condition": args.reopen_condition,
            "changed_files": changed_files,
            "touched_tests": touched_tests,
            "touched_test_stats": touched_test_stats,
            "recovery_sha": recovery_sha,
            "commit_sha": commit_sha,
            "best_ref": best_ref,
            "rolled_back": rolled_back,
            "rollback_verified": rollback_verified,
            "pre_attempt_preserved": pre_preserved,
            "suspicious_gain": suspicious_gain,
            "bound_override": bound_override,
            "holdout_metric": holdout_metric,
            "holdout_regression": holdout_regression,
            "metrics": metrics,
            "guards": guards_summary,
            "violations": violations,
            "log_file": str(log_path),
            "holdout_log_file": str(holdout_log_path) if holdout_log_path.exists() else None,
        }
        append_jsonl(state_dir / "events.jsonl", record)

        stdout_payload = {
            "ok": True,
            "command": "evaluate",
            **{k: v for k, v in record.items() if k not in ("event", "timestamp", "guards")},
            "attempts_used": run_data["state"]["attempts_used"],
            "consecutive_non_keeps": run_data["state"]["consecutive_non_keeps"],
            "fork_and_flush_recommended": fork_flush,
            "stop_reason": stop_reason,
            "elapsed_wall_minutes": elapsed_min,
            "calendar_elapsed_minutes": calendar_min,
        }
        if verdict == "guard_fail" and guards_summary:
            stdout_payload["guards"] = guards_summary
        emit_json(stdout_payload)
        return EXIT_OK

    # Forced rollback for interrupted/crashed workers.
    if args.force_rollback:
        return finalize("aborted", reason="forced_rollback")

    # Frozen hash integrity check.
    frozen_violations = verify_frozen_hashes(run_data)
    if frozen_violations:
        return finalize("harness_tampered", reason="frozen_file_modified", rollback_reason="harness_tampered", violations=frozen_violations)

    # Empty diff & scope checks.
    if not changed_files:
        return finalize("discard", reason="empty_diff", rollback_reason="empty_diff")

    forbid_globs, allow_globs = scope.get("forbid_globs", []), scope.get("allow_globs", [])
    scope_violations: List[Dict[str, str]] = []
    for rel_path in changed_files:
        if forbid_globs and matches_any_glob(rel_path, forbid_globs):
            scope_violations.append({"file": rel_path, "rule": "forbid_glob"})
        elif allow_globs and not matches_any_glob(rel_path, allow_globs):
            scope_violations.append({"file": rel_path, "rule": "outside_allow_glob"})
    if scope_violations:
        return finalize("scope_fail", reason="scope_violation", rollback_reason="scope_violation", violations=scope_violations)

    # Optional candidate setup command (once per evaluate, before guards & measurements).
    harness = run_data["harness"]
    if harness.get("candidate_setup_cmd"):
        setup_out = _run_with_infra_retries(
            harness,
            deadline=wall_deadline(run_data),
            state_dir=state_dir,
            cmd=harness["candidate_setup_cmd"],
            target_dir=repo_root,
            side="candidate_setup",
            attempt_num=attempt_id,
            timeout_sec=float(harness.get("setup_timeout_sec", harness["timeout_sec"])),
            log_path=log_path,
            label="candidate-setup",
            use_runner_prefix=True,
        )
        if setup_out["status"] == "infra_abort":
            return finalize("infra_abort", reason=f"candidate_setup_infra_abort:{setup_out['reason']}")
        if setup_out["status"] == "timeout":
            return finalize("crash", reason="candidate_setup_timeout", rollback_reason="candidate_setup_timeout")
        if setup_out["status"] != "ok":
            return finalize("crash", reason=f"candidate_setup_failed:{setup_out['reason']}", rollback_reason="candidate_setup_failed")

    # Guards.
    guard_res = _run_guards(run_data, repo_root=repo_root, attempt_id=attempt_id, log_path=log_path)
    if guard_res["status"] == "infra_abort":
        return finalize("infra_abort", reason=f"guard_infra_abort:{guard_res['failed_guard']}:{guard_res['reason']}", guards_summary=guard_res["guards"])
    if guard_res["status"] == "guard_fail":
        return finalize("guard_fail", reason=guard_res["reason"], rollback_reason=guard_res["reason"], guards_summary=guard_res["guards"])

    # Measurements.
    mode = run_data["mode"]
    direction = run_data["metric"]["direction"]
    max_plausible = (
        float(args.max_plausible_gain_pct)
        if args.max_plausible_gain_pct is not None
        else run_data["thresholds"].get("max_plausible_gain_pct")
    )
    baseline_init_spread = float(run_data["baseline"].get("spread_abs") or 0.0)
    baseline_init_median = float(run_data["baseline"]["median"])

    if mode == "timing":
        t_res = _run_timing_pairs(run_data, repo_root=repo_root, attempt_id=attempt_id, log_path=log_path)
        if t_res["status"] == "infra_abort":
            return finalize("infra_abort", reason=f"measurement_infra_abort:{t_res['reason']}", guards_summary=guard_res["guards"])
        if t_res["status"] != "ok":
            return finalize("crash", reason=t_res["reason"], rollback_reason=t_res["reason"], guards_summary=guard_res["guards"])

        b_samples: List[float] = t_res["baseline_samples"]
        c_samples: List[float] = t_res["candidate_samples"]
        pairs_count = len(b_samples)
        raw_diffs = [improvement_delta(direction, b_i, c_i) for b_i, c_i in zip(b_samples, c_samples)]

        prior_best_pct = float(run_data["state"].get("best_paired_pct") or 0.0)
        prior_best_delta = float(run_data["state"].get("best_paired_delta") or 0.0)
        if run_data["state"]["kept_count"] > 0:
            if abs(baseline_init_median) > 1e-12:
                step_diffs = [d_i - (abs(b_i) * (prior_best_pct / 100.0)) for d_i, b_i in zip(raw_diffs, b_samples)]
            else:
                step_diffs = [d_i - prior_best_delta for d_i in raw_diffs]
        else:
            step_diffs = list(raw_diffs)

        baseline_median = float(statistics.median(b_samples))
        candidate_median = float(statistics.median(c_samples))
        paired_median = float(statistics.median(raw_diffs))
        step_median = float(statistics.median(step_diffs))

        if run_data["state"]["kept_count"] > 0 and abs(baseline_init_median) > 1e-12:
            sign = -1.0 if direction == "lower" else 1.0
            current_best_est = baseline_median + sign * abs(baseline_median) * (prior_best_pct / 100.0)
        else:
            current_best_est = baseline_median

        # Anchor threshold on current_best_est and calibration baseline_init_spread (not unpaired wave_spread).
        wave_spread = max(b_samples) - min(b_samples)
        noisy_environment = bool(baseline_init_spread > 0 and wave_spread > 2.0 * baseline_init_spread)
        effective_threshold = compute_effective_threshold(run_data, current_best_est, baseline_init_spread)

        delta_abs = step_median
        delta_pct = safe_pct(delta_abs, current_best_est)
        cumulative_delta_abs = paired_median
        cumulative_delta_pct = safe_pct(paired_median, baseline_median)
        pairs_won = sum(1 for d_i in step_diffs if d_i > 0)
        min_pairs_needed = min_pairs_for_dominance(pairs_count, bool(run_data.get("strict_dominance")))

        metrics_summary: Dict[str, Any] = {
            "mode": "timing",
            "pair_orders": t_res["pair_orders"],
            "baseline_samples": b_samples,
            "candidate_samples": c_samples,
            "paired_diffs": raw_diffs,
            "step_diffs": step_diffs,
            "baseline_median": baseline_median,
            "current_best_est": current_best_est,
            "candidate_median": candidate_median,
            "paired_median": paired_median,
            "delta_abs": delta_abs,
            "delta_pct": round(delta_pct, 4),
            "cumulative_delta_abs": cumulative_delta_abs,
            "cumulative_delta_pct": round(cumulative_delta_pct, 4),
            "baseline_spread_abs": baseline_init_spread,
            "wave_spread_abs": wave_spread,
            "noisy_environment": noisy_environment,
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

        if delta_abs > 0 and delta_abs >= effective_threshold and pairs_won >= min_pairs_needed:
            verdict, reason = "keep", "cleared_threshold_and_dominance"
        elif delta_abs > 0 and pairs_won >= min_pairs_needed:
            verdict, reason = "neutral", "below_effective_threshold"
        elif delta_abs > 0 and pairs_won < min_pairs_needed:
            verdict, reason = "inconclusive", "insufficient_pair_dominance"
        else:
            verdict, reason = "discard", "no_improvement_or_regression"
    else:
        e_res = _run_eval_repeats(run_data, repo_root=repo_root, attempt_id=attempt_id, log_path=log_path)
        if e_res["status"] == "infra_abort":
            return finalize("infra_abort", reason=f"measurement_infra_abort:{e_res['reason']}", guards_summary=guard_res["guards"])
        if e_res["status"] != "ok":
            return finalize("crash", reason=e_res["reason"], rollback_reason=e_res["reason"], guards_summary=guard_res["guards"])

        c_samples = e_res["candidate_samples"]
        candidate_median = float(statistics.median(c_samples))
        ref_metric = float(run_data["state"]["best_metric"])
        delta_abs = improvement_delta(direction, ref_metric, candidate_median)
        delta_pct = safe_pct(delta_abs, ref_metric)
        cumulative_delta_abs = improvement_delta(direction, baseline_init_median, candidate_median)
        cumulative_delta_pct = safe_pct(cumulative_delta_abs, baseline_init_median)
        effective_threshold = compute_effective_threshold(run_data, ref_metric, baseline_init_spread)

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
            verdict, reason = "keep", "cleared_threshold"
        elif delta_abs > 0:
            verdict, reason = "neutral", "below_effective_threshold"
        else:
            verdict, reason = "discard", "no_improvement_or_regression"

    # Explicit opt-in holdout check when --holdout is passed and dev passes keep.
    holdout_metric: Optional[float] = None
    holdout_regression = False
    if verdict == "keep" and bool(harness.get("holdout_cmd")) and bool(args.holdout):
        h_res = _run_single_measurement(
            run_data,
            cmd=harness["holdout_cmd"],
            target_dir=repo_root,
            side="holdout",
            attempt_num=attempt_id,
            log_path=holdout_log_path,
            label=f"holdout-{attempt_id}",
        )
        if h_res["status"] == "infra_abort":
            return finalize("infra_abort", reason=f"holdout_infra_abort:{h_res['reason']}", metrics=metrics_summary, guards_summary=guard_res["guards"])
        if h_res["status"] != "ok":
            return finalize("crash", reason=f"holdout_failed:{h_res['reason']}", rollback_reason=f"holdout_failed:{h_res['reason']}", metrics=metrics_summary, guards_summary=guard_res["guards"])
        holdout_metric = float(h_res["value"])
        ref_holdout = run_data["state"].get("best_holdout_metric")
        if ref_holdout is None:
            ref_holdout = run_data["baseline"].get("holdout_metric")
        if ref_holdout is not None and is_regression(direction, float(ref_holdout), holdout_metric):
            holdout_regression = True
            verdict, reason = "discard", "holdout_regression"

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
# Subcommand: confirm (Phase 2 independent verification)
# ---------------------------------------------------------------------------


def cmd_confirm(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)

    if not run_data["baseline"].get("calibrated"):
        raise LoopError("Baseline calibration has not been run yet. Run `baseline` first.", code="missing_baseline")
    if (state_dir / "pre_attempt.json").exists():
        raise LoopError("Active attempt in progress (pre_attempt.json exists). Finish or abort it before `confirm`.", code="attempt_in_progress")

    if not run_data["state"]["kept_count"]:
        raise LoopError("No kept candidate to confirm.", code="missing_candidate")
    check_wall_budget(wall_deadline(run_data))
    if run_data["state"].get("confirm") is not None:
        run_data["state"]["confirm"] = None
        atomic_write_json(state_dir / "run.json", run_data)
    violations = verify_frozen_hashes(run_data)
    if violations:
        raise LoopError("Frozen harness files modified before confirm.", code="harness_tampered", extra={"violations": violations})

    repo_root = Path(run_data["repo_root"])
    drift_code, drift_info = check_git_drift(repo_root, run_data)
    if drift_code is not None:
        raise LoopError(f"Git state drifted before confirm ({drift_code}).", code=drift_code, extra=drift_info)

    best_ref = run_data["state"]["best_ref"]
    best_tree = run_git(repo_root, ["rev-parse", best_ref + "^{tree}"]).stdout.strip()
    require_matching_candidate(run_data, best_tree)
    harness = run_data["harness"]
    mode = run_data["mode"]
    direction = run_data["metric"]["direction"]
    log_path = state_dir / "logs" / "confirm.log"
    holdout_log_path = state_dir / "logs" / "confirm-holdout.log"
    if log_path.exists():
        log_path.unlink()

    if harness.get("candidate_setup_cmd"):
        setup_out = _run_with_infra_retries(
            harness,
            deadline=wall_deadline(run_data),
            state_dir=state_dir,
            cmd=harness["candidate_setup_cmd"],
            target_dir=repo_root,
            side="candidate_setup",
            attempt_num=run_data["state"]["attempts_used"],
            timeout_sec=float(harness.get("setup_timeout_sec", harness["timeout_sec"])),
            log_path=log_path,
            label="confirm-candidate-setup",
            use_runner_prefix=True,
        )
        if setup_out["status"] != "ok":
            code = "infra_abort" if setup_out["status"] == "infra_abort" else (
                "candidate_setup_timeout" if setup_out["status"] == "timeout" else "candidate_setup_failed"
            )
            raise LoopError(f"Confirm candidate setup failed ({setup_out['reason']}).", code=code, extra={"log_file": str(log_path)})

    baseline_init_spread = float(run_data["baseline"].get("spread_abs") or 0.0)
    baseline_init_median = float(run_data["baseline"]["median"])
    pairs_override = int(args.pairs) if args.pairs is not None else None

    if mode == "timing":
        t_res = _run_timing_pairs(
            run_data,
            repo_root=repo_root,
            attempt_id=run_data["state"]["attempts_used"],
            log_path=log_path,
            pairs_override=pairs_override,
            label_prefix="confirm",
        )
        if t_res["status"] != "ok":
            raise LoopError(f"Confirm timing run failed: {t_res['status']} ({t_res['reason']})", code=t_res["status"], extra={"log_file": str(log_path)})

        b_samples, c_samples = t_res["baseline_samples"], t_res["candidate_samples"]
        raw_diffs = [improvement_delta(direction, b_i, c_i) for b_i, c_i in zip(b_samples, c_samples)]
        baseline_median = float(statistics.median(b_samples))
        candidate_median = float(statistics.median(c_samples))
        paired_median = float(statistics.median(raw_diffs))
        cum_pct = safe_pct(paired_median, baseline_median)
        pairs_won = sum(1 for d in raw_diffs if d > 0)
        pairs_total = len(raw_diffs)
        min_needed = min_pairs_for_dominance(pairs_total, bool(run_data.get("strict_dominance")))
        eff_threshold = compute_effective_threshold(run_data, baseline_median, baseline_init_spread)
        confirmed = bool(paired_median > 0 and paired_median >= eff_threshold and pairs_won >= min_needed)
        metrics: Dict[str, Any] = {
            "mode": "timing",
            "pair_orders": t_res["pair_orders"],
            "baseline_samples": b_samples,
            "candidate_samples": c_samples,
            "baseline_median": baseline_median,
            "candidate_median": candidate_median,
            "paired_median": paired_median,
            "cumulative_delta_abs": paired_median,
            "cumulative_delta_pct": round(cum_pct, 4),
            "effective_threshold": eff_threshold,
            "pairs_won": pairs_won,
            "pairs_total": pairs_total,
            "min_pairs_needed": min_needed,
        }
    else:
        e_res = _run_eval_repeats(
            run_data,
            repo_root=repo_root,
            attempt_id=run_data["state"]["attempts_used"],
            log_path=log_path,
            repeats_override=pairs_override,
            label_prefix="confirm",
        )
        if e_res["status"] != "ok":
            raise LoopError(f"Confirm eval run failed: {e_res['status']} ({e_res['reason']})", code=e_res["status"], extra={"log_file": str(log_path)})
        c_samples = e_res["candidate_samples"]
        candidate_median = float(statistics.median(c_samples))
        cum_abs = improvement_delta(direction, baseline_init_median, candidate_median)
        cum_pct = safe_pct(cum_abs, baseline_init_median)
        eff_threshold = compute_effective_threshold(run_data, baseline_init_median, baseline_init_spread)
        confirmed = bool(cum_abs > 0 and cum_abs >= eff_threshold)
        metrics = {
            "mode": "eval",
            "candidate_samples": c_samples,
            "baseline_median": baseline_init_median,
            "candidate_median": candidate_median,
            "cumulative_delta_abs": cum_abs,
            "cumulative_delta_pct": round(cum_pct, 4),
            "effective_threshold": eff_threshold,
        }

    holdout_metric: Optional[float] = None
    holdout_regression = False
    if harness.get("holdout_cmd"):
        if holdout_log_path.exists():
            holdout_log_path.unlink()
        h_res = _run_single_measurement(
            run_data,
            cmd=harness["holdout_cmd"],
            target_dir=repo_root,
            side="holdout",
            attempt_num=run_data["state"]["attempts_used"],
            log_path=holdout_log_path,
            label="confirm-holdout",
        )
        if h_res["status"] != "ok":
            raise LoopError(f"Confirm holdout failed: {h_res['status']} ({h_res['reason']})", code=h_res["status"], extra={"log_file": str(holdout_log_path)})
        holdout_metric = float(h_res["value"])
        base_holdout = run_data["baseline"].get("holdout_metric")
        if base_holdout is not None and is_regression(direction, float(base_holdout), holdout_metric):
            holdout_regression = True
            confirmed = False
    elif args.holdout:
        raise LoopError("--holdout was passed to confirm, but no --holdout-cmd was configured in init.", code="missing_holdout_cmd")

    require_matching_candidate(run_data, best_tree)
    if mode == "eval":
        metrics["dev_repeat_passed"] = cum_abs > 0 and cum_abs >= eff_threshold
        if holdout_metric is None or run_data["baseline"].get("holdout_metric") is None:
            confirmed = False
            metrics["evidence"] = "NOT_PROVEN"
        else:
            gain = improvement_delta(direction, float(run_data["baseline"]["holdout_metric"]), holdout_metric)
            metrics["holdout_gain"] = gain
            threshold = compute_effective_threshold(run_data, float(run_data["baseline"]["holdout_metric"]), 0.0)
            metrics["holdout_threshold"] = threshold
            confirmed = confirmed and gain > 0 and gain >= threshold
    confirm_record: Dict[str, Any] = {
        "event": "confirm",
        "best_ref": best_ref,
        "timestamp": utc_now_iso(),
        "confirmed": confirmed,
        "metrics": metrics,
        "holdout_metric": holdout_metric,
        "holdout_regression": holdout_regression,
        "log_file": str(log_path),
        "holdout_log_file": str(holdout_log_path) if holdout_log_path.exists() else None,
    }
    run_data["state"]["confirm"] = {k: v for k, v in confirm_record.items() if k != "event"}
    atomic_write_json(state_dir / "run.json", run_data)
    append_jsonl(state_dir / "events.jsonl", confirm_record)

    emit_json({
        "ok": True,
        "command": "confirm",
        "best_ref": best_ref,
        "slug": run_data["slug"],
        "confirmed": confirmed,
        "metrics": metrics,
        "holdout_metric": holdout_metric,
        "holdout_regression": holdout_regression,
        "log_file": str(log_path),
        "holdout_log_file": confirm_record["holdout_log_file"],
    })
    return EXIT_OK


# ---------------------------------------------------------------------------
# Subcommand: status
# ---------------------------------------------------------------------------


def _summarize_events(events: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    kept_attempts: List[Dict[str, Any]] = []
    reverted_attempts: List[Dict[str, Any]] = []
    friction_events: List[Dict[str, Any]] = []
    kept_tests_map: Dict[str, List[Dict[str, Any]]] = {}

    for ev in events:
        if ev.get("event") == "friction":
            friction_events.append(ev)
            continue
        if ev.get("event") != "attempt":
            continue
        verdict = ev.get("verdict")
        if verdict in ("infra_abort", "aborted"):
            continue
        if verdict == "keep":
            kept_attempts.append(ev)
            stats_by_file = {s["file"]: s for s in (ev.get("touched_test_stats") or []) if isinstance(s, dict)}
            for test_file in ev.get("touched_tests") or []:
                st = stats_by_file.get(test_file) or {}
                kept_tests_map.setdefault(test_file, []).append({
                    "attempt_id": ev.get("attempt_id"),
                    "hypothesis": ev.get("hypothesis", ""),
                    "change_type": st.get("change_type", "M"),
                    "added": int(st.get("added", 0)),
                    "deleted": int(st.get("deleted", 0)),
                })
        else:
            reverted_attempts.append(ev)

    return {
        "kept_attempts": kept_attempts,
        "reverted_attempts": reverted_attempts,
        "friction_events": friction_events,
        "kept_tests_map": kept_tests_map,
    }


def _compute_cumulative(run_data: Dict[str, Any]) -> Tuple[Optional[float], Optional[float]]:
    baseline_med = run_data["baseline"].get("median")
    best_med = run_data["state"].get("best_metric")
    if baseline_med is None or best_med is None:
        return None, None
    if run_data["mode"] == "timing" and run_data["state"]["kept_count"] > 0:
        return float(run_data["state"].get("best_paired_delta") or 0.0), round(float(run_data["state"].get("best_paired_pct") or 0.0), 4)
    cum_abs = improvement_delta(run_data["metric"]["direction"], float(baseline_med), float(best_med))
    return cum_abs, round(safe_pct(cum_abs, float(baseline_med)), 4)


def current_confirmation(run_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    state = run_data["state"]
    confirmation = state.get("confirm")
    if not confirmation or confirmation.get("best_ref") != state["best_ref"]:
        return None
    if (Path(run_data["state_dir"]) / "pre_attempt.json").exists():
        return None
    root = Path(run_data["repo_root"])
    try:
        if check_git_drift(root, run_data)[0]:
            return None
        require_matching_candidate(run_data, state["best_ref"] + "^{tree}")
    except LoopError:
        # A report can still describe historical measurements after the checkout changes.
        return None
    return confirmation


def cmd_status(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)
    events = read_events(state_dir)
    summary = _summarize_events(events)
    stop_reason, fork_flush, elapsed_min, calendar_min = compute_stop_state(run_data)
    cum_abs, cum_pct = _compute_cumulative(run_data)

    repo_root = Path(run_data["repo_root"])
    current_head = git_head_sha(repo_root)
    current_branch = git_current_branch(repo_root)
    expected_head = run_data["state"].get("expected_head")
    head_drifted = bool(expected_head and current_head != expected_head)
    branch_drifted = bool(current_branch != run_data.get("branch_name"))

    kept_hypotheses = [
        {
            "attempt_id": ev.get("attempt_id"),
            "hypothesis": ev.get("hypothesis"),
            "delta_pct": (ev.get("metrics") or {}).get("delta_pct"),
            "changed_files": ev.get("changed_files") or [],
        }
        for ev in summary["kept_attempts"]
    ]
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
    confirm_info = current_confirmation(run_data)

    emit_json({
        "ok": True,
        "command": "status",
        "slug": run_data["slug"],
        "mode": run_data["mode"],
        "metric_name": run_data["metric"]["name"],
        "direction": run_data["metric"]["direction"],
        "unit": run_data["metric"]["unit"],
        "base_sha": run_data["base_sha"],
        "best_sha": run_data["state"]["best_sha"],
        "best_ref": run_data["state"].get("best_ref"),
        "branch_name": run_data.get("branch_name"),
        "current_branch": current_branch,
        "expected_head_sha": expected_head,
        "current_head_sha": current_head,
        "head_drifted": head_drifted,
        "branch_drifted": branch_drifted,
        "baseline_cleanup_needed": is_baseline_cleanup_needed(run_data),
        "baseline_calibrated": bool(run_data["baseline"].get("calibrated")),
        "baseline_median": run_data["baseline"].get("median"),
        "best_metric": run_data["state"].get("best_metric"),
        "best_holdout_metric": run_data["state"].get("best_holdout_metric"),
        "confirmed": confirm_info.get("confirmed") if isinstance(confirm_info, dict) else None,
        "cumulative_delta_abs": cum_abs,
        "cumulative_delta_pct": cum_pct,
        "attempts_used": run_data["state"]["attempts_used"],
        "max_attempts": run_data["budgets"]["max_attempts"],
        "consecutive_non_keeps": run_data["state"]["consecutive_non_keeps"],
        "max_consecutive_non_keeps": run_data["budgets"]["max_consecutive_non_keeps"],
        "elapsed_wall_minutes": elapsed_min,
        "remaining_wall_minutes": round(max(0.0, float(run_data["budgets"]["max_wall_minutes"]) - elapsed_min), 2),
        "calendar_elapsed_minutes": calendar_min,
        "max_wall_minutes": run_data["budgets"]["max_wall_minutes"],
        "fork_and_flush_recommended": fork_flush,
        "stop_reason": stop_reason,
        "kept_count": run_data["state"]["kept_count"],
        "reverted_count": run_data["state"]["reverted_count"],
        "infra_abort_count": run_data["state"]["infra_abort_count"],
        "friction_count": len(summary["friction_events"]),
        "active_attempt": (state_dir / "pre_attempt.json").is_file(),
        "kept_touched_tests": sorted(summary["kept_tests_map"].keys()),
        "kept_hypotheses": kept_hypotheses,
        "rejected_hypotheses": rejected,
    })
    return EXIT_OK


# ---------------------------------------------------------------------------
# Subcommand: report
# ---------------------------------------------------------------------------


def _fmt_num(val: Optional[float], unit: str = "") -> str:
    if val is None:
        return "n/a"
    return f"{val:.4g} {unit}" if unit else f"{val:.4g}"


def _md_escape(text: Optional[str]) -> str:
    return "-" if not text else str(text).replace("|", "\\|").replace("\n", " ").strip()


def render_report(
    run_data: Dict[str, Any],
    events: Sequence[Dict[str, Any]],
    *,
    terminal_status: Optional[str],
    qualifiers: Sequence[str] = (),
) -> Tuple[str, str]:
    summary = _summarize_events(events)
    stop_reason, _, elapsed_min, _ = compute_stop_state(run_data)
    cum_abs, cum_pct = _compute_cumulative(run_data)

    confirm_info = current_confirmation(run_data)
    active = (Path(run_data["state_dir"]) / "pre_attempt.json").exists()
    verified = bool(not active and confirm_info and confirm_info["confirmed"])
    if terminal_status == "COMPLETE" and not verified:
        raise LoopError("COMPLETE requires a successful confirm for the current winner and no open attempt.",
                        code="unconfirmed_candidate")
    if terminal_status:
        status_label = terminal_status
    elif active:
        status_label = "BLOCKED" if stop_reason else "IN_PROGRESS"
    elif stop_reason == "plateau":
        status_label = "PLATEAU"
    elif stop_reason in ("budget_attempts", "budget_wall_time"):
        status_label = "COMPLETE" if verified else "PLATEAU"
    else:
        status_label = "IN_PROGRESS"

    dedup_qualifiers: List[str] = []
    for q in qualifiers:
        if q and q not in dedup_qualifiers:
            dedup_qualifiers.append(q)
    status_display = f"{status_label} ({', '.join(dedup_qualifiers)})" if dedup_qualifiers else status_label

    metric = run_data["metric"]
    unit = metric.get("unit") or ""
    harness = run_data["harness"]
    baseline = run_data["baseline"]
    state = run_data["state"]

    lines: List[str] = [
        f"# Optimization Report: {run_data['slug']}",
        "",
        "## Summary",
        "",
        f"- **Status:** {status_display}",
        f"- **Mode:** `{run_data['mode']}` (`{metric['name']}`, `{metric['direction']}` is better)",
        f"- **Base commit:** `{run_data['base_sha']}`",
        f"- **Best commit / ref:** `{state['best_sha']}` (snapshot `{state.get('best_ref') or state['best_sha']}`)",
        f"- **Harness command:** `{harness['cmd']}`",
    ]
    if harness.get("runner_prefix"):
        lines.append(f"- **Runner prefix:** `{harness['runner_prefix']}`")
    if isinstance(confirm_info, dict):
        lines.append(f"- **Confirmed:** {'yes' if confirm_info.get('confirmed') else 'no'}")
    lines.extend([
        f"- **Attempts:** {state['attempts_used']}/{run_data['budgets']['max_attempts']} "
        f"(kept: {state['kept_count']}, reverted: {state['reverted_count']}, "
        f"infra_abort: {state['infra_abort_count']}, wall: {elapsed_min:.1f}m)",
        f"- **State & raw logs:** `{run_data['state_dir']}` (`logs/`)",
        "",
        "## Before -> After",
        "",
        "| Stage | Median | Spread / Notes |",
        "| --- | --- | --- |",
    ])

    spread_pct = baseline.get("spread_pct")
    spread_pct_str = f"{spread_pct:.2f}%" if spread_pct is not None else "n/a"
    lines.append(
        f"| Baseline | {_fmt_num(baseline.get('median'), unit)} | "
        f"spread {_fmt_num(baseline.get('spread_abs'), unit)} ({spread_pct_str}), "
        f"threshold {_fmt_num(baseline.get('effective_threshold'), unit)} |"
    )
    cum_str = f"+{_fmt_num(cum_abs, unit)} ({cum_pct:+.2f}%)" if (cum_abs is not None and cum_pct is not None) else "n/a"
    lines.append(f"| Best | {_fmt_num(state.get('best_metric'), unit)} | cumulative gain: {cum_str} |")

    if run_data["mode"] == "timing" and summary["kept_attempts"]:
        lm = summary["kept_attempts"][-1].get("metrics") or {}
        if lm.get("pairs_total") is not None:
            orders = ", ".join(lm.get("pair_orders") or [])
            lines.append(
                f"| Latest kept A/B | paired {_fmt_num(lm.get('paired_median'), unit)} | "
                f"wins {lm.get('pairs_won')}/{lm.get('pairs_total')} "
                f"(order: `{orders}`, baseline wave median {_fmt_num(lm.get('baseline_median'), unit)}) |"
            )

    if isinstance(confirm_info, dict):
        cm = confirm_info.get("metrics") or {}
        c_delta_pct = cm.get("cumulative_delta_pct")
        c_pct_s = f"{c_delta_pct:+.2f}%" if c_delta_pct is not None else "n/a"
        extra_bits = [f"confirmed: {'yes' if confirm_info.get('confirmed') else 'no'}", f"gain: {c_pct_s}"]
        if cm.get("pairs_total") is not None:
            extra_bits.append(f"wins {cm.get('pairs_won')}/{cm.get('pairs_total')}")
        if confirm_info.get("holdout_metric") is not None:
            extra_bits.append(f"holdout {_fmt_num(confirm_info.get('holdout_metric'), unit)}")
        if cm.get("evidence") == "NOT_PROVEN":
            extra_bits.append("dev repeat only, independent gain NOT_PROVEN")
        lines.append(
            f"| Confirmed | {_fmt_num(cm.get('baseline_median'), unit)} -> {_fmt_num(cm.get('candidate_median'), unit)} | "
            f"{', '.join(extra_bits)} |"
        )

    if state.get("best_holdout_metric") is not None or baseline.get("holdout_metric") is not None:
        lines.append(
            f"| Holdout | {_fmt_num(state.get('best_holdout_metric'), unit)} | "
            f"baseline holdout: {_fmt_num(baseline.get('holdout_metric'), unit)} |"
        )

    lines.extend(["", "## Kept attempts", ""])
    if summary["kept_attempts"]:
        lines.extend([
            "| # | Hypothesis | Step delta | Cumulative | Commit | Touched tests |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for ev in summary["kept_attempts"]:
            m = ev.get("metrics") or {}
            d_abs, d_pct, c_pct = m.get("delta_abs"), m.get("delta_pct"), m.get("cumulative_delta_pct")
            step_s = f"{_fmt_num(d_abs, unit)} ({d_pct:+.2f}%)" if (d_abs is not None and d_pct is not None) else "-"
            cum_s = f"{c_pct:+.2f}%" if c_pct is not None else "-"
            sha_short = (ev.get("commit_sha") or "-")[:10]
            tests_s = ", ".join(f"`{t}`" for t in (ev.get("touched_tests") or [])) or "None"
            lines.append(f"| {ev.get('attempt_id')} | {_md_escape(ev.get('hypothesis'))} | {step_s} | {cum_s} | `{sha_short}` | {tests_s} |")
    else:
        lines.append("None.")

    lines.extend(["", "## Reverted / discarded attempts", ""])
    if summary["reverted_attempts"]:
        lines.extend([
            "| # | Hypothesis | Verdict | Step delta | Rollback reason | Reopen condition | Recovery SHA |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ])
        for ev in summary["reverted_attempts"]:
            m = ev.get("metrics") or {}
            d_abs, d_pct = m.get("delta_abs"), m.get("delta_pct")
            step_s = f"{_fmt_num(d_abs, unit)} ({d_pct:+.2f}%)" if (d_abs is not None and d_pct is not None) else "-"
            rec_sha = (ev.get("recovery_sha") or "-")[:10]
            lines.append(
                f"| {ev.get('attempt_id')} | {_md_escape(ev.get('hypothesis'))} | `{ev.get('verdict')}` | {step_s} | "
                f"{_md_escape(ev.get('rollback_reason'))} | {_md_escape(ev.get('reopen_condition'))} | `{rec_sha}` |"
            )
    else:
        lines.append("None.")

    lines.extend(["", "## Touched tests", ""])
    if summary["kept_tests_map"]:
        for test_file in sorted(summary["kept_tests_map"].keys()):
            refs = summary["kept_tests_map"][test_file]
            total_added = sum(r["added"] for r in refs)
            total_deleted = sum(r["deleted"] for r in refs)
            change_type = "A" if refs[0]["change_type"] == "A" and refs[-1]["change_type"] != "D" else refs[-1]["change_type"]
            ref_str = "; ".join(f"attempt #{r['attempt_id']} ({r['hypothesis']})" for r in refs)
            lines.append(f"- `{test_file}` (`{change_type}`, `+{total_added}/-{total_deleted}`) — {ref_str}")
    else:
        lines.append("None")

    if summary["friction_events"]:
        lines.extend(["", "## Environment friction", ""])
        for ev in summary["friction_events"]:
            att_s = f" (attempt #{ev['attempt_id']})" if ev.get("attempt_id") is not None else ""
            lines.append(f"- `{ev.get('category', 'other')}`{att_s}: {_md_escape(ev.get('summary'))}")

    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines.extend([
        "",
        "## Journal entry",
        "",
        "```markdown",
        f"- **{date_str} — {run_data['slug']} [{status_display}]:** "
        f"`{metric['name']}` {_fmt_num(baseline.get('median'), unit)} -> {_fmt_num(state.get('best_metric'), unit)} ({cum_str}); "
        f"{state['kept_count']} kept / {state['reverted_count']} reverted "
        f"(base `{run_data['base_sha'][:8]}`, best `{state['best_sha'][:8]}`).",
        "```",
        "",
    ])
    return "\n".join(lines), status_label


def cmd_report(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)
    events = read_events(state_dir)
    qualifiers: List[str] = []
    for q in args.qualifier or []:
        if q not in qualifiers:
            qualifiers.append(q)
    markdown, resolved_status = render_report(run_data, events, terminal_status=args.terminal_status, qualifiers=qualifiers)
    if args.out:
        out_path = Path(args.out).resolve()
        atomic_write_text(out_path, markdown)
        emit_json({
            "ok": True,
            "command": "report",
            "out": str(out_path),
            "terminal_status": resolved_status,
            "qualifiers": qualifiers,
            "qualifier": ", ".join(qualifiers) if qualifiers else None,
            "baseline_cleanup_needed": is_baseline_cleanup_needed(run_data),
        })
    else:
        sys.stdout.write(markdown)
    return EXIT_OK


# ---------------------------------------------------------------------------
# Subcommand: cleanup-baseline
# ---------------------------------------------------------------------------


def cmd_friction(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    load_run_data(state_dir)
    summary_text = args.summary.strip()
    if not summary_text:
        raise LoopError("Friction summary must be non-empty.", code="invalid_friction")
    record: Dict[str, Any] = {
        "event": "friction",
        "timestamp": utc_now_iso(),
        "category": args.category,
        "summary": summary_text,
    }
    if args.attempt_id is not None:
        record["attempt_id"] = int(args.attempt_id)
    append_jsonl(state_dir / "events.jsonl", record)
    events = read_events(state_dir)
    friction_count = sum(1 for ev in events if ev.get("event") == "friction")
    emit_json({
        "ok": True,
        "command": "friction",
        "category": args.category,
        "attempt_id": args.attempt_id,
        "friction_count": friction_count,
    })
    return EXIT_OK


def cmd_cleanup_baseline(args: argparse.Namespace) -> int:
    state_dir = Path(args.state_dir).resolve()
    run_data = load_run_data(state_dir)
    baseline = run_data["baseline"]

    if not baseline.get("managed_by_tool"):
        raise LoopError(
            "Refusing cleanup-baseline: baseline directory is not managed_by_tool.",
            code="unmanaged_baseline",
            extra={"baseline_mode": baseline.get("mode"), "baseline_path": baseline.get("path"), "managed_by_tool": False},
        )
    baseline_path_str = baseline.get("path")
    if not baseline_path_str:
        raise LoopError("No baseline worktree path recorded.", code="missing_baseline_path")

    repo_root = Path(run_data["repo_root"])
    baseline_path = Path(baseline_path_str)
    existed = baseline_path.exists()
    if existed:
        run_git(repo_root, ["worktree", "remove", "--force", str(baseline_path)])
    else:
        run_git(repo_root, ["worktree", "prune"], check=False)

    run_data["baseline"]["cleaned_up"] = True
    atomic_write_json(state_dir / "run.json", run_data)
    append_jsonl(state_dir / "events.jsonl", {"event": "cleanup_baseline", "timestamp": utc_now_iso(), "baseline_path": baseline_path_str, "removed": existed})
    emit_json({"ok": True, "command": "cleanup-baseline", "baseline_path": baseline_path_str, "removed": existed, "cleaned_up": True})
    return EXIT_OK


# ---------------------------------------------------------------------------
# CLI parser & entrypoint
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="opt_loop.py", description="Deterministic optimization loop runner for x9-optimize.")
    sub = parser.add_subparsers(dest="subcommand", required=True)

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
    p_init.add_argument("--timeout-sec", type=float, default=120.0, help="Per-measurement command timeout in seconds (default: 120).")
    p_init.add_argument("--setup-timeout-sec", type=float, default=600.0, help="Timeout for setup and guard commands in seconds (default: 600).")
    p_init.add_argument("--warmup", type=int, default=None, help="Warmup runs (default: 1 for timing, 0 for eval).")
    p_init.add_argument("--pairs", type=int, default=None, help="Balanced A/B pairs for timing (default: 5) or repeats for eval (default: 3).")
    p_init.add_argument("--min-delta-abs", type=float, default=0.0, help="Minimum absolute improvement to keep.")
    p_init.add_argument("--min-delta-pct", type=float, default=0.0, help="Minimum percent improvement to keep (e.g. 5.0 for 5%%).")
    p_init.add_argument("--noise-multiplier", type=float, default=2.0, help="Multiplier on baseline spread for effective threshold (default: 2.0).")
    p_init.add_argument("--max-plausible-gain-pct", type=float, default=None, help="Flag improvements exceeding this %% as suspicious_gain/inconclusive.")
    p_init.add_argument("--runner-prefix", default=None, help="Optional shell prefix prepended to setup, guard, and benchmark commands.")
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
    p_init.add_argument("--candidate-setup-cmd", default=None, help="Optional setup/build command run once per evaluate/confirm before guards and measurement.")
    p_init.add_argument("--isolation", default="in_place", choices=["branch", "in_place"], help="Git isolation mode (default: in_place).")
    p_init.add_argument("--auto-commit", dest="auto_commit", action="store_true", default=None, help="Auto-commit changed files on keep (default: on for branch, off for in_place).")
    p_init.add_argument("--no-auto-commit", dest="auto_commit", action="store_false", help="Disable auto-commit on keep even in branch isolation mode.")
    p_init.add_argument("--strict-dominance", action="store_true", help="Require 100%% of pairs to win regardless of pair count.")
    p_init.add_argument("--max-attempts", type=int, default=20, help="Maximum counted attempts (default: 20).")
    p_init.add_argument("--max-consecutive-non-keeps", type=int, default=5, help="Plateau stop threshold (default: 5).")
    p_init.add_argument("--fork-flush-after", type=int, default=3, help="Consecutive non-keeps before recommending Fork-and-Flush (default: 3).")
    p_init.add_argument("--max-wall-minutes", type=float, default=180.0, help="Wall-clock budget in minutes from first begin (default: 180).")
    p_init.add_argument("--allow-dirty-init", action="store_true", help="Allow initializing with uncommitted changes.")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing state dir initialization and clean stale state.")
    p_init.set_defaults(func=cmd_init)

    p_base = sub.add_parser("baseline", help="Run preflight guards and A/A baseline calibration.")
    p_base.add_argument("--state-dir", required=True, help="State directory.")
    p_base.add_argument("--runs", type=int, default=None, help="Override baseline run/pair count.")
    p_base.add_argument("--warmup", type=int, default=None, help="Override warmup run count.")
    p_base.add_argument("--recalibrate", action="store_true", help="Allow overwriting an already-calibrated baseline.")
    p_base.set_defaults(func=cmd_baseline)

    p_begin = sub.add_parser("begin", help="Snapshot pre-attempt state and check budgets/plateau/git drift.")
    p_begin.add_argument("--state-dir", required=True, help="State directory.")
    p_begin.add_argument("--hypothesis", required=True, help="Short hypothesis for this attempt.")
    p_begin.add_argument("--worker-mode", default="standard", choices=["standard", "fork_and_flush"], help="Worker context mode.")
    p_begin.set_defaults(func=cmd_begin)

    p_eval = sub.add_parser("evaluate", help="Verify, measure, judge, and keep or cleanly rollback.")
    p_eval.add_argument("--state-dir", required=True, help="State directory.")
    p_eval.add_argument("--hypothesis", default=None, help="Optional hypothesis override.")
    p_eval.add_argument("--rollback-reason", default=None, help="Optional caller-supplied rollback note.")
    p_eval.add_argument("--next-action-hint", default=None, help="Optional hint for next iteration.")
    p_eval.add_argument("--reopen-condition", default=None, help="Condition under which a rejected hypothesis could be revisited.")
    p_eval.add_argument("--force-rollback", action="store_true", help="Abort active attempt, snapshot recovery_sha, rollback cleanly, and do not count against budgets.")
    p_eval.add_argument("--holdout", action="store_true", help="Explicitly run configured holdout command when dev passes keep.")
    p_eval.add_argument("--max-plausible-gain-pct", type=float, default=None, help="Per-attempt override of max plausible gain %% bound.")
    p_eval.set_defaults(func=cmd_evaluate)

    p_confirm = sub.add_parser("confirm", help="Phase 2 independent verification against fixed baseline and holdout.")
    p_confirm.add_argument("--state-dir", required=True, help="State directory.")
    p_confirm.add_argument("--pairs", type=int, default=None, help="Override pair/repeat count for confirmation.")
    p_confirm.add_argument("--holdout", action="store_true", help="Require and run holdout verification.")
    p_confirm.set_defaults(func=cmd_confirm)

    p_status = sub.add_parser("status", help="Show compact JSON run status.")
    p_status.add_argument("--state-dir", required=True, help="State directory.")
    p_status.set_defaults(func=cmd_status)

    p_report = sub.add_parser("report", help="Render Markdown optimization report.")
    p_report.add_argument("--state-dir", required=True, help="State directory.")
    p_report.add_argument("--out", default=None, help="Optional output Markdown file path.")
    p_report.add_argument("--terminal-status", default=None, choices=["COMPLETE", "PLATEAU", "BLOCKED", "IN_PROGRESS"], help="Explicit terminal status label.")
    p_report.add_argument("--qualifier", action="append", default=[], choices=["DEGRADED", "NOT_PROVEN"], help="Optional evidence qualifier (repeatable).")
    p_report.set_defaults(func=cmd_report)

    p_friction = sub.add_parser("friction", help="Record an environment, tool, harness, or spec friction note.")
    p_friction.add_argument("--state-dir", required=True, help="State directory.")
    p_friction.add_argument("--category", default="env", choices=["env", "tool", "harness", "spec", "other"], help="Friction category (default: env).")
    p_friction.add_argument("--summary", required=True, help="Short description of the observed friction.")
    p_friction.add_argument("--attempt-id", type=int, default=None, help="Optional attempt ID where friction occurred.")
    p_friction.set_defaults(func=cmd_friction)

    p_clean = sub.add_parser("cleanup-baseline", help="Remove managed baseline git worktree.")
    p_clean.add_argument("--state-dir", required=True, help="State directory.")
    p_clean.set_defaults(func=cmd_cleanup_baseline)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except LoopError as exc:
        payload = {"ok": False, "error": exc.code, "message": exc.message}
        payload.update(exc.extra)
        emit_json(payload)
        return exc.exit_code
    except Exception as exc:
        emit_json({"ok": False, "error": "unexpected_error", "message": str(exc)})
        return EXIT_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
