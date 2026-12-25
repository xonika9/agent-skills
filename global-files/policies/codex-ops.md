---
when: "Creating a user-owned task/top-level thread or worktree, managing $CODEX_HOME/evidence or $CODEX_HOME/worktrees task storage, or delegating to native Codex subagents"
runtimes: [codex]
---

# Codex task creation, storage hygiene, and native subagent delegation

### User-owned task creation

- Give each requested task or top-level conversation a distinct title. When the tool documents safe retries, supply a stable request key on the first call and reuse it on retry (for example, `clientRequestId` with `t3_thread_launch`).
- If creation may have succeeded and a safe retry is unavailable, list existing tasks and read candidates as needed to match by title, project, prompt, and creation time. Reuse the matching task; create a replacement only after confirming no match exists.
- If duplicate tasks are discovered, identify a canonical task and preserve any unique work. Report the duplicates; stop or archive them only when that cleanup is explicitly authorized.

### Local storage hygiene

- Keep `$CODEX_HOME/evidence` and manually created worktrees under `$CODEX_HOME/worktrees` as bounded task storage. Leave Codex-managed worktrees to the app's cleanup lifecycle.
- Report the size and disposition of task data created there or materially expanded by the task. Remove disposable task outputs only when authorized; otherwise ask whether to keep or remove them. Preserve user changes and evidence needed to resume or audit the work.

### Subagent delegation

The named controls below apply only to native Codex subagents; use the current orchestrator's equivalent controls and completion delivery for orchestrator-owned children.

- Subject to the shared delegation restrictions, inherit the primary session's model and reasoning effort for substantive delegated work; do not configure a lower-cost subagent default. An explicit user or applicable skill model choice takes precedence within those restrictions.
- Use `fork_turns: "none"` by default. Include recent conversation context only when the subagent's task cannot be made self-contained.
- Have each worker complete its assignment, including focused verification and evidence collection. Workers message the owner early only when the owner needs to act before the result. Otherwise, deliver consolidated findings to the owner or parent in the final response.
- Finish independent work before waiting on active direct children. Use the native wait's long default unless a deadline requires a shorter wait, and handle completions or actionable messages before waiting again. After one timeout, check status once and keep waiting if the child is active and shows no signs of failure. After a second consecutive timeout or a deadline, investigate. Interrupt, replace, or duplicate a worker only with evidence of failure.
