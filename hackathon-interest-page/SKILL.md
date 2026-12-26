---
name: hackathon-interest-page
description: "Build and launch a coming-soon site for a hackathon, game jam, or similar event whose partners, prizes, and venues are not confirmed yet, and measure interest before they are: an art-led interactive page, an email-first interest list, track votes, an idea wall, tickets with invite links, live cursors, and an organizer dashboard, on one Cloudflare Worker with D1 and a Durable Object, plus Resend email, bot checks, and an attack test suite. Covers reading the planning doc and its comments, what stays off the page, build order, the local smoke suite, deploy, email and DNS, and the co-organizer handoff. Use when asked to make the site or interest list for a hackathon or event that is still coming soon. For a product landing page or waitlist use landing-page."
---

# hackathon-interest-page

A coming-soon page has two jobs: make people want in, and tell the organizers how
many want in and what would bring them. Everything on the page serves one of those.
Nothing unconfirmed goes on it.

The first run took about one hour of agent time, spread over three hours of wall
clock: 27 minutes to build, 4 to deploy, 16 for email and security, 10 for the domain.
It had 12 commits and no rejected versions (November 2026).

This is the T-8 interest page in [hackathon-organizer](../hackathon-organizer/SKILL.md); the full site at T-6 is
[hackathon-website](../hackathon-website/SKILL.md). For landing-page section anatomy use [landing-page](../landing-page/SKILL.md).
This skill owns the site's 1200×630 `og.png`. It does not announce anything.

## Rules

1. **Confirmed facts only.** No partner, host, judge, sponsor, prize, venue, or
   audience figure goes on the page until the owner confirms it in writing. Use one line instead,
   such as "<What is still open> is next. The list hears first."
2. **Email first.** Save the email on its own before asking anything else, so a
   half-finished signup still counts. Ask follow-up questions after the save.
3. **Ask what settles open decisions.** Each follow-up question must answer a
   question the organizers are arguing about. If none of them needs the answer, don't ask.
4. **The form never says who is on the list.** A repeat signup gets the same response as a new one.
5. **Never see a secret.** The owner pipes keys straight into `wrangler secret put`.
   Never print, echo, or paste a key, the organizer key, or a webhook secret.
6. **Stop before anything public.** The repo starts private. Get the owner's go-ahead
   before the first deploy, and again before the link is shared.
7. **Barebones copy.** A heading and the interaction. No taglines, hints or section descriptions;
   add a line only when the page can't work without it.

## Inputs

- The planning doc. Read it **with comments**: the comments hold the open
  questions (prizes vs gift cards, teams vs matching, "coming soon for now").
- The event banner or brand art. The colours, slant, and motifs come from it.
- Dates. Check the weekday: a Friday-to-Monday event must start on a Friday. If the doc
  and banner disagree, **stop and ask the owner**. No date goes on the page until they confirm it.
  In the first run the doc said 2026, the banner said 2027, and only 2027 made the dates a Friday to Monday.
- Who can attend (countries, students only, online vs in person). Word tentative
  cities as plans.

## Workflow

### 1. Read and research

1. Read the doc with comments (Drive connector `read_file_content`, `includeComments: true`).
2. Open the banner in a browser and zoom in on it. Write down the hex colours, the type, and the shapes.
3. Study two or three large hackathon sites (Hack the North, Cal Hacks) and the owner's named
   inspirations in a browser, with screenshots. Take the bar, not the design: full-bleed, art-led, interactive.
4. Write a one-line list of what is confirmed and what is not. Everything not confirmed stays off the page.

### 2. Decide the page

Use this section order. Each one either makes people want in or measures them.

| Section | Makes them want in | Measures |
|---|---|---|
| Hero: name, dates, format, email field, interactive centrepiece | yes | signups |
| One full-screen interactive world per track, each with a one-tap vote | yes | track votes, no signup needed |
| A "What if `<the theme>` ___?" idea wall | yes | ideas, held until an organizer approves them |
| Schedule and what teams hand in, from the doc | yes | none |
| Buttons for "I could mentor", "We'd like to partner", "I have a venue" | none | supply-side leads |
| Closing signup | yes | signups |

