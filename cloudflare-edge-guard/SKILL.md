---
name: cloudflare-edge-guard
description: Block scanner, scraper and bad-bot traffic at the Cloudflare edge before a Worker or origin runs, on a fleet of Free-plan zones. Merges scattered WAF custom rules into three standard rules, adds one auth rate-limit rule, turns on HTTPS-only and TLS 1.2, with a backup, a canary and a restore. Lists who each rule can block by mistake. Use when someone asks to "block .env / wp-login scanners", "challenge high-risk countries", "rate limit login", "cut Cloudflare cost from bots", or "apply WAF rules to all our zones".
---

# Cloudflare edge guard

A request that the WAF blocks or challenges never starts a Worker. It costs no Worker
request, no CPU time and no D1 read. So the cheapest bot is the one the edge stops.

This skill applies one standard rule set to every zone in an account. It is written for
the Free plan, where the limits are tight. The script is `scripts/edge_guard.py`.

## Free-plan limits that shape the design

- **5 custom rules per zone.** Agents that add one rule per incident fill the 5 slots
  fast. Then a new protection does not fit. The script merges rules by action into 3
  standard rules and keeps up to 2 slots for site-specific rules.
- **1 rate-limit rule per zone.** The period is 10 seconds only. Block lasts 10 seconds.
  A challenge action is allowed, but on Free it throttles and you cannot set a duration. The counter is per IP and per data center. You cannot get
  "5 per minute". "1 per 10 seconds" is the closest average, but it blocks a user who
  submits a form twice. The script uses 3 per 10 seconds and blocks for 10 seconds.
- **No custom block response.** A block shows the Cloudflare 403 page.
- **No ASN, bot score or JA3 in analytics.** GraphQL refuses `clientAsn` on a Free zone.
  You can still use `ip.src.asnum` in a rule expression.
- **The Cloudflare docs list only path and verified-bot fields for Free rate limits.** In
  practice the API accepted `http.request.method` on Free zones in December 2026. Eight GETs
  to `/login` passed and the fourth POST got 429. Test it on your canary. The script falls
  back to a path-only rule if the API refuses it.
- **`regex matches` is not available.** Use `contains`, `starts_with`, `ends_with` and `in`.
- **An expression has a size limit.** Keep each rule under about 4,000 characters. The
  script prints each length with `show`.

## The rule set

| # | Action | What it matches |
|---|---|---|
| 1 | Block | Scanner paths (`/.env`, `/.git/`, `/wp-admin/`, `/wp-content/`, `/phpmyadmin/`, `/cgi-bin/`, `/actuator/`, and paths that end in `.php`, `.sql`, `.bak`, `.log`, `.asp`, `.aspx`, `.jsp`, `.cgi` and more), `TRACE`/`TRACK`/`CONNECT`, and an empty `User-Agent` on page paths |
| 2 | Block | Scanner and scraper user agents (`sqlmap`, `nuclei`, `zgrab`, `masscan`, `censys`, `semrushbot`, `mj12bot`, `bytespider` and more), a known fake browser UA, every request from AS199457 (a hosting network; all paths, APIs included), and generic HTTP clients (`python-requests`, `go-http-client`, `okhttp`) on page paths. Verified bots are exempt, except the "Search Engine Optimization" category: Cloudflare verifies DataForSeoBot, SemrushBot and MJ12bot, so without that exception the rule names them and lets them through |
| 3 | Managed Challenge | Countries `CN RU KP IR SG HK` and hosting ASNs AS214483 and AS62610 that sent scrapers, on page paths only. Verified bots are exempt. Plus the optional `EDGE_GUARD_EXTRA_CHALLENGE` paths |
| RL | Block 10 s | More than 3 `POST` requests in 10 s from one IP to `/login`, `/register`, `/signup`, `/sign-in`, `/forgot-password`, `/reset-password`, `/magic-link`, `/otp`, `/api/auth/*`, `/auth/*` |
| Zone | Setting | Always Use HTTPS `on`, minimum TLS `1.2` |

"Page paths" means every path except the machine paths: `/api/`, `/mcp`, `/.well-known/`,
`/sitemap*`, `/webhook*`, `/feed*`, `robots.txt`, `llms.txt`, `ai.txt`, `rss.xml` and
`favicon.ico`. Machines cannot solve a challenge, so these paths never get one.

