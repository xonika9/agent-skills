---
name: x9-trello
description: Use when the user wants to read or change Trello boards, lists, cards, or comments — «добавь карточку в Трелло», «перенеси в Done», «что на доске», «прокомментируй карточку», "add a Trello card". Not for other kanban tools (Jira, Linear, Asana) or for a board whose repository skill defines its own Trello workflow.
compatibility: Requires bash, curl, jq, and TRELLO_API_KEY and TRELLO_TOKEN in the environment or the repository-root .env.
---

# Trello

Read and change Trello through its REST API so that every write is either confirmed or explicitly unproven, and no failure creates a duplicate.

The [machine-readable onboarding contract](references/onboarding.json) lists external prerequisites.

## Credentials

Send every request through [request.sh](scripts/request.sh) (set `trello_request` to its absolute path in this skill's directory). It takes `TRELLO_API_KEY` and `TRELLO_TOKEN` from the environment or, if they are missing, from the `.env` at the current repository root, which it reads as data. It passes them to curl in an `Authorization` header via stdin, so they never appear in a URL, process arguments, or output. Never print, echo, `source`, or commit the credentials or `.env`, and never ask for them in chat. When the script reports them missing, point the user to https://trello.com/app-key and stop only the Trello requests.

## Requests

```bash
bash "$trello_request" METHOD /route [curl --data-urlencode options]
```

The script sends one request, never retries, prints the body only for HTTP 2xx, and otherwise exits nonzero with a credential-free status line. Pass every user-supplied value with `--data-urlencode`; for `GET` the script sends them as query parameters. Narrow reads with `fields=` or `jq` to what the task needs, because a full board response is large. Take board, list, and card IDs from read results; do not guess them from URL fragments.

| Operation | Route | Confirm in the JSON |
| --- | --- | --- |
| Boards | `GET /members/me/boards` | — |
| Lists, cards on a board | `GET /boards/{id}/lists`, `GET /boards/{id}/cards` | — |
| Cards in a list | `GET /lists/{id}/cards` | — |
| Comments on a card | `GET /cards/{id}/actions?filter=commentCard` | — |
| Create a card | `POST /cards` with `idList`, `name`, `desc` | new `id`, same `idList`, `name`, `desc` |
| Move a card | `PUT /cards/{id}` with `idList` | `id`, new `idList` |
| Comment | `POST /cards/{id}/actions/comments` with `text` | new `id`, `data.card.id`, `data.text` |
| Archive a card | `PUT /cards/{id}` with `closed=true` | `id`, `closed == true` |

Other operations follow the current [Trello REST API reference](https://developer.atlassian.com/cloud/trello/rest/). Permanent deletion cannot be undone; confirm the exact object with the user first and offer archiving instead.

Confirm each write with `jq -e` against the fields in the table, for example:

```bash
response=$(bash "$trello_request" PUT "/cards/$card_id" --data-urlencode "idList=$target_list") &&
  printf '%s\n' "$response" | jq -e --arg card "$card_id" --arg list "$target_list" \
    'select(.id == $card and .idList == $list) | {id, idList}'
```

## Failed or unknown writes

A write is done only when its JSON confirmation passes. An empty, malformed, or mismatched response is not success, and a network failure is not a server rejection.

After a timeout, disconnect, rate limit, or ambiguous server error, read the target before any retry: the list's cards (list, title, description) for a card, or the card's comments (text, author, time) for a comment. Reuse a matching result. If the match is ambiguous or the read fails, report the write as `NOT_PROVEN` and do not send it again.
