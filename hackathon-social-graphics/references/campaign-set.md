# Campaign set: marketing posters, partner posters and badges

Use this when the owner wants a full promo set (weeks of posts) rather than one announcement.

**Lesson:** build every poster from the event's own art, put every confirmed partner on every poster, and check
each render at 100% before anyone sees it.

## The set

| Poster | Layout | Variants |
|---|---|---|
| Save the date | Tag, then the dates huge. The track colours run as slanted bands, each named, with the hero art bursting across them | 1 |
| Join the list | The headline huge, the URL set as a site-style form with the button, and a crowd of the site's motif heading for it. Hero art fills the far corner | 1 |
| Cities / hybrid | Full-bleed track colour, each city huge with a pin, an "Online from anywhere" plate, and the hero art cropped off a corner | 1 |
| Free | The site's cursors draw one word ("FREE") in giant type on a bright colour. Under it: known facts (the activity, the format), the cities, and the date and URL on a plate. No headcount: the first run's owner cut "about 500 builders" | 1 |
| Countdown | An object from the site with the number on its screen or plate and a two-word label. The same layout every day | 30, 14, 7, 1 |
| Track | Each track on its own site scene, with the name on a skewed slab, the question on a plate, and a different composition for each track | one per track |
| Welcome partner | Full-bleed site colour, "Welcome our partner" (or "Hosted by"), the partner's logo large on a slanted tile, and the hero art over the tile's corner | one per partner |
| Partner wall | The host on one wide tile, the partners on equal tiles with no tiers. This differs from the sponsor wall in [formats](formats.md) on purpose: a partner set has no ranking | 1 |
| Badge | `square`: the hero art, then "<Event> × <partner logo>" and the date line | one per partner |

Every poster except join (whose form shows the URL) ends with the date row and the event URL on its own line under it,
in the same place on every poster, the partner posters and badges included. Render every design in dark and light at
feed (1080×1350) and story (1080×1920); badges use `square` (1080×1080). The campaign kit (see "Running it") renders all
three from one `kit/campaign.json` with `scripts/render-campaign.mjs`, so fixing a fact means one edit and a re-render.

Include only partners the owner confirmed. Take every logo from its brand kit and list it in `kit/logos/SOURCES.md` (rules 1 and 2).

## Running it

The kit in `assets/campaign/` draws this whole set from one `campaign.json`. Its [README](../assets/campaign/README.md) lists every field.

```bash
npm i --prefix "$SKILL_DIR/scripts"                                    # once
mkdir -p kit && cp "$SKILL_DIR/assets/campaign/campaign.example.json" kit/campaign.json
node "$SKILL_DIR/scripts/make-placeholders.mjs" kit                    # stand-ins for missing art and logos
node "$SKILL_DIR/scripts/render-campaign.mjs" kit out                  # the whole set; exits 1 on any problem
node "$SKILL_DIR/scripts/render-campaign.mjs" kit out track-2,welcome  # only names containing these
```

1. Fill `event`, `tracks`, `partners`, and the palette and themes, from the event's site and the owner's confirmed list.
2. Render once on placeholders. The example passes with 0 problems, so any failure now comes from your copy: a long
   name or an extra city, row or partner. Cut the copy, or stay within the limits in the README.
3. Capture the real art into `kit/site/` (see "Capturing the site's art" below) under the names the config uses.
   Delete the placeholders, put in the official logos and record them in `kit/logos/SOURCES.md`.
4. Retune one poster at a time with a filter: each track's `dy`, `dx`, `zoom` and `copy`, the cut-outs' `x`, `y`, `w`,
   and the countdown's `plate.rect`. Read every JSON line and fix the layout, never the check.
5. Make a contact sheet for the overview, then open every PNG at 100% for the checklist below.

Rendering 90 to 100 frames takes about 30 s.

## How the first run got there

The first run made about 100 graphics over three owner rounds:

1. Brand-only posters (clean type on the brand colour, no sponsors, no site art). The owner called them boring and
   wanted every sponsor's badge on every poster, small.
