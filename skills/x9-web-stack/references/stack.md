# Stack and project structure

The template has two parts. **Core** ships in every project from day one. **On demand** is added only when its trigger appears. Library specifics live in [library notes](library-notes.md).

## Contents

- [Core](#core)
- [On demand](#on-demand)
- [Project structure](#project-structure)

## Core

| Layer | Choice | Why |
| --- | --- | --- |
| Language and runtime | TypeScript (strict); Bun for packages, scripts, and server; Bun workspaces with root catalog | One toolchain; catalog keeps shared versions identical |
| Client | React + Vite | Plain SPA served as static files |
| UI | Tailwind CSS 4 + shadcn/ui on Base UI; Lucide icons; shadcn `Toast` | Owned component source, accessible primitives |
| Routing | TanStack Router (file-based, committed `routeTree.gen.ts`) | Typed routes and search params |
| Client data | TanStack Query (server data), TanStack Form + Zod, React (local UI state) | One cache owner; shared schema style with server |
| Server | Hono on Bun | Web-standard `Request`/`Response`, portable to Node for tests |
| API contract | Zod + `@hono/zod-openapi`; Hono `hc` over `fetch` (no axios) | Types and OpenAPI from one definition |
| Database | PostgreSQL + Drizzle (latest stable line), SQL migrations, `postgres` driver | Typed SQL close to the database |
| Quality | Biome (format, lint, module boundaries) + knip (dead code) + `typecheck` (`bun check` per workspace) | Mechanical boundaries; dead code fails verify |
| Tests | Vitest on Node + Testing Library | Server tests against real PostgreSQL |
| Packaging | Docker + Compose; Caddy as sole public service terminating TLS | One origin for client and API |

### Sign-in, when the product needs it

Pick one per project. In every variant the sign-in service only establishes identity; the server verifies tokens and enforces permissions itself. Every variant needs outgoing email.

- **A. Full self-hosted Supabase.** Its PostgreSQL is the project database. Pick when other Supabase services are wanted (storage, realtime, Studio).
- **B. Own database + Better Auth.** Everything in one Compose project; users/sessions in the same DB with `httpOnly` cookie sessions. Watch Better Auth security advisories and upgrade promptly.
- **C. Own database + only `supabase/auth`.** One container on the project DB for ready sign-in flows and `supabase-js` without full Supabase. Least proven variant; see [library notes](library-notes.md#sign-in).

## On demand

| What | Trigger | With |
| --- | --- | --- |
| Server rendering (SSR) | SEO or streaming is needed | TanStack Start on the same TanStack Router and Query |
| Database backups and restore test | before first real data | scheduled `pg_dump` (pgBackRest for PITR) + file volume / off-server S3 copy + off-server `.env`/keys; restore into isolated env with recorded date/result (verifying referenced files open), `not verified` until recorded |
| Outgoing email | first email (confirmation, password reset) | `nodemailer` over external SMTP (Mailpit locally); enqueue in same DB transaction via `pg-boss` with unique delivery receipts (`event_id`, recipient), reconcile ambiguous timeouts before resending, separate transactional/bulk streams, surface dead letters |
| File storage | first upload | Docker volume behind a `storage` module (`put`, `get`, `delete`, signed link); in variant A, Supabase Storage |
| S3-compatible storage | multiple servers, direct browser uploads, large volume, or off-server copy | managed S3 (Hetzner, B2, R2); self-hosted Garage; RustFS once mature (not MinIO—archived) |
| Uptime monitoring | first live users | external monitor / Uptime Kuma outside the app's failure domain asserting `/health` body (not just status), TLS, and domain expiry; heartbeat ping per periodic `pg-boss` job (treat URL as secret); complete only after a controlled failure alerts on-call |
| Error tracking | first live deployment | Sentry SaaS or self-hosted GlitchTip |
| External service (payments, LLM) | first such service | small module (interface, real implementation, test fake) injected via `createApp` |
| Background jobs | work outliving a request, or scheduled | `pg-boss` on the same DB in a separate process; idempotent handlers; enqueue in same transaction |
| Bun-specific APIs | `Bun.*` needed outside entry file | `src/platform/` with small interfaces (plus a matching Biome override) |
| Rate limiting on costly routes | public route spends money (LLM, SMS, email) | rate-limit middleware; PostgreSQL or Valkey store across multiple instances |
| Shared secrets | second person or server | SOPS + age for secrets in Git |
| Multiple UI languages | second language | Paraglide JS |
| Search | plain filter is insufficient | PostgreSQL full-text search and `pg_trgm` |
| Complex module boundaries | Biome rules are insufficient | dependency-cruiser |
| Client runtime validation of own API | client must validate responses at runtime | `packages/contract` with shared Zod schemas |
| Editor speed | `hc` type hints slow down | prebuilt server types, one client per module |
| Upload progress | progress bar needed | `XMLHttpRequest` inside `src/api/` |
| Shared client UI state | distant subtrees + Context re-renders | Zustand with selector subscriptions |
| One image for multiple envs | staging/prod differ in client settings | client fetches settings from server at startup |
| API versions | external consumer or mobile app | `/api/v1`, deprecation marks, OpenAPI compatibility check in CI |
| End-to-end tests | flow missed by unit/server tests | Playwright in `tests/` |
| Property/model-based tests | invariants, parsers, round trips, stateful workflows | `fast-check` via `@fast-check/vitest` |
| Decision records | template departure or costly choice | `docs/decisions/NNNN-title.md` (one page); module README for non-obvious rules |
| Zero-downtime deploys | app cannot stop during migration | rule B5 in [rules](rules.md#database) |

## Project structure

`assets/project/` is the canonical instance of this layout. Key entry points and boundaries:

- **`apps/api/`** (`#api/*` imports, `./contract` export): `src/index.ts` wires real deps (`Bun.serve`, shutdown) into `createApp(deps)` in `src/app.ts`; `src/contract.ts` exports `AppType` and `ErrorCode` (the client's sole server import); `src/env.ts` parses startup config; `src/db/` owns connection, migrator, and schema barrel; `src/shared/` holds closed infrastructure only. Each domain module under `src/modules/<name>/` keeps `index.ts` (public functions/types, never routes), `routes.ts` (mounted only by `app.ts`), `schemas.ts`, `service.ts`, `queries.ts` (always access-scoped), `schema.ts`, and `testing.ts` (tests only). `test/` holds test-app factory, DB-reset global setup, and the `openapi.json` snapshot test.
- **`apps/web/`** (`#web/*` imports): `src/routes/` holds thin TanStack Router files (params, loader, module component, plus route-local `-components/`); `src/modules/<name>/` owns queries, components, and forms; `src/api/` is the sole layer importing `hono`/`api` or calling global `fetch`; `src/components/ui/` holds shadcn components only.
- **Root:** `compose.yaml` (production-shaped), `compose.dev.yaml` (publishes dev DB on loopback), `biome.json`, `knip.jsonc`, `AGENTS.md`, and `tests/` once E2E tests exist. Add `packages/`, `scripts/`, `docs/`, or client `env.ts` only when needed; extract a shared package at its second real consumer.

**Why `#api/` and `#web/` instead of `@/`:** workspaces declare distinct `package.json` `imports` prefixes rather than `tsconfig` `paths` because `apps/web` type-checks server files through `AppType`, and `tsconfig` `paths` resolve per program—a shared `@/` alias breaks server types inside the client.
