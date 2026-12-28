# Avito traffic discipline

Treat one account, browser profile, and public IP as one browsing lane for the whole
parent task. Avito work is sequential even when the rest of the research is delegated:

- appoint one Avito operator; subagents may analyze captured data but must not browse
  `avito.ru` concurrently;
- keep only one Avito navigation, search, or listing load in flight. Prefer one task
  tab; extra tabs may hold queued pages, but interact with only one at a time;
- let the current page finish loading and inspect it before requesting the next page;
  shortlist from search results and reuse captured data instead of repeatedly reopening
  or refreshing listings;
- do not bulk-load listings, paginate rapidly, poll availability, or repeat searches
  and listing loads to work around throttling;
- on a transient Avito loading error, site timeout page, or soft security interstitial
  with **no** CAPTCHA where reloading is safe: keep the same page, controller, and
  profile, wait five seconds without another request, and inspect it. If that transient
  error remains, refresh the page at most twice, waiting five seconds and inspecting
  after each refresh. Continue serial browsing once the requested content is visible;
- on any literal CAPTCHA, interactive challenge, or `Продолжить`/`Continue` gate leading
  to CAPTCHA — or if a transient error persists after the two refreshes, or Avito
  returns `429` or access-denied — stop Avito requests immediately across the parent
  task, preserve collected results, and return `DEGRADED`. Do not click `Продолжить`,
  attempt to solve, wait out, or hand off the CAPTCHA, and do not switch controllers,
  profiles, agents, or IP addresses to continue;
- resume only when the user requests another check or ordinary access is already
  visibly restored. Perform that check serially through the same browser profile.
