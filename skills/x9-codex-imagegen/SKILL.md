---
name: x9-codex-imagegen
description: Generate or edit raster images via the user's Codex subscription from outside Codex (Claude Code, OpenCode, Antigravity) — «сгенерируй картинку через Codex», «нарисуй иллюстрацию». Not for use inside Codex (native imagegen), editable diagrams, local crop/resize edits, or non-image tasks.
---

# Generate images through Codex

Codex generates images with its built-in tool under the user's ChatGPT login; no `OPENAI_API_KEY` is needed. This skill lets an agent on any model use that route: it hands Codex a brief, Codex shapes the prompt with its own `imagegen` skill, and image production is proven by a verified PNG on disk, never just Codex's reply.

The [onboarding declaration](references/onboarding.json) is the machine-readable onboarding contract.

## Brief

Codex sees nothing of the conversation, so the brief carries everything the image depends on: what to depict and what it is for, exact text to render (quoted) — or that the image must contain no text or leave clean space for text overlaid later — aspect ratio, the role of each attached image by its order (`Image 1: edit target`, `Image 2: style reference`), what must stay unchanged in an edit, a transparent background when needed, and any style or constraints the user set. Leave prompt wording to Codex.

When the user supplies a finished prompt, pass it with `--verbatim` to instruct Codex to use it unchanged. Here `final_prompt` records the supplied text.

## Generate

Single image:

```bash
python3 <skill-directory>/scripts/codex_image.py --brief "A red square on white" --out <absolute/path.png> [--image <reference.png>] [--root <dir>] [--verbatim]
```

For a long or multiline brief, use `--brief-file <brief.txt>` instead of `--brief`. Repeat `--image` in reference order.

For independent images use `python3 <skill-directory>/scripts/codex_image.py --batch <jobs.json> [--parallel 3]`. Each job needs a distinct destination. Start dependent edits after their inputs exist.

```json
[{"out":"a.png","brief":"A red square"},{"out":"b.png","brief_file":"b.txt","images":["ref.png"]}]
```

- Allow at least 15 minutes per wave or run in the background and wait. An early interruption risks duplicate generation.
- `--root` defaults to the output folder and must contain `--out`. Use `--overwrite` only for an explicitly requested replacement. Codex writes to staging and the wrapper publishes a validated PNG atomically.
- The script checks for ChatGPT login before generation. Leave account and `X9_CODEX_IMAGE_PROXY` settings to the user.

Generate only the images the user asked for. Never substitute an image drawn another way (SVG, code, a local library) for a failed generation.

## Handle the result

Read the JSON for each job in input order. See `--help` for fields. Retry only affected jobs.

- `ok` means a verified PNG and a prompt are available. `incomplete` (exit 1) means the PNG at `out` is valid but the prompt is missing. Deliver it with that caveat, without regenerating.
- In either case check provenance separately. `tool_image: true` means a fresh valid PNG was found in the thread. `null` means the store was unavailable. Reject `false` even for a valid PNG and report `log_dir`.
- Compare proportions and crop or scale a copy if needed. `fully_opaque: true` rules out transparency. Otherwise visually confirm any requested transparent background.
- When image viewing is available, check exact text, unchanged regions and other brief constraints. For content defects allow one targeted Codex retry from the original inputs. Never patch pixels or add text locally. Disclose remaining defects.

For `interrupted` or a timeout, inspect `thread_id` and any unpublished `artifact` before considering a retry. Cancellation cannot rule out completed work. For `network_error` retry only a likely transient failure within the available budget. Stop on a repeated cause. Repeated `idle_cut_suspected` suggests a route dropping quiet connections.

For `not_logged_in` request ChatGPT login. For `proxy_unreachable` report the connection issue. Correct usage errors before retrying. For a refusal, revise only within the user's intent and applicable limits. Explain any change and stop if the intent itself or the revision is refused.

## Done

Deliver each verified image with the available prompt and any adjustments or limitations. Report failed jobs with a sanitized reason and the available log path. Keep credentials and raw diagnostics private.
