#!/usr/bin/env python3
"""Edge guard for Cloudflare Free-plan zones.

Replaces scattered per-zone WAF rules with three standard rules, keeps site-specific
rules, adds one auth rate-limit rule, and turns on HTTPS-only + TLS 1.2.

  CF_TOKEN=... python3 -I edge_guard.py backup  <dir>
  CF_TOKEN=... python3 -I edge_guard.py plan    [zone,zone]
  CF_TOKEN=... python3 -I edge_guard.py apply   [zone,zone]
  CF_TOKEN=... python3 -I edge_guard.py restore <dir> [zone,zone]

Token needs Zone WAF Write, Zone Settings Write, Zone Read on all zones.
"""
import json, os, sys, pathlib, urllib.request, concurrent.futures as cf

TOK = os.environ["CF_TOKEN"]
API = "https://api.cloudflare.com/client/v4"
TAG = os.environ.get("EDGE_GUARD_TAG", "[edge-guard]")
P = "http.request.uri.path"
LP = f"lower({P})"

# Paths that machines must always reach: APIs, MCP, feeds, crawl metadata, webhooks.
EXEMPT = (f'starts_with({P}, "/api/") or {P} eq "/mcp" or starts_with({P}, "/mcp/") or starts_with({P}, "/.well-known/")'
          f' or starts_with({P}, "/sitemap") or starts_with({P}, "/webhook") or {P} eq "/feed" or starts_with({P}, "/feed/")'
          f' or {P} in {{"/robots.txt" "/llms.txt" "/llms-full.txt" "/ai.txt" "/rss.xml" "/favicon.ico"}}')

# Dotfile and tool folders. Each entry ends in "/" or names a dotfile, so a blog slug such as
# "/guides/wp-admin-hardening" still reaches the app. "*.php" (below) covers wp-login.php and xmlrpc.php.
SCAN_CONTAINS = ["/.env", "/.git/", "/.aws", "/.ds_store", "/.vscode", "/.svn", "/.idea", "/.ssh",
                 "/.htaccess", "/.htpasswd", "/.terraform", "/wp-admin/", "/wp-content/", "/wp-includes/",
                 "/wp-json/", "/phpmyadmin/", "/phpunit/", "/docker-compose.y"]
# Each prefix matches the exact path or the path plus "/", so a slug such as
# "/telescopes" or "/wordpress-hosting" still reaches the app.
SCAN_PREFIX = ["/cgi-bin", "/actuator", "/boaform", "/hnap1", "/server-status", "/telescope",
               "/_profiler", "/solr", "/jenkins", "/manager/html", "/wordpress", "/owa", "/ecp",
               "/remote/login", "/autodiscover", "/geoserver", "/console", "/_ignition", "/debug/default"]
SCAN_SUFFIX = ["/wp-admin", "/phpmyadmin", ".php", "/.git", ".sql", ".bak", ".old", ".swp", ".env", ".ini", ".log", ".asp", ".aspx", ".jsp", ".cgi"]

RULE_SCANNERS = " or ".join(
    [f'{LP} contains "{s}"' for s in SCAN_CONTAINS]
    + [f'{LP} in {{' + " ".join(f'"{s}"' for s in SCAN_PREFIX) + '}']
    + [f'starts_with({LP}, "{s}/")' for s in SCAN_PREFIX]
    + [f'ends_with({LP}, "{s}")' for s in SCAN_SUFFIX]
    + ['http.request.method in {"TRACE" "TRACK" "CONNECT"}']
    + [f'(http.user_agent eq "" and not ({EXEMPT}))'])

UA = "lower(http.user_agent)"
BAD_UA = ["semrushbot", "mj12bot", "censys", "dotbot", "dataforseo", "leakix", "l9scan", "l9explore",
          "palo alto networks", "paloaltonetworks", "qlyzebot", "elevenlabscrawler", "bytespider",
          "reflectionbot", "tokenfoundrybot", "aionbot", "awariobot", "barkrowler", "serankingbacklinksbot",
          "sqlspider", "spiderling", "terncrawler", "lightpanda", "zgrab", "masscan", "nikto", "sqlmap",
          "nuclei", "wpscan", "scrapy", "expanse", "internet-measurement", "odin.io", "netcraft"]
