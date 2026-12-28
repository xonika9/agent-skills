# Bootstrapping a new project

The result is a verified local repository passing `CI=true bun run verify` against a dedicated local PostgreSQL database, with the reference `orders` module as the pattern for new modules and the rules block in `AGENTS.md`.

## Inputs

- **Target directory:** absent, or empty except `.git`. The script refuses anything else and refuses any directory inside another Git repository before creating files, because the template expects to be a repository root.
- **Sign-in variant (A, B, C, or none yet) and SSR:** neither blocks scaffolding; ask only when needed for the step at hand.
- **Bun version (optional override):** `bootstrap.py` defaults to the detected local `bun --version` (requiring `>= 1.5` for `bun check`). Pass `--bun-version <x.y.z>` only when pinning a different release; the script warns if local and pinned versions differ.

Required on `PATH`: `python3`, `bun` (1.5+), `node` (for Vitest; check `node -v` only if Vitest/Vite errors or CI needs a specific Node LTS pin), and `git`; Docker is needed for the dev database and container builds.

## Scaffold

```bash
python3 <skill-directory>/scripts/bootstrap.py <target> [--bun-version <x.y.z>] [--name <package-name>]
```

The script copies `assets/project`, installs the newest releases older than `minimumReleaseAge` (one week), moves shared dependencies into the root catalog (failing cleanly on version conflicts), generates the initial migration and `routeTree.gen.ts`, formats generated/template files, and creates `.env` from `.env.example`. Package installs reach the public npm registry as part of the bootstrap request.

If a step fails, fix the cause and rerun the same command: `.x9-web-stack-bootstrap` verifies project identity/Bun version, preserves existing edits, skips already-declared dependencies and existing migrations, and finishes cleanly.

## Verify the local scaffold

Start the dedicated local dev/test database and generate the OpenAPI snapshot once, then run a single CI-mode verify pass:

```bash
bun run db:up
bun run --filter api test test/openapi.test.ts   # creates apps/api/openapi.json (resets local *_test DB schema)
CI=true bun run verify                           # proves lint, knip, typecheck, tests, migrations, build, and snapshot stability
```

Note that `apps/api/test/global-setup.ts` drops and recreates schemas on `TEST_DATABASE_URL` (guarded to loopback `*_test` databases only). After `CI=true bun run verify`, confirm generated artifacts (`bun.lock`, `apps/api/migrations/`, `apps/web/src/routeTree.gen.ts`, `apps/api/openapi.json`) exist and remained stable across the verify run (accounting for untracked files in a fresh repo).

If installation or verification fails, fix the cause within the scaffold. When an upstream library change breaks a template asset, fix it in the new project and report the difference rather than pinning an old version to hide it.

## Complete local scaffold

- **Closed auth default:** by default, `authenticate` in `apps/api/src/index.ts` returns `null`, so unauthenticated browser visits to `/orders` receive `401` while tests inject a test user via `test/app.ts`. That closed stub is expected for a local scaffold; wiring real sign-in is a separate product step below (unless the user asked for a working signed-in flow now, in which case wire and test the real auth path).
- **Rules block in `AGENTS.md`:** write the development-rules block per [agents-block.md](agents-block.md) (creating `AGENTS.md` and `CLAUDE.md` directly or with `x9-agent-instructions` if available). Do **not** create `docs/stack/` on bootstrap unless the user explicitly asks for persistent stack notes.

## When adding product features or shipping (Day-2)

Leave these out of bare scaffold completion unless the user asked for them now:

- **Sign-in:** replace `authenticate` in `apps/api/src/index.ts` with the chosen variant (see [library notes](library-notes.md#sign-in)), add its services to `compose.yaml`, define access boundaries, and test the real login path.
- **UI components:** initialize `shadcn/ui` in `apps/web` (Base UI) together with the first component a screen actually imports (`src/components/ui/`); `knip` flags unused components/deps, so delete unused `src/lib/utils.ts` re-exports if init generates one.
- **Replace the `orders` example:** copy `orders` as the pattern for the first real module; delete `orders`, its error codes, and client messages once a real module exists, dropping its tables via a new migration (never edit applied migrations).
- **App identity before shipping:** add a favicon and replace `__APP_NAME__` in `apps/web/index.html` (`<title>`) and `apps/api/src/app.ts` (OpenAPI `info.title`) with a human-readable title if needed.

## Done

`CI=true bun run verify` exits 0 in the new project after `apps/api/openapi.json` is generated and generated artifacts are stable; `git status` shows `bun.lock`, the initial migration, `routeTree.gen.ts`, and `openapi.json` ready to commit with no `.env`; `AGENTS.md` contains the rules block; and the final report states the Bun version, whether sign-in is pending or wired, and anything not verified.
