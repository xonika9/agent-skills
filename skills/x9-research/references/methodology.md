# Research methodology

## Research firewall

Project context and user-supplied artifacts (notes, drafts, PRDs, repo docs, earlier chat assertions) define what to ask, which premises to test, and what user constraints apply — never what is externally true. Triage supplied material into user constraints, external claims that still require verification, and open questions, and keep user-provided context distinct from independently verified facts. When delegating retrieval subagents, pass only the research brief and non-identifying public constraints — no ambient project files or private user context unless a named document is explicitly the object under test.

## Claim ledger

List the claims that materially affect the conclusion. For each, record:

- claim type: direct fact, contested fact, inference, forecast, sentiment, or personal-case application;
- best source of truth;
- evidence opened in this run (for high-stakes, contested, or rule/rate/deadline claims in durable research, include a short verbatim supporting excerpt copied from the opened source alongside the URL);
- period, unit, and basis for numeric or pricing claims (currency, timeframe, per-seat vs flat, monthly vs annual, pre- vs post-fee);
- disconfirming search performed;
- freshness and confidence;
- unresolved conflict.

Rate confidence per load-bearing claim as `high` (current owning source, no credible dispute), `medium` (corroborated secondary or minor unresolved conflict), or `low` (single non-owning source, inference, or stale). A conclusion's confidence is capped by its weakest necessary claim.

## Evidence thresholds

- **Direct authoritative fact:** one current primary source may be sufficient when it directly owns the fact and there is no sign of dispute. A vendor or organization owns its stated prices, terms, specs, and official policies — not comparative superiority, reliability, market share, traction, or self-run benchmarks; label those as self-reported and corroborate them independently. Verify entity ownership or affiliation from an authoritative registry or primary disclosure rather than inferring it from domains, branding, or co-appearance. Attribute news, filings, cases, or posts to an entity or person only with a second matching identifier (domain, registration number, address, named officer, verified handle), and search former or legal names for rebrands and trade-name splits.
- **Contested, inferential, surprising, or high-stakes claim:** require independent corroboration and an active search for evidence that would overturn it.
- **High-stakes rule, eligibility, rate, or deadline:** also verify against the current authoritative text, confirming issuer, jurisdiction, and that it is enacted and in force rather than a bill, draft, or non-binding guidance.
- **Quantitative claims and sizing:** independently recompute derived totals, percentages, and unit or currency conversions, and verify that comparisons normalize the denominator and timeframe (for example per-capita, inflation-adjusted, monthly vs annual, or total cost with fees). For market sizing or derived estimates, state assumptions and sanity-check top-down figures against a bottom-up or independent order-of-magnitude check. Label derived figures as derived, with their inputs and formula; never cite a source for a number it did not publish. Do not sum overlapping or non-additive quantities, and keep an explicit unknown remainder rather than forcing totals to 100%.
- **Forecast:** separate observations from assumptions and give scenarios rather than false precision.
- **Sentiment:** describe the sample, search terms, platform bias, and what was not observed.
- **Quote or attribution:** verify against the original utterance (post, transcript, recording, filing) and its surrounding context for dropped qualifiers or quote mining.
- **Choice among options:** eliminate options that fail hard constraints, with the reason. Report trade-offs per dimension instead of an invented blended score unless the user supplied a rubric. Name the runner-up and the condition under which it would win.

Independence means sources do not merely repeat the same press release, dataset, or unnamed report, or wrap the same upstream database.

### Negative-evidence and inference boundaries

- **Not observed ≠ absent:** a page that omits a feature, fee, or condition proves omission on that page, not absence. Check primary docs or terms, or write `"not listed on [page] as of [date]"`. `"No public pricing"` is neither `"free"` nor `"expensive"`.
- **Snapshot ≠ history:** a single current page visit cannot support longitudinal claims (`"unchanged since..."`, `"no recent releases"`); those require dated changelogs, archives, filings, or prior snapshots.
- **Observed change, not motive:** separate observed facts from inferred motives and recommendations; do not attribute motives unless stated publicly by the source.
- **Allegation ≠ finding:** lawsuits, complaints, press claims, and reviews are allegations; judgments, final regulator orders, and the entity's own disclosures are findings. A settlement without admission establishes the settlement, not the underlying claim. Check for later appeals or dismissals before stating status.
- **Clean absence vs. failed retrieval:** report thin public data or verified absence as a finding only after a clean, completed query against the owning source (naming the search performed); never equate rate-limits, auth walls, timeouts, or partial fetches with `"nothing found"`. A zero result under narrow filters is not clean absence until at least one broader query also returns nothing.

## Source conflicts

Prefer direct/current/authoritative evidence, but do not hide a credible disagreement. Explain whether sources differ by date, jurisdiction, definition, sample, or interpretation. Lower confidence when the conflict cannot be resolved.

Synthesize multi-source findings by claim, option, or theme rather than listing results source-by-source (unless the user explicitly asks to compare platforms). Collapse duplicate echoes of the same underlying item into one attributed point, and separate chronological evolution (for example a superseded v1 policy replaced by v2) from unresolved disagreement.

## Broad and multi-axis research

Keep narrow or single-axis lookups in the primary session. On an unfamiliar or fast-changing topic, run one or two orientation searches before fixing the axes. When a broad question spans 3+ independent axes (such as multi-option comparisons or 15+ opened pages) and the runtime exposes subagents, optionally fan out 3–5 non-overlapping read-only tracks under the research firewall with an explicit search/tool-step budget (for example 8–12 steps), returning distilled claim digests with verbatim URLs, dates, conflicts, and negative search results rather than raw page dumps. Cancel a stalled straggler once other tracks finish; after the tracks return, revise the coverage list if findings broke a scope assumption or exposed a missing decision-relevant axis, and aim the single targeted follow-up pass at those material gaps. When subagents are unavailable, run the same tracks sequentially and persist digests incrementally for durable runs.

## Independent verification

For durable or high-stakes conclusions, give a fresh-context reviewer the claim ledger and opened sources. Ask it to find unsupported claims, stale facts, citation mismatches, paraphrase drift or dropped qualifiers compared against verbatim ledger excerpts, self-reported claims treated as independent proof, unconfirmed absence or attributed motive, plausible disconfirming evidence, coverage items missing or excluded without reason, reachable gaps left unchecked, unchecked premises, and follow-up questions the answer leaves open. The reviewer checks the real sources, not the researcher's narrative.

Record a concise disposition tied to the claim ledger: issues found, corrections made, and unresolved objections. Put it in the chat handoff for chat mode and in the Markdown work file for durable mode. If the reviewer route is unavailable but the load-bearing conclusion remains supported, record the missing check and use `DEGRADED`.

## Completion

Research is complete when the answer's load-bearing claims meet their evidence thresholds and remaining uncertainty is explicit. It is `DEGRADED` when some required evidence or an independent check was unavailable but the load-bearing conclusion remains supported. It is `BLOCKED/NOT_PROVEN` when all load-bearing sources are unavailable or the conclusion cannot be checked; no substantive answer is supplied from memory.
