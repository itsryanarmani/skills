---
name: hackathon-website
description: "Use when building a hackathon sign-up site: the pages it needs (home, tracks, schedule, prizes, sponsors, FAQ, code of conduct, privacy), an interest list with a role field, consent and anti-spam (bot check, CASL and GDPR basics), an organizer dashboard, and serving the site under a sub-path behind a reverse proxy."
---

# hackathon-website

Build a small site that turns interest into consented sign-ups. Keep the organizer view behind a login.

This is step 7 in [hackathon-organizer](../hackathon-organizer/SKILL.md). Publish a simple interest page at T-8 weeks; [hackathon-interest-page](../hackathon-interest-page/SKILL.md) builds it end to end. Launch the full site at T-6 weeks.

## When to use

- **Triggers:** 'hackathon website', 'hackathon sign-up form', 'interest list', 'organizer dashboard', 'serve app under a sub-path', 'reverse proxy base path'.
- Do not use it for the marketing pushes. Those are in [hackathon-community-partners](../hackathon-community-partners/SKILL.md).

## Pages

| Page | Contents |
|---|---|
| Home | \<Event name\>, \<dates\>, \<format\>, \<city\>, one-line pitch, sign-up button |
| Tracks | Each track as a question, bounties, the open track |
| Schedule | Day-by-day times. Mark times as "draft" until fixed |
| Prizes | Confirmed prizes only. See [hackathon-sponsorship-deck](../hackathon-sponsorship-deck/SKILL.md) |
| Sponsors and partners | Confirmed logos only, by tier, plus community partners |
| FAQ | Cost, eligibility, team size, what to bring, overnight, accessibility, travel |
| Code of conduct | The rules and the reporting path. See [hackathon-logistics](../hackathon-logistics/SKILL.md) |
| Privacy | What you collect, why, who sees it, how long you keep it, how to delete it |
| Rules | From [hackathon-tracks-and-prizes](../hackathon-tracks-and-prizes/SKILL.md) |

## Interest list

One form, short. Every extra field costs sign-ups.

| Field | Required | Note |
|---|---|---|
| Name | Yes | |
| Email | Yes | Confirm with a link before you count it |
| Role | Yes | `build`, `mentor`, `partner`, `venue` |
| Experience level | No | For team balance |
| Track interest | No | For mentor planning |
| Dietary and access needs | No | Can reveal health or religion. Ask in a separate form with its own consent, closer to the event, and delete after it |
| Consent: news and future events | No | Unticked by default. Sign-up works without it |
| Consent: share with sponsors | No | Separate box, unticked, names the sponsors or tiers |
| Source | Hidden | The `ref` tag from the link |

The role field routes people. A `partner` row goes to the outreach tracker. A `venue` row goes to the `Venues` tab.

## Consent and anti-spam

- **Consent boxes start unticked, and sign-up never depends on them.** Event logistics email to a registrant (confirmation, schedule, changes) usually rests on the registration itself. Under CASL that holds only while the message stays non-commercial or fits an exemption, so the owner confirms it. Marketing and future-event email need the consent box. Store the box text, the time, and the page version with each record.
- **CASL (Canada):** express consent is the safe default for marketing email. The request must say who asks and how to withdraw. Each marketing email names the sender, gives a mailing address, and has a working unsubscribe.
- **GDPR (EU and UK):** state the lawful basis, collect only what you use, and honor delete requests.
- **Double opt-in:** send a confirmation link. Count only confirmed emails.
- **Bot check:** add a challenge such as Cloudflare Turnstile or hCaptcha to the form. Add a hidden honeypot field. Rate-limit by IP.
- **Sponsor sharing:** export only people who ticked the sponsor box. Log each export.

This is general guidance, not legal advice. The owner decides the final privacy text.

## Organizer dashboard

Put it behind a login. Only organizers see personal data.

- Counts: sign-ups by role, by track, by `ref` tag, by day.
- Confirmed versus unconfirmed emails.
- Export to CSV, with a filter for the sponsor-consent box.
- Check-in mode for the event day: search by name, mark arrived.
- Delete a person on request, from every table.

Show counts without names on any screen a sponsor might see.

## Serving under a sub-path

Often the site lives at `https://<host-site>/<event-slug>/` behind the host's reverse proxy. Most breakage comes from this.

| Trap | Symptom | Fix |
|---|---|---|
| No base path set | CSS and JS 404, blank page | Set the framework's base path to `/<event-slug>/` |
| Absolute API calls (`/api/...`) | Requests go to the host site's root | Use relative calls, or prefix with the base path from config |
| Email links built from the request | Links point at the internal host or port | Build links from a configured public URL, such as `PUBLIC_URL` |
| Proxy strips or keeps the prefix | 404 on every route, or a double prefix | Agree on one: the proxy strips the prefix, or the app expects it. Test both paths |
| Bot-check hostname | The challenge fails on the live site | Add the public hostname to the bot-check site settings |
| Cookies | Login lost between pages | Set the cookie path to the base path, `Secure`, and `SameSite=Lax` |
| WebSockets | Live counts or chat do not connect | Many proxies need an explicit upgrade setting. Fall back to polling if you cannot change it |
| Redirects | Redirect to `/` leaves the sub-path | Build redirect targets with the base path |

Check each trap on the live URL, not only on `localhost`.

## Verify before launch

1. Sign up as each role on the live URL. Confirm the email link opens the live site.
2. Leave both consent boxes unticked. Confirm sign-up succeeds, and confirm the person is excluded from marketing and sponsor exports.
3. Submit the form from a script with no bot token. Confirm the server rejects it.
4. Delete a test person. Confirm every table loses the row.
5. Load every page on a phone at 360 px wide.

## Human gates

- The owner approves the privacy text and the code of conduct.
- The owner approves each sponsor logo before it goes live.
- The owner launches the site.
