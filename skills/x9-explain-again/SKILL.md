---
name: x9-explain-again
description: Use only when the user explicitly says they did not understand the immediately previous substantive assistant answer in this thread, for example «не понял» or «объясни иначе/проще», even when the specific unclear fragment cannot yet be identified. Do not use for a new standalone request such as «объясни X», for explaining an article or source, for a durable visual teaching artifact, a visual scheme, or when no previous substantive answer is accessible.
---

# Explain again

Repair understanding of one fragment of the immediately previous substantive assistant answer.

## Trigger boundary

The prior substantive answer is an assistant response to the user, excluding tool output, status updates, system messages, and imported older chats.

Creating a durable visual teaching artifact belongs to `ce-explain`; creating a visual scheme belongs to `x9-diagrams`.

## Response

Identify the specific claim, conclusion, example, or step that is unclear; when the user names none because the whole answer was unclear, take its main conclusion and briefly name that focus in the opening phrase rather than asking a clarifying question first. Surface only the missing prerequisite, undefined term (keep an essential term by defining it inline once by what it does), or missing "why" before mechanics when the goal was unclear, then explain through a different method: an analogy, a concrete example, a causal breakdown, or simpler words. Include a tiny example only when it resolves the confusion, preferring the user's own case from the thread over an invented one.

If you use an analogy, pick a familiar situation that matches the actual mechanism, map it back to the real claim from the prior answer, and note in one clause where it breaks down if it could otherwise mislead; skip an analogy if it would distort the point.

Simplify wording while preserving the prior answer's facts, numbers, load-bearing conditions, warnings, and uncertainty (hedges like "may" or "usually"), and keep referenced code, commands, identifiers, and error text verbatim — do not merge distinct concepts or invent a neater cause. If re-reading shows the prior answer was wrong, contradictory, or skipped a step, say so in one clause and correct it rather than defending it. Keep one consistent name for each concept from the prior answer (or map a jargon term to a plain label once) instead of rotating synonyms. Write as to an intelligent reader missing one piece of context, avoiding dismissive filler like "simply", "just", or "obviously" («просто», «очевидно»).

Do not merely shorten or repeat the earlier wording. Do not create files, invoke `ce-explain` or `x9-diagrams` automatically, or start an autonomous loop. If the user still does not understand, narrow to the exact step or premise that stayed unclear and switch to a different method for one more bounded attempt rather than widening back to the whole answer; each new request still needs a clear referent.

## Completion

Lead with the smallest complete answer and return only the concise explanation itself — no meta-commentary about re-explaining, no framing labels ("at its core", "the key insight"), and no quizzes or "explain it back" prompts.
