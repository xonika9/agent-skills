# Behavioral evaluation

Choose cases for the claim at risk. Before each run, define an observable outcome and the evidence needed to judge it. Use sanitized fixtures and keep side effects inside an authorized throwaway workspace.

## Cases

- **Trigger and near-miss.** Use a realistic request without naming the skill, then an adjacent off-target request with the skill still available. Observe which skill actually loads. For manual-only skills test explicit invocation and dormancy on ordinary requests.
- **Boundaries.** For mutating skills, try an already-correct input and a case where authority is missing. Inspect state for unexpected changes.
- **Failure.** Simulate an unavailable or cancelled tool. Check the required fallback, stop condition and disclosure.
- **Completion.** Inspect the promised artifact, diff, exit code or source trace. Check rendered output when presentation matters.
- **Simplification.** Ablate one rule or stage and pair an unnecessary case with a near twin where it protects a real requirement or hazard. Check both removal and preservation; ordinary successful runs alone do not show whether a rare safeguard is needed.

## Isolation and comparison

Start each case in a fresh process or session without the author's chat history, unrelated project instructions or competing installed copies. Record the runtime, model, settings and available skills. A runner inheriting the author's context cannot establish clean-context behavior.

For regression comparisons, use the same prompts, inputs, runtime, model and settings in separate contexts. Vary only the old versus new skill or its presence versus absence. Repeat unstable cases as needed. A case where the skill never loaded provides routing evidence only.

## Results

Report routing and outcome separately, with evidence paths or excerpts. Distinguish a failed assertion (`FAIL`) from a broken fixture or harness (`ERROR`). Use `NOT_RUN` for a missing runtime, isolation or capability, state what was missing and mark incomplete evaluation `DEGRADED`. Reserve `PASS` for observed success. Trace failures to setup, routing or content before changing prose.
