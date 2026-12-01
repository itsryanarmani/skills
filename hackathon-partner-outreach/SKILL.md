---
name: hackathon-partner-outreach
description: "Use when asking companies to sponsor or partner on a hackathon through their public web forms: writing the short partner message, finding the right form (event and DevRel forms before sales forms), logging every send in a tracker sheet, and filling forms with a real Chrome over CDP without solving captchas or booking meetings."
---

# hackathon-partner-outreach

Send a short partner message through each company's own public form, and log every send. This is step 3 in [hackathon-organizer](../hackathon-organizer/SKILL.md). It follows the deck in [hackathon-sponsorship-deck](../hackathon-sponsorship-deck/SKILL.md).

The method comes from one campaign that worked through about 180 candidate companies in late 2026. A form sends the message to the inbox the company chose for inbound contact, and it often reaches a person who owns the reply. That is a design choice, not a measured win over email. Read each site's terms, and skip a form that forbids solicitation.

## When to use

- **Triggers:** 'find hackathon sponsors', 'partner outreach', 'fill sponsor forms', 'contact DevRel teams', 'sponsor tracker sheet'.
- Use it after the tracks and tiers exist. The message must name a date, a format, and a head count.
- Do not use it for bulk cold email. That is [growth-cold-email](../growth-cold-email/SKILL.md), with its own consent rules.

## Hard rules

Read these before every round.

- **Check the do-not-contact list first.** Remove every match from the round.
- **Check the confirmed partners first.** Never cold-pitch a company that already said yes.
- **Never solve a captcha.** This covers reCAPTCHA images, hCaptcha, a Cloudflare checkbox, and math sums. Fill the form, log `Not sent (captcha)`, and hand the URL to the owner.
- **Never book a meeting.** If a form ends on a Calendly, SavvyCal or HubSpot booking page, stop. The lead may have gone through. Log it and let the owner decide.
- **Untick optional marketing opt-ins.** If a form forces an opt-in, log that in the notes.
- **Give honest answers only.** For company size, "are you a user", seat counts or budget bands, use the true answer. If you do not know it, leave the field blank or hand the form to the owner. Write what you chose in `Fields / notes`.
- **Verify on the page, not by the click.** A send counts only when the page shows a thank-you, or a screenshot shows one.
- **Record email-only contacts.** An agent does not send email for the owner. Log the address for a human to send.
- **Get the round approved.** The owner approves the round list and the message text before the first submit.

## The message

Keep the short form. A partner reads it in five seconds and knows what to forward.

> Hi, \<Host\> and \<Co-host\> are hosting a hackathon \<dates\>. Love to have \<Company\> as a partner. Down to collab?

Use the long form when the form has a large message box:

> Hi, \<Host\> and \<Co-host\> are hosting a hackathon \<dates\> (\<Event name\>: \<format\>, \<city\>, ~\<N\> builders). Love to have \<Company\> as a partner, e.g. credits, prizes, or a judge. Down to collab? Not a sales inquiry - please route to events/DevRel/partnerships. - \<Name\>, \<Title\>, \<Org\> (\<email\>)

The line "Not a sales inquiry - please route to ..." matters on sales forms. Without it, the message goes to a sales rep who has no budget for events.

For food and drink brands, ask for product:

> Hi, \<Host\> and \<Co-host\> are hosting a hackathon \<dates\> in \<city\>, ~\<N\> builders on site. Would \<Company\> like to supply product for the venue days? We credit in-kind partners on the site and on stage. Down to collab?

Change only the bracketed parts per company. A full rewrite per company costs time, and its effect on replies was not measured.

## Where to find the form

Try these in order. Stop at the first one that fits.

1. **Event-specific forms.** Hackathon-support forms, "sponsor an event", community-event forms, DevRel request forms.
2. **Startup and education programs** that list hackathons as a use. They often give credits, which is a fast yes.
3. **Partnerships or events pages.** Read the page first. Most `/partners` pages are agency, reseller or integration programs. Skip those.
4. **Sales or contact forms as a fallback.** Pick "Partnership", "Marketing", "Events" or "Other" in the reason dropdown.

Unconventional targets worth a row:

