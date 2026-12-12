---
name: hackathon-social-graphics
description: "Make the social graphics and post text for an event announcement, such as a hackathon going on a partner's livestream, a co-hosted launch, or registration opening. Study how big events and the partners themselves design these posters, pick the matching format, capture the hero art from the event's own website, set exact text over it in an HTML template (optionally with a duotone photo panel), and render LinkedIn, Instagram, X and stream-slate sizes with a headless browser. Every render fails if text leaves the safe area, touches the art, is too small for a phone, has low contrast on the real pixels behind it, or still holds a [bracket]. Writes the LinkedIn and X posts and alt text. Use when asked for a social graphic, LinkedIn graphic, collab poster, livestream promo, or post copy for an event."
---

# hackathon-social-graphics

An announcement graphic has one job: say the news in one second, in the feed, at phone size.
Brand art alone does not do that. The format does. So look at how the big events and the
partners themselves post this kind of news, take the layout, and fill it with the event's own art and words.

The first run made a hackathon's livestream poster with two co-hosts (December 2026). The
first draft reused the site's share card with a small pill on it. The owner rejected it:
it used the brand but didn't read as a livestream poster. The second draft took the hosts'
own livestream layout and was kept. Each re-render takes about 5 s.

It makes the image and posts that [hackathon-community-partners](../hackathon-community-partners/SKILL.md) asks for.
For ad creatives at scale use [ad-creative-templates](../ad-creative-templates/SKILL.md). To schedule or
cross-post use [social-launch-post](../social-launch-post/SKILL.md). To build the event site use
[hackathon-interest-page](../hackathon-interest-page/SKILL.md). This skill does not post anything.

For a full promo set (save the date, countdown, join, cities, tracks, partner welcome posters, badges, with every
partner on every poster) read [campaign set](references/campaign-set.md) first.

## Rules

1. **Confirmed names only.** Name a host, partner or sponsor only when the owner says that
   organization agreed. Ask whether its brand team must review the graphic. Never post before that.
2. **Official logos only.** Take a logo only from the company's brand kit or a file the company publishes itself.
   Record each file's source in `kit/logos/SOURCES.md`. Never redraw, recolour or stretch it. Use only
   the light and dark variants it ships; if it ships one, ask the company for the other.
3. **Photos with rights only.** Use a photo only if the organizers own it and the people in it agreed,
   or if it is licensed stock (name the licence). Record each source in `kit/photos/SOURCES.md`.
   Flag every identifiable person to the owner before posting.
4. **No invented facts.** Unknown dates, times and links stay as `[brackets]`. The render fails while any bracket is left.
5. **Take the layout, not the artwork.** Borrow structure from references. Never reuse another event's art, photos or marks.
6. **The page sets the type.** Image models misspell. Generated art is for backgrounds without text only.
7. **Same facts everywhere.** Image, post, alt text and site agree on dates, format and names.

## Workflow

### 1. Study references (15 minutes)

Look before designing. Use the browser in the owner's signed-in session, read only: never post, like, follow or DM.

1. Search X for image posts from the partners and from large events, for example
   `(from:<partner> OR from:<event>) (livestream OR "live on" OR cohost OR announcing) filter:images`.
   Start with the partners' own accounts: their format is what their audience expects.
2. Lay the found images out as a contact sheet in the page and screenshot it (see [formats](references/formats.md)).
   Don't download them.
3. Name the format that fits the news, using the table in [formats](references/formats.md). Write down 3 to 5 traits to copy.

### 2. Capture the art

Needs Node 18+ and Google Chrome. Scripts launch the installed Chrome; `CHROME_CHANNEL=chromium` uses Playwright's own browser.
Capture once, for every theme, with a neutral grey key:

```bash
SKILL_DIR=<path to this skill>
npm i --prefix "$SKILL_DIR/scripts"                    # once: installs playwright next to the scripts
node "$SKILL_DIR/scripts/capture-art.mjs" --url "https://<site>/" --out kit/art.png --clear "#808080" \
  --hide "<selectors for copy, nav and forms>" --css "<stage override, if the art is clipped>"
```

- `--clear` repaints the WebGL clear colour and the page background in that colour, then keys it out. On a grey key,
  dark outlines and white strokes both survive, and the edges read as normal antialiasing on a dark or a light background.
  Without `--clear`, the script keys out `--key` (default `#0b0a0d`), which must equal the page background exactly,
  and outlines in that colour vanish. Per-theme art (`"art": { "dark": ..., "light": ... }`) still works but is rarely needed.
- `--block` (default `**/api/**`) aborts those requests and closes their WebSockets, so the capture adds no visits, votes or live cursors.
  `--block none` turns it off.
- Other flags: `--viewport` (default `1800x1100`), `--scale` (2), `--wait` in ms (3500), `--pad` in px around the crop (20).
- It prints one JSON line. If it reports that the art touches an edge, it exits 1: the canvas clipped the art. Widen or
  shift the stage with `--css` and run again. First-run example: `.stage{inset:0 auto 0 -1350px!important;width:2900px!important}`
  at the default viewport. Find the stage by inspecting the element that holds the canvas.
- Animated scenes differ per capture (a strummed string, a moving sprite). Capture several times, lay the results
  side by side, and keep the cleanest.

### 3. Fill and render