Change the country list from data, not from a list of "bad countries". Pull 24 hours of
traffic that reached the app, grouped by country (see "Measure first"). Challenge a
country only when it sends a large share of that traffic and you expect few real users
from it.

## Downsides: who can get blocked

Read this table before you apply. Each row is a real way to block a real user.

| Rule | Who it can hit | How the script limits it |
|---|---|---|
| Scanner paths | A site that serves a real path such as `/solr/<slug>` or `/console`. Any site on PHP, ASP.NET, JSP or CGI: every page ends in a blocked suffix, so the whole site returns 403 | Prefixes and WordPress folders match a whole path segment, so `/telescopes`, `/wordpress-hosting` and `/guides/wp-admin-hardening` still pass. Remove the suffix list for a site that is not on Workers or a static host. Check your routes first |
| Empty user agent | An uptime monitor, a webhook sender or a health check that sends no UA | Machine paths are exempt. Check analytics for empty-UA traffic you want first |
| SEO crawlers | SEO tools (Semrush, DataForSEO, Majestic) stop crawling the sites, so their backlink and audit reports go stale. Search engines are not affected | Remove the names from `BAD_UA` if you rely on one of those tools for your own sites |
| Generic HTTP clients | Your own scripts, an integration, a partner that scrapes a page with `python-requests`, and link-preview or unfurl fetchers that use a stock client and are not verified bots | Machine paths are exempt. Give integrations an `/api/` route. Check previews in the chat tools your users share links in |
| ASN rules | Real users and integrations on those hosting networks. AS199457 is blocked on every path, APIs and webhooks included. AS214483 and AS62610 get a challenge on pages. Edit `SCRAPER_ASNS` and the `ip.src.asnum eq` line in rule 2 to change them. Hosting ASNs also hold VPN exits and business customers | Pick ASNs from your own data. Verified bots are exempt. Drop an ASN when its traffic stops |
| Country challenge | Real visitors from those countries see a short interstitial. A browser with JavaScript off, or a strict privacy setup, can fail it. Non-verified crawlers (a smaller search engine, a link preview bot) in those countries get no page | Verified bots and machine paths are exempt. Paid ads that target those countries land on a challenge |
| Auth rate limit | Many users behind one IP (an office, a school, mobile carrier NAT) who all sign in within 10 s. A client that POSTs to `/api/auth/*` often, such as a session refresh | Counts only `POST`. Page loads are not counted. The block lasts 10 s. If your plan refuses the method field, the script falls back to a path-only rule at 5 per 10 s, which also counts page loads |
| HTTPS-only | A client or webhook that only speaks plain HTTP | Very rare. HTTP now gets a 301 to HTTPS |
| TLS 1.2 minimum | Very old devices (Android 4.3 and older, Windows XP browsers) | Under 0.1% of traffic on most sites |

Do not turn these on with this skill. Each one has a larger downside than its saving:

- **Bot Fight Mode.** On Free you cannot skip it for a path. It challenges API clients,
  webhooks and MCP clients, and nothing can exempt them.
- **Block AI bots.** It blocks the AI crawlers that GEO and AI-search visibility depend on.
- **HSTS with preload.** Browsers keep the preload for months. A later HTTP need cannot be
  undone in time. Plain HSTS without preload is fine to add on its own.
- **A challenge on NL, DE, BE, FI or US.** These countries host the large cloud regions,
  so they send a lot of bot traffic. They also send most of your real users.

## Measure first, and measure the right thing

Use `httpRequestsAdaptiveGroups` for the last 24 hours. Filter on `requestSource: "eyeball"`.

`edgeWorkerCacheAPI` rows are the Worker's own Cache API reads and writes. They show an
empty user agent, the country of the data center and paths like `/<buildId>/<hash>.fetch`.
They are not billed requests and no WAF rule can stop them. If you forget the filter,
they look like a large empty-UA bot that your rule fails to block.

Useful splits, all on eyeball traffic:

- `securityAction` shows what is already blocked or challenged.
- With `securityAction: "unknown"`, group by `clientCountryName`, then `userAgent`, then
  `clientRequestPath`.

Compare before and after with the same query a week later. A blocked request still shows in
analytics with `securityAction: "block"`. The saving is the drop in `unknown` eyeball
requests that start the Worker.

## Procedure

