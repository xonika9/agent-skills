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

- Run the primary setup or usage command when safe. When execution is blocked (needs credentials, hardware, or external services), validate CLI flags against `--help` or run a write-free compile/typecheck check on code snippets (such as `--noEmit` or outside the repo tree during a read-only audit) against the current API instead of relying on prose inspection alone, and label what remained unexecuted.
- Verify documented CLI flags, subcommands, environment variables, config keys, defaults, runtime/version floors, exported symbols, HTTP endpoints, and specific behavioral claims (counts, retries, timeouts, case sensitivity, automatic actions) against manifests and code rather than memory; remove or downgrade unverified status claims ("production ready", unbacked benchmarks, or "coming soon" for shipped features).
- Check copy-paste hygiene: keep copyable command blocks free of shell prompts (`$`) and interleaved output, use unmistakable placeholders (such as `<YOUR_API_KEY>`), and state all required prerequisites upfront before step 1.
- Confirm links and paths exist, check that CI badges reference an existing workflow file and the default branch and that version badges are dynamic rather than hard-coded, ensure essential setup commands appear as text (not trapped only inside screenshots or GIFs), check for diverging shadowed copies such as `.github/README.md`, and for repos publishing to a package registry (npm, PyPI, etc.), verify relative links and raw HTML will render cleanly there. Label platform-specific or untested instructions explicitly.
