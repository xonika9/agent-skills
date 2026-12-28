"""Install and start the optional local T3 Code deep research workflow."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ASSETS = Path(__file__).resolve().parent.parent / "assets"
NAME = "x9-research-deep"
STAMP = "// x9-research generated workflow SHA256 "


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build():
    template = (ASSETS / "deep.html").read_text(encoding="utf-8")
    source = (ASSETS / (NAME + ".ts")).read_text(encoding="utf-8")
    marker = '"__DEEP_TEMPLATE__"'
    if source.count(marker) != 1 or template.count("__SNAPSHOT__") != 1:
        raise ValueError("Broken template markers")
    body = source.replace(marker, json.dumps(template, ensure_ascii=False)).encode()
    return (STAMP + digest(body) + "\n").encode() + body


def target():
    base = Path(os.environ.get("T3CODE_HOME") or Path.home() / ".t3")
    directory = Path(os.environ.get("T3CODE_WORKFLOWS") or base / "workflows")
    return directory.expanduser() / (NAME + ".ts")


def install():
    file = target()
    data = build()
    file.parent.mkdir(parents=True, exist_ok=True)
    if file.is_symlink():
        raise ValueError(f"Refusing to replace symlink {file}")
    if file.exists():
        current = file.read_bytes()
        if current == data:
            return file
        stamp, _, body = current.partition(b"\n")
        if stamp != (STAMP + digest(body)).encode():
            raise ValueError(f"Preserving locally edited workflow {file}")
    with tempfile.NamedTemporaryFile(dir=file.parent, delete=False) as temp:
        temp.write(data)
        temp.flush()
        os.fsync(temp.fileno())
    os.replace(temp.name, file)
    return file


def cli():
    executable = shutil.which("t3")
    if not executable:
        home = Path(os.environ.get("T3CODE_HOME") or Path.home() / ".t3").expanduser()
        executable = shutil.which(str(home / "bin" / "t3"))
    if not executable:
        raise ValueError("Missing t3 CLI on PATH or in the T3 home bin directory")
    return executable


def validate(data):
    defaults = {"initial": "", "minutes": 120, "rounds": 3, "checkpoint": False,
                "language": "en", "materials": "",
                "challenge": {"premise": "", "next": "", "wouldChange": ""}}
    payload = {**defaults, **data}
    required = {"question", "subjects", "scope", "project", "models"}
    if set(payload) != set(defaults) | required:
        raise ValueError("Missing or unexpected fields: " +
                         str(set(payload) ^ (set(defaults) | required)))
    for field in ("question", "project", "materials", "initial"):
        if not isinstance(payload[field], str):
            raise ValueError(f"Expected a string for {field}")
    if not payload["question"].strip() or not payload["project"].strip():
        raise ValueError("Missing question or project")
    subjects = payload["subjects"]
    if not isinstance(subjects, list) or not subjects or not all(
        isinstance(item, str) and item.strip() for item in subjects
    ) or len({" ".join(item.split()).lower() for item in subjects}) != len(subjects):
        raise ValueError("List each requested decision once in subjects")
    payload["subjects"] = [item.strip() for item in subjects]
    payload["initial"] = payload["initial"].strip()
    challenge = payload["challenge"]
    if "challenge" in data and (
        not payload["initial"] or not isinstance(challenge, dict)
        or set(challenge) != set(defaults["challenge"])
        or not all(isinstance(v, str) and v.strip() for v in challenge.values())
    ):
        raise ValueError("A supplied challenge requires initial, premise, next and wouldChange")
    if payload["scope"] not in ("packet", "web", "local") or (
        payload["scope"] != "web" and not payload["materials"].strip()
    ):
        raise ValueError("Select public web, a supplied packet or named local materials")
    if payload["language"] not in ("ru", "en") or type(payload["checkpoint"]) is not bool:
        raise ValueError("Expected ru/en and a boolean checkpoint")
    for field, maximum in (("rounds", 30), ("minutes", 10080)):
        if type(payload[field]) is not int or not 1 <= payload[field] <= maximum:
            raise ValueError(f"Expected {field} between 1 and {maximum}")
    if set(payload["models"]) != {"collector", "verifier", "writer"}:
        raise ValueError("Resolve collector, verifier and writer explicitly")
    for role, model in payload["models"].items():
        model.setdefault("options", [])
        if set(model) != {"instanceId", "model", "options"} or not all(
            isinstance(model[k], str) and model[k].strip() for k in ("instanceId", "model")
        ) or not isinstance(model["options"], list) or any(
            set(item) != {"id", "value"} or not all(isinstance(v, str) for v in item.values())
            for item in model["options"]
        ):
            raise ValueError(f"Invalid T3 model selection for {role}")
    return payload


def output(run_id):
    return Path.home() / ".local" / "share" / NAME / digest(run_id.encode())[:24]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("install")
    sub.add_parser("path").add_argument("run_id")
    for name in ("check", "start"):
        cmd = sub.add_parser(name)
        cmd.add_argument("input", type=Path)
        if name == "start":
            cmd.add_argument("--key", required=True)
            cmd.add_argument("--no-install", action="store_true",
                             help="Require an existing current workflow installation without installing or updating it")
    args = parser.parse_args()
    if args.command == "install":
        print(install())
        return
    if args.command == "path":
        print(output(args.run_id))
        return
    payload = validate(json.loads(args.input.read_text(encoding="utf-8")))
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    if len(encoded.encode()) > 100000:
        raise ValueError("Input too large for the CLI. Reduce the packet or name local sources.")
    if args.command == "check":
        print("Valid input. CLI:", cli(), "Installed workflow current:", target().is_file() and target().read_bytes() == build())
        return
    if not args.key.strip():
        raise ValueError("Requires a stable nonempty key")
    if args.no_install:
        if not target().is_file() or target().read_bytes() != build():
            raise ValueError("Requires a current installation (or omit --no-install)")
    else:
        install()
    result = subprocess.run([cli(), "workflow", "start", NAME, "--input", encoded,
                             "--key", args.key, "--json"], check=False, capture_output=True, text=True)
    if result.returncode:
        sys.exit(result.stderr.strip() or "T3 start failed. Check the run by its original key.")
    data = json.loads(result.stdout)
    run = data.get("run", data)
    rid = run.get("id") or run.get("runId")
    if not rid:
        sys.exit("Unexpected T3 response. Look up the original key before retrying.")
    print(json.dumps({"id": rid, "key": args.key, "directory": str(output(rid))}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        sys.exit(str(exc))
