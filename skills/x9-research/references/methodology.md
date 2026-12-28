# Research methodology

Load this guide for multi-source comparisons, contested, quantitative, or high-stakes research, external-report audits, and independent verification. For a single undisputed direct fact from its owning source, check for exceptions in that source and answer directly without a heavy ledger.

## Claim evidence

Record each material claim once with exact opened URLs, publication/effective dates (`not-stated` if absent), access dates, and relevant conditions. Normalize prices and quantities to a common period, unit, and basis, including fees.

- For straightforward comparisons, a structured row with link, date, units, and conditions is sufficient.
- For contested, high-stakes, rule, rate, or deadline claims — and formal saved research — also include a short verbatim excerpt, disconfirming searches tried, and unresolved conflicts.
- Rate confidence per load-bearing claim as `high` (current owning source, no credible dispute), `medium` (corroborated secondary or minor unresolved conflict), or `low` (single non-owning source, inference, or stale). A conclusion's confidence is capped by its weakest necessary claim.

## Evidence thresholds

- **Direct authoritative fact:** one current primary source is sufficient when it owns the fact and there is no sign of dispute. A vendor owns its stated prices, terms, specs, and official policies — NOT comparative superiority, reliability, market share, traction, or self-run benchmarks; label those self-reported and corroborate independently. Verify entity ownership/affiliation from an authoritative registry or primary disclosure rather than domains or branding. Attribute news, filings, cases, or posts to an entity or person only with a second matching identifier (domain, registration number, address, named officer, verified handle), and check former/legal names for rebrands.
- **Contested, inferential, surprising, or high-stakes claim:** require independent corroboration and an active search for disconfirming evidence. Independence means sources do not repeat the same press release, dataset, unnamed report, or upstream database.
- **High-stakes rule, eligibility, rate, or deadline:** verify against the current authoritative text, confirming issuer, jurisdiction, and that it is enacted and in force (not a bill, draft, or non-binding guidance).
- **Quantitative claims and sizing:** independently recompute derived totals, percentages, and unit/currency conversions; verify comparable denominators and timeframes (per-capita, inflation-adjusted, monthly vs annual, total cost with fees). For market sizing or estimates, state assumptions and sanity-check top-down figures against a bottom-up or independent order-of-magnitude check. Label derived numbers as derived with inputs and formula; never cite a source for a number it did not publish. Do not sum overlapping quantities; keep an explicit unknown remainder rather than forcing 100%.
- **Forecast:** separate observations from assumptions and give scenarios rather than false precision.
- **Sentiment:** describe the sample, search terms, platform bias, and what was not observed.
- **Quote or attribution:** verify against the original utterance (post, transcript, recording, filing) and surrounding context for dropped qualifiers or quote mining.
- **Choice among options:** eliminate options failing hard constraints with reasons. Report trade-offs per dimension instead of an invented blended score unless the user supplied a rubric. Name the runner-up and the condition under which it would win.

### Negative-evidence and inference boundaries

- **Not observed ≠ absent:** a page omitting a feature, fee, or condition proves omission on that page, not absence. Check primary docs/terms, or write `"not listed on [page] as of [date]"`. `"No public pricing"` is neither `"free"` nor `"expensive"`.
- **Snapshot ≠ history:** a single current visit cannot prove longitudinal claims (`"unchanged since..."`, `"no recent releases"`); those require dated changelogs, archives, filings, or prior snapshots.
- **Observed change ≠ motive:** do not attribute motives unless stated publicly by the source.
- **Allegation ≠ finding:** lawsuits, complaints, press claims, and reviews are allegations; judgments, final regulator orders, and own disclosures are findings. A settlement without admission establishes the settlement, not the underlying claim; check for later appeals or dismissals.
- **Clean absence vs failed retrieval:** report verified absence only after a completed query against the owning source (naming the search), and broaden at least once before treating a narrow zero-result filter as clean absence.

## Source conflicts and external reports

Prefer direct, current, authoritative evidence without hiding credible disagreement. Explain whether sources differ by date, jurisdiction, definition, sample, or interpretation, and lower confidence when unresolved. Synthesize multi-source findings by claim, option, or theme rather than listing source-by-source (unless comparing platforms); collapse duplicate echoes into one point and separate chronological evolution (v1 superseded by v2) from live disagreement.

When the user supplies a finished external report to fact-check (even in chat-only mode), follow [external-report verification](delivery-modes.md#process-an-external-research-report).

## Independent verification

Required for high-stakes conclusions (legal, financial, medical, irreversible), contested claims, external-report fact-checks, and formal/high-stakes saved deliverables; optional on routine low-stakes saves unless requested.

A fresh-context **Verifier** ([orchestration.md](orchestration.md)) checks load-bearing claims against the real opened sources for unsupported premises, stale facts, citation mismatches, dropped qualifiers, self-reports treated as independent proof, unjustified absence/motive claims, critical math errors, missing requested items, and credible counterevidence.

Record a brief disposition (issues found, corrections made, unresolved objections) in chat or the saved Markdown file. If fresh-context verification is unavailable while the load-bearing conclusion stays supported, note the missing check and mark `DEGRADED`.