2. Site-art-led posters with a sponsor strip on every one. These were kept.
3. A refinement round. The owner asked for site art in an empty corner, and for no clipping, no overlaps and even spacing on every graphic.

## Sponsor strip (every marketing poster)

- A solid band on the site's slant across the foot of the poster:
  - "Hosted by" with the host's logo on the left.
  - A thin vertical rule.
  - "Partners" over the rest, in a fixed-column grid.
- Use 3 columns of about 180px each. Four or five partners fill two rows with the last row centred; six fill 3×2.
- Use the variant each company ships: its mono or white version on ink, its colour version on paper. If it ships only one, ask for the other.
- Balance each logo by area with its `scale.strip` (strip) and `scale.card` (tiles) in `campaign.json`: a wordmark-only logo reads small next to one with a symbol.
- Labels are at least 26px (SKILL.md's floor is 2% of the width). The host's logo is about 48px tall and vertically centred on the grid.
- References: DeltaHacks and Cerebral Valley put partners in a quiet foot row. Other student events often leave sponsors off
  promo posts, so check the references you studied. The first run's owner wanted them on every poster.

## Capturing the site's art

- Capture each scene (track worlds, objects, crowds, the hero art) at 2x from the running site with `capture-art.mjs`.
  Crop 6px (at 2x) off each side of the capture so neighbouring sections don't show.
- Let world captures run about 40px under the strip so they never end in a hard line above it.
- If a figure lands under the copy, recapture the world wider rather than moving the copy onto the art.

## Story sizes

- Compose each story layout for 9:16. A feed layout stretched to 1920px leaves a dead band in the middle.
- Keep text, logos and faces out of the top 250px and the bottom 340px of a 1080×1920 story. Instagram's profile bar, reply bar and buttons
  cover those areas. The strip's band may run to the bottom edge, but every logo and label in it ends by y 1580. Check the numbers against Meta's current guide.

## Refinement checklist

Open every PNG at full size and crop into the corners, the strip and each text plate. A contact sheet hides these faults.

- **The brand lockup sits on clean space.** No art runs under it or gets cut by the top edge behind it.
- **No slivers.** An object cut by the canvas edge is either fully inside the frame or cut by at least 15% of its area.
  A smaller cut reads as a mistake.
- **No near-touches.** Apart from text against art, which SKILL.md checks at 3%, keep at least 8px between any two edges that aren't meant to touch.
  Plates never cover the art's focal points (faces, eyes, screens).
- **Even spacing.** Use SKILL.md's 3% edge margin (32px at 1080) on every poster. Keep the gaps between lockup, title, plates, date and strip equal.
- **No empty corners.** A corner is empty when more than a quarter of the frame has no art or text. Fill it with the hero art or another site object.
- **No orphans.** The last line of a headline never holds one short word. Date ranges use an unspaced en dash: 15–18.
- **No repeats.** Don't put the same hero art in the same place on two posters in one set.

Automate what you can:
- In the render script, after `await document.fonts.ready`, compare `getBoundingClientRect()` of each art element against the plates and the lockup.
  Boxes overstate skewed and padded art, so use trimmed art PNGs and treat an overlap as a flag to review, not a failure.
- Use SKILL.md's pixel check for text.
- Flag any element that has under 15% cut off by the canvas edge, or under 15% still showing.
- Flag vertical gaps between lockup, title, plates, date and strip that differ by more than 2px.

Then do the fresh-agent review in SKILL.md step 4. Ask for a 0–10 score per poster, each score with exact fixes, and fix and re-render until
every poster scores 8.5 or higher.

## Failure notes

| Symptom | Cause | Fix |
|---|---|---|
| Story has a dead band in the middle | A feed layout was stretched | Recompose for 9:16 |
| Posters read as plain brand cards | No site art | Capture the site's scenes and build each poster on one |
| Art runs under the brand lockup | Capture placed too high | Move or recapture the art; the lockup needs clean space |
| Strip logos look uneven | Logos balanced by height, not area | Set each logo's `scale` |
