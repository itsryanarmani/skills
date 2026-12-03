# Partners, prizes and the livestream

Add these once partners start saying yes, between T-8 and T-6. The page is still a coming-soon page: it shows who is
confirmed and what is possible, and says plainly that the list can change. Every line of copy below is the minimum its
section needs, so the barebones rule still applies.

Written from the second run (December 2026). Two directions failed: a draft in the site's own theme with weak craft
("too AI, not polished"), and a generic sponsor board and prize table ("boring and out of place"). The version that
stayed was the site-themed draft with craft fixes from two fresh reviewers.

**"More polished, like the references" means fixing craft inside the site's own theme.** Keep its colours, slants,
motifs and display type. From the references, take only their discipline: alignment, tiering, real logos and honest labels.

## Source of truth

- The partner tracker decides who appears: a sheet with a **Confirmed** tab listing partner, status, what they give and the next step.
  Only rows marked `Confirmed` go on the page. `Offer`, `Asking for more` and `Call booked` stay off.
- **Hosted by** is a claim. Use it only for the organization the owner names as host. A large partner that runs a
  livestream with you is still a partner.
- Prize lists in the planning doc marked with `*` or "TBD" are tentative. Never invent amounts.
- Ask which partners approved logo use, and get the owner's go-ahead before the page goes live with the others.

## Research

Capture the sponsor, prize and livestream sections of 4–6 large hackathons at 1440 and 390 px
(Hack the North, Cal Hacks, HackHarvard, TreeHacks, ETHGlobal). They share three things:

- Real logo files, never names typed out.
- Tiers shown by tile size (1-up, 2-up, 4-up) rather than labels.
- A calm structure sitting on the event's own art.

Upcoming events usually leave prizes off. If yours shows them, one plain sentence covers the uncertainty.

## Partner wall

- A display-size **Partners** heading, a small **Hosted by** label, one full-width host tile, then a 4-column partner grid.
- Tiles use the track colours at rest, with each logo in ink from a mono SVG sprite (`currentColor`). Each tile links
  to the partner's site, so the hover lift means something.
- End with a dashed **Your logo here** tile that fills the last row and opens a "Partner with us" sheet.
- Getting logos, only for partners whose logo use is approved:
  - Take each wordmark from the company's site header (`document.querySelector('header a[href="/"] svg').outerHTML`),
    its `/brand` page, or Wikimedia Commons.
  - If a site blocks headless Chromium, run Playwright with `channel: 'chrome', headless: false`.
  - If only a raster exists, threshold it with Pillow, trace it with `potrace`, and record that it was traced.
- Build the sprite with a script:
  - Strip editor metadata (one Inkscape attribute breaks the whole sprite; check with `xmllint --noout`), clip paths
    and inline `style="fill:…"`.
  - Start each `viewBox` at `0 0` and trim it to the drawing, or the logo sits off-centre.
  - Balance optical weight per logo with a scale variable.

## Prizes

- Heading **Prizes include**. After the cards, one line: "More prizes to be announced. We're still lining them up, so this list
  can change." The owner preferred this line to a "Not final" stamp.
- Colour cards in a 4-column grid: two 2-wide headline cards first, then full rows of four. A 2-wide card fills any gap in the last row.
- Each card: a pixel icon top right, the prize at the bottom, and the giver underneath. Use `grid-template-rows:1fr auto minmax(1.6em,auto)`,
  so titles line up and a two-line giver can't overlap the title.
- Pixel icons are string grids merged into one `<path>`, all at one pixel size, with no duplicates. Don't rotate them on hover
  (it blurs the pixels); a `steps(2)` bob is fine. Avoid shapes that read as a non-partner's logo.
- Put per-participant perks in the last card.

## Livestream

- A tag with a hollow ring that fills only when live, a heading ending in the partner's logo (inside the `h2`, so screen
  readers get the full sentence), **Remind me**, and "Date soon" until the date is set.
- **Remind me** opens the signup sheet with its own title and button label, and records a normal list signup.
- The art is a flat CSS TV: thick bezel, stand, colour bars in the track colours, light grain and scanlines, and a
  "<Event> / Stand by" card. The pointer rolls the bars slightly (ease-out; an overshoot exposes the bezel behind them).
  Pause the grain animation while the section is off screen.

## Rules and FAQ

- **The rules**: a 1:2 grid with "Who can build" on the left (cities, size, details to come) and a numbered, ruled list on the right.
- **Questions**: native `<details>` rows (keyboard-accessible with no JS) and a plus mark that turns 45°. Animate opening with
  `details::details-content` (`block-size` and `content-visibility` transitions, `allow-discrete`) plus
  `interpolate-size:allow-keywords` on `:root`. Only Chromium animates it for now; elsewhere it opens instantly, which is fine.
- List every in-person city wherever cities appear, and keep the lists in step.

## Header

- One bar on the page's slant: brand | on-page nav | **Join the list**. Hover and the current section fill with that link's colour.
- Keep a small script that caches section tops (ResizeObserver) and sets `aria-current` on rAF-throttled scroll.
  Sections with no link (an idea wall, the livestream) light nothing.
- Over the hero, show only the links, on a transparent bar. The brand and Join fade in further down, using
  `visibility:hidden` while faded so they leave the tab order.
- Hide on scroll down and show on scroll up. A nav click scrolls down, so set `data-jump` on click and clear it on `scrollend`,
  with a timeout of about 1.5 s for jumps that don't scroll.
  Add `.bar:focus-within{transform:none}`.
- Drop the brand text where the bar gets tight. On phones, the nav becomes a second row that scrolls sideways. Make every target at least 44px.

## Layout rules from review

- On phones, never skew a whole grid. Over a tall stack the slant adds up and cards drift off-screen.
  Skew each card instead, and give the icon its own row above the title.
- On desktop, inset a skewed grid by half its height × tan(slant), so the outer corners land on the page gutter.
- Give every section the same bottom padding as its top. The next section's slanted edge makes smaller values look lopsided.
- A white tile on a near-white background disappears; use the ink colour.
- Sheets carry the same consent line as the hero form.

## Then

Update the closing line that said what was still open. Screenshot each new section at 1440×900 and 390×844, read the
console, and run two fresh reviewers: one for clarity and honesty, one for visual craft.
