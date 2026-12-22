# Library notes

Facts checked on 2026-10-08 (with Better Auth, Biome, Hono, Zod, Drizzle, TanStack, Vite, Docker, and Caddy additions on 2026-12-02, knip on 2026-12-15, and Bun 1.5 and fast-check on 2026-12-21) against official documentation, package sources, or a run (`[run]`). Libraries change; when a note decides a fix or a config value, confirm it against the installed version or current documentation first, and treat a contradiction as the note being stale. Under `linker = "isolated"`, resolve the installed package from the workspace that imports it rather than assuming a flat root `node_modules/<pkg>`.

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
- `minimumReleaseAge` in `bunfig.toml` is in seconds (604800 = one week) and applies to new resolutions only. [bunfig](https://bun.com/docs/runtime/bunfig)
- Install scripts are blocked by default; setting `trustedDependencies` replaces the built-in trusted list rather than extending it. [lifecycle](https://bun.com/docs/pm/lifecycle)
- `bun ci` is the frozen-lockfile install; Bun does not freeze automatically in CI. [install](https://bun.com/docs/pm/cli/install)
- `bun audit --audit-level=high --prod`; `bun pm diff` shows new install scripts between versions. [audit](https://bun.com/docs/pm/cli/audit)
- Isolated installs are the default for new workspaces; pin `linker = "isolated"` explicitly. [isolated installs](https://bun.com/docs/pm/isolated-installs)
- `package.json` `imports` with `#api/*` resolve in Bun 1.4.2, TypeScript 7, Vitest 5, Vite 8, and drizzle-kit; a bare `#/*` prefix does not resolve in Bun 1.4.2. [run]
- [`bun check`](https://bun.com/docs/runtime/check) is built into [Bun 1.5](https://bun.com/blog/bun-v1.5) and later. It uses the TypeScript version bundled with Bun. Keep the workspace `typescript` dependency for the editor and check for version drift if diagnostics differ.
- `Server.stop()` waits for in-flight requests; `stop(true)` closes them. [Server.stop](https://bun.com/reference/bun/Server/stop)

## TypeScript 7

- `baseUrl` is an error in 7.0; `strict` on and empty `types` are defaults since 6.0, so list `types` explicitly (`["bun"]`, `["vite/client"]`). [TS 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/)
- No programmatic API until 7.1; tools that import `typescript` need it aliased to `@typescript/typescript6`. dependency-cruiser silently degrades under TS 7. [#1069](https://github.com/sverweij/dependency-cruiser/issues/1069)
- `allowImportingTsExtensions` with `noEmit` lets every tool share `.ts`-suffixed imports. [run]

## Hono and the contract

- `csrf` middleware inspects only form content types; JSON APIs with cookies need their own `Sec-Fetch-Site`/`Origin` check. [csrf](https://hono.dev/docs/middleware/builtin/csrf)
- `bodyLimit` requires `maxSize`; Bun's `maxRequestBodySize` fires first when smaller and bypasses `onError`. [body limit](https://hono.dev/docs/middleware/builtin/body-limit)
- `secureHeaders` sends no Content-Security-Policy unless configured.
- `@hono/zod-openapi`: `defaultHook` is per `OpenAPIHono` instance; route types reach `AppType` only through chained `.openapi()` calls and `.route()`. [Hono RPC](https://hono.dev/docs/guides/rpc)
- Returning `c.notFound()` from a route handler breaks Hono RPC response type inference — throw `AppError` (or return explicit `c.json(..., 404)`) instead. Standalone handlers extracted from `@hono/zod-openapi` chains are typed with `RouteHandler<typeof route, AppEnv>` (use `createFactory` only in plain Hono apps).
- Hono normalizes request header names to lowercase, so Zod `header` validation schemas must declare lowercase keys; `query` and `form` values arrive as strings and need `z.coerce.*` or explicit transforms (see `pagination.ts`).
- `hono/client` `parseResponse` throws `DetailedError` whose `detail.data` holds the parsed `application/problem+json` body. [run]
- `strict: true` is required on both sides or `hc` loses types. [Hono RPC](https://hono.dev/docs/guides/rpc)
- Zod 4: top-level format validators (`z.email()`, `z.uuid()`, `z.url()`) replace `z.string().email()`/`uuid()`/`url()`; use a single `{ error }` option instead of `required_error`/`invalid_type_error`/`message`; use `schema.extend(other.shape)` instead of `.merge()`, `z.strictObject()` instead of `.strict()`, and `code: "custom"` instead of `z.ZodIssueCode.custom`.
- From Hono v5 (ESM-only, Node >= 22.12): runtime-specific helpers (`getConnInfo`, `serveStatic`, `upgradeWebSocket`) move from `hono/<runtime>` to separate `@hono/<runtime>` packages (for example `@hono/bun`); `hono/adapter` stays in `hono`. Verify against the installed Hono version.

## Drizzle and PostgreSQL

- Stable line 0.45.x; v1 is a release candidate. The website documents v1, so check examples against the installed version: 0.x uses `relations()` while v1 uses `defineRelations()`, so do not mix APIs or infer them from an npm dist-tag.
- ORM `relations()` metadata does not create SQL foreign keys; declare `.references(() => table.col, { onDelete: ... })` separately on columns (arrow functions avoid circular-import issues).
- For data backfills before tightening a constraint, create a dedicated custom migration with `drizzle-kit generate --custom --name <name>` and confirm its order before the generated DDL migration in `migrations/meta/_journal.json`.
- `ALTER TABLE ... ADD COLUMN ... NOT NULL DEFAULT <const>` avoids a table rewrite on PostgreSQL 11+ but still acquires `ACCESS EXCLUSIVE` (`lock_timeout` still applies); a volatile default (such as `clock_timestamp()`) triggers a full table rewrite.
- PostgreSQL does not support `ADD CONSTRAINT IF NOT EXISTS` (syntax error `42601`) — idempotent custom migrations check `pg_constraint` in a `DO $$ ... $$` block. `UNIQUE` allows multiple `NULL`s by default; on PostgreSQL 15+ use `UNIQUE NULLS NOT DISTINCT` when at most one `NULL` is intended.
- Chunk large multi-row `.insert().values(rows)` calls so total bind parameters (`columns × rows`) stay safely below PostgreSQL's 65,535-parameter limit.
- The migrator takes no lock (parallel runs race, [#874](https://github.com/drizzle-team/drizzle-orm/issues/874)) and applies all pending migrations in one transaction, so `CREATE INDEX CONCURRENTLY` fails inside it ([#860](https://github.com/drizzle-team/drizzle-orm/issues/860)).
- The migrator applies only migrations whose folder timestamp is newer than the last applied one and skips older ones without error (`pg-core/dialect.js`, 0.45.3). [run]
- `PgDatabase<PostgresJsQueryResultHKT>` accepts both the root database and a transaction when `drizzle()` is called without a schema. [run]
- `uuidv7()` is built in from PostgreSQL 18. [UUID functions](https://www.postgresql.org/docs/current/functions-uuid.html)
- From PostgreSQL 18, `ON DELETE RESTRICT` violations raise SQLSTATE `23001` (`restrict_violation`) rather than `23503` (`foreign_key_violation`), while `NO ACTION` and missing-parent inserts still raise `23503`; error mapping and tests should accept both codes whenever dev and prod major versions can differ.
- The `postgres:18` image keeps data under `/var/lib/postgresql`; mount that path. [postgres image](https://hub.docker.com/_/postgres)

## Client

- TanStack Query: `ensureQueryData`, `fetchQuery`, `prefetchQuery` are deprecated; use `queryClient.query(options)`, with `staleTime: 'static'` for `ensureQueryData` behaviour; include every variable read by `queryFn` in `queryKey`. [QueryClient](https://tanstack.com/query/latest/docs/reference/QueryClient)
- TanStack Router: `tanstackRouter({ target: 'react', autoCodeSplitting: true })` before `react()`; register the router type; Zod 4 schemas go straight into `validateSearch`; with Query set `defaultPreloadStaleTime: 0` and pair `defaultErrorComponent` with `useQueryErrorResetBoundary()` and `router.invalidate()` so retries clear rejected queries; declare any search params read by a loader in `loaderDeps` so the loader re-runs and caches per param value. [data loading](https://tanstack.com/router/latest/docs/framework/react/guide/data-loading)
- TanStack Start (SSR): create a fresh `QueryClient` per request on the server (never reuse a module-scope singleton, which leaks cached user data across requests) with a non-zero `staleTime` to avoid immediate post-hydration refetch; verify auth and validate input inside `createServerFn` middleware rather than relying on route `beforeLoad`, because server functions are directly callable endpoints.
- Vite 8 bundles with Rolldown (`build.rolldownOptions`); React Compiler runs through `@rolldown/plugin-babel` with `reactCompilerPreset()` and needs `@babel/core`; with React Compiler enabled, skip manual `useMemo`, `useCallback`, and `React.memo` unless profiling proves a need. On Vite 7 → 8 upgrades and audits, migrate deprecated `esbuild` → `oxc`, `build.rollupOptions` → `build.rolldownOptions`, `optimizeDeps.esbuildOptions` → `optimizeDeps.rolldownOptions`, and `manualChunks` → Rolldown `codeSplitting`; `build.commonjsOptions` is a silent no-op in Vite 8. [migration](https://vite.dev/guide/migration), [React Compiler 1.0](https://react.dev/blog/2025/10/07/react-compiler-1)
- Vite does not type-check. [Vite features](https://vite.dev/guide/features)
- Testing Library unmounts between tests automatically only when Vitest globals are enabled; otherwise call `cleanup` in `afterEach`. [run]
- shadcn defaults to Base UI and ships its own `Toast` (July 2026); Sonner remains in the Radix branch. [Toast](https://ui.shadcn.com/docs/changelog/2026-07-toast)

## Biome

- Rules run at 2.5.15 [run]:
  - `noRestrictedImports` patterns match the import string as written, including relative paths and `#` aliases;
  - `!` negation works inside a group;
  - when several `overrides` match a file, the last one replaces the rule's whole option list, so each override restates its complete set;
  - `noImportCycles` follows `#` aliases.
- `linter.rules.recommended` is deprecated in favour of `preset: "recommended"`. Biome 2 excludes paths via `files.includes` with `!` negation (`files.ignore` was removed). [run]
- `noImportCycles` is not in the recommended set and is costly; `noFloatingPromises` is nursery, so keep it a warning. [noImportCycles](https://biomejs.dev/linter/rules/no-import-cycles/)
- Set `css.parser.tailwindDirectives: true` so Biome parses Tailwind CSS v4 at-rules (`@theme`, `@custom-variant`, `@utility`, `@apply`), including the rules `shadcn/ui` init writes into `styles.css`.

## knip

- Run knip on Node (the default `knip` binary), not `knip-bun` or `bunx --bun knip`: under Bun it fails to load `apps/api/vitest.config.ts`, which passes a `URL` to `process.loadEnvFile`. [run]
- Its Vite, Vitest, Drizzle, and TanStack Router plugins find the template's entry points without configuration; only module `index.ts` files, which have no consumer before a second module exists, are declared as entries. [run]
- `ignoreIssues` with `["exports", "types"]` hides unused parts of used `shadcn/ui` components while unused component files are still reported. [run]

## fast-check

- `fast-check` 5 is ESM-only and requires Node >= 22.12. `@fast-check/vitest` 0.6 supports Vitest 4.1+ / 5 and `fast-check` 4.10.3+ / 5, and re-exports `fc` alongside `test.prop`/`it.prop`. Under `linker = "isolated"` (rule D1), declare `fast-check` directly in the workspace manifest if importing from `"fast-check"`. [fast-check](https://fast-check.dev/), [@fast-check/vitest](https://github.com/dubzzz/fast-check/tree/main/packages/vitest#readme)
- `@fast-check/vitest` runs Vitest's `beforeEach`/`afterEach` per predicate iteration, except a cleanup function returned by `beforeEach` on the first iteration is deferred until the end of the test; clean up per-iteration state in `afterEach` or inside the predicate.
- Target pure domain logic, schemas, parsers, and state models (`fc.commands`, `fc.modelRun`/`fc.asyncModelRun`) first; when a property test hits PostgreSQL (rule T1, `fileParallelism: false`), bound `numRuns` so `bun run verify` stays fast and move high-iteration runs to a scheduled tier (`x9-test-quality` owns property-test design and run tiers). [model-based testing](https://fast-check.dev/docs/guides/model-based-testing/)

## Sign-in

- `@supabase/ssr` cookies are not `httpOnly` by default; an `httpOnly` session in variants A and C requires server-side sign-in handlers that set the cookie.
- Verify Supabase tokens with `jose` against the JWKS: algorithm allowlist (`ES256`), `iss`, `aud: "authenticated"`. [JWTs](https://supabase.com/docs/guides/auth/jwts)
- Self-hosted Supabase uses Envoy as its gateway; signing keys go in `JWT_KEYS`/`JWT_JWKS`, read by the auth service as `GOTRUE_JWT_KEYS`, which the official Compose ships commented out. [self-hosted keys](https://supabase.com/docs/guides/self-hosting/self-hosted-auth-keys)
- Variant A (full self-hosted Supabase): keep application Drizzle tables in a dedicated schema excluded from PostgREST's exposed schemas (or omit the `rest` service entirely) because all app access goes through Hono, and keep RLS enabled on exposed tables as defense in depth; verify the installed self-hosted Supabase release's default `public` grants before exposing any schema.
- Variant C: pre-create the `supabase_auth_admin` role and the `auth` schema; a `postgres` role must exist. No public end-to-end example was found. [init_postgres.sql](https://raw.githubusercontent.com/supabase/auth/master/hack/init_postgres.sql)
- Better Auth had several 2026 advisories; use a version at or above the latest fixed release. [advisories](https://github.com/better-auth/better-auth/security/advisories)
- Better Auth with Drizzle: generate its schema via the Better Auth CLI (`auth generate`), then feed it into `drizzle-kit generate` for versioned SQL migrations (B1), and re-run schema generation after adding or changing any plugin. `drizzleAdapter(db, { provider: "pg" })` takes an initialized `drizzle()` instance; Better Auth config references ORM model names rather than raw DB table names; import plugins from dedicated subpaths (for example `better-auth/plugins/two-factor`) rather than the barrel export.
- Better Auth behind Caddy (X4/X5): set `rateLimit.storage: "database"` (default `"memory"` resets on restart and breaks across instances), configure `advanced.ipAddress.ipAddressHeaders` for the real client IP (X5), set `BETTER_AUTH_URL` to the exact public origin with no trailing slash (or enable `advanced.trustedProxyHeaders: true` only if deriving `baseURL` from `X-Forwarded-Host`/`X-Forwarded-Proto`), configure `trustedOrigins` explicitly, keep `disableCSRFCheck`/`disableOriginCheck` off, generate a distinct `BETTER_AUTH_SECRET` per environment, and enable `account.encryptOAuthTokens: true` when storing OAuth provider tokens. Verify exact option names against the installed Better Auth version.

## Storage and operations

- MinIO's repository was archived on 2026-04-24; use managed S3, Garage, or RustFS once mature.
- Docker `json-file` logs grow without `max-size`/`max-file`. [compose services](https://docs.docker.com/reference/compose-file/services/)
- Validate Compose files with `docker compose config --quiet` (plain `docker compose config` prints interpolated `.env` and `env_file` secrets to stdout and tool logs). Never run `docker compose down -v` as a troubleshooting restart — it deletes named volumes including database data.
- Validate `Caddyfile` with `caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile` (during image build with `SITE_ADDRESS=:80` so TLS is not requested). When adding SSE or streaming responses (such as LLM endpoints) behind Caddy's site-wide `encode`, set `flush_interval -1` on the streaming `reverse_proxy` route so chunks are not buffered.
- Dependabot supports `package-ecosystem: bun` with `cooldown` but sends no security updates for Bun. [Dependabot](https://docs.github.com/en/code-security/dependabot)