CLIENT_UA = ["python-requests", "go-http-client", "aiohttp", "python-urllib", "java/", "okhttp", "libwww-perl"]
RULE_BADBOTS = (
    "((" + " or ".join(f'{UA} contains "{u}"' for u in BAD_UA)
    + ' or http.user_agent eq "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"'
    + " or ip.src.asnum eq 199457"
    + " or ((" + " or ".join(f'{UA} contains "{u}"' for u in CLIENT_UA) + f") and not ({EXEMPT}))"
    # Cloudflare verifies some SEO crawlers (DataForSeoBot, SemrushBot, MJ12bot). They are on the
    # list on purpose, so only verified bots outside that category keep their exemption.
    + ') and not (cf.client.bot and cf.verified_bot_category ne "Search Engine Optimization"))')
# Optional site-wide extra block expression, for example a verified crawler on costly pages.
EXTRA_BLOCK = os.environ.get("EDGE_GUARD_EXTRA_BLOCK", "").strip()
if EXTRA_BLOCK:
    RULE_BADBOTS += f" or ({EXTRA_BLOCK})"

RISK_COUNTRIES = ["CN", "RU", "KP", "IR", "SG", "HK"]
SCRAPER_ASNS = [214483, 62610]
RULE_RISK = ("(ip.src.country in {" + " ".join(f'"{c}"' for c in RISK_COUNTRIES) + "}"
             " or ip.src.asnum in {" + " ".join(map(str, SCRAPER_ASNS)) + "})"
             f" and not cf.client.bot and not ({EXEMPT})")
# Optional extra challenge expression, for example robots-disallowed noindex pages. The caller
# writes its own bot and method conditions; it is ORed in as is.
EXTRA_CHALLENGE = os.environ.get("EDGE_GUARD_EXTRA_CHALLENGE", "").strip()
if EXTRA_CHALLENGE:
    # Machine paths never get a challenge: those clients cannot solve one.
    RULE_RISK = f"({RULE_RISK}) or (({EXTRA_CHALLENGE}) and not ({EXEMPT}))"

STANDARD = [
    {"action": "block", "description": f"{TAG} Block scanner paths, bad methods, empty UA on pages",
     "expression": RULE_SCANNERS},
    {"action": "block", "description": f"{TAG} Block scanners, scrapers and robots.txt violators by UA",
     "expression": RULE_BADBOTS},
    {"action": "managed_challenge", "description": f"{TAG} Challenge high-risk countries and scraper ASNs on pages"
                    + (" and extra challenge paths" if EXTRA_CHALLENGE else ""),
     "expression": RULE_RISK},
]

AUTH_PATHS = ["/login", "/register", "/signup", "/sign-up", "/signin", "/sign-in", "/forgot-password",
              "/reset-password", "/magic-link", "/otp", "/verify-otp"]
RL_EXPR = (f'http.request.method eq "POST" and ({P} in {{' + " ".join(f'"{p}"' for p in AUTH_PATHS) + "}"
           f' or starts_with({P}, "/api/auth/") or starts_with({P}, "/auth/"))')
RATE_LIMIT = {"action": "block", "description": f"{TAG} Rate limit auth form posts per IP",
              "expression": RL_EXPR,
              "ratelimit": {"characteristics": ["ip.src", "cf.colo.id"], "period": 10,
                            "requests_per_period": 3, "mitigation_timeout": 10}}

