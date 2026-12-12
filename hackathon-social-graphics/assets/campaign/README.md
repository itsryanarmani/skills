# Campaign kit

`posters.html` draws the marketing posters (save the date, join, cities, a "free" poster, countdown, one per track) and
`sponsors.html` the partner graphics (a welcome poster per partner, the partner wall, a badge per partner). Each
draws one frame per load, from `campaign.json` in the kit, in every theme in `brand.themes`, at `feed` (1080×1350)
and `story` (1080×1920); badges at `square` (1080×1080). Every poster carries the partner strip. Every poster except join
(whose form already shows it) ends with the date row and `event.url` on its own line under it, in the same place each time.
`scripts/render-campaign.mjs` renders the set, runs `layout-check.js` in each page, and exits 1 on any problem.

Needs Node 18+ and Google Chrome. Without Chrome, run `npx playwright install chromium` and set `CHROME_CHANNEL=chromium`.

```bash
SKILL_DIR=<path to this skill>
npm i --prefix "$SKILL_DIR/scripts"                                   # once
mkdir -p kit && cp "$SKILL_DIR/assets/campaign/campaign.example.json" kit/campaign.json   # then edit
node "$SKILL_DIR/scripts/make-placeholders.mjs" kit                   # flat stand-ins for every missing art and logo file
node "$SKILL_DIR/scripts/render-campaign.mjs" kit out                 # every poster; exits 1 on any problem
node "$SKILL_DIR/scripts/render-campaign.mjs" kit out welcome,badge   # only names containing these
```

The renderer serves `posters.html`, `sponsors.html` and `layout-check.js` from the kit when it has its own copy,
otherwise from this folder. Copy them into the kit only to change a layout. Outputs are
`out/marketing/<slug>-<theme>-<size>-<w>x<h>.png` and `out/sponsors/...`.

## Folder

```text
kit/
  campaign.json              from campaign.example.json
  art.png                    brand.art: the hero art, transparent PNG trimmed to its ink (save, join, cities, badges)
  site/                      art captured from the event site with scripts/capture-art.mjs
    track-1-feed.png         tracks[].poster.world: an opaque full-bleed scene, one per size ({size} = feed | story)
    track-1-story.png
    track-4-object.png       tracks[].poster.art.src: a transparent cut-out object
    countdown-dark.png       countdown.art: a transparent object with a screen or plate, per theme
    countdown-light.png
  logos/partners/mono/       one SVG per partner, white or black fills (black is drawn white), for dark grounds
  logos/partners/color/      the same logos in colour, for light grounds
  logos/SOURCES.md           where each logo came from
  fonts/<brand>.woff2        brand.font.file (optional)
```

The file names are whatever `campaign.json` says; the example uses the names above.

- **World scenes** cover the poster from under the header band to 40px below the strip. Capture at 2x (2160px wide).
  Feed scenes need a height of about 1.05× their width, story scenes about 1.4×. A scene that ends above the strip fails.
- **Cut-outs, the hero art and the countdown object** are transparent PNGs trimmed to their ink. Checks read their
  alpha, so a stray pixel counts as art.
- **The countdown object's screen** is `countdown.plate.rect`. Measure it on the image. Without `countdown.art`, the
  poster draws a plain big-number plate on the colour band.
- **Logos** come from each company's brand kit (SKILL.md rules 1 and 2). Each logo is trimmed to its ink and sized by area.
- **No fonts ship with this skill.** Put a woff2 the brand owns or an open-licensed one in `fonts/`, with its licence.
  Without `brand.font.file`, the installed `brand.font.family` is used (`system-ui` in the example). A family that isn't
  installed fails the render: it would measure the same as the monospace fallback.

`make-placeholders.mjs` draws flat shapes for every file the config names that is missing. It never overwrites a file:
delete a placeholder to redraw it. A path that resolves outside the kit stops it before anything is written.
They only prove the config renders. Replace every one before anything is posted.

## Config

