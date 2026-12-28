# Development rules

Each rule has a stable ID, a **principle**, the **template** form (when specific), and what **enforces** it in the template. Audits cite IDs; the `AGENTS.md` block draws from this pool ([agents-block.md](agents-block.md)). "Prose" means nothing mechanical catches a violation.

Rules tagged **(convention)** state one reasonable choice among several; on another stack they apply only when the project lacks a consistent convention of its own.

## Structure

- **S1 Public module entry.** Principle: group code by domain area; other areas import a module only through its declared public surface. Template: `index.ts` exports functions/types (never routes); relative imports inside, `#api/modules/<name>/index.ts` across. Enforced: Biome `noRestrictedImports`.
- **S2 Data ownership.** Principle: one module owns each table and every write to it; others call its functions (FK references allowed). Template: tables in module `schema.ts`; `db/schema.ts` collects them for drizzle-kit. Enforced: prose (Biome blocks cross-module `schema.ts` imports, not raw SQL).
- **S3 Dependency direction.** Principle: no import cycles; lower modules never import higher ones (move shared logic down or merge); post-commit side effects enqueue a job in the same transaction. Enforced: Biome `noImportCycles`; direction is prose.
- **S4 Explicit dependencies.** Principle: business functions receive dependencies (db, actor, logger, clock) instead of globals or the HTTP framework. Template: `fn(ctx, input)`; `createApp(deps)`. Enforced: Biome forbids `hono` outside `routes.ts`/`app.ts` and `db/client.ts` outside entry/migrate/tests.
- **S5 Transaction owner.** Principle: the initiating module opens cross-module transactions and passes `tx` down; every query inside uses `tx` (never outer `ctx.db`), and external I/O (HTTP, payments, email, LLM) stays outside open transactions. Template: `ctx.db.transaction(tx => other.fn({ ...ctx, db: tx }, ...))`. Enforced: prose.
- **S6 Closed shared code.** Principle: shared code holds infrastructure only (errors, context, pagination, column helpers, time), no domain concepts, never imports modules; move code there at its second consumer. Enforced: Biome blocks module imports from `shared/`; content is prose.
- **S7 Thin client routes.** Principle: route files bind URL, loader, and a module component; queries, mutations, components, and forms live in client modules; `src/api/` holds only client, fetch wrapper, and error messages. Enforced: Biome blocks `hono`, `api/*` outside `src/api/`, and deep cross-module imports; thinness is prose.
- **S8 Tests beside code (convention).** Principle: tests stay easy to locate alongside owned behavior and build data through the owning module's factories; end-to-end tests stay separated. Template: colocated tests + root `tests/` for E2E. Enforced: Biome restricts `testing.ts` to tests; placement is prose.

## Dependencies and supply chain

- **D1 Reproducible installs.** Principle: commit one lockfile and install strictly from it in CI; use workspace links for internal packages and declare every imported dependency in the consuming workspace manifest (no phantom hoisted deps). Exact manifest pins are a project choice, not a finding. Template: `bun.lock`, `bun ci`, `workspace:*`, `linker = "isolated"`. Enforced: CI and isolated linker.
- **D2 One toolchain version.** Principle: pin the runtime version in one place so images and CI stay aligned; upgrade only after a full CI pass. Template: `packageManager`, `oven/bun:<same>` images, `setup-bun` reading `package.json`. Enforced: prose.
- **D3 Dependencies earn their place.** Principle: add a dependency or service only for a concrete capability the platform and existing stack do not already provide. Enforced: prose.
- **D4 Release delay and scripts.** Principle: new releases wait before install, install scripts are opt-in, automated updates use cooldowns, vulnerability audits run on dependency changes/schedule without blocking unrelated merges, and auth/router/server advisories are watched. Template: `minimumReleaseAge`, minimal `trustedDependencies`, Dependabot `cooldown`, `audit.yml`. Enforced: config; advisory watching is prose.
- **D5 Ready before own.** Principle: prefer behavior already provided by an accepted core library or the platform over hand-rolled equivalents (own code needs a concrete contract, semantics, or operating-cost reason); an existing hand-written copy is never precedent for new work. Template: `shadcn/ui` on Base UI, TanStack Query/Router, Zod/`@hono/zod-openapi`, Drizzle, Hono built-in middleware. Enforced: prose and review.

## Portability and configuration

