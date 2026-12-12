# Architecture

One Worker, one D1 database, one Durable Object class, one cron, plus Resend and Turnstile.

## Files

| Path | Holds |
|---|---|
| `index.html`, `src/style.css` | Page and look. Colours and fonts as CSS variables from the banner. |
| `src/config.ts` | Tracks, dates, colours, form choices. One place to edit. |
| `src/globe.ts`, `src/scenes/*` | The centrepiece and one canvas scene per track. |
| `src/signup.ts`, `src/ticket.ts` | Two-step signup sheet, email-link handling, ticket art. |
| `src/presence.ts` | Live cursors client. |
| `worker/index.ts` | API, invite pages, admin. |
| `worker/email.ts` | Outbox, send, webhook, cron tick. |
| `worker/lib.ts` | Input cleaning, hashing, rate limits, origin checks, API headers. |
| `worker/room.ts` | Durable Object for cursors. Stores nothing. |
| `migrations/*.sql` | D1 schema. |
| `organizers.html`, `privacy.html` | Dashboard and privacy page, as extra Vite inputs. |
| `scripts/smoke.mjs`, `scripts/land.mjs` | Local test suite; `npm run land` bakes `public/land.json`. |

`wrangler.jsonc`: `assets: { directory: "./dist", binding: "ASSETS", run_worker_first: ["/api/*", "/i/*"] }`
(the invite page needs the `ASSETS` binding), `triggers.crons: ["* * * * *"]`,
`preview_urls: false`, the D1 binding, the Durable Object binding with a `new_sqlite_classes` migration, and `vars`.

## Routes

| Route | Does |
|---|---|
| `GET /api/state` | Public count (null under the threshold), vote shares (null under 50 votes), globe points (whole degrees, no ids), approved ideas. Cached 10 s with the Cache API, which does nothing on a `workers.dev` host: it only caches on a custom domain. |
| `GET /api/config` | Turnstile site key, only when the secret is set. |
| `POST /api/visit` | One row per random visitor id per day: source, country, engaged, shared. |
| `POST /api/signup` | Honeypot, email check, rate limit, Turnstile, insert or shadow row, queue mail, return a session token. |
| `POST /api/open` | Email link token: single use, confirms the address, returns a session. |
| `PATCH /api/signup` | Step-two answers, by session. Unknown values dropped. |
| `POST /api/leave` | Delete my signup. |
| `GET /api/ticket/<id>` | Name, number, tracks, invite count. |
| `POST /api/vote`, `POST /api/whatif` | One-tap vote; idea goes in as pending. |
| `GET /api/room?n=0..4` | WebSocket to one of 5 cursor rooms. |
| `POST /api/unsubscribe` | Signed one-click unsubscribe. |
| `POST /api/resend` | Resend webhook (Svix signature). |
| `/api/admin/*` | `login`, `logout`, `summary`, `signups` with search, `whatif` moderation, `delete`, `test` mail, `export` CSV. |
| `/i/<id>` | The home page with the inviter's name in `og:title`, via `HTMLRewriter`, `noindex`. |

**Email links wait for a click.** The page reads `#open=` or `#unsubscribe=`, strips the hash,
and calls the API only when the person presses the button. A mail scanner that opens the link changes nothing.

## Tables

`signups` (public id, email unique, answers as JSON arrays, referral, source, rough geo,
`confirmed_at`, `unsubscribed_at`, `suppressed_at`, `shadow_of`), `votes`, `whatifs`
(pending, approved, rejected), `visitors`, `rate`, `sessions`, `email_tokens`,
`admin_sessions`, `emails` (the outbox), `audit`, `meta`.

- Only hashes go in `sessions`, `email_tokens`, and `admin_sessions`.
- A repeat signup makes a shadow row with a NULL email. It is never counted and is deleted after 2 days. Visitor rows are deleted after 200 days.
- Rough location comes from `request.cf`, rounded to 0.1°. The globe gets whole degrees only.
- Deleting a signup also removes its sessions, tokens, and mail rows, and nulls its referrals and idea links.
- Once mail works, the public count and globe include only confirmed emails. The count can drop at that moment.

## Secrets and vars

| Name | Kind | Notes |
|---|---|---|
| `ADMIN_TOKEN` | secret | 16+ characters. The organizer key. |
| `IP_SALT` | secret | Required in production: without it every rate-limited route returns 500. IPv6 is cut to /64. |
| `LINK_SECRET` | secret | Signs unsubscribe links. Without it nothing sends and mail counts as not live. |
| `OWNER_EMAIL` | secret | Reply-to, digest, sandbox recipient. |
| `RESEND_API_KEY` | secret | Sending-only, locked to the domain. |
| `RESEND_WEBHOOK_SECRET` | secret | Starts `whsec_`. |
| `TURNSTILE_SECRET` | secret | Optional bot check. |
| `RESEND_URL` | local only | Fake mail server for the smoke suite; ignored unless `APP_URL` is localhost. |
| `APP_URL` | var | Every email link is built from this, never from the request. |
| `PUBLIC_COUNT_MIN` | var | 100. |
| `EMAIL_FROM`, `EMAIL_POSTAL` | var | Sender, CASL address. |
| `EMAIL_DAILY_MAX` | var | Daily brake. Defaults to 90 when unset. |
| `TURNSTILE_SITE_KEY` | var | Public. |

Admin sessions are not tied to the key: rotating it must also clear `admin_sessions` (see [handoff](handoff.md)).

## Security controls

- JSON only. Bodies over 8000 bytes are refused: `Content-Length` is checked first, then the stream is counted. The webhook allows 64 KB.
- Origin: any non-GET that carries an `Origin` must be ours (the app URL, the request's own origin, or `localhost:5199` locally). A missing `Origin` passes, except on admin POSTs, where it is required. Unsubscribe and the webhook skip the check. Admin GETs rely on the SameSite cookie, and export also checks `sec-fetch-site`.
- Input cleaning strips control and bidi characters; names lose `<>"`; enums are allow-listed.
- Rate limits in D1 keyed by salted IP hash, per action. A classroom can share an IP, so signup allows 25 an hour.
- Email links put the token in the URL fragment, so it never reaches a server log or `Referer`.
- Admin: the key is exchanged for a 12-hour `__Host-` cookie (HttpOnly, Secure, SameSite=Strict).
  More than 8 sign-in tries in 15 minutes locks the IP out, and more than 200 an hour locks everyone out (so anyone can lock organizers out for an hour). The raw key no longer opens the API. Every change goes to `audit`; reads do not.
- Turnstile fails closed when siteverify can't be reached. Its hostname check is skipped locally.
- CSV export prefixes `'` to cells starting with `= + - @`, a tab, a carriage return, or leading whitespace.
- `public/_headers` covers static files only: strict CSP (`default-src 'none'`, Turnstile allowed,
  `style-src-attr 'unsafe-inline'` for the inline styles the page writes), HSTS, `nosniff`, `X-Frame-Options: DENY`,
  a locked-down `Permissions-Policy`, `noindex` and `no-store` on `/organizers`. API responses get their headers in code.
- Cursor rooms: capped at 40, messages over 80 characters dropped, 70 ms throttle, coordinates clamped.
  WebSocket upgrades from another origin are refused; one with no `Origin` passes.