The centrepiece in the first run was a Three.js globe built from the brand art. You
could strum its strings, signups appeared on it as pixel cursors, and scrolling zoomed
into it until the event's question filled the screen. Build something the visitor can
touch, from the event's own art. Animate its entrance instead of showing a placeholder while the module loads. Keep sound off; don't ship a sound toggle.

### 3. Decide the signup

- Under the email field, say what they will get and that they can unsubscribe any time. Keep `created_at` and `source` as the consent record.
- Step one saves the email alone. Step two asks name, city, role (build, mentor,
  partner or sponsor, venue), tracks, in person or online, and team (have one, match me, not sure).
- Add one question for the biggest open argument. The first run asked "What would
  get you there?" with options for hardware, cash or gift cards, hiring teams,
  being featured, the people, learning, and building something weird. It was meant to settle the prize debate with data.
- Each signup gets a ticket: generated art (seeded by the signup number) and an
  invite link `/i/<id>` whose share preview says "<name> saved you a spot". The dashboard ranks the top inviters.
- Keep the public count hidden until it passes a threshold (`PUBLIC_COUNT_MIN`, 100),
  and once email works, count only confirmed emails. Survey numbers from elsewhere never seed it.

### 4. Build

Build the backend first, then the page. One Cloudflare Worker serves everything:
static assets, the API, invite pages, and a cron. See [architecture](references/architecture.md)
for routes, tables, secrets, and the security controls.

```bash
npm i three "@fontsource-variable/<brand-font>"
npm i -D vite typescript wrangler @cloudflare/workers-types @types/three world-atlas topojson-client d3-geo
```

- Bake heavy data once, not at runtime: `npm run land` turns `world-atlas`, `topojson-client`,
  and `d3-geo` into `public/land.json`, which is committed. It is not part of `build`.
- Show the words and the form first. Load the 3D scene after the first frame, build
  each track world just before it scrolls in, free it afterwards, and lower the resolution on weak devices.
- Add a `/?og` view that hides the form, and capture it at 1200×630 as `public/og.png`
  with a headless browser. Point `og:image` at the absolute URL.
- `_headers` does not apply to responses the Worker builds, so routes in `run_worker_first`
  (`/api/*`, `/i/*`) must set their security headers in code (Cloudflare docs, checked 2026-12-01).
- Lock the page edges: `overscroll-behavior: none` and the page colour on `html`,
  so nothing white shows past the top or bottom. Size the pinned hero in `svh`/`dvh`.
- Keep remote cursors relative to a section, and clamp them, so they can't stretch the page.
- Partners confirmed: [partners and prizes](references/partners-and-prizes.md). Load and frame rate: [performance](references/performance.md).

### 5. Test locally

Assets come from `./dist`, so build before every local run or deploy. Write `.dev.vars` first
(keys in [checks](references/checks.md)), then:

```bash
npm run build && npx wrangler d1 migrations apply <db> --local
npx wrangler dev --port 8787                  # or "preview" in package.json
npm test                                      # "test": "node scripts/smoke.mjs"
```

`scripts/smoke.mjs` uses a fake mail server on a local port and refuses to run against anything
but localhost. The first run's 57 assertions passed on the third run, after two real bugs:
markup in a name on the invite page, and a stale CSV check.

Then check by eye: screenshot each section after a scripted scroll, read the console, and check
three 390 px phone frames. Targets: steady 60 fps on a phone profile with the CPU slowed 4×, and
Lighthouse mobile at 90 or more in every category. The first run went from 91 to 100 by preloading fonts and building the worlds lazily.

Then get two fresh reviews in parallel: new agents with no context, given only the live URL, phone
screenshots and the owner's inspirations, never each other's verdicts. Fix what both flag; check disagreements live.

### 6. Repo and deploy