Any colour is a key of `brand.palette` or a hex value, `#rgb` or `#rrggbb` (palette values too). Anything else, such as
`red`, `rgb()` or `#rrggbbaa`, stops the page with an error naming the colour. Text in `[brackets]` fails the render, so keep unknown facts bracketed.
`<Angle>` placeholders render as typed.

| Field | Meaning |
|---|---|
| `brand.font` | `{ family, file? }`. `file` is a woff2 path, loaded at weights 300 to 900. Leave it out to use an installed family. |
| `brand.palette` | Named colours. The pages read three roles by name: `ink` (darkest; outlines and dark slabs), `paper` (lightest), `white` (mono logos, cursor fills). Name the rest anything, e.g. `accent1` to `accent6`. |
| `brand.themes.<name>` | One per output theme (the example has `dark` and `light`). Keys: `bg`, `text`, `muted`; `band`, `bandText` (the lockup's band); `tag`, `tagText`; `accent` (the mark); `stripBg`, `stripText`, `stripMuted`, `stripRule` (the partner strip); `logo` (`mono` or `color`: the logo set on the strip); `tile`, `tileLogo` (wall and welcome tiles). |
| `brand.onField` | `{ light, dark }`: `text`, `muted`, `band`, `bandText`, `accent` for copy on a coloured field. A poster picks whichever reads better on its field. |
| `brand.slab` | `bg`, `text`, `accent`, `band`, `bandText` of the lockup when it sits on its own slab (join, cities, free). |
| `brand.mark` | The square glyph before the event name: `{ viewBox, path }` (an SVG path filled with `accent`), a path string on an 8×12 grid, or `null` for none. Default: a plain square. |
| `brand.cursor` | Optional pixel sprite for every cursor (crowds, pins, the word figure): rows of `k` (ink edge), `w` (fill), `.` (clear). Default: a plain 12×17 arrow. |
| `brand.art` | The hero art file. |
| `event` | `title` (array of lines; the lockup joins them), `band` (the lockup's band, e.g. "Hackathon 2027"), `dates`, `format`, `url` (its own line under the date row; the orphan check skips it), `what` (what people do there, e.g. "Build with AI"). |
| `save` | `slug`, `tag`, `lines`: 1 to 3 headline lines. A third line sets the headline at 82% and takes its height from the track bands. One band per track; 3 to 6 tracks read well. |
| `join` | `slug`, `lines` (headline), `button`, `theme.{dark,light}` (theme keys, plus `slabBg`, `slabText`, `slabBand`, `slabBandText` for the lockup slab), `field` (`bg`, `text`, `button` of the URL form), `crowd.{dark,light}` (cursor colours), `crowdSeed` (default 7). |
| `hybrid` | `slug`, `cities` (1 to 4; a 4th shrinks the type and pins so the list keeps the height of 3, and long names shrink to fit), `online` (the plate under the list), `pin` (pin fill, default `white`), `theme` (theme keys; `band` and `bandText` colour the plate). |
| `facts` | The "free" poster. `slug`, `rows` (0 to 3 known facts in big type, e.g. the activity and the format), `cities` (`false` drops the `hybrid.cities` line under the rows), `bg`, `figure` (`{ word, cursors, seed }`: that many cursors draw `word` above the copy, e.g. "FREE"; any short text works, digits included; `seed` keeps the layout stable, default 7; leave `figure` out to drop it), `colors` (cursor fills). Say only confirmed facts: no headcount or other number that might not hold. |
| `countdown` | `slug`, `one` / `many` (the label), `days` (one poster each), `art` (`{ dark, light }`, one file, or `null`), `plate` (`bg`, `text`, `label`, `rect` `[x, y, w, h]` as shares of the art, `rotate` in degrees, default -2), `bandFrom` (share of the art height where the colour band starts, default 0.3), `colors` (band colour per day, plus `default`). |
| `trackTag` | The tag over each track name. `{n}` and `{total}` are filled in. |
| `tracks[]` | `id`, `name`, `q` (the track question), `color`, `poster` (below). |
| `welcome` | `slug`, `h` (headline), `host` (headline on the host's poster), `cursors` (3 colours; the field colour is skipped), `field` (default field when a partner has none). |
| `wall` | `slug`, `h` ("Partners", also the strip label), `host` ("Hosted by", also the strip label). |
| `badge` | `slug`. |
| `partners[]` | `id`, `name` (the logo's alt text), `host: true` on at most one, `file` (`{set}` becomes `mono` or `color`), `scale.strip` / `scale.card` (area balance, 1 = even), `field` (its welcome poster colour). The strip holds the host and up to 9 partners; the wall holds the host and up to 10. |

`tracks[].poster`, where any value may be one number or `{ feed, story }`:

| Key | Meaning |
|---|---|
| `bg` | Field colour behind the scene (default: the track colour). |
| `world` | A full-bleed scene file; `{size}` becomes `feed` or `story`. |
| `dy`, `dx`, `zoom` | Move the scene down (negative raises it) and sideways, and scale it. `dy` above 10 fails: the scene would start below the header band. |
| `art` | A cut-out: `{ src, x, y, w }`, or `{ src, center: true, cy, w }` to centre it. `under: true` lets the copy plates sit on it. |
| `copy` | `align` (`l`, `r`, `c`), then `y` (px, or `"top"`: under the header band) or `bottom` (px from the copy line above the strip), `name` (px), `q` (question width in em). `mode: "band"` instead sets the name on a band on the strip, with the question top right. |

## Retuning for new art

Work one poster at a time with a filter, and read the JSON lines.

- **Track posters:** move `dy`, `dx`, `zoom` until the scene's focal point clears the copy and nothing sits under the lockup.
  Then set `copy.y` or `copy.bottom`, `name` and `q`. Give each track a different composition.
- **Cut-outs:** `art.x`, `art.y`, `art.w` (or `cy`). The page shrinks art to 70% and nudges it up to 160px to clear the copy.
  It reports a failure only if no placement works.
- **Hero art on save, join and cities:** the `A(x, y, w)` calls in each branch of `posters.html`, per size. On badges: `gh` (art height) in `sponsors.html`.
- **Countdown:** `plate.rect` to the object's screen, `bandFrom` to where the band should meet the object.
- **Logos:** `scale.strip` and `scale.card` per partner, until marks and wordmarks look the same weight.
- **Frames:** `SIZES` at the top of each page. `side`, `top`, `bot` are copy margins. `safeTop` and `safeBot` are the
  limits no text may cross. On `story` they keep text out of the top 250px and the bottom 340px, which Instagram covers.
  `stripTop` is the strip's edge at the right.

## Checks

Each frame prints one JSON line, `{ ok, name, file, kb, problems }`, then a count. A frame that errors (a bad colour, a missing
file, a page that never finishes) fails alone, with the page's error as its problem. The script exits 1 if any frame has a
problem or the filter matches nothing, and 2 if `campaign.json` is missing or two graphics would share a file name.
`NOCHECK=1` skips `layout-check.js` while you iterate. Never loosen a threshold to pass.

The page itself reports:
- a text box outside the safe area or under 22px;
- text on the art (by pixels) or running into the strip;
- contrast under 4.5:1 for text on the field and on the strip, and under 3:1 for text over a world scene;
- art cut by an edge or by the strip by a sliver;
- a font, logo or art file that failed to load, or a logo or art with no visible pixel (`is empty`);
- a world scene that ends above the strip;
- a word figure with fewer cursors than `figure.cursors` (the word needs more room: fewer rows, or fewer cursors);
- a `[bracket]` left in the text.

`layout-check.js` adds geometry checks. Each is one named function, and every threshold is in `CHECK` at its top:
- art ink within 8px of copy or plates, or within 12px of the lockup;
- boxes that overlap or come within 8px;
- copy straddling a band edge;
- copy within 16px of the strip;
- slivers under 15% of an art's ink cut by an edge or the strip;
- glyphs past the side margin, or plate tips past the 68px line;
- uneven gaps in a stack (over 4px) or in a poster's vertical rhythm (over 12px);
- a wrapped line ending on one word (the URL line is exempt).

The example renders with 0 problems on its placeholders. Real art usually trips the sliver and near-miss checks first:
move the art or recapture it wider, never cut the check.