```bash
mkdir -p kit/fonts kit/logos kit/photos
cp "$SKILL_DIR/assets/template/index.html" kit/
cp "$SKILL_DIR/assets/template/config.example.json" kit/config.json   # then edit
cp <brand>/head.woff2 <brand>/body.woff2 kit/fonts/
cp <official logo files> kit/logos/                    # plus kit/logos/SOURCES.md
node "$SKILL_DIR/scripts/render.mjs" kit out           # every theme × size; exits 1 on any problem
```

The config fields and the folder are in the [template README](assets/template/README.md). Outputs are
`out/<theme>-<size>-<w>x<h>.png`. A third argument renders some sizes only: `render.mjs kit out portrait,wide`.

Render a dark and a light theme: dark for the event's own look, light for the partners' house style. A theme
with `photo` adds a duotone photo in a slanted panel, with the art over its corner; the text stays off the photo.
Read every JSON line. Fix problems by moving the numbers in `SIZES` at the top of `index.html` or by cutting copy.
Never loosen a check. A preview with an unfilled `when` fails only on the bracket check; that's expected until the time is known.

### 4. Stress-test and look

1. In a copy of the kit, fill every field with its longest likely value and render again.
2. Open every PNG at full size and at about 360 px wide. In one second, can you tell what, who, and when?
3. Get a fresh review: a new agent with no context, given only the PNGs, the posts and the references,
   asked for exact fixes (pixel values, colours, wording) and a score per theme. Apply them, render, look again.
   In the first run three rounds moved the set from "doesn't look refined" to kept.

### 5. Write the posts

Use [copy](references/copy.md). Say what people do at the event (build with AI, for example) in the poster's `sub` and in both posts.
Count the X post. Write alt text in plain words ("<Host A> and <Host B>", not "×").
Hand over the PNGs, the posts, the logo and photo sources, and the list of brackets still open. Post only when the owner asks.

## Campaign kit

For the full set, use `assets/campaign/`, not the single-poster template. Fill `campaign.json` from
[campaign.example.json](assets/campaign/campaign.example.json), drop the art in `kit/site/` and the logos in
`kit/logos/partners/{mono,color}/`, then run `node "$SKILL_DIR/scripts/render-campaign.mjs" kit out`. It renders every
poster in every theme (feed, story and square badges) and exits 1 on any problem. `scripts/make-placeholders.mjs kit`
draws stand-ins for missing files so the set renders before the art exists. The fields, the folder and the checks are in
the [campaign README](assets/campaign/README.md). How to run a campaign is in [campaign set](references/campaign-set.md).

## Sizes

| Size | Pixels | Use |
|---|---|---|
| `portrait` | 1080×1350 | LinkedIn and Instagram feed |
| `square` | 1080×1080 | Any feed |
| `landscape` | 1200×675 | X and LinkedIn at 16:9 |
| `wide` | 1920×1080 | Stream holding slate, YouTube, slides |

The site's 1200×630 Open Graph image belongs to the site, not this kit.

## Checks

`render.mjs` fails a frame when the page reports any of these:

- a text box closer than 3% of the width to an edge;
- a text box, padded by 3% of the width, with more than 0.4% of its area over art pixels (alpha above 40).
  The art shrinks first, right edge fixed, down to 70%;
- text smaller than 2% of the frame width (about 22 px at 1080);
- contrast under 4.5:1 for `text` on `bg`, `ink` on `band`, or `tagText` on `tag`;
- on a photo theme, contrast under 4.5:1 between `text` and the rendered pixels under any text box, the logo row
  included (the worst 5% of them; the band and label have their own fill);
- a `[bracket]` left in the text;
- a font, a logo, the art or the photo that did not load, or a PNG over 5 MB.

The art and photo checks read real pixels, so a sprite or a bright patch under the text fails even when the boxes look clear.

## Failure notes

| Symptom | Cause | Fix |
|---|---|---|
| The poster looks like the site's share card | Started from the brand, not from a format | Do step 1; copy a real announcement layout |
| `addStyleTag` fails with a CSP error | The site's `style-src 'self'` | The script sets `bypassCSP`; keep it |
| Art cut off on one side | The WebGL canvas ends there | Widen the stage with `--css`; the script exits 1 on edges |
| Art sits on a dark box | The site's canvas is opaque | Capture with `--clear "#808080"`, or set `--key` to the page background exactly |
| Light theme: sprites lost their dark outlines | Art keyed on the dark page colour | Recapture with `--clear "#808080"` |
| Photo with fuzzy edges, or text over a busy photo | Photo used as a background | Use a photo theme: hard-edged panel, type on solid colour |
| A dark logo disappears over a photo | Logo row runs onto a dark part of the panel | The contrast check fails it; move the panel or set `photoX`/`photoY` |
| A logo shows as text on one theme | The theme is not named `dark` or `light` and has no `base` | Set `base` on that theme |
| A logo looks smaller or higher than its partner's | Logos carry different padding and weight | The template trims to ink; balance with each host's `scale` and `dy` |
| `ERR_MODULE_NOT_FOUND: playwright` | Installed in the project, not next to the scripts | `npm i --prefix "$SKILL_DIR/scripts"` |
| `config.json` fails to load | Opened over `file://` | Use `render.mjs`; it serves the folder on 127.0.0.1 |

## Related skills

- [ad-creative-templates](../ad-creative-templates/SKILL.md): the same HTML-to-PNG method for ads at scale.
- [social-launch-post](../social-launch-post/SKILL.md): scheduling and cross-posting through an API.
- [hackathon-interest-page](../hackathon-interest-page/SKILL.md): the site the art comes from.