- **P1 Web-standard server code (convention).** Principle: server code uses web standards so tests can run on another runtime; runtime-specific APIs stay in the entry file or behind `src/platform/`. Template: Biome `noRestrictedGlobals` bans `Bun` outside `src/index.ts` (add a `src/platform/` override in `biome.json` if that folder is created). Enforced: Biome.
- **C1 Validated environment.** Principle: validate env settings at startup with a schema (treating `""` as unset); `.env.example` lists keys without secrets. Keep prod operator credentials outside dev `.env` and agent environments under distinct names (e.g., `PROD_DATABASE_URL`) loaded per command. Enforced: code (`env.ts`); credential isolation is prose.
- **C2 Public client settings.** Principle: everything entering the client bundle is public; secrets stay server-side. Template: `VITE_*` vars are public. Enforced: prose.
- **C3 One origin (convention).** Principle: serve client and API from one origin through a proxy. Template: Caddy proxies `/api`; Vite `server.proxy` in dev. Enforced: config.

## Contract and client

- **K1 Validate what enters.** Principle: validate requests, config, and third-party responses at runtime; keep untrusted data `unknown` until parsed (`z.infer`, `$inferSelect`/`$inferInsert`), avoiding `as` casts across boundaries (`satisfies` and `never` exhaustiveness instead). Enforced: code for routes/env; casts and third-party responses are prose.
- **K2 Typed route chain.** Principle: keep the client-consumed API type complete. Template: chain `.openapi()` and `.route()` with explicit status codes in `c.json`; otherwise `AppType` silently drops routes. Enforced: client typecheck.
- **K3 Visible contract changes (convention).** Principle: commit a generated API spec verified by tests so contract changes show in diffs. Template: `openapi.json` via `toMatchFileSnapshot` (`vitest run -u`). Enforced: test.
- **K4 Additive API changes.** Principle: evolve APIs additively; keep deprecated fields until live consumers (web tabs, workers, mobile/external clients) have rolled past them. Enforced: prose.
- **K5 One network layer.** Principle: route all client requests through one wrapper owning shared headers and 401 handling. Template: `src/api/client.ts` passing its `fetch` to `hc`. Enforced: Biome forbids `hono`, `api/*`, and global `fetch` outside `src/api/`.
- **K6 Release-safe client.** Principle: deploys must not strand open tabs on missing chunks. Template: `index.html` `no-cache`, hashed assets `immutable`, reload once on `vite:preloadError`. Enforced: config and code.
- **K7 Single state owner.** Principle: keep server data in the query cache (never copied into `useState`/`useEffect`) and URL-addressable view state (filters, pagination, sort, tab) in router search params. Template: TanStack Query + TanStack Router `validateSearch`. Enforced: prose.

## Access

- **A1 Server decides.** Principle: the server checks permission for every action and object, owns writes to product data, and denies by default. Enforced: prose.
- **A2 Scoped queries.** Principle: every data query includes the access condition (owner/tenant), returning 404 identically for missing and unauthorized objects. Enforced: prose + A4 tests.
- **A3 Explicit response fields.** Principle: serialize explicit response fields so new columns never leak. Template: per-resource `toDto`. Enforced: prose.
- **A4 Access tests.** Principle: every resource has tests attempting to reach another user's or tenant's objects. Enforced: prose (review).

## Errors

- **E1 Problem details (convention).** Principle: return RFC 9457 `application/problem+json` with stable `code`, field `errors`, and `requestId` (including unknown `/api/*` routes—never `3xx` HTML redirects or SPA `index.html` fallback). Note: bodies exceeding Bun's `maxRequestBodySize` return a bare `413` before the app runs. Enforced: code (`onError`, `notFound`, `rejectInvalid`).
- **E2 One code registry.** Principle: keep namespaced error codes (`orders.not_found`) in one registry; never change a code's meaning. Enforced: prose.
- **E3 Every code has a message.** Principle: map every error code to a client message (build fails on missing keys), surface field errors on forms, and recover from render/loader errors via a root error boundary that resets failed queries. Template: `Record<ErrorCode, string>` and `defaultErrorComponent`. Enforced: typecheck + code.
- **E4 Bounded retry.** Principle: retry only network errors and 5xx. Enforced: code (`shouldRetry`).

## Protection

