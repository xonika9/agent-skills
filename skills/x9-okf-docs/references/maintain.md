# Write and maintain documents

## Repository instructions

If the repository's instructions say it does not use OKF or exclude this skill, write no metadata and stop. Otherwise, when `AGENTS.md` already holds the block, bring it in line with [the block template](agents-block.md) as part of this task. When the instructions say nothing about OKF, propose the block and install it only after the user agrees; an explicit request to adopt OKF or to put the block into `AGENTS.md` is that agreement. Write the requested metadata either way.

## Documents

[The contract](okf-format.md) defines the header. Which documents to touch:

- **A document you create** gets the full header as you write it.
- **A document you work on anyway**, editing or extending its content, leaves this task with a valid header:
  1. Add a missing header or fill missing fields.
  2. Compare `description` against the **current** body (not the old header) and update it if scope, outcome, or audience shifted.
  3. Update `title` or `tags` if the subject changed; prefer existing repository tags (`validate_okf.py --tags`) over minting synonyms or singular/plural variants.
  4. Delete retired OKF fields unless Local keeps them, and keep every field the contract does not name (such as a repository's own `state`).
- **Every other document** stays as it is, even when its header is missing or old. A repository-wide pass happens only when the user asks; it follows [adapt](adapt.md).
- Reading a document, fixing a link, or formatting never changes its header.

Then check what you wrote (pass the repository or vault root directory as `<root-dir>`, and one or more root-relative or in-root absolute file paths after `--paths`):

```bash
python3 <skill-directory>/scripts/validate_okf.py <root-dir> --paths <path> [<path> ...]
```

## Completion

Only the documents this task worked on changed, plus `.x9-okf.json` when needed and the instruction-file changes allowed by [the block template](agents-block.md#writing-and-updating), and the check passes for those documents.
