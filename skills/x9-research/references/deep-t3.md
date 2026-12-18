# Deep research in T3 Code

Use this adapter for an explicit deep run. It owns launch, continuation, run-local files and handoff. The ordinary [source policy](sources.md), [evidence thresholds](methodology.md#evidence-thresholds), [role settings and data boundary](orchestration.md#roles-and-model-routing) still apply. The workflow orchestrates its own fresh workers. Do not start a parallel ordinary study.

## Frame the run

Put the neutral question, hard constraints and applicable evidence thresholds in `question`. Workers do not load the references themselves. Include only criteria that affect this decision, such as jurisdiction and effective date, comparable billing periods, or study population and publication status. List every separately requested decision once in `subjects` using short, unique labels in the output language. Check this list against the request before launch. The workflow checks coverage against this list.

Keep the prior shortlist or proposal in `initial`. The independent search sees the neutral question, subjects and materials. Keep earlier recommendations, evaluation keys and unrelated project instructions out of them. Preserve constraints even if they favor one candidate. Only if the user already specified an executable test of the proposal and what would change the choice, supply `challenge` with nonempty `premise`, `next` (the test) and `wouldChange`. Otherwise omit it.

Choose one evidence boundary.

- `web` for public research. Put public search constraints or starting URLs in `materials`. Use it only with agents able to open primary sources. No logged-in surfaces.
- `packet` for conclusions strictly conditional on supplied records. Put the complete numbered evidence in `materials`. Workers use no retrieval tools.
- `local` for explicitly named documents or code in a registered local project. Supply paths and the relevant revision. Workers have read-only instructions. These instructions do not sandbox the project.

Use a neutral registered T3 project for web and packet work when available. Check that every configured provider may receive the material, including findings sent on to other roles. Remove secrets, personal identifiers and private search terms. Local T3 retains prompts, replies and run history. The CLI passes the brief as a process argument. Exclude sensitive data even from the run title and key. If an essential source requires access outside the chosen boundary or the user lacks an authorized provider route, name the limitation before launching. Never silently widen the boundary.

## Start once

Requires a local T3 server with Workflows enabled, the matching `t3` CLI and Python 3. Use the same T3 home as the server. Do not change server settings. Resolve `<skill>` to the installed skill directory. Check for an existing run of this request by its stable key before launching. Do not overwrite an active version while a run still needs it.

1. Use the host project list for `project` and the current host model catalog for `models`. Resolve `x9_research_{collector,verifier,writer}_*` in [precedence order](orchestration.md#roles-and-model-routing). Map aliases to the matching catalog ID and effort to the provider's option ID. For unconfigured routes, use the current authorized selection explicitly. Preserve any user model exclusions. If a selected route is unavailable, stop and report it.
2. Create a private JSON file outside the project. Replace all placeholders with actual values. Omit `options` when no options apply. Use `ru` or `en` for output. Defaults are 120 minutes and 3 review rounds. Honor lower user limits. The maximum is 7 days and 30 rounds. Allow four steps for the first round, one extra for a proposal without a supplied test and two per additional round. T3 may retry within a step. The deadline stops admission of further work, individual attempts have timeouts, and costs are unmetered. Do not promise a monetary cap or launch against one you cannot enforce.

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
    "collector": {"instanceId": "<provider>", "model": "<model>", "options": [{"id":"<option>", "value":"<value>"}]},
    "verifier": {"instanceId": "<provider>", "model": "<model>"},
    "writer": {"instanceId": "<provider>", "model": "<model>"}
  }
}
```

3. Use [deep.py](../scripts/deep.py) to validate, install the [workflow](../assets/x9-research-deep.ts) with its [page](../assets/deep.html) when missing or outdated, and start it. The installer preserves locally edited files. Installation writes a single T3 workflow without a schedule. The check prints the CLI path resolved from PATH or the T3 home bin directory. Use that executable for all `t3` commands below. A missing CLI, disabled Workflows or failed install blocks this mode. Report the cause instead of claiming the ordinary route was deep.

```sh
python3 <skill>/scripts/deep.py check <input.json>
python3 <skill>/scripts/deep.py install
python3 <skill>/scripts/deep.py start <input.json> --key <stable-key>
t3 workflow show <run-id> --json
```

T3 reloads files asynchronously. After a lost response, look up the run with `t3 workflow list --json` and retain the same key for the same request. A changed question or revised evidence needs a distinct run. Give the user the run ID and absolute link to `index.html` once it appears. The page refreshes from disk while active in a browser. Open journal entries pause refresh. A static preview may need reopening.

## Continuation and acceptance

When a prior needs a test, the verifier designs it first. The collector tests the proposal or investigates the question in parallel with a fresh verifier solving the neutral brief. Separate sessions reduce anchoring but do not prove source or model independence. The writer compares their findings once, without tools or the raw materials. The reviewer checks originals and owns each final action, its evidence, rival, objections and reopening condition.

Only an unresolved decision with a feasible new source or calculation and a stated consequence warrants another round. The collector runs that test. The reviewer updates open and affected decisions, revisiting all when dependencies are unclear. The workflow preserves other reviewed decisions. It catches repeated test text or basis after case and whitespace normalization. The reviewer judges substantive novelty.

For an explicit checkpoint only, set `"checkpoint": true`. It waits after the two initial searches. Continue the same run with `t3 workflow signal '"continue"' --run <run-id> --wait continue --id <stable-signal-id>`. This wait counts toward the time limit. Check the T3 run for tool approvals or a paused step if the page stops changing. After resolving a failed step, `t3 workflow resume <run-id>` retries that paused step. A terminal run cannot be resumed this way.

Use `python3 <skill>/scripts/deep.py path <run-id>` to recover the local output directory. Read `state.json` for the ordered observations, tests, objections and model selections, `report.md` for the latest written conclusion and `index.html` for the live view. Files are private to the local user. Publishing, copying to a project or updating existing research requires a separate user request.

At handoff distinguish a running study from a finished one. If the user asked for completion, follow the run through its final state. Match the reviewed subjects to the original request and check that the page, report, decisive sources and T3 outcome agree before reporting success. A nonempty citation alone does not prove support. A T3 completion may contain a failed research result.

- `accepted` means the review resolved every requested decision within the stated constraints. It may recommend against an action. This does not establish global optimality.
- `limited` means only some decisions are resolved. Identify the missing fact for each open decision, keeping speculative objections separate from requirements.
- `blocked` means no decision is supported. A repeat or exhausted limit preserves the last reviewed outcome. Report the stop reason separately and disclose any unreviewed observations in the journal.
- `budget` before a completed review, `failed`, `stopped` and `cancelled` leave results provisional. Check the last T3 step for failure details. Missing, duplicate or unexpected subjects invalidate the review.

Link the actual files. Summarize the strongest rival, decisive evidence, limitations and reopening condition. Keep workflow artifacts out of the ordinary OKF and editorial HTML pipeline.
