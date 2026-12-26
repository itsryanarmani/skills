# Handoff

Two documents close the run: a status tab for co-organizers and the event listing text.

## Status doc for co-organizers

**Check access first.** Look at who can open the doc. In the first run, everyone in the
host organization could edit it. So the tab must not hold:

- the organizer key, or any hint of where it is stored;
- the owner's personal email;
- anything about other projects.

Write it as short sections, in this order:

1. **Website.** Live URL, status as of a date, signup count.
2. **What's on the page.** One line per section.
3. **How it measures interest.** Signups (email first), the open-question fields, votes, invites, when the public count appears, and that it can drop once only confirmed emails count.
4. **Organizer dashboard.** Link; "ask <owner> for the key in a direct message"; you stay signed in 12 hours; lockout after wrong tries; the key never goes in a doc, comment, or group chat.
5. **What you can do there.** Stats, search, CSV export, idea moderation, email health, delete on request. Exports hold personal data: keep them private, delete them after use.
6. **Email.** Who it comes from, where replies go, unsubscribe, retries. Announcements to the list are not built yet: export the CSV and drop unsubscribed and suppressed rows.
7. **Data and privacy.** Where data lives, what is stored, no ads or third-party analytics, self-service delete, the protections, and "no outside security review yet".
8. **Left off the site for now.** The unconfirmed names and why.
9. **What we need from the group.** Each open decision as a question: public link OK, brand or legal review, naming hosts and partners, domain, postal address, who answers email, team rules, prizes, when applications open, any date conflicts.
10. **For anyone working on the code.** Private repo, ask for access, where the README is.

Send the key one-to-one, ideally through a password manager share. If it might have
leaked, rotate it: write a new `ADMIN_TOKEN` to `.prod.vars`, then
`sed -n 's/^ADMIN_TOKEN=//p' .prod.vars | npx wrangler secret put ADMIN_TOKEN` (this deploys it), then
`npx wrangler d1 execute <db> --remote --command "DELETE FROM admin_sessions"` to end open sessions.

Pasting formatted text into Google Docs (macOS only): write the draft as HTML, put it on the
clipboard as `public.html` with a short JXA `osascript` call, paste into a new tab, then read the
tab back through the Drive connector to check it.

## Event listing (Luma or similar)

Build it only from the doc and the live site:

- one-line tagline (the event's question);
- dates, format, and time zone of the main hub;
- the tracks, one line each;
- the schedule;
- what teams hand in;
- solo or team, and matching if offered;
- who can join (for example: students in person in named countries, online from anywhere);
- hubs, worded as planned;
- "Coming soon: prizes, partners, judges, venues."

Before publishing, flag anything still open: eligibility, cities, host names, time zone, and
any prize strip on a banner used as the cover image.
