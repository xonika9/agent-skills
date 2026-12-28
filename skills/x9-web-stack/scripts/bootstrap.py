#!/usr/bin/env python3
"""Create a new project from the x9-web-stack template.

Copies assets/project into an empty target directory, substitutes the Bun
version and project name, installs the newest release of every dependency that
is older than minimumReleaseAge, moves dependencies shared by several
workspaces into the root catalog, and generates the files the first verify run
needs. If a step fails, fix the cause and rerun the same command: the marker
file lets it continue idempotently in the partly built directory.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "project"

# Every asset file. The script refuses to run when assets/project differs from
# this list, so a stray file never reaches a new project.
FILES = (
    "Caddyfile",
    "_dockerignore",
    "_env.example",
    "_github/dependabot.yml",
    "_github/workflows/audit.yml",
    "_github/workflows/ci.yml",
    "_gitignore",
    "apps/api/Dockerfile",
    "apps/api/drizzle.config.ts",
    "apps/api/package.json",
    "apps/api/src/app.test.ts",
    "apps/api/src/app.ts",
    "apps/api/src/contract.ts",
    "apps/api/src/db/client.ts",
    "apps/api/src/db/migrate.ts",
    "apps/api/src/db/schema.ts",
    "apps/api/src/env.test.ts",
    "apps/api/src/env.ts",
    "apps/api/src/index.ts",
    "apps/api/src/modules/orders/index.ts",
    "apps/api/src/modules/orders/orders.test.ts",
    "apps/api/src/modules/orders/queries.ts",
    "apps/api/src/modules/orders/routes.ts",
    "apps/api/src/modules/orders/schema.ts",
    "apps/api/src/modules/orders/schemas.ts",
    "apps/api/src/modules/orders/service.ts",
    "apps/api/src/modules/orders/testing.ts",
    "apps/api/src/shared/columns.ts",
    "apps/api/src/shared/ctx.ts",
    "apps/api/src/shared/errors.ts",
    "apps/api/src/shared/log.ts",
    "apps/api/src/shared/pagination.ts",
    "apps/api/src/shared/problem-schema.ts",
    "apps/api/test/app.ts",
    "apps/api/test/global-setup.ts",
    "apps/api/test/openapi.test.ts",
    "apps/api/tsconfig.json",
    "apps/api/vitest.config.ts",
    "apps/web/Dockerfile",
    "apps/web/index.html",
    "apps/web/package.json",
    "apps/web/src/api/client.ts",
    "apps/web/src/api/messages.ts",
    "apps/web/src/main.tsx",
    "apps/web/src/modules/orders/components/order-list.tsx",
    "apps/web/src/modules/orders/forms/new-order-form.test.tsx",
    "apps/web/src/modules/orders/forms/new-order-form.tsx",
    "apps/web/src/modules/orders/index.ts",
    "apps/web/src/modules/orders/queries.ts",
    "apps/web/src/routes/__root.tsx",
    "apps/web/src/routes/index.tsx",
    "apps/web/src/routes/orders/index.tsx",
    "apps/web/src/styles.css",
    "apps/web/src/test-setup.ts",
    "apps/web/tsconfig.json",
    "apps/web/vite.config.ts",
    "biome.json",
    "bunfig.toml",
    "compose.dev.yaml",
    "compose.yaml",
    "knip.jsonc",
    "package.json",
    "scripts/dev-db-init.sql",
    "tsconfig.base.json",
)

# Stored without a leading dot so packaging tools never drop them.
RENAMES = {"_gitignore": ".gitignore", "_dockerignore": ".dockerignore", "_env.example": ".env.example", "_github": ".github"}

DEPENDENCIES = {
    ".": {"dev": ["@biomejs/biome", "knip"]},
    "apps/api": {
        "prod": ["hono", "@hono/zod-openapi", "zod", "drizzle-orm", "postgres"],
        "dev": ["drizzle-kit", "vitest", "typescript", "@types/bun", "@types/node"],
    },
    "apps/web": {
        "prod": [
            "react",
            "react-dom",
            "@tanstack/react-router",
            "@tanstack/react-query",
            "@tanstack/react-form",
            "zod",
            "hono",
            "api@workspace:*",
        ],
        "dev": [
            "vite",
            "@vitejs/plugin-react",
            "@tanstack/router-plugin",
            "@rolldown/plugin-babel",
            "babel-plugin-react-compiler",
            "@babel/core",
            "tailwindcss",
            "@tailwindcss/vite",
            "typescript",
            "@types/react",
            "@types/react-dom",
            "vitest",
            "jsdom",
            "@testing-library/react",
            "@testing-library/jest-dom",
        ],
    },
}

MARKER = ".x9-web-stack-bootstrap"
OS_JUNK = {".DS_Store", "Thumbs.db"}

TEXT_SUFFIXES = {".json", ".ts", ".tsx", ".toml", ".yaml", ".yml", ".md", ".css", ".html", ".sql", ""}
BIOME_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".json", ".jsonc", ".css", ".yml", ".yaml"}


def run(cmd: list[str], cwd: Path) -> None:
    print("$", " ".join(cmd), f"  (in {cwd})", flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def check_assets() -> None:
    present = {
        p.relative_to(ASSETS).as_posix() for p in ASSETS.rglob("*") if p.is_file() and p.name not in OS_JUNK
    }
    expected = set(FILES)
    if present != expected:
        raise SystemExit(
            f"assets/project does not match FILES: missing {sorted(expected - present)}, "
            f"unexpected {sorted(present - expected)}"
        )


def package_name_from_spec(spec: str) -> str:
    if spec.startswith("@"):
        return "@" + spec[1:].split("@", 1)[0]
    return spec.split("@", 1)[0]


def missing_packages(manifest_path: Path, specs: list[str]) -> list[str]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    declared = set(manifest.get("dependencies", {})) | set(manifest.get("devDependencies", {}))
    return [spec for spec in specs if package_name_from_spec(spec) not in declared]


def has_migrations(target: Path) -> bool:
    migrations_dir = target / "apps/api/migrations"
    return migrations_dir.is_dir() and any(migrations_dir.glob("*.sql"))


def read_resume_identity(target: Path) -> tuple[str | None, str | None]:
    marker_path = target / MARKER
    try:
        data = json.loads(marker_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data.get("name"), data.get("bun_version")
    except (OSError, json.JSONDecodeError):
        pass
    pkg_path = target / "package.json"
    if pkg_path.is_file():
        try:
            pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
            pm = pkg.get("packageManager", "")
            bun_ver = pm.removeprefix("bun@") if isinstance(pm, str) and pm.startswith("bun@") else None
            return pkg.get("name"), bun_ver
        except (OSError, json.JSONDecodeError):
            pass
    return None, None


def copy_assets(target: Path, name: str, bun_version: str, *, preserve_existing: bool = False) -> list[Path]:
    target = target.resolve()
    destinations = []
    for rel in FILES:
        source = ASSETS / rel
        parts = [RENAMES.get(part, part) for part in source.relative_to(ASSETS).parts]
        dest = target.joinpath(*parts)
        # A resumed bootstrap must not copy or run tools through user-owned links.
        for part in (dest, *dest.parents):
            if part == target:
                break
            if part.is_symlink():
                raise SystemExit(f"refusing to bootstrap through symbolic link: {part}")
        if not dest.resolve().is_relative_to(target):
            raise SystemExit(f"refusing to write outside the project: {dest}")
        if dest.is_file() and dest.stat().st_nlink > 1:
            raise SystemExit(f"refusing to bootstrap through multiply-linked file: {dest}")
        destinations.append((source, dest))
    written: list[Path] = []
    for source, dest in destinations:
        if preserve_existing and dest.exists():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        if source.suffix in TEXT_SUFFIXES or source.name == "Dockerfile":
            text = source.read_text(encoding="utf-8")
            text = text.replace("__BUN_VERSION__", bun_version).replace("__APP_NAME__", name)
            dest.write_text(text, encoding="utf-8")
        else:
            shutil.copy2(source, dest)
        written.append(dest)
    return written


def move_shared_to_catalog(target: Path) -> list[str]:
    root_path = target / "package.json"
    root_raw = root_path.read_text(encoding="utf-8")
    root = json.loads(root_raw)
    ws_paths = ("apps/api", "apps/web")
    raw_manifests = {p: (target / p / "package.json").read_text(encoding="utf-8") for p in ws_paths}
    manifests = {p: json.loads(raw) for p, raw in raw_manifests.items()}

    def deps(manifest: dict) -> dict[str, str]:
        return {**manifest.get("dependencies", {}), **manifest.get("devDependencies", {})}

    ws_deps = {p: deps(m) for p, m in manifests.items()}
    candidates = sorted(set.intersection(*(set(d) for d in ws_deps.values())))
    catalog = dict(root["workspaces"].get("catalog", {}))
    shared: list[str] = []

    for n in candidates:
        declared = {p: ws_deps[p][n] for p in ws_paths}
        workspace_refs = {p: v for p, v in declared.items() if v.startswith("workspace:")}
        if len(workspace_refs) == len(ws_paths):
            continue
        if workspace_refs:
            details = ", ".join(f"{p}={v}" for p, v in sorted(declared.items()))
            raise SystemExit(f"catalog version conflict for {n} ({details}); nothing written")

        concrete = {p: v for p, v in declared.items() if v != "catalog:"}
        if not concrete:
            if n not in catalog:
                raise SystemExit(f"missing existing catalog version for {n}; nothing written")
        else:
            unique_versions = set(concrete.values())
            if len(unique_versions) > 1:
                details = ", ".join(f"{p}={v}" for p, v in sorted(concrete.items()))
                raise SystemExit(f"catalog version conflict for {n} ({details}); nothing written")
            version = next(iter(unique_versions))
            if n in catalog and catalog[n] != version:
                raise SystemExit(
                    f"catalog version conflict for {n} (catalog={catalog[n]}, workspace={version}); "
                    "preserve the existing entry and resolve before continuing"
                )
            catalog[n] = version
        shared.append(n)

    root["workspaces"]["catalog"] = catalog
    new_root_raw = json.dumps(root, indent=2) + "\n"
    if new_root_raw != root_raw:
        root_path.write_text(new_root_raw, encoding="utf-8")
    for path, manifest in manifests.items():
        for section in ("dependencies", "devDependencies"):
            for n in manifest.get(section, {}):
                if n in shared:
                    manifest[section][n] = "catalog:"
        new_raw = json.dumps(manifest, indent=2) + "\n"
        if new_raw != raw_manifests[path]:
            (target / path / "package.json").write_text(new_raw, encoding="utf-8")
    return shared


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="new project directory; must be absent or empty except .git")
    parser.add_argument(
        "--bun-version",
        help="Bun release to pin, e.g. 1.5.0 (defaults to detected local `bun --version`)",
    )
    parser.add_argument("--name", help="package name of the root workspace (default: directory name)")
    args = parser.parse_args()

    if args.bun_version is not None and not re.fullmatch(r"\d+\.\d+\.\d+", args.bun_version):
        parser.error("--bun-version must look like 1.5.0")
    target = args.target.resolve()
    if target.exists() and not target.is_dir():
        parser.error(f"{target} is not a directory")
    resuming = (target / MARKER).exists()
    if target.exists() and not resuming and any(p.name not in {".git", *OS_JUNK} for p in target.iterdir()):
        parser.error(f"{target} is not empty; refusing to overwrite")
    name = args.name or re.sub(r"[^a-z0-9-]+", "-", target.name.lower()).strip("-") or "app"
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", name):
        parser.error("--name must be a lowercase npm package name")

    bun, node, git = shutil.which("bun"), shutil.which("node"), shutil.which("git")
    if not bun or not node or not git:
        print("bun, node, and git must be on PATH", file=sys.stderr)
        return 2
    # The template assumes it is the repository root (.github/, Dependabot).
    existing = next(p for p in (target, *target.parents) if p.is_dir())
    parent = subprocess.run([git, "rev-parse", "--show-toplevel"], cwd=existing, capture_output=True, text=True)
    if parent.returncode == 0 and Path(parent.stdout.strip()).resolve() != target:
        print(
            f"{target} is inside the Git repository {parent.stdout.strip()}; the template expects to be a repository "
            "root (.github/, Dependabot). Choose a directory outside it. Nothing was created.",
            file=sys.stderr,
        )
        return 2
    local = subprocess.run([bun, "--version"], capture_output=True, text=True).stdout.strip()
    bun_version = args.bun_version or local
    if not re.fullmatch(r"\d+\.\d+\.\d+", bun_version):
        print(
            f"could not determine a semver Bun version from local `bun --version` ({local or 'unknown'}); "
            "pass --bun-version <x.y.z>",
            file=sys.stderr,
        )
        return 2
    for source, version in (("local", local), ("pinned", bun_version)):
        match = re.match(r"^(\d+)\.(\d+)\.", version)
        if not match or tuple(map(int, match.groups())) < (1, 5):
            print(f"bun check requires Bun 1.5+ ({source}: {version or 'unknown'})", file=sys.stderr)
            return 2
    if local != bun_version:
        print(f"warning: local bun is {local}, project pins {bun_version}", file=sys.stderr)

    if resuming:
        recorded_name, recorded_bun = read_resume_identity(target)
        if recorded_name and recorded_name != name:
            print(
                f"resume identity mismatch: existing project name is {recorded_name!r}, requested {name!r}; nothing modified",
                file=sys.stderr,
            )
            return 2
        if recorded_bun and recorded_bun != bun_version:
            print(
                f"resume Bun version mismatch: existing project pins {recorded_bun!r}, requested {bun_version!r}; nothing modified",
                file=sys.stderr,
            )
            return 2

    check_assets()
    if resuming:
        print(f"continuing the bootstrap in {target}")
    else:
        target.mkdir(parents=True, exist_ok=True)
        (target / MARKER).write_text(
            json.dumps({"name": name, "bun_version": bun_version}, indent=2) + "\n",
            encoding="utf-8",
        )
    written_files = copy_assets(target, name, bun_version, preserve_existing=resuming)
    if not (target / ".git").exists():
        run([git, "init", "-q"], target)

    touched_manifests: set[Path] = set()
    for workspace, groups in DEPENDENCIES.items():
        cwd = target / workspace
        manifest_path = cwd / "package.json"
        prod_missing = missing_packages(manifest_path, groups.get("prod", []))
        if prod_missing:
            run([bun, "add", *prod_missing], cwd)
            touched_manifests.add(manifest_path.resolve())
        dev_missing = missing_packages(manifest_path, groups.get("dev", []))
        if dev_missing:
            run([bun, "add", "-d", *dev_missing], cwd)
            touched_manifests.add(manifest_path.resolve())

    manifest_before = {
        p: (target / p).read_text(encoding="utf-8")
        for p in ("package.json", "apps/api/package.json", "apps/web/package.json")
    }
    shared = move_shared_to_catalog(target)
    print("catalog:", ", ".join(shared))
    for p, before in manifest_before.items():
        if (target / p).read_text(encoding="utf-8") != before:
            touched_manifests.add((target / p).resolve())
    run([bun, "install"], target)

    if not has_migrations(target):
        run([bun, "run", "db:generate", "--name", "init"], target / "apps/api")
    # Also generates src/routeTree.gen.ts, which typecheck needs.
    run([bun, "run", "build"], target / "apps/web")

    format_candidates = set(written_files) | touched_manifests
    biome_targets = sorted(
        p.relative_to(target).as_posix()
        for p in format_candidates
        if p.is_file() and p.suffix in BIOME_SUFFIXES
    )
    if biome_targets:
        run([str(target / "node_modules/.bin/biome"), "check", "--write", "--no-errors-on-unmatched", *biome_targets], target)

    if not (target / ".env").exists():
        shutil.copy2(target / ".env.example", target / ".env")
    (target / MARKER).unlink()
    print(f"\nCreated {target}. Next: start the dev database and run `bun run verify`.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as error:
        print(f"\nstep failed: {' '.join(error.cmd)}\nFix the cause and rerun the same command to continue.", file=sys.stderr)
        sys.exit(1)
