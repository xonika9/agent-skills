# Integrate selected branches

Give one fresh integrator (`delegate_task` with worktree isolation) the approved
IDs, reviewed branch names and exact SHAs, baseline, shard corrections,
conflicts and project checks. Use a dedicated local integration branch.
Apply [worktree preparation](worker-brief.md#worktree-preparation) for dependencies.

Verify the integration base and each selected commit against the reviewed
revision. Stop on drift or unreviewed dependencies. Integrate the exact commits
one at a time. Resolve conflicts within the approved scope and apply required
small fixes. Consolidate any deferred release notes. Inspect the combined diff
and run project verification, including applicable build, tests and isolated
end-to-end checks. Preserve partial work and report unresolved conflicts.
Commit locally within the grant.

Only after verification, clean up run-owned resources by exact identity.
Remove only clean task worktrees and branches proven merged into the integration
branch and authorized for cleanup. Preserve unselected, unmerged or changed
work and the primary checkout.

Update the ledger and final report with branch, resulting SHA, integrated IDs,
checks and cleanup. Append the adoption outcome to history. Distinguish local
integration from delivery to the default branch. Offer the owner a local
handoff, merge or publication under the main guide's authority boundaries.
