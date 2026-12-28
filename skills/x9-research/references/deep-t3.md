# Deep research in T3 Code

Use this adapter only for an explicit deep research **run**. It owns launch, continuation, run-local files, and handoff while ordinary [source policy](sources.md), [evidence thresholds](methodology.md#evidence-thresholds), and [model routing](orchestration.md#roles-and-model-routing) still apply. The workflow orchestrates its own fresh workers — do not start a parallel ordinary study.

## Frame the run

Put the neutral question, hard constraints, and applicable evidence thresholds in `question` (workers do not load skill references themselves). Include only criteria affecting this decision (jurisdiction, effective date, comparable billing periods, study population/status). List every separately requested decision once in `subjects` using short unique labels in the output language; the workflow checks coverage against this list.

Keep any prior shortlist or proposal in `initial` — the blind branch sees only `question`, `subjects`, and `materials` (keep prior recommendations, evaluation keys, and unrelated project instructions out of them; preserve constraints even when they favor one option). Supply `challenge` (nonempty `premise`, `next`, `wouldChange`) only if the user already specified an executable test of the proposal; otherwise omit it.

Choose one evidence boundary (never widen it silently):

- `web` — public research (put public constraints or starting URLs in `materials`). Agents must be able to open primary sources; no logged-in surfaces.
- `packet` — conclusions strictly conditional on supplied numbered records in `materials`. Workers use no retrieval tools.
- `local` — explicitly named files/code in a registered local project (supply paths and revision). Workers get read-only instructions (note: instructions do not sandbox the project).

Prefer a neutral registered T3 project for `web` and `packet` runs. Strip secrets before launch (local T3 retains prompts, replies, and run history, and the CLI passes input via process arguments — exclude secrets from title and key too).

## Start once

Requires a local T3 server with Workflows enabled, matching `t3` CLI, and Python 3 (same `T3CODE_HOME` as the server; do not alter server settings). Resolve `<skill>` to the installed skill directory. Check for an existing run by its stable key via `t3 workflow list --json` before launching, and do not overwrite an active workflow file while a run needs it.

1. **Discover `project` and `models`:**
   - `project`: use a registered T3 project ID or absolute folder path (from the host project list / `orchestrator_capabilities`, verify a folder with `t3 thread list --project <path> --json`, or register a neutral folder with `t3 project add <path>`).
   - `models`: inspect live provider `instanceId`, model slugs, and option IDs from host `orchestrator_capabilities` or an existing thread (`t3 thread configure <thread-id> --json`; e.g., Codex `reasoningEffort`, Claude `effort`). Resolve `x9_research_{collector,verifier,writer}_*` in [precedence order](orchestration.md#roles-and-model-routing), mapping aliases to catalog IDs and effort to provider options; for unconfigured routes use the current authorized selection explicitly. Preserve user exclusions; stop and report if a selected route is unavailable.
2. **Create a private JSON input file outside the project** (omit `options` when unused; `language` is `ru` or `en`; defaults `minutes: 120`, `rounds: 3`; max `10080` minutes / `30` rounds; honor lower user limits; costs are unmetered — do not promise a monetary cap):

```json
{
  "question": "<decision, constraints and criteria>",
  "subjects": ["<one label per requested decision>"],
  "initial": "<optional prior, empty if none>",
  "scope": "packet",
  "materials": "<permitted source records>",
  "project": "<local T3 project ID or absolute folder>",
  "language": "ru",
  "models": {
    "collector": {"instanceId": "<provider>", "model": "<model>", "options": [{"id": "<option>", "value": "<value>"}]},
    "verifier": {"instanceId": "<provider>", "model": "<model>"},
    "writer": {"instanceId": "<provider>", "model": "<model>"}
  }
}
```

3. **Launch via [scripts/deep.py](../scripts/deep.py):** `start` validates the JSON, auto-installs or updates [x9-research-deep.ts](../assets/x9-research-deep.ts) + [deep.html](../assets/deep.html) when missing or outdated (preserving locally edited workflow files and refusing symlinks; pass `--no-install` to skip auto-install), resolves `t3` from `PATH` or `<T3CODE_HOME>/bin`, and starts the run. (`deep.py check <input.json>` and `deep.py install` remain available separately.)

```sh
python3 <skill>/scripts/deep.py start <input.json> --key <stable-key>
t3 workflow show <run-id> --json
```

A missing CLI, disabled Workflows, or install/validation error blocks deep mode — report the cause instead of claiming the ordinary route was deep. After a lost response, check `t3 workflow list --json` and keep the same `--key` for the same request (use a new key if the question or evidence changes). Share the run ID and absolute link to `index.html` once created.

## Continuation and acceptance

- When a prior needs a test, `verifier` designs it first; `collector` tests the proposal (or investigates) in parallel with a blind `verifier` solving the neutral brief. `writer` compares findings once without tools or raw materials; `verifier` (`audit`) checks originals and owns each final decision, evidence, rival, objections, and reopening condition. Each step gets one automatic schema-repair retry on malformed/incomplete JSON before failing.
- Additional rounds run only for open decisions with a feasible new `next`, `newBasis`, and `wouldChange`. The workflow normalizes subject casing/whitespace back to canonical labels, preserves unaffected reviewed decisions, and stops on repeated tests (matching both `next` and `newBasis`, or repeating an initial challenge test).
- **Checkpoint:** set `"checkpoint": true` only when an explicit pause after the two initial searches is wanted. Continue via `t3 workflow signal '"continue"' --run <run-id> --wait continue --id <stable-signal-id>` (wait counts toward deadline). After resolving a paused/failed step, `t3 workflow resume <run-id>` retries it (terminal runs cannot resume).
- **Outputs:** recover the private output directory via `python3 <skill>/scripts/deep.py path <run-id>` (`state.json`, `report.md`, `index.html`). Copying, publishing, or updating project research requires a separate user request; keep workflow artifacts out of the ordinary OKF/editorial HTML pipeline.

At handoff, distinguish running from finished runs; verify reviewed subjects match the request and that `index.html`, `report.md`, decisive sources, and T3 outcome agree (a T3 completion can hold a failed research verdict):

- `accepted`: every requested decision resolved within constraints (does not prove global optimality).
- `limited`: some decisions resolved; name the missing fact for each open decision.
- `blocked`: no decision supported. Repeat/limit stops preserve the last reviewed outcome; report stop reason and any unreviewed journal observations separately.
- `budget` (before first review), `failed`, `stopped`, `cancelled`: provisional only — check the last T3 step for failure details.

Link the actual files and summarize the strongest rival, decisive evidence, limitations, and reopening condition.
