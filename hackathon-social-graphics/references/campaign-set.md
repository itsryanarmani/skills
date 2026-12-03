# Campaign set: marketing posters, partner posters and badges

Use this when the owner wants a full promo set (weeks of posts) rather than one announcement. The first run
(December 2026) made 98 graphics: 52 marketing posters and 46 partner posters and badges.

It took three rounds, in this order:

1. **Brand-first posters.** Clean type on the brand colour, with no sponsors and no site art. The owner: "kinda ass and boring",
   and "in the marketing posters themself have every sponsor badge small".
2. **Site-art-led posters with a sponsor strip on every one.** These were kept.
3. **Refinement round.** The owner asked to fill an empty corner with site art, then: "go thru every graphic and refine
   so that there is no clipping, weird overlapping, bad spacing… it must be hyper optimized".

**Lesson: every poster is built from the event's own art, every poster carries every partner, and nothing ships
until each render has been checked at 100%.**

## The set

| Poster | Layout | Variants |
|---|---|---|
| Save the date | Tag, then the dates huge. The track colours run as slanted bands, each named, with the hero art bursting across them | 1 |
| Join the list | The headline huge, the URL set as a site-style form with the button, and a crowd of cursors (the site's motif) heading for it. Hero art fills the far corner | 1 |
| Cities / hybrid | Full-bleed track colour, each city huge with a cursor pin, an "Online from anywhere" plate, and the hero art cropped off a corner | 1 |
| Numbers | Three short facts in giant ink type on a bright colour, with the site's crowd art at the foot | 1 |
| Countdown | An object from the site (a TV in the first run) with the number on its screen plate and a two-word label. The same layout every day | 30, 14, 7, 1 |
| Track | Each track on its own site scene, with the name on a skewed slab, the question on a plate, and a different composition for each track | one per track |
| Welcome partner | Full-bleed site colour, "Welcome our partner" (or "Hosted by"), the partner's logo large on a slanted tile, and the hero art over the tile's corner | one per partner |
| Partner wall | The host on one wide tile, the partners on equal tiles (the site's own wall layout), with no tiers | 1 |
| Badge | Square: the hero art, then "<Event> × <partner logo>" and the date line | one per partner |

Every design is rendered in dark and light, at feed (1080×1350) and story (1080×1920) sizes; badges are 1080×1080.
Keep all copy in one JSON file (`marketing.json`), so fixing a fact is a single edit and a re-render.

## Sponsor strip (every marketing poster)

- It's a solid band on the site's slant across the foot of the poster:
  - "Hosted by" with the host's logo on the left.
  - A thin vertical rule.
  - "Partners" over the rest, in a fixed-column grid (3×2 for six).
- Mono logos on ink, colour logos on paper. Trim each logo to its ink, then balance by area (`--s` per logo): a wordmark-only logo
  reads small next to one with a symbol.
- Labels are at least 26px. The host's logo is about 48px tall and vertically centred on the grid. Use fixed columns (about 180px) so the logos line up.
- References: DeltaHacks and Cerebral Valley put the partners in a quiet foot row. Student hackathons rarely carry sponsors on promo posts;
  the first run's owner wanted them on every one.

## Capturing the site's art

- Capture each scene (track worlds, objects, crowds, the hero art) at 2x from the running site.
  Cut it out of its background, and crop 6px off each side so neighbouring sections don't show.
- Let world captures run about 40px under the strip, so they never end in a hard line above it.
- If a figure lands under the copy, recapture the world wider rather than moving the copy onto the art.

## Story sizes

- Compose each story layout for 9:16. A feed layout stretched to 1920px leaves a dead band in the middle.
- Instagram's reply bar covers roughly the bottom 250px, so end the strip's logos by about y 1520, and keep the top 220px
  free of anything important.

## Refinement checklist (before showing anyone)

Open every PNG at full size and crop into the corners, the strip and each text plate. The contact sheet hides these faults:

- **The brand lockup sits on clean space.** No art runs under it or gets cut by the top edge behind it.
- **No slivers.** Anything cut by the canvas edge is a deliberate bleed of at least 15% of the object.
- **No near-touches.** No two edges sit within 8px unless they're meant to touch. Plates don't cover the art's focal points (faces, eyes, screens).
- **Even spacing.** Use one safe-area value for every poster, and keep the gaps between lockup, title, plates, date and strip equal.
- **Fill empty corners with site art.** Use the hero art or another object from the site. A plain field next to a short headline reads as unfinished.
- **No orphan words, short en dashes.** Keep en dashes short and unspaced in date ranges (15–18).
- **No repeated layouts.** Don't use the same hero art in the same place on two posters of one set.

Automate what you can: in the render script, compare `getBoundingClientRect()` of the art against the plates and lockup,
flag edge-clipped elements under 15% visible, and flag uneven vertical gaps. Then run a fresh reviewer with no context
(the PNGs and the reference bar only). The first round scored 6.5/10 for marketing and 5.5/10 for sponsors; fix and re-render until it scores 8.5.
