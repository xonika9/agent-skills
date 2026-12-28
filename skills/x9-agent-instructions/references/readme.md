# README contract

A README serves a human deciding what the project is and how to run the normal path.

## Default content

- Purpose and current status.
- Supported setup prerequisites.
- The shortest verified setup/run example.
- Normal usage and main outputs.
- Links to canonical architecture, operations, contribution, and agent instructions when those exist.

Calibrate sections to the repository's actual type and audience instead of assuming open-source defaults: internal/private repos prioritize setup, architecture, and runbooks over badges, license, or contributing boilerplate; config repos prioritize what is here, how to extend it, and gotchas; monorepo roots act as a router to per-package READMEs; repos with a docs site keep README as a front door rather than mirroring the site. Describe current behavior in present tense and avoid changelog-speak (such as "now supports" or "new in vX").

## Existing README

Treat it as user-owned. Merge corrections and missing sections; do not replace its voice, positioning, caveats, or examples merely to fit a template. A user request for a full rewrite is sufficient authority, but still preserve factual content unless the user also changes it. When tightening an overgrown README, relocate bulky valid reference material (such as exhaustive flag tables or deep architecture) to `docs/` — or confirm it already exists there — and leave a pointer rather than silently deleting factual content.

## Duplication

Canonical facts may be summarized for human readability. Keep the command or rule in one authoritative location and link there when full detail would drift.

## Verification

Verify the requested scope. For a narrow edit, check the affected claims, links and commands against their sources. For a full README or setup change, also test the main usage path when safe, checking prerequisites and copyable examples. Use CLI help, manifests, source or write-free checks when execution needs credentials, hardware or external services. Identify what remains unverified.

Check rendering, badges, alternate README locations and registry-specific links when the change affects how readers see them.
