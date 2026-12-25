# x9 OKF metadata contract

The contract follows OKF v0.3, whose canonical specification is `SPEC.md` in [open-knowledge-format/open-knowledge-format](https://github.com/open-knowledge-format/open-knowledge-format). OKF requires only `type`; every other field is optional. Before changing this contract or the scripts, compare them with the current specification.

## Fields

A document is a UTF-8 Markdown file whose YAML header holds all four fields. Every one is required, so no agent has to judge which to skip.

| Field | Rule |
|---|---|
| `type` | The kind of document in a few words, such as `Тема`, `Research Note`, or `Playbook`; use the values the repository's block lists. |
| `title` | The human name, even when the file name looks descriptive. |
| `description` | One plain-text line (aim for ≤200 chars) on what the document holds and what it is for, so an agent can decide whether to open it. Start directly with substance; keep it distinct from neighbouring documents. |
| `tags` | One to five unique English kebab-case tags with at least one letter for subjects that cross folders, such as `health` or `video-ideas`. Prefer existing repository tags over minting synonyms or singular/plural variants. |

```yaml
---
type: "Тема"
title: "Обследование 2026"
description: "План и результаты осеннего обследования: анализы, врачи, выводы"
tags: ["health", "checkup"]
---
```

Write string values in double quotes: an unquoted value containing `:`, or a date-like string such as `2026-04-01`, breaks YAML parsing or loses its string type. Escape inner double quotes (`\"`) and backslashes (`\\`) when writing a header by hand, e.g. `title: "He said \"Hello\""`. Write `tags` as a YAML list (`["health", "checkup"]`): OKF reads a scalar `tags: health, checkup` as one tag.

For `description`, avoid placeholders (`TODO`, `TBD`), restating `title`, Markdown or template markers (`{{...}}`), boilerplate openers (`This document describes…`, `Этот документ описывает…`), and label prefixes (`Reference - …`, `Guide - …`):

| Avoid | Prefer |
|---|---|
| `"This document explains how to deploy the API."` | `"Production API deploy steps, required env vars, and rollback checks"` |
| `"Reference - Auth"` | `"JWT token lifetimes, refresh endpoints, and error codes for API clients"` |
| `"Обследование 2026"` *(repeats `title`)* | `"План и результаты осеннего обследования: анализы, врачи, выводы"` |

Write no other OKF field. `generated`, `timestamp`, `verified`, `status`, `stale_after`, `sources`, `usage_window`, `resource`, and `superseded_by` are not part of this contract. Retired OKF fields are deleted from a document whose content you edit anyway, or on request, unless Local keeps them. Every field this contract does not name, including a repository's own such as `state`, stays untouched unless the user asks to remove it.

## Repository rules

The Local part of a repository's block outranks this contract. It may keep a retired OKF field with its OKF meaning, such as `status` for `draft`, `stable`, and `deprecated` documents, and it may name the repository's own header fields, which this skill never touches. A repository's own field never reuses an OKF field name; OKF v0.3 reserves `x-<producer>-<name>` for extension keys that will never collide with future OKF keys. Files whose header another tool owns under OKF names, such as Compound Engineering plans with `type: feat`, are excluded from scope in `.x9-okf.json` and named in Local.

When a repository's Local keeps retired OKF lifecycle or provenance fields:

- Absent `status` reads as `stable`; unknown `status` values read as not current; `superseded_by` pairs only with `status: deprecated`.
- Never write a `verified` entry for agent-generated edits, and never infer `human:<id>` from git config or OS login without explicit confirmation from that person.
- Write provenance timestamps in RFC 3339 with an explicit UTC offset (such as `"2026-06-30T14:00:00Z"`), never offsetless datetimes.

## Files that are not documents

- `index.md` and `log.md` are reserved by OKF and have no header; only a bundle-root `index.md` may carry bundle metadata (`okf_version` as a quoted string such as `"0.3"` or `"0.2"`, plus optional `title`, `description`, `license`, and `x-*` extension keys). An `index.md` directly inside an `include` folder is that folder's bundle root. A `log.md` uses `## YYYY-MM-DD` headings (optional summary text after the date is allowed, e.g. `## 2026-05-21: Summary`), newest first.
- `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` are repository instructions and never get a header.
- `README.md` is a document only where the repository's scope includes it.

## Scope

Hidden folders, links, and the folders `raw`, `transcripts`, `summaries`, `artifacts`, `archive`, `node_modules`, `dist`, `build`, and `vendor` are outside scope. A repository sets its scope and optional local validation lists in `.x9-okf.json` at its root, which every script reads:

```json
{"include": ["docs", "research"], "exclude": ["Входящее", "Система/Шаблоны"], "include_readme": true, "keep_fields": ["status"], "types": ["Research Note", "Playbook"]}
```

- `include` limits documents to these folders, as paths from the root, including a listed hidden folder; without it the whole root is in scope. Empty or root-level entries (`""`, `"."`, `"/"`) fail closed.
- `exclude` removes folders and files: an entry without `/` excludes every folder or file of that name, such as `PLAN.md`; an entry with `/` is a path from the root. Empty or root-level entries fail closed.
- `include_readme` makes `README.md` files documents (including the root `README.md` even when `include` is set, unless excluded); they are excluded by default.
- `keep_fields` (optional) lists retired OKF fields that Local intentionally keeps, silencing their `WARN` lines in `validate_okf.py`.
- `types` (optional) lists allowed `type` values from Local; unlisted values emit a `WARN`.

Case and Unicode form are ignored when names are compared.
