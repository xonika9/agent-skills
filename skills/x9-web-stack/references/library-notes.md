# Library notes

**Section-selective reference:** use the table of contents below to read only sections matching tools actually installed or chosen. Libraries change quickly; before a note decides a fix or config value, confirm against the installed version or current documentation and treat any contradiction as the note being stale. Under `linker = "isolated"`, resolve the installed package from the workspace that imports it rather than assuming a flat root `node_modules/<pkg>`.

## Contents

- [Bun](#bun)
- [TypeScript 7](#typescript-7)
- [Hono and the contract](#hono-and-the-contract)
- [Drizzle and PostgreSQL](#drizzle-and-postgresql)
- [Client](#client)
- [Biome](#biome)
- [knip](#knip)
- [fast-check](#fast-check)
- [Sign-in](#sign-in)
- [Storage and operations](#storage-and-operations)

## Bun

- Version pinned in `packageManager`; `oven-sh/setup-bun` reads it with `bun-version-file: package.json`. Whether Bun itself enforces the field is unconfirmed.
- `minimumReleaseAge` in `bunfig.toml` is in seconds (`604800` = one week) and applies to new resolutions only. [bunfig](https://bun.com/docs/runtime/bunfig)
- Install scripts are blocked by default; setting `trustedDependencies` replaces the built-in trusted list rather than extending it. [lifecycle](https://bun.com/docs/pm/lifecycle)
- `bun ci` is the frozen-lockfile install; Bun does not freeze automatically in CI. [install](https://bun.com/docs/pm/cli/install)
- `bun audit --audit-level=high --prod`; `bun pm diff` shows new install scripts between versions. [audit](https://bun.com/docs/pm/cli/audit)
- Isolated installs are the default for new workspaces; pin `linker = "isolated"` explicitly. [isolated installs](https://bun.com/docs/pm/isolated-installs)
- `package.json` `imports` with `#api/*` resolve in Bun 1.4.2+, TypeScript 7, Vitest 5, Vite 8, and drizzle-kit; a bare `#/*` prefix does not resolve in Bun 1.4.2.
- [`bun check`](https://bun.com/docs/runtime/check) is built into [Bun 1.5](https://bun.com/blog/bun-v1.5) and later and uses Bun's bundled TypeScript; keep the workspace `typescript` dependency for the editor and check for version drift if diagnostics differ.
- `Server.stop()` waits for in-flight requests; `stop(true)` closes them. [Server.stop](https://bun.com/reference/bun/Server/stop)

## TypeScript 7

- `baseUrl` is an error in 7.0; `strict` on and empty `types` are defaults since 6.0, so list `types` explicitly (`["bun"]`, `["vite/client"]`). [TS 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/)
- No programmatic API until 7.1; tools importing `typescript` need it aliased to `@typescript/typescript6`. `dependency-cruiser` silently degrades under TS 7. [#1069](https://github.com/sverweij/dependency-cruiser/issues/1069)
- `allowImportingTsExtensions` with `noEmit` lets every tool share `.ts`-suffixed imports.

## Hono and the contract

- `csrf` middleware inspects only form content types; JSON APIs with cookies need their own `Sec-Fetch-Site`/`Origin` check. [csrf](https://hono.dev/docs/middleware/builtin/csrf)
- `bodyLimit` requires `maxSize`; Bun's `maxRequestBodySize` fires first when smaller and bypasses `onError`. [body limit](https://hono.dev/docs/middleware/builtin/body-limit)
- `secureHeaders` sends no Content-Security-Policy unless configured.
- `@hono/zod-openapi`: `defaultHook` is per `OpenAPIHono` instance; route types reach `AppType` only through chained `.openapi()` calls and `.route()`. [Hono RPC](https://hono.dev/docs/guides/rpc)
- Returning `c.notFound()` from a route handler breaks Hono RPC response type inference — throw `AppError` (or return explicit `c.json(..., 404)`) instead. Standalone handlers extracted from `@hono/zod-openapi` chains use `RouteHandler<typeof route, AppEnv>` (`createFactory` is for plain Hono).
- Hono lowercases request header names, so Zod `header` schemas must declare lowercase keys; `query` and `form` values arrive as strings and need `z.coerce.*` or explicit transforms.
- `hono/client` `parseResponse` throws `DetailedError` whose `detail.data` holds the parsed `application/problem+json` body.
- `strict: true` is required on both sides or `hc` loses types. [Hono RPC](https://hono.dev/docs/guides/rpc)
- Zod 4: top-level format validators (`z.email()`, `z.uuid()`, `z.url()`) replace `z.string().email()`/`uuid()`/`url()`; use `{ error }` instead of `required_error`/`invalid_type_error`/`message`; use `schema.extend(other.shape)` instead of `.merge()`, `z.strictObject()` instead of `.strict()`, and `code: "custom"` instead of `z.ZodIssueCode.custom`.
- Hono v5+ (ESM-only, Node >= 22.12): runtime-specific helpers (`getConnInfo`, `serveStatic`, `upgradeWebSocket`) move from `hono/<runtime>` to `@hono/<runtime>` (e.g., `@hono/bun`); `hono/adapter` stays in `hono`. Verify against the installed version.

## Drizzle and PostgreSQL

- Drizzle 0.x uses `relations()` while v1 uses `defineRelations()` — check examples against the installed version (the website documents v1) and never mix APIs.
- ORM `relations()` metadata does not create SQL foreign keys; declare `.references(() => table.col, { onDelete: ... })` on columns (arrow functions avoid circular imports).
- For data backfills before tightening a constraint, create a dedicated custom migration with `drizzle-kit generate --custom --name <name>` and confirm its order before the generated DDL migration in `migrations/meta/_journal.json` (fits small tables; large tables need out-of-band batched backfills per rule B5).
- `ALTER TABLE ... ADD COLUMN ... NOT NULL DEFAULT <const>` avoids a table rewrite on PostgreSQL 11+ but still acquires `ACCESS EXCLUSIVE` (`lock_timeout` applies); volatile defaults (e.g., `clock_timestamp()`) trigger a full table rewrite.
- PostgreSQL lacks `ADD CONSTRAINT IF NOT EXISTS` (syntax error `42601`) — idempotent custom migrations check `pg_constraint` in a `DO $$ ... $$` block. `UNIQUE` allows multiple `NULL`s by default; on PG 15+ use `UNIQUE NULLS NOT DISTINCT` when at most one `NULL` is intended.
- Chunk large multi-row `.insert().values(rows)` calls so `columns × rows` stays safely below PostgreSQL's 65,535-parameter limit.
- Drizzle's migrator takes no lock (parallel runs race, [#874](https://github.com/drizzle-team/drizzle-orm/issues/874)) and applies all pending migrations in one transaction, so `CREATE INDEX CONCURRENTLY` fails inside it ([#860](https://github.com/drizzle-team/drizzle-orm/issues/860)).
- Drizzle's migrator applies only migrations whose folder timestamp is newer than the last applied one and silently skips older ones (`pg-core/dialect.js`).
- `PgDatabase<PostgresJsQueryResultHKT>` accepts both the root DB and a transaction when `drizzle()` is called without a schema.
- `uuidv7()` is built in from PostgreSQL 18. [UUID functions](https://www.postgresql.org/docs/current/functions-uuid.html)
- From PostgreSQL 18, `ON DELETE RESTRICT` violations raise SQLSTATE `23001` (`restrict_violation`) rather than `23503` (`foreign_key_violation`), while `NO ACTION` and missing-parent inserts still raise `23503`; accept both when dev and prod major versions can differ.
- The `postgres:18` image stores data under `/var/lib/postgresql`; mount that path. [postgres image](https://hub.docker.com/_/postgres)

## Client

- TanStack Query: `ensureQueryData`, `fetchQuery`, `prefetchQuery` are deprecated; use `queryClient.query(options)` (with `staleTime: 'static'` for `ensureQueryData` behavior) and include every variable read by `queryFn` in `queryKey`. [QueryClient](https://tanstack.com/query/latest/docs/reference/QueryClient)
- TanStack Router: put `tanstackRouter({ target: 'react', autoCodeSplitting: true })` before `react()`; register the router type; pass Zod 4 schemas directly into `validateSearch`; with Query set `defaultPreloadStaleTime: 0` and pair `defaultErrorComponent` with `useQueryErrorResetBoundary()` + `router.invalidate()`; declare loader-read search params in `loaderDeps`. [data loading](https://tanstack.com/router/latest/docs/framework/react/guide/data-loading)
- TanStack Start (SSR): create a fresh `QueryClient` per request on the server (never a module-scope singleton, which leaks user data across requests) with non-zero `staleTime`; enforce auth and input validation inside `createServerFn` middleware rather than relying on route `beforeLoad`, because server functions are directly callable endpoints.
- Vite 8 (Rolldown): React Compiler runs via `@rolldown/plugin-babel` with `reactCompilerPreset()` and needs `@babel/core`; with React Compiler enabled, skip manual `useMemo`/`useCallback`/`React.memo` unless profiling proves a need. On Vite 7 → 8 upgrades, migrate `esbuild` → `oxc`, `build.rollupOptions` → `build.rolldownOptions`, `optimizeDeps.esbuildOptions` → `optimizeDeps.rolldownOptions`, and `manualChunks` → Rolldown `codeSplitting`; `build.commonjsOptions` is a silent no-op in Vite 8. [migration](https://vite.dev/guide/migration), [React Compiler 1.0](https://react.dev/blog/2025/10/07/react-compiler-1)
- Vite does not type-check. [Vite features](https://vite.dev/guide/features)
- Testing Library auto-unmounts between tests only when Vitest globals are enabled; otherwise call `cleanup` in `afterEach`.
- shadcn defaults to Base UI and ships its own `Toast`; Sonner remains in the Radix branch. [Toast](https://ui.shadcn.com/docs/changelog/2026-07-toast)

## Biome

- `noRestrictedImports` patterns match the import string as written (including relative paths and `#` aliases); `!` negation works inside a group; when several `overrides` match a file, the last one replaces the rule's whole option list, so each override restates its complete set; `noImportCycles` follows `#` aliases.
- `linter.rules.recommended` is deprecated in favor of `preset: "recommended"`. Biome 2 excludes paths via `files.includes` with `!` negation (`files.ignore` was removed).
- `noImportCycles` is outside the recommended set and costly; `noFloatingPromises` is nursery (keep as warning). [noImportCycles](https://biomejs.dev/linter/rules/no-import-cycles/)
- Set `css.parser.tailwindDirectives: true` so Biome parses Tailwind CSS v4 at-rules (`@theme`, `@custom-variant`, `@utility`, `@apply`).

## knip

- Run knip on Node (the default `knip` binary), not `knip-bun` or `bunx --bun knip`: under Bun it fails to load `apps/api/vitest.config.ts`, which passes a `URL` to `process.loadEnvFile`.
- Its Vite, Vitest, Drizzle, and TanStack Router plugins detect template entry points automatically; only module `index.ts` files (no consumer before a second module exists) are listed as entries.
- `ignoreIssues` with `["exports", "types"]` hides unused parts of used `shadcn/ui` components while unused component files are still reported.

## fast-check

- `fast-check` 5 is ESM-only (Node >= 22.12). `@fast-check/vitest` 0.6 supports Vitest 4.1+ / 5 and re-exports `fc` alongside `test.prop`/`it.prop`. Under `linker = "isolated"` (D1), declare `fast-check` directly in the workspace manifest if importing from `"fast-check"`. [fast-check](https://fast-check.dev/), [@fast-check/vitest](https://github.com/dubzzz/fast-check/tree/main/packages/vitest#readme)
- `@fast-check/vitest` runs `beforeEach`/`afterEach` per predicate iteration, except a cleanup returned by `beforeEach` on the first iteration is deferred until test end; clean up per-iteration state in `afterEach` or inside the predicate.
- Target pure logic, schemas, parsers, and state models (`fc.commands`, `fc.modelRun`/`fc.asyncModelRun`) first; when hitting PostgreSQL (T1, `fileParallelism: false`), bound `numRuns` in `verify` and move high-iteration runs to a scheduled tier. [model-based testing](https://fast-check.dev/docs/guides/model-based-testing/)

## Sign-in

- `@supabase/ssr` cookies are not `httpOnly` by default; `httpOnly` sessions in variants A/C require server-side sign-in handlers setting the cookie.
- Verify Supabase tokens with `jose` against JWKS: algorithm allowlist (`ES256`), `iss`, `aud: "authenticated"`. [JWTs](https://supabase.com/docs/guides/auth/jwts)
- Self-hosted Supabase uses Envoy; signing keys go in `JWT_KEYS`/`JWT_JWKS` (read as `GOTRUE_JWT_KEYS`, shipped commented out in official Compose). [self-hosted keys](https://supabase.com/docs/guides/self-hosting/self-hosted-auth-keys)
- Variant A (full self-hosted Supabase): keep app Drizzle tables in a dedicated schema excluded from PostgREST's exposed schemas (or omit `rest`), keep RLS enabled on exposed tables as defense in depth, and check default `public` grants on the installed release.
- Variant C: pre-create `supabase_auth_admin` role and `auth` schema; a `postgres` role must exist. [init_postgres.sql](https://raw.githubusercontent.com/supabase/auth/master/hack/init_postgres.sql)
- Better Auth: stay on the latest fixed release ([advisories](https://github.com/better-auth/better-auth/security/advisories)). Generate schema via Better Auth CLI (`auth generate`) → feed into `drizzle-kit generate` for SQL migrations (re-run after adding/changing plugins). `drizzleAdapter(db, { provider: "pg" })` takes an initialized `drizzle()` instance; config references ORM model names; import plugins from subpaths (e.g., `better-auth/plugins/two-factor`).
- Better Auth behind Caddy (X4/X5): set `rateLimit.storage: "database"` (default `"memory"` breaks across restarts/instances), configure `advanced.ipAddress.ipAddressHeaders` for client IP, set `BETTER_AUTH_URL` to exact public origin without trailing slash (or enable `advanced.trustedProxyHeaders: true` only when deriving from trusted proxy headers), configure `trustedOrigins`, keep `disableCSRFCheck`/`disableOriginCheck` off, use distinct `BETTER_AUTH_SECRET` per env, and enable `account.encryptOAuthTokens: true` when storing OAuth tokens. Verify exact option names against the installed version.

## Storage and operations

- MinIO's repository is archived; use managed S3, Garage, or RustFS once mature.
- Docker `json-file` logs grow unbounded without `max-size`/`max-file`. [compose services](https://docs.docker.com/reference/compose-file/services/)
- Validate Compose files with `docker compose config --quiet` (plain `docker compose config` prints interpolated `.env`/`env_file` secrets to stdout). Never run `docker compose down -v` as a troubleshooting restart — it deletes named volumes including DB data.
- Validate `Caddyfile` with `caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile` (during image build with `SITE_ADDRESS=:80`). For SSE/streaming routes (e.g., LLM endpoints) behind Caddy's site-wide `encode`, set `flush_interval -1` on the streaming `reverse_proxy` so chunks are not buffered.
- Dependabot supports `package-ecosystem: bun` with `cooldown` but sends no security updates for Bun. [Dependabot](https://docs.github.com/en/code-security/dependabot)