| Target | What to ask for |
|---|---|
| Drink and snack brands with event-sponsorship forms | Product for the venue days |
| Hardware makers with educator or sponsorship forms | Boards or devices as prizes |
| Coffee shops near the venue | Coffee for a morning |
| Domain registrars, design tools, browser makers | Credits, licenses, a judge |
| Open-source foundations | A mentor or a judge. Often email only. |
| Grant funds | List them as follow-on funding for winners, not as sponsors |

Local venues are usually paid rentals. Route venue asks to [hackathon-venue-scouting](../hackathon-venue-scouting/SKILL.md).

## Tracker sheet

Use one row per company in the `Partners` tab of `<your-sheet>`.

| Column | Contents |
|---|---|
| Priority | 1 (best fit) to 3 |
| Company | Name |
| Category | Cloud, AI, devtools, hardware, food, community, grant |
| Form URL | The exact form page |
| Form type | Event, startup program, partnerships, sales, email only |
| Fields / notes | Required fields, answers chosen or left blank, forced opt-ins |
| Why relevant | One line: which track or audience fits |
| Verified (date) | The date you confirmed the form loads |
| Message to paste | The exact text, with the company name filled |
| Status | One value from the list below |
| Date sent | ISO date |
| Reply / next step | What came back, and who acts next |

Status values. Use these words exactly, so a filter works:

- `Submitted` - the page showed a thank-you.
- `Submitted (unconfirmed)` - the form sent, but no thank-you showed. Example: the iframe vanished.
- `Partial` - no message box, or the form ends on a call-booking page. Do not book. Note "booking offered, not booked".
- `Not sent (captcha)` - handed to the owner.
- `Not sent (<reason>)` - for example `Not sent (form broken)` or `Not sent (email only)`.

Write the sheet in one batch at the end of each round. Single-cell writes hit the API rate limit.

## Workflow

1. Build the round: 20-40 rows, priority 1 first.
2. Remove do-not-contact and confirmed companies.
3. Get the owner's approval for the round list and the message text.
4. Start Chrome: `scripts/chrome.sh 9333`.
5. Copy `scripts/profile.example.json` to `~/.config/hackathon-outreach/profile.json`. Fill your values. Keep it outside any repo.
6. For each row, run `scripts/go.sh "<form-url>" "<Company>"`.
7. Read the report. Fill selects and empty required fields by hand through `agent-browser`.
8. Untick opt-ins. Remove overlays again if the submit button is covered.
9. Submit. Read the page or take a screenshot. Set the status.
10. At the end of the round, write all rows to the sheet in one batch.
11. Follow up once after 7 days on rows with no reply. Then stop.

`scripts/msg.sh "<Company>"` prints the message for forms the filler missed and for email-only rows.

## Browser technique

Use real Chrome with `--remote-debugging-port` and a throwaway `--user-data-dir`. Drive it over CDP with `agent-browser --cdp <port>`.

Many forms break or hide fields in headless mode, so use a real window. The fresh profile keeps your saved logins out of the run. A real browser is not a way past bot checks. If any challenge appears, stop and log `Not sent (captcha)`.

`scripts/autofill.js` fills visible text fields by label. It reads every value from `window.__PROFILE`, so the script holds no personal data. It puts the message in every text area, skips newsletter and search fields, and leaves size, seat and budget questions for a person. It never ticks a box or clicks submit. It lists pre-ticked boxes and required boxes for you to handle. Its report lists what it filled, the visible selects, and the required fields still empty.

`scripts/declutter.js` removes cookie, consent and chat overlays that cover the submit button. It removes the nodes. It does not click "accept".

Form-specific traps, with the fix for each, are in [references/form-traps.md](references/form-traps.md). Read it when a form does not behave.

## Results to expect

Measured in the source campaign (late 2026), across about 180 candidate rows:

- About 85 reached `Submitted`, and 3 more `Submitted (unconfirmed)`.
- About 20 were skipped or not sent because the only form was the wrong kind: reseller, support, or agency.
- The rest stopped for a named reason: email only, a required account or sign-in, a required phone number, a paid venue, a closed form, a call slot, a captcha, or "file a GitHub issue".

In that one campaign, about half of the raw candidate list ended in a real send. Treat it as one data point, not a rate. Reply rates were not measured at the time of writing. Measure your own in the tracker, and do not promise a reply rate to the owner.
