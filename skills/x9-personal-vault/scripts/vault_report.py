"""Exclusive JSON reports outside the surveyed roots."""

from __future__ import annotations

import json
import os
import tempfile
import unicodedata
from pathlib import Path


def report_path(out: Path | None, roots: list[Path]) -> Path:
    if out is None:
        out = Path(tempfile.mkdtemp(prefix="x9-vault-inspect-")) / "inspect.json"
    out = out.expanduser()
    out = out.parent.resolve() / out.name

    def key(path):
        return Path(unicodedata.normalize("NFC", str(path)).casefold())

    output = key(out)
    for root in roots:
        base = key(root.expanduser().resolve())
        if output == base or base in output.parents:
            raise ValueError(f"report file {out} is inside inspected folder {root}; pass --out outside it")
    if os.path.lexists(out):
        raise ValueError(f"--out already exists or is a symlink: {out}")
    return out


def write_report(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