1. **Get a narrow token.** It needs `Zone WAF Write`, `Zone Settings Write` and `Zone Read`
   on all zones. Do not reuse a deploy token. See `cloudflare-agent-credentials` to mint it.
2. **Back up every zone.**
   `CF_TOKEN=... python3 -I scripts/edge_guard.py backup <dir>`
   This saves both rule phases and both settings per zone. Keep the folder out of git.
3. **Name the old rules to replace.** Put description substrings of the older rules in
   `EDGE_GUARD_LEGACY`, separated by commas. The script keeps every rule it does not match.
4. **Plan.** `python3 -I scripts/edge_guard.py plan` prints `old -> new` rule counts and
   the kept rules for each zone. A zone that would need more than 5 rules is not changed.
5. **Canary on two zones.** `apply zone-a.example,zone-b.example`. Pick one high-traffic
   site and one site with a login.
6. **Verify the canary with curl.** A browser UA gets 200 on `/`, `/robots.txt`,
   `/sitemap.xml` and `GET /login`. HTTP gets 301. `/.env`, `/wp-login.php`, `/.git/config`,
   an empty UA on `/` and `sqlmap` get 403. A request with an empty UA to `/api/...` reaches
   the app. The fourth `POST /login` within 10 s gets 429. `--tls-max 1.1` fails.
7. **Apply to all zones.** `apply` with no zone list.
8. **Smoke-test every zone.** Request `/` and `/.env` on each one. Expect 200 (or a redirect)
   and 403. For any other code, compare with the backup before you blame the rules. A 500 is
   from the app, a DNS failure is from the zone, and a WAF block is a 403.
9. **Undo.** `restore <dir> [zone,...]` puts back both phases and both settings.

## Rule hygiene

- Set `EDGE_GUARD_EXTRA_BLOCK` to one extra expression that rule 2 adds with `or`. Use it for a
  fleet-specific block, for example a verified crawler on costly pages. That part is not
  exempt for verified bots.
- `EDGE_GUARD_EXTRA_CHALLENGE` adds an expression to the managed-challenge rule (rule 3) with `or`.
  Use it for pages that robots.txt disallows, such as `/login` or `/claim/`. It fits zones
  whose 5 rule slots are full. The script excludes the machine paths. Write the bot and method
  conditions yourself, for example `http.request.method eq "GET" and not cf.client.bot`.
  Match on `lower(http.request.uri.path)`. Keep it to GET: a browser cannot complete a
  challenge on a POST, so a form posted from an unchallenged page would fail. A browser that
  passed the GET challenge has the clearance cookie, so its form POST goes through.
  With it set, the canary GET of those paths returns the challenge (`cf-mitigated: challenge`),
  not 200. Real visitors in any country see a short check page on those paths.
- Keep allowlists as `skip` rules. The script keeps them first and in their order, because a
  skip rule only skips the rules after it.
- A failed read of a zone stops the script for that zone. It never treats a failed read as
  "no rules", so it cannot wipe a zone. `backup` refuses a folder that is not empty.

- Tag every rule you own. The script uses `EDGE_GUARD_TAG` (default `[edge-guard]`) and
  replaces its own tagged rules on each run. A run is safe to repeat.
- A `PUT` to a phase entrypoint replaces every rule in that phase. Always send the full
  list. The script reads the rules first and sends back the ones it keeps.
- Order: block rules first, then challenge rules.
- When a feature is switched off at the edge (for example a search page blocked to save
  cost), rules that only shaped traffic to it are dead weight. Name them in
  `EDGE_GUARD_REDUNDANT_IF_PAUSED` and the script drops them on zones with the pause rule.

## Cloudflare skill family

| Stage | Skill |
|---|---|
| Get a token | `cloudflare-agent-credentials` |
| Buy a domain, first deploy | `cloudflare-domain-launch`, `registrar-transfer-to-cloudflare` |
| Deploy an app | `deploy-app-cloudflare`, `multi-site-deploy-optimization` |
| Pull-request previews | `cloudflare-worker-previews` |
| Protect the edge | `cloudflare-edge-guard` (this skill), `live-site-security-sweep` |
| Find the cost | `cloudflare-cost-audit` |
| Cut the cost in code | `cloudflare-worker-cost-cut` |

Run the edge guard before a cost cut in code. It removes bot traffic first, so the code
work then measures real users.