- **X1 Security headers.** Principle: send security headers and an explicit CSP on HTML and API responses. Template: Caddy for client, `secureHeaders` + CSP for API. Enforced: config.
- **X2 Body limit.** Principle: enforce a framework request-body limit with the runtime cap at or above it. Enforced: code.
- **X3 Cross-origin writes.** Principle: reject state-changing cross-origin requests (including bodiless ones) in middleware. Template: `Sec-Fetch-Site`, then `Origin` in `app.ts`. Enforced: code and test.
- **X4 Sign-in rate limit.** Principle: rate-limit sign-in and other abusable routes. Enforced: prose.
- **X5 Trusted client address.** Principle: behind a proxy, read client IP only from the trusted proxy's header. Enforced: prose.

## Operations

- **O1 Structured logs.** Principle: JSON logs to stdout with `requestId`, never secrets or PII. Enforced: code for format; content is prose.
- **O2 Health route.** Principle: `/health` returns `200` only when config parsed and DB answers (`select 1`), else `503` (status only, no data rows; monitor worker lag externally via heartbeats). Enforced: code (`app.ts`) and test.
- **O3 Graceful shutdown.** Principle: on `SIGTERM`, stop accepting, drain in-flight requests within container stop timeout, close pool. Enforced: code (`index.ts`).
- **O4 Container hygiene.** Principle: pinned image tags (no `latest`/untagged), exec-form `CMD`, `init: true`, non-root user, `depends_on` with `condition: service_healthy`, proxy as sole published port, and log rotation on every service. Enforced: config.
- **O5 Post-deploy verification (live deploy check).** Principle: treat a deploy as live only after read-only probes pass against the public origin (`/health` body/status, TLS/headers, one critical read, and worker heartbeat if applicable) with a verified rollback path. Enforced: prose (applicable to deploy/live audits, not local-only repo checks).

## Database

- **B1 Versioned migrations.** Principle: change schemas only via reviewed, immutable versioned SQL migrations (`push` is local only); put data backfills before constraint tightening in dedicated migrations ordered ahead of DDL (never in app startup), and keep branch migrations newer than main. For Drizzle/PostgreSQL mechanics (`--custom`, `_journal.json`, timestamp-skip trap), see [library notes](library-notes.md#drizzle-and-postgresql). Enforced: `db:check`; review/immutability/ordering are prose.
- **B2 Fresh and upgrade paths.** Principle: tests build from scratch; CI applies base-branch migrations then branch migrations. Enforced: test setup and CI.
- **B3 Migrations before start.** Principle: run migrations as a separate single-runner step before starting new app instances. Template: Compose `migrate` service. Enforced: config.
- **B4 Schema conventions.** Principle: UUID keys (`gen_random_uuid()`, or `uuidv7()` when all DBs are PG 18+), `timestamptz`, `text` over `varchar(n)` (convention), `text` + `CHECK` over `ENUM` for evolving statuses, money as `numeric` or integer minor units, `created_at`/`updated_at`, snake_case columns, FK indexes, explicit `ON DELETE`, and DB-level constraints (`NOT NULL`, `UNIQUE`, `CHECK`, FKs). Enforced: prose.
- **B5 Online migrations (on demand).** Principle: when downtime is unacceptable, expand then contract across *all* separately deployed processes (API, workers, cron), build indexes `CONCURRENTLY` outside transactions, batch large-table backfills outside single-transaction migrators, add `CHECK`/FK constraints `NOT VALID` then `VALIDATE CONSTRAINT`, and set `lock_timeout` (see [library notes](library-notes.md#drizzle-and-postgresql)). Enforced: prose.

## Conventions

- **N1 Clock from context.** Principle: time-dependent logic reads an injected clock rather than calling system time directly. Template: `ctx.now()`. Enforced: prose.
- **N2 Names (convention).** Principle: kebab-case files, `/api/<plural>/:id`, camelCase JSON, ISO-8601 UTC timestamps. Enforced: prose.
- **T1 Server tests.** Principle: real PostgreSQL matching production major version, migrations once per run, isolated per-test data, serial or per-worker DB isolation. Enforced: Vitest config; isolation is prose.

## Verification

- **V1 One verify command.** Principle: one command runs lint, dead-code check, typecheck (bundlers do not type-check), tests, migration check, and build before merge. Template: `bun run verify`. Enforced: CI.
- **V2 Generated files.** Principle: regenerate rather than hand-edit generated artifacts (`routeTree.gen.ts`, `openapi.json`, `bun.lock`). Enforced: prose.
- **V3 Lint over prose.** Principle: configure mechanically checkable rules in the linter rather than prose; unexplained inline suppressions or exclusions violate the underlying rule and are never precedent. Enforced: this pool.
