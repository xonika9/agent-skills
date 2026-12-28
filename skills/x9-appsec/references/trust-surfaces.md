# Trust surfaces

Select only the sections matching the project's actual data flows, assets, and deployment. These are lenses to trace controls, not findings by themselves.

## Public forms, uploads, search, and rendered content

- Bound untrusted input and trace handler to sink: validation, output encoding, renderer-sink injections, parser/proxy/validator differentials, size/time limits, and storage/error behavior.
- Canonicalize derived file and archive-entry paths (including symlinks) against an allowed root.
- Check upload serving origin, `Content-Type`, and `Content-Disposition`.
- Keep capability URLs (unguessable share links) out of `Referer` headers, search indexes, sitemaps, and link previews.

## Accounts, roles, tenants, and admin actions

- Trace route and middleware to object query, mutation predicate, and policy: every protected operation must check identity and authority for the specific object, every referenced object, and the action—including inside mutations (no check-then-write races).
- Verify pinned token verification contracts (`alg`, issuer, audience, keys; unknown `kid` checked against cached JWKS with a refresh cooldown; roles and membership re-checked in the database rather than trusting offline JWT claims alone).
- Check keyed-hash storage and sufficient entropy for tokens/secrets, atomic refresh rotation with reuse revocation, and OAuth `state`, PKCE, `redirect_uri`, and account-linking checks.
- Verify state-changing email links act only on `POST` behind a confirming page (mail scanners prefetch `GET`) and messages to unverified addresses carry their own per-account budget.
- Check cookie flags and CSRF controls when sessions use cookies; use cross-principal dummy fixtures when testing isolation.

## APIs, webhooks, integrations, and server fetches

- Inventory endpoints (including versioned routes) and verify caller and provider signature authentication plus replay/idempotency protection.
- Confirm handlers consume validated output rather than raw payloads, with allowlisted input and response projections at every nesting depth (including error and debug bodies) to prevent mass assignment and field leaks.
- Check outbound server fetches for SSRF protections across redirects and DNS rebinding, plus CORS policy and response-size bounds.

## Background jobs, queues, and scheduled tasks

- Trace producer to consumer: a job must carry only intended authority, and untrusted payloads must not select another tenant or privileged action.
- Check payload validation, tenant scoping, idempotency across retries, and bounded retry/dead-letter behavior.

## Databases, caches, and object storage

- Trace queries, policies, migrations, backup access, and cache/object key construction so reads and writes preserve tenant and role boundaries across every copy.
- Check storage permissions and keys match intended exposure.
- Verify stored third-party credentials (customer API keys, OAuth refresh tokens, webhook secrets) are encrypted under a key outside the database, bound to their row, decrypted only at use, and never returned after save.

## Personal or sensitive data

- Inventory fields and data flows across queries, serializers, log sinks, CSP origins, real browser storage (`cookies`, `localStorage`, `sessionStorage`, `IndexedDB`) before and after consent, and user input sent to model providers.
- Verify collection, exposure, retention, deletion, export, recovery paths, provider config, and backups match stated purpose and access rules.
- Confirm every stated retention period is backed by a running scheduled deletion job (with no public trigger endpoint).

## Telemetry, analytics, crash, and trace reporting

- Verify events carry only fields needed for their stated purpose, identifiers use salted or keyed derivation (not bare hashes of account IDs) so they cannot be joined back to an account, and free-form names of private models, endpoints, or deployments are bucketed via allowlist (for example as `custom`).
- Check third-party browser tags and session replay across client-side SPA navigation (`history`, signed URLs, referrers) so private routes and URL tokens are never observed.
- Check device/version granularity and verify opt-out holds by environment variable, setting, and managed policy across desktop, browser, mobile, and relay paths.

## AI/LLM features, retrieval, and tool calls

- Enforce authority in code, never in prompts: check prompt/context assembly, retrieval tenant/ACL filters, and tool-call authorization and argument validation.
- Bind caller identity and tenant from the server session rather than tool arguments, and treat client-supplied conversation history (including `assistant` turns) as untrusted wherever it can steer tool calls.
- Gate high-impact mutations with propose-then-confirm, sanitize tool exceptions before returning them to the model, treat model output as untrusted at every sink, and enforce token and tool-loop limits.

## Payments, subscriptions, quotas, and credits

- Verify server-side price and entitlement lookup so client claims cannot set price or access.
- Check webhook signature verification, idempotency keys, atomic state transitions and ledger/state-machine reconciliation against concurrency races (TOCTOU), refund/cancellation paths, and limits on expensive actions.

## Dependencies, CI, configuration, and deployment

- Check lockfile diffs for new or changed packages (provenance, not only advisories), install-time scripts, caches and artifacts consumed by release jobs, and workflow token permissions.
- Trace CI workflow trust boundaries: base-branch triggers, composite/reusable workflows, pinned actions on privileged jobs, and externally triggerable privileged jobs that must not execute untrusted code, PR-controlled configs, or indirect `env:` taint into shell or CI-run AI agents.
- Verify config wrappers and fallback lookups fail closed on missing env vars, development-only switches (mail redirect, auth test mode) are refused in production keyed on the real production origin rather than `NODE_ENV`, and scanner suppression/ignore files (`.github/secret_scanning.yml`, SAST ignores) do not hide real issues.
- Check secret injection, TLS/headers, manifests, environment, and gateway evidence.

## Service availability

- Trace costly code paths, request/body limits, timeouts, queues, quotas, retry behavior, deployment probes, and backup/restore evidence so one request or retry cannot consume unbounded work.
- Check rate limits and abuse controls across trusted proxy hops and forwarding headers (`X-Forwarded-For`, `Host`) for both rate limits and audit logs, IPv6 subnet grouping, and shared vs. per-process limit stores across multiple instances.

## Stack-specific lenses

Apply only when the corresponding stack exists:

- **PostgreSQL / databases:** row-level security policies, definer-privilege functions or views bypassing them (`SECURITY DEFINER` without an empty `search_path`), and global default `EXECUTE` grants to `PUBLIC` on new PostgreSQL functions.
- **GraphQL / WebSockets / runtime:** GraphQL depth, complexity, batching, aliasing, and per-field authorization; WebSocket origin and authorization; container privileges; serverless shared rate limits; CDN caching; framework escape hatches.
- **Static sites:** focus on form handlers and third-party endpoints actually used; do not invent an application server.
- **Externally managed controls:** record the owner and observation status instead of inferring deployed values from source alone.
