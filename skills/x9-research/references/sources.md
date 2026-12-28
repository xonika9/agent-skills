# Source and tool selection

Inspect live tools exposed by the current runtime; prefer purpose-built connectors/APIs for structured resources. Core untrusted-content, firewall, verbatim-URL, and token-stripping rules live in `SKILL.md`.

## Preferred order

1. Primary source or authoritative registry, specification, or filing.
2. Purpose-built connector, API, or CLI for structured or account-owned data.
3. Reputable independent reporting or research for context and corroboration.
4. Browser interaction (`x9-browser-session`) when a source is visual, gated, or has no usable structured route.
5. Social/community material for lived experience and sentiment, clearly labeled as such.

Open the source page rather than quoting snippets; never guess, reconstruct, or trim a specific page/post URL to a root domain. On pricing and offer pages, inspect interactive billing toggles (monthly vs annual) and expanded limit tables rather than quoting only the default landing view, and label `contact sales` or gated pricing explicitly instead of estimating.

Treat SEO roundups, affiliate pages, content farms, and AI summary sites as discovery leads only. Treat fetches returning a model summary, empty script shell, or truncated page as failed retrievals — escalate to another route or the browser, and verify figures verbatim in the retrieved text or rendered page. For a dead or moved primary URL, try a web archive, keeping capture date distinct from publication date (removal does not prove official withdrawal). When consecutive queries stop changing the evidence, change an axis instead of rephrasing: search in the language where primary evidence lives, or switch representation (marketing page → filing, changelog, docs, archive); otherwise stop and report the gap.

## Social search

Deliberately sample primary posts across queries, dates, and views, recording platform, time window, query terms, sorting method, sample limits, and observed disagreement. Sample both supporting and opposing posts on contested claims; distinguish reach/repetition from independent agreement, and exclude or label posts from the vendor, employees, affiliates, or paid placements. Corroborate load-bearing factual claims against a source that owns the fact.

### X / Twitter

Use `x9-browser-session` and the user's authenticated browser for X/Twitter research. Open-web search may locate candidate posts, but inspect original posts, threads, replies, and quote posts in X before citing them so login-gated context is visible and snippets do not stand in for the source.

Prefer targeted/advanced searches (accounts, exact phrases, date windows, language, links, exclusions) over the home feed, and disclose personalization bias when it limits the conclusion:

- compare `Latest` and `Top` when both views are available and record which ordering was sampled;
- open relevant threads in full and inspect replies and quote posts for counter-evidence;
- record author, post date, query/window, and why the account is informative; treat engagement as reach, not independent agreement.

### Reddit and forums

Use open-web discovery (`site:reddit.com <query>`) when native search is weak, then open the original thread. When HTML pages are heavy, try appending `.json` to a Reddit thread or listing URL as a lightweight first route before falling back to search or the browser (expect occasional `429`/`403` blocks and switch routes cleanly). Sample more than one community/thread for broad claims, include `controversial` and `new` alongside time-windowed `top` sorts, note dates and selection bias, and inspect disagreement rather than only the top comment.

## Academic and scientific sources

Verify scholarly claims in priority order: DOI or publisher landing page > arXiv > CrossRef / Semantic Scholar (Google Scholar is a discovery fallback, not canonical authority). Check preprint vs peer-reviewed status and errata/retractions, and verify the specific claim inside the paper body rather than relying on an abstract or secondary blog summary.

## Freshness

Capture publication/effective dates and access date; record `not-stated` with the access date when absent (never infer from URL slugs or copyright years). Re-check volatile tables, prices, versions, schedules, and policies on every substantive run.

Match query date granularity to the user's horizon using today's date (exact month+day+year for breaking events, week range for this week, month+year for recent changes, year for annual trends; skip rigid dates for evergreen primary docs). Match staleness to claim class: live prices/availability require current-run checks, active policies/versions require the current official page, laws/rules require effective dates plus amendment checks, and market/industry figures older than 12–18 months should be labeled historical rather than current fact.
