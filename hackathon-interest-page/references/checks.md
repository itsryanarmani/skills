# Smoke suite

`scripts/smoke.mjs` runs against `wrangler dev` on localhost only, with a fake Resend server on port 9099 that can accept, answer `429 daily_quota_exceeded`, or answer `503`. It writes test rows, wipes nothing, prints `ok` or `FAIL` per line, and exits non-zero on any failure.

## Setup

- `npm run preview` running in another terminal, and `.dev.vars` (git-ignored) setting `APP_URL=http://localhost:8787` (exactly `localhost`, not `127.0.0.1`),
  `RESEND_URL=http://localhost:9099`, `RESEND_API_KEY=re_local_fake`, `LINK_SECRET`, `OWNER_EMAIL`,
  a `whsec_` webhook secret, `ADMIN_TOKEN`, and `IP_SALT`. The suite reads it directly.
- Turnstile off locally. `EMAIL_FROM` must not be a `resend.dev` address, or the sandbox holds the welcome mail and the run fails.
- **One run per 15 minutes.** The lockout test blocks admin login for 15 minutes, test mail is capped at 5 an hour,
  and each run uses 5 of the 25 signups an hour. The rate table persists in local D1.

## What the first run checked

57 assertions, grouped here into fewer lines (several items cover more than one assertion).

**Signup**

- [ ] Refuse bad emails: `nope`, `a@b`, `a b@c.com`, `x@y.com\nbcc:z@z.com`, `a@b..com`, `<x>@y.com`, `a,b@c.com`.
- [ ] Signup returns a 43-character token.
- [ ] Welcome mail sent once, with reply-to, an `idempotency-key`, and the auth header.
- [ ] Mail carries `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`.
- [ ] A repeat signup's response looks exactly like a new one, and can't read or change the real signup.
- [ ] A session works only on its own signup.
- [ ] No second mail to one address inside ten minutes.
- [ ] The honeypot field is accepted silently and stores nothing.
- [ ] Step-two answers are saved; unknown values are dropped.

**Email links**

- [ ] The token appears only in the URL fragment.
- [ ] The link works exactly once, even with two requests at the same moment, and opens the real ticket.
- [ ] A made-up link and a forged unsubscribe signature are refused.
- [ ] Opening the unsubscribe page changes nothing; the one-click POST unsubscribes.

**Admin**

- [ ] Admin routes are locked without a session; the raw key no longer opens the API.
- [ ] Login requires our origin; a wrong key is refused.
- [ ] The cookie is HttpOnly, Secure, SameSite=Strict, and named `__Host-`.
- [ ] A cross-site admin request is refused.
- [ ] Summary returns counts; signup table and search work; `%` and `'` in search are inert.
- [ ] Export includes consent columns; cross-site export is refused.
- [ ] Repeated sign-in tries lock the IP out.

**Sending and webhook**

- [ ] Test mail reaches the owner.
- [ ] Over quota or Resend down: mail stays queued, nothing lost.
- [ ] Wrong key, tampered body, unsigned request, and a replay after five minutes are refused.
- [ ] A temporary bounce keeps the person; a hard bounce sets `suppressed_at`.

**Requests and deletion**

- [ ] Cross-site POST, `Origin: null`, a `text/plain` POST, and an oversized body are refused.
- [ ] The invite page escapes names. Every page sends the CSP header.
- [ ] Vote and idea submit work. Public state leaks no email or id.
- [ ] Live cursors refuse another origin.
- [ ] Nobody can delete someone else's signup; delete my signup works; sign out ends the admin session.

## Add these (the first run did not test them)

- the `kind` tag on sent mail;
- shadow rows left out of the summary;
- `_` in search;
- a complaint suppresses, and later mail to a suppressed address is skipped;
- retry backoff timing when Resend is down;
- delete removes sessions, tokens, and mail rows;
- public state holds no exact location;
- a form-encoded (`application/x-www-form-urlencoded`) POST is refused.

## After the suite

Run once on production by hand, then delete the row: signup, sign in, find the row,
delete it. Send a test mail and a real signup through Turnstile, and confirm both show
`delivered` via the webhook. Run `npm audit`.
