---
name: x9-web-stack
description: Bootstrap a TypeScript web app (Bun, React, Hono, PostgreSQL), audit a web stack/dev rules, or add them to AGENTS.md — «создай проект на нашем стеке», «проверь стек». Excludes health audits (x9-project-health), security (x9-appsec), tests (x9-test-quality), or general AGENTS.md (x9-agent-instructions).
compatibility: Bootstrap requires python3, Bun 1.5+, node for Vitest, and git; Docker for the dev database. Audit needs read access to the project. Writing durable AGENTS.md rules needs authorized write access.
---

# Web stack

This skill owns a vetted template for TypeScript web applications — the stack, the project structure, and the development rules — and three ways to apply it. The template lives in this skill: [stack and structure](references/stack.md), [rules](references/rules.md), section-selective [library notes](references/library-notes.md), and the verified project scaffold in `assets/project`.

## Select the action

- **Bootstrap:** a new project on this stack. The request authorizes creating the project in an empty target directory, installing packages from the public registry, starting local containers, and running local checks. Follow [bootstrap](references/bootstrap.md).
- **Audit:** an existing project, on this stack or another. Read-only by default: deliver a ranked report in chat per [audit](references/audit.md) without creating or editing files unless the owner asks for tracking or agrees (read existing stack notes if present per [notes](references/notes.md)). Apply only findings the user selects; an explicit request to fix already selects them.
- **Rules block:** write or refresh the development-rules block in the project's `AGENTS.md` per [agents-block](references/agents-block.md). A request for it authorizes editing the block. Bootstrap writes it; an audit offers it when a concrete gap exists.

Infer the action from the whole request. A request to "set up" or "improve" an existing repository is an audit, not a bootstrap.

## Freshness

Versions, action tags, and library behavior change faster than this skill. Install current releases and verify version-specific details against installed packages or current docs rather than copying versions from these files.

## Boundaries

- Never overwrite a non-empty directory, migrate a framework, language, or database, run migrations against non-local databases, deploy, commit, push, or create remote repositories unless the user asked for that exact action.
- Preserve user changes.
- Keep secrets out of reports and committed files; `.env` stays untracked.

## Done

- Bootstrap: the done condition in [bootstrap](references/bootstrap.md#done) holds and the report names what was not verified.
- Audit: the report follows [audit](references/audit.md#report) (writing or updating notes only per [notes](references/notes.md) when requested or consented); after fixes, each applied finding has check output and, if tracked, its updated register status.
- Rules block: the done condition in [agents-block](references/agents-block.md#done) holds.

The [onboarding declaration](references/onboarding.json) lists external prerequisites.
