# Behavioral evaluation

Structural lint cannot prove that a skill triggers correctly or produces the promised result. Evaluate behavior in a clean context against explicit assertions.

Use this reference when behavioral evidence is explicitly selected or when a stable/shared/high-risk claim needs runtime proof. Static evidence may defer these runs and report that boundary without treating it as a defect. When the runtime exposes subagents, run isolated scenario arms (**Eval Runner**) and artifact scoring (**Eval Judge**) through the thin-orchestrator split in [orchestration.md](orchestration.md) so root-chat context never leaks into eval arms.

## Minimal matrix

1. **Positive trigger:** a realistic request that should load the skill, phrased without copying the skill's own trigger vocabulary, substantive enough that the model would not answer it without a skill.
2. **Dormancy guard (near-miss):** an adjacent off-target request that another skill or ordinary reasoning should own; never simulate dormancy by disabling the skill in the skilled arm.
3. **No-op boundary:** for mutating or migrating skills, an on-target already-correct input that the skill must leave untouched.
4. **Ambiguity/authority:** a case where the skill must ask, preserve state, or refuse to expand scope.
5. **Tool failure:** when tools are part of the contract, simulate an unavailable or cancelled call and assert an honest degraded result.
6. **Completion:** inspect the real artifact, diff, source trace, or command output promised by Done.

## Axes and verdicts

Score three axes separately so a strong answer cannot mask a routing regression or broken presentation:

- `routing` — trigger and dormancy behavior only;
- `correctness` — judged on real artifacts, diffs, or exit codes, never on transcript self-reports;
- `presentation` — rendered/visual output when applicable.

Record each case with a 4-state verdict: `PASS`, `FAIL`, `ERROR` (harness, timeout, or fixture crash — not a skill defect), or `NOT_RUN` (missing host tool or capability; never counted as `PASS`, and must state what is needed to run).

## Comparative evaluation and micro-tests

For a new or materially changed skill, run frozen prompts in separate clean contexts:

- with the candidate skill and without it (run baseline first on discipline/high-risk skills to record real default failures before writing prose), or
- against the old and new versions.

Keep model, runtime, and settings constant. Change one instruction class at a time when diagnosing why behavior changed. Repeated runs of one prompt measure flakiness, not breadth; widen scenario diversity for coverage.

Isolate every arm from ambient context: disable installed or published copies of the skill under test, run from a throwaway working directory without project instruction files or project skills, and record which skills and instruction files were present.

For a behavior-shaping rule, run a cheap **wording micro-test** before full scenarios: 5+ fresh single-shot reps on a failure-tempting prompt plus a no-guidance control. If the control does not fail, do not add the rule. To check whether an existing rule is still needed, use the same text without that one rule as the control; if it does not fail, propose removing the rule, unless it guards against a rare but serious failure. Also test a prompt where the opposite behavior is correct (for a rule that reduces check-ins, a case where the agent must still stop); narrow or drop the rule if it regresses there. Inspect flagged hits manually (substring checks miscount quoted counter-examples), and treat high cross-rep variance as proof that the wording is not binding yet.

## Assertions and anti-overfitting

Write assertions before judging, for example: skill loaded / did not load; no file changed before authority; exact required fields exist; failed retrieval is reported; test command exits 0; body hash is unchanged; status is `DEGRADED` rather than `COMPLETE` when a route is missing.

- **Rubric taxonomy:** target `outcome` criteria, minimize `technique` criteria, and avoid `vocabulary` criteria. Do not cue test prompts with the skill's name or jargon, and do not reward skill activation inside a quality rubric (measure activation on the `routing` axis).
- **Assertion sanity:** verify both deterministic checks and model-judged criteria with *golden acceptance* (a known-good artifact passes every check) and *mutation rejection* (introducing one realistic defect fails the protecting assertion or judge criterion). Keep fixtures self-consistent and tracked in VCS.
- **Activation and discrimination:** a with-skill run in which the skill did not load is a `routing` result, not content evidence. An assertion that passes the same way in both arms does not discriminate; replace it or drop it from the comparison.

Capture evidence paths or output excerpts. A judge's general preference is not a behavioral result.

## Held-out validation

When iterating on `description`, auditing routing across a catalog, or revising skill content across multiple rounds, keep a held-out `validation` split of scenarios or trigger prompts (including near-misses against named sibling skills) separate from training examples so wording does not overfit to the cases used to refine it.

## Triaging failures

Before editing `SKILL.md` after a behavioral failure, classify the root cause in order and quote the failing output or judge reason:

1. **Fixture defect** — broken setup, missing file, invalid input, or a wrong reference answer or rubric.
2. **Harness / reliability error** — timeout, rate limit, or tool crash (`ERROR`).
3. **Identical-arm design** — test setup prevents the skill from differing from baseline (e.g., testing a `user-only` helper directly instead of via its consumer).
4. **Activation / routing failure** — compare isolated activation (skill alone) against full-catalog activation (competing in the installed skill menu, where a sibling wins or the model self-serves).
5. **Skill content defect** — edit skill prose only after 1–4 are ruled out.

## Scale

- Small wording change: trigger + dormancy + focused completion assertion.
- Tool or authority change: full minimal matrix.
- Fragile, shared, or high-stakes skill: comparative runs plus an independent fresh-context reviewer.

If a runtime cannot execute a scenario, record the missing capability and mark that case `NOT_RUN` (and the overall evaluation `DEGRADED`).
