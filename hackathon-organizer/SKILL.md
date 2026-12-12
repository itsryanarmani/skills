---
name: hackathon-organizer
description: "Use when planning or running a hackathon end to end and you need to know which step comes next: the T-minus timeline from twelve weeks out to two weeks after, the order of work (tracks, tiers, partner outreach, venue, community, mentors and judges, website, marketing, logistics, judging and wrap-up), the shared tracker sheet, and which hackathon-* skill owns each step."
---

# hackathon-organizer

Run a hackathon in a fixed order. Each step feeds the next one, so a skipped step costs more later.

This skill is the router for the `hackathon-*` family. It owns the timeline, the order, and the shared tracker. A sibling skill owns the work inside each step.

## When to use

- **Triggers:** 'organize a hackathon', 'hackathon timeline', 'what do I do next for the hackathon', 'hackathon checklist', 'run of show for a hackathon'.
- Use it at the start, and again at each weekly check-in.
- Do not use it for a single step. Go to the sibling skill directly.

## The order, and why

Do the steps in this order. Each one produces an input for the next.

| # | Step | Produces | Skill |
|---|---|---|---|
| 1 | Tracks and prizes | 3-6 tracks, a prize budget range | [hackathon-tracks-and-prizes](../hackathon-tracks-and-prizes/SKILL.md) |
| 2 | Tiers and deck | Sponsor tiers, a one-page deck | [hackathon-sponsorship-deck](../hackathon-sponsorship-deck/SKILL.md) |
| 3 | Partner outreach | A tracker of sent forms and replies | [hackathon-partner-outreach](../hackathon-partner-outreach/SKILL.md) |
| 4 | Venue | A signed or held venue, capacity, date | [hackathon-venue-scouting](../hackathon-venue-scouting/SKILL.md) |
| 5 | Community partners and marketing | Groups that promote the event, a launch plan | [hackathon-community-partners](../hackathon-community-partners/SKILL.md) |
| 6 | Mentors and judges | Named people, shifts, a rubric | [hackathon-mentors-and-judges](../hackathon-mentors-and-judges/SKILL.md) |
| 7 | Website | A sign-up site with consent and a dashboard | [hackathon-website](../hackathon-website/SKILL.md) |
| 8 | Logistics | Run of show, food, safety, volunteers | [hackathon-logistics](../hackathon-logistics/SKILL.md) |
| 9 | Judging and wrap-up | Winners, sponsor reports, survey | [hackathon-mentors-and-judges](../hackathon-mentors-and-judges/SKILL.md), [hackathon-logistics](../hackathon-logistics/SKILL.md) |

**Tracks come before the deck.** A sponsor buys access to builders who work on a theme. Without tracks, the deck has nothing to sell.

**Outreach comes before the venue.** A sponsor can offer an office as the venue. A partner reply can also change the expected head count.

**The website comes after the first partners.** A site with no partner logos and no prizes converts poorly. Publish a simple interest page early if you must, and add the full site later.

## T-minus timeline

Count weeks from the first event day (T). Adjust the dates, but keep the order.

| When | Do this | Done when |
|---|---|---|
| T-12 weeks | Set the goal, format (in person, virtual, hybrid), target head count, budget range. Draft tracks. | One page that names these five facts |
| T-11 | Write tiers and the deck. Build the tracker sheet. | Deck exported, tracker has the columns below |
| T-10 to T-6 | Partner outreach in rounds of 20-40 forms. Follow up after 7 days. | Every row has a status |
| T-10 to T-8 | Scout and hold a venue. | Written hold with date and capacity |
| T-8 | Publish the interest page ([hackathon-interest-page](../hackathon-interest-page/SKILL.md)). Contact community partners. | Page live, first 5 groups contacted |
| T-7 to T-5 | Recruit mentors and judges. Draft the rubric. | Named judges for each track |
| T-6 | Launch the full website with tracks, prizes, partners. | Sign-up form records consent |
| T-5 to T-1 | Participant marketing pushes at T-5, T-3, T-1. | Sign-ups reach target plus a no-show margin |
| T-4 | Order food, swag, AV. Confirm insurance. | Purchase orders sent |
| T-2 | Volunteer roster, run of show, code of conduct contacts. | Every slot has a name |
| T-1 | Final reminders. Judge calibration. Day-of checklist. | Checklist printed |
| T | Run the event. | Demos judged, winners named |
| T+1 week | Draft the winner announcement, prize payouts and sponsor reports. The owner approves, pays and sends. | Every sponsor has a report |
| T+2 weeks | Survey results, retro, thank-you notes. | Retro doc written |

Plan for a no-show rate. Free events often lose 30-50% of sign-ups. Measure your own rate and record it for next time.

## Shared tracker sheet

Use one spreadsheet (`<your-sheet>`) with one tab per step. One file stops the steps from drifting apart.

| Tab | Owner skill | Key columns |
|---|---|---|
| `Partners` | partner-outreach | See the column list in [hackathon-partner-outreach](../hackathon-partner-outreach/SKILL.md#tracker-sheet) |
| `Do not contact` | partner-outreach | Company, reason, date added |
| `Confirmed` | partner-outreach, sponsorship-deck | Company, tier, value, contact role, promised benefits, invoice status |
| `Venues` | venue-scouting | Venue, capacity, cost, power, Wi-Fi, overnight, hold date, status |
| `Community` | community-partners | Group, channel, audience size, offer, status |
| `People` | mentors-and-judges | Role, track, shift, conflicts, confirmed |
| `Budget` | logistics | Item, estimate, actual, paid by |
| `Run of show` | logistics | Time, item, owner, location, backup |

Rules for the sheet:

- Write in batches, once per round. Single-cell writes hit API rate limits.
- Date every status change.
- Keep contact details for people out of any public copy of the sheet.

## Weekly check-in

Run this every week from T-12 to T+2.

1. Read the timeline row for this week.
2. Open the tracker. Count rows by status in each tab.
3. Name the one step that is behind. Run its skill.
4. Write the counts and the decision in a dated note.

## Human gates

Stop and get the owner's decision for these:

- Signing a venue contract or paying a deposit.
- Accepting a sponsor tier or announcing a sponsor.
- Publishing the website or sending a mass email.
- Any message that commits money, prizes, or a partner's name.
- Paying prizes, announcing winners, and sending sponsor reports.

An agent prepares each of these. The owner approves and sends.
