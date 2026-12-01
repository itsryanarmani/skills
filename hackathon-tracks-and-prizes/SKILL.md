---
name: hackathon-tracks-and-prizes
description: "Use when choosing hackathon tracks and prizes: framing 3-6 tracks as open questions, adding sponsor bounties without letting a sponsor own a track, the prize mix (cash, hardware, credits, featuring), eligibility, and basic rules and IP terms."
---

# hackathon-tracks-and-prizes

Pick the tracks first. Tracks decide who signs up, which sponsors fit, and how judges score.

This is step 1 in [hackathon-organizer](../hackathon-organizer/SKILL.md). [hackathon-sponsorship-deck](../hackathon-sponsorship-deck/SKILL.md) sells the tracks. [hackathon-mentors-and-judges](../hackathon-mentors-and-judges/SKILL.md) scores against them.

## When to use

- **Triggers:** 'hackathon tracks', 'hackathon themes', 'prize categories', 'sponsor bounty', 'hackathon rules', 'who owns the IP'.
- Do not use it for the prize budget split between sponsors. That is in the deck skill.

## Frame tracks as open questions

A track is a question that builders answer with a demo. A question gives a builder a starting point, and it gives a judge something to score.

| Weak (a topic) | Strong (an open question) |
|---|---|
| AI | How can an agent finish a task on the web without a human copying data? |
| Privacy | What can a user do in a browser that no server ever sees? |
| Education | How does a student get feedback in under one minute? |

Rules:

- Use 3-6 tracks. Fewer than 3 limits the field. More than 6 splits the judges and the prizes.
- Each track must fit a 24-48 hour demo.
- Each track needs at least one mentor and two judges who know the field.
- Add one open track for strong projects that fit no theme. Give it a smaller prize.

## Sponsor bounties

A bounty is a prize for the best use of one sponsor's product. It sits across tracks. It does not replace a track.

- **Do not let a sponsor own a track.** A track named after a product scares off builders who do not use it. It also makes judging look bought.
- A team can win a track prize and a bounty with the same project.
- The sponsor picks the bounty winner from the teams that opt in. The event's judges pick the track winners.
- Write each bounty as one sentence with a clear test, for example "best project that uses \<product\> for \<task\>".
- Limit bounties to what mentors can support. A bounty with no sponsor mentor on site gets few entries.

## Prize mix

Spread the value. One large prize and nothing else pushes teams to quit when they fall behind.

| Prize type | Use for | Note |
|---|---|---|
| Cash | Track winners, grand prize | Plan the payout method and tax forms before the event |
| Hardware | Hardware or device tracks | Hand over on site. Shipping across borders is slow |
| Credits | Every team, and runners-up | Give the codes on day one |
| Featuring | Winners who plan to keep building | A blog post, a demo slot, or an intro. Say exactly what it is |
| Follow-on funding | Winners | Point to grant funds. Do not present a grant as a prize unless the fund confirmed it |

A simple split: a grand prize, one prize per track, sponsor bounties, and a small prize such as "best first-time team".

## Eligibility

Write these on the site before sign-up opens:

- Age floor (often 18, or the age of majority where the event runs). Minors need a guardian form and extra safety steps.
- Team size (often 1-4 or 2-5).
- Who cannot win: organizers, judges, and staff of a sponsor for that sponsor's bounty.
- Regions where cash prizes cannot be paid. Check sanctions rules and local contest law with the owner.
- Whether work started before the event counts. The usual rule: ideas yes, code no. Allow open-source libraries.

## Rules and IP basics

Keep the rules short. Link them from the sign-up form and from the judging page.

- **IP stays with the team.** The event and sponsors get no rights to the code by default.
- If a sponsor wants rights, say so on the bounty, before sign-up. Most builders skip such bounties.
- Ask teams for a public repo or a demo video. Say whether the event may show it in a recap.
- State the judging criteria. Link the rubric from [hackathon-mentors-and-judges](../hackathon-mentors-and-judges/SKILL.md).
- State the code of conduct and the reporting path. See [hackathon-logistics](../hackathon-logistics/SKILL.md).
- State how disputes end. The usual rule: the organizers' decision is final.

Get approval from the owner for the final rules text. Contest rules can have legal effect, and some regions need a lawyer's review for cash prizes.

## Output

Write a one-page `tracks.md` with:

1. Each track: the question, one example project, the mentor field.
2. The open track.
3. The bounty slots, still empty until sponsors confirm.
4. The prize split, as a range until sponsors confirm.
5. Eligibility and the rules summary.