1. Run `gitleaks detect --log-opts=--all` and stop on a non-zero exit. Check for private names too.
   Then create the GitHub repo **private**. If git has no identity, ask the owner for a name and email; don't invent one.
2. Ask the owner to run `! npx wrangler login`. Ask: deploy, deploy hidden from search
   (`X-Robots-Tag: noindex` on every page until the announcement), or not yet.
3. Write the secrets without displaying them:

   ```bash
   grep -qx '.prod.vars' .gitignore || echo '.prod.vars' >> .gitignore
   (umask 077; for k in ADMIN_TOKEN IP_SALT LINK_SECRET; do echo "$k=$(openssl rand -hex 24)"; done > .prod.vars)
   ```

4. `npx wrangler d1 create <db>`, put the id in `wrangler.jsonc`, then `npx wrangler d1 migrations apply <db> --remote`.
5. `npm run build && npx wrangler deploy --secrets-file .prod.vars`. Later deploys: `npm run deploy`
   (build, migrate, deploy). A new `workers.dev` subdomain takes about 100 s for DNS and TLS, so retry the first check.
6. Smoke-test production by hand: sign up, sign in to `/organizers`, find the row, delete it.
7. After pushing, run `gitleaks detect --log-opts=--all` again.

### 7. Email, domain, and bots

Follow [email and domain](references/email-and-domain.md). In short: an outbox table and a
one-minute cron send through Resend; until a domain is verified only the owner gets mail
and everyone else waits in the queue; DKIM, SPF, and DMARC records go in at the DNS host; then the webhook, Turnstile,
and the postal address the anti-spam law requires.

### 8. Hand off

Write the co-organizer status doc and the event listing text with
[handoff](references/handoff.md). Check who can open the doc before writing it. The organizer key never goes in it.

## Failure notes

| Symptom | Cause | Fix |
|---|---|---|
| Every send fails with `network: TypeError` | Workers do not support `fetch(..., { redirect: 'error' })` | Use `redirect: 'manual'` |
| Cron run errors partway through a batch | Free plan allows about 50 D1 queries per invocation; each email took 3 | Batches of 10, cron every minute, reset stuck rows each tick |
| Config change has no effect locally | `wrangler dev` does not reload `.dev.vars` | Restart it |
| Two dev servers fight over port 8787 | Stale `workerd` processes | Kill them, start one |
| Build breaks on an input-cleaning regex | Literal invisible Unicode characters in source | Write them as `\uXXXX` |
| Mail to anyone but the owner never arrives | Still sending from `onboarding@resend.dev` | Verify a domain, change `EMAIL_FROM` |
| Webhook receives other projects' events | Resend webhooks are account-wide | Ignore unknown `email_id`s |
| A pre-push secret scan printed nothing | It silently did not run | Check the scanner's exit code; re-scan after pushing |
| Public state is never cached | Cache API does nothing on `workers.dev` | Expect caching only on a custom domain |
| Organizers locked out for an hour | The global login cap (200 an hour) was hit | Wait it out, or clear `rate` rows for `login:all` |

## Verify

- `npm test` passes every check in [checks](references/checks.md) against localhost.
- A live signup that passed Turnstile shows `delivered` in the dashboard, through the webhook.
- The page names nothing the owner has not confirmed.
- Lighthouse mobile is 90 or more in every category, and a 390 px screenshot of every section is clean.
- `.prod.vars` and `.dev.vars` are git-ignored, and `gitleaks detect --log-opts=--all` exits 0.
- `curl -sI` on `/`, an `/api/` route, and a real `/i/<id>` link each shows the CSP and HSTS headers.
- Tell the owner it has had no outside security review.

## Related skills

- [deploy-app-cloudflare](../deploy-app-cloudflare/SKILL.md) for container-sized apps on the same stack.
- [agentic-email](../agentic-email/SKILL.md) for consent, unsubscribe, and volume rules once the list gets announcements.
- [launch-seo](../launch-seo/SKILL.md) once the site moves to its final domain.