# Descriptions (lowercase substrings) of older rules that the three standard rules replace.
# Example: EDGE_GUARD_LEGACY="block scanner paths,challenge sg/hk"
SUPERSEDED = [x.strip().lower() for x in os.environ.get("EDGE_GUARD_LEGACY", "").split(",") if x.strip()]
# A rule whose description holds this marks a feature that is switched off at the edge.
# Rules listed in EDGE_GUARD_REDUNDANT_IF_PAUSED are then dropped as dead weight.
SEARCH_PAUSED = os.environ.get("EDGE_GUARD_PAUSED_MARKER", "search paused").lower()
REDUNDANT_IF_PAUSED = [x.strip().lower() for x in os.environ.get("EDGE_GUARD_REDUNDANT_IF_PAUSED", "").split(",") if x.strip()]

SETTINGS = {"always_use_https": "on", "min_tls_version": "1.2"}


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(API + path, data=data, method=method,
                               headers={"Authorization": f"Bearer {TOK}", "Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e:
        try:
            return json.load(e)
        except ValueError:
            return {"success": False, "errors": [{"code": e.code, "message": "http error"}]}
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return {"success": False, "errors": [{"code": 0, "message": str(e)}]}


def zones(filter_=None):
    out, page = [], 1
    while True:
        d = call("GET", f"/zones?per_page=50&page={page}")
        out += d["result"]
        if page >= d["result_info"]["total_pages"]:
            break
        page += 1
    if filter_:
        want = set(filter_.split(","))
        out = [z for z in out if z["name"] in want]
    return sorted(out, key=lambda z: z["name"])


class ReadError(Exception):
    pass


def entry(zid, phase):
    """Rules in a phase. [] only when the phase has no entrypoint yet; raise on any other failure."""
    d = call("GET", f"/zones/{zid}/rulesets/phases/{phase}/entrypoint")
    if d.get("success"):
        return d["result"].get("rules", [])
    if any(e.get("code") == 10003 for e in d.get("errors") or []):
        return []
    raise ReadError(f"{phase}: {d.get('errors')}")


def strip(r):
    keep = ("action", "description", "expression", "enabled", "action_parameters", "ratelimit", "logging")
    return {k: r[k] for k in keep if k in r}


def plan_custom(rules):
    desc = lambda r: r.get("description", "").lower()
    paused = any(SEARCH_PAUSED in desc(r) for r in rules)
    keep = []
    for r in rules:
        d = desc(r)
        if d.startswith(TAG.lower()) or any(s in d for s in SUPERSEDED):
            continue
        if paused and any(s in d for s in REDUNDANT_IF_PAUSED):
            continue
        keep.append(strip(r))
    # A skip rule only skips the rules after it, so allowlists stay first.
    skips = [r for r in keep if r["action"] == "skip"]
    blocks = [r for r in keep if r["action"] == "block"]
    others = [r for r in keep if r["action"] not in ("skip", "block")]
    new = skips + STANDARD[:2] + blocks + STANDARD[2:] + others
    return new, keep


def plan_rl(rules, paused):
    desc = lambda r: r.get("description", "").lower()
    keep = [strip(r) for r in rules if not desc(r).startswith(TAG.lower())
            and not (paused and any(s in desc(r) for s in REDUNDANT_IF_PAUSED))]
    return keep  # Free plan allows one rule; keep a site-specific one if it exists.


def do_zone(z, apply):
    zid, name = z["id"], z["name"]
    log = {"zone": name}
    try:
        custom = entry(zid, "http_request_firewall_custom")
        rl_old = entry(zid, "http_ratelimit")
    except ReadError as e:
        log["error"] = f"read failed, zone not changed: {e}"
        return log
    new, kept = plan_custom(custom)
    log["custom"] = f"{len(custom)} -> {len(new)} (kept {[r.get('description','')[:50] for r in kept]})"
    if len(new) > 5:
        log["error"] = "more than 5 custom rules; not changed"
        return log
    paused = any(SEARCH_PAUSED in r.get("description", "").lower() for r in custom)
    rl_keep = plan_rl(rl_old, paused)
    rl_new = rl_keep if rl_keep else [RATE_LIMIT]
    log["ratelimit"] = "kept site rule" if rl_keep else "auth rule"
    if not apply:
        return log
    d = call("PUT", f"/zones/{zid}/rulesets/phases/http_request_firewall_custom/entrypoint", {"rules": new})
    if not d.get("success"):
        log["error"] = f"custom: {d.get('errors')}"
        return log
    d = call("PUT", f"/zones/{zid}/rulesets/phases/http_ratelimit/entrypoint", {"rules": rl_new})
    if not d.get("success") and rl_keep:
        log["ratelimit"] = f"error, site rule left as is: {d.get('errors')}"
    elif not d.get("success") and not any("method" in str(e.get("message", "")).lower()
                                          or "entitle" in str(e.get("message", "")).lower()
                                          for e in d.get("errors") or []):
        log["ratelimit"] = f"error, not changed: {d.get('errors')}"
    elif not d.get("success"):
        # The API refused the method field on this plan; retry with a path-only rule.
        alt = dict(RATE_LIMIT, expression=RL_EXPR.replace('http.request.method eq "POST" and ', ""),
                   ratelimit=dict(RATE_LIMIT["ratelimit"], requests_per_period=5))
        d2 = call("PUT", f"/zones/{zid}/rulesets/phases/http_ratelimit/entrypoint", {"rules": [alt]})
        log["ratelimit"] = "auth rule (path only)" if d2.get("success") else f"error {d.get('errors')} / {d2.get('errors')}"
    for k, v in SETTINGS.items():
        d = call("PATCH", f"/zones/{zid}/settings/{k}", {"value": v})
        if not d.get("success"):
            log.setdefault("settings_error", []).append(f"{k}: {d.get('errors')}")
    return log


def backup(dirpath):
    p = pathlib.Path(dirpath)
    if p.exists() and any(p.iterdir()):
        sys.exit(f"{p} is not empty; pick a new folder so the old backup survives")
    p.mkdir(parents=True, exist_ok=True)
    def one(z):
        out = {"zone": z["name"], "id": z["id"]}
        for ph in ("http_request_firewall_custom", "http_ratelimit"):
            out[ph] = [strip(r) for r in entry(z["id"], ph)]
        out["settings"] = {}
        for k in SETTINGS:
            d = call("GET", f"/zones/{z['id']}/settings/{k}")
            if not d.get("success"):
                raise ReadError(f"{z['name']} setting {k}: {d.get('errors')}")
            out["settings"][k] = d["result"]["value"]
        (p / f"{z['name']}.json").write_text(json.dumps(out, indent=1))
        return z["name"]
    with cf.ThreadPoolExecutor(6) as ex:
        n = list(ex.map(one, zones()))
    print(f"backed up {len(n)} zones to {p}")


def restore(dirpath, filter_):
    for z in zones(filter_):
        f = pathlib.Path(dirpath) / f"{z['name']}.json"
        if not f.exists():
            print(z["name"], "no backup file, skipped")
            continue
        b = json.loads(f.read_text())
        for ph in ("http_request_firewall_custom", "http_ratelimit"):
            d = call("PUT", f"/zones/{z['id']}/rulesets/phases/{ph}/entrypoint", {"rules": b[ph]})
            print(z["name"], ph, d.get("success"), d.get("errors") or "")
        for k, v in b["settings"].items():
            d = call("PATCH", f"/zones/{z['id']}/settings/{k}", {"value": v})
            if not d.get("success"):
                print(z["name"], k, "restore failed", d.get("errors"))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "backup":
        backup(sys.argv[2])
    elif cmd == "restore":
        restore(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    elif cmd in ("plan", "apply"):
        zs = zones(sys.argv[2] if len(sys.argv) > 2 else None)
        with cf.ThreadPoolExecutor(4) as ex:
            for log in ex.map(lambda z: do_zone(z, cmd == "apply"), zs):
                print(json.dumps(log))
    elif cmd == "show":
        for r in STANDARD + [RATE_LIMIT]:
            print(r["description"], len(r["expression"]), "chars")
