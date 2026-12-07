---
name: x9-loop-engineering
description: Use when designing a repeated agent loop, manager/orchestrator skill, multi-agent workflow, evaluator/optimizer cycle, or long-running autonomous process, including turning a recurring manual workflow into one reusable skill — «спроектируй агентный цикл», «оберни ручной процесс в скилл», «сделай скилл-оркестратор», «спроектируй multi-agent workflow», "design an agent loop", "design a graph-structured workflow". Do not use for auditing ordinary Agent Skills, one-off delegation, simple linear scripts, ordinary project planning, adding multiple agents without a demonstrated coordination need, running an iterative local/staging optimization loop (x9-optimize), or running a live production metric campaign (x9-metric-loop).
---

# Loop engineering

Design loops as bounded decision systems, not repeated prompts.

## Qualify the loop

Build a loop only when the work recurs, one cycle's observations can change the next cycle's action, its state can live in durable artifacts, and coordination or repeated verification is a meaningful part of the cost. If the task is one-off, no cycle's result feeds the next, state is only conversational, or human judgment dominates the work, recommend a scheduled one-shot, bounded delegation, or linear workflow instead of adding loop machinery.

Distinguish finite-goal loops (servo), which converge to a terminal status, from ongoing maintenance loops (regulator), which hold a codebase or state invariant over time and emit a per-cycle status (including `NO_OP` when drift stays within the dead-band). Running an optimization loop on a repeatable local or staging metric belongs to `x9-optimize`, and live production metric campaigns across deploys belong to `x9-metric-loop`, rather than designing a generic loop here.

## Qualify the topology

Default to the smallest topology that can satisfy the contract:

- one agent when one context, toolset, and authority boundary are sufficient;
- a linear workflow when order matters but no branching or independent ownership is needed;
- a static graph when work has stable parallel branches, specialist ownership, joins, or independent gates;
- a dynamic graph only when evidence discovered at runtime can legitimately create, cancel, merge, or reorder work.

Add a node only when it provides distinct context, tools, authority, evidence, or parallel capacity. Do not create agents merely to simulate job titles, add agreeable reviewers, or make the workflow look multi-agent.

## Invariants

Every production loop needs:

- an explicit outcome, decision contract, and authority for each load-bearing decision;
- the smallest sufficient topology, with a demonstrated responsibility for every added stage or node;
- a boundary contract and receiving-side acceptance check for every handoff that can change downstream work;
- explicit ownership for every shared state field and contended resource that exists;
- durable state sufficient to resume without reconstructing hidden context when work must survive interruption, never assuming commit authority, Git availability, or conversation memory;
- an observable completion condition plus a bounded non-convergence condition;
- evidence proportional to the consequence, independent when self-certification would be unsafe;
- a human gate before irreversible or externally consequential actions unless standing authority explicitly covers them, with explicit interactive versus headless behavior;
- an honest terminal status such as `COMPLETE`, `DEGRADED`, `NOT_PROVEN`, or `BLOCKED`, with any non-blocking residuals written to a consumer-visible durable artifact before emitting `COMPLETE` or `DEGRADED`.

## Design method

1. For resumable or mutating work, start and resume by reconciling the durable contract, current artifacts or Git state, live owner state, and current evidence. Before the first mutation, record an immutable run baseline (such as starting revision and pre-existing uncommitted paths); never re-derive it from current state on resume. Adopt valid completed or partial work instead of redispatching it merely because the orchestrator restarted.
2. For graph-shaped multi-node work, read [references/topology.md](references/topology.md), draw the declared graph, and define its nodes, edges, joins, gates, and terminal states. For a linear workflow, define only the ordered stage boundaries, gates, and terminal states unless graph mechanics change a decision.
3. Pair machine-verifiable completion criteria with explicit negative boundary conditions (what the executor must not delete, weaken, or mutate), keep the loop's acceptance criteria and verifier outside executor write authority (or verify the diff against weakened or deleted checks when hard write isolation is unavailable), and prefer external reconciliation over self-authored assertions when an independent source of truth exists.
4. Select only the patterns that address demonstrated failure modes. Read [references/principles.md](references/principles.md) as a pattern catalog, not a mandatory checklist.
5. Validate representative success and failure scenarios in proportion to the selected topology, adding stale-dependency, duplicate-delivery, crash/resume, lifecycle, and budget-exhaustion scenarios only when those mechanisms exist. For recurring or unattended workflows, run a non-destructive preflight and graduate automation in stages: standalone manual run, then single orchestrated run, then scheduled execution.
6. When the requested deliverable is a reusable Agent Skill, hand one validated workflow contract to `x9-skill-creator`. This skill owns topology, boundary contracts, workflow state, authority, checkpoints, budgets, and recovery; `x9-skill-creator` owns triggering, package structure, progressive disclosure, runtime adapters, and skill validation. Do not maintain two independent designs.

Use [references/harvesting.md](references/harvesting.md) only after real runs exist: record significant candidate lessons, promote them only after representative repeated evidence, and prune obsolete scaffolding after model or runtime upgrades.

## Done

- The delivered workflow contract identifies the qualified outcome, selected topology,
  applicable invariants, terminal statuses, and evidence for consequential decisions.
- Validation records at least one representative success and one applicable failure
  scenario as executed or unverified.
- When packaging was requested, the resulting Agent Skill preserves this workflow
  contract as its single design and passes `x9-skill-creator` checks.
