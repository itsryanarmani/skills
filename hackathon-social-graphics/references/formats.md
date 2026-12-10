# Formats

Pick the format from the news, not from the brand. These are the shapes that big events and
their partners used on X, seen in December 2026. Take the structure. Never take the artwork.

| News | Format | Traits to copy | Seen at |
|---|---|---|---|
| The event is on a partner's livestream | **Livestream poster** (the template) | Host names top-left with a thin divider; a "Livestream" tag with a broadcast dot, next to an outlined date and time chip; one big topic title; art or speaker photos on the right; nothing else | Developer livestream posts from large tech companies |
| A partner or cohost joins | **Partner card** | A framed card split into panels: partner name, what they bring (prize, track), a URL pill at the bottom, the event mark small in a corner | ETHGlobal partner announcements; Cal Hacks cohost reveal |
| A person speaks or hosts | **Speaker poster** | "AMA with" or "Keynote" small, the name huge, one role line, a date and time row with icons, a cutout photo | Hack Club AMA; Hack the North keynote speakers |
| Many sponsors | **Sponsor wall** | "Thank you sponsors" title, logos in white tiles on a grid, tiers by tile size | Hack the North, HackMIT |
| Applications open, a deadline | **Countdown** | One number huge ("3 days left"), one line, the event art | Hack the North, Cal Hacks |
| Weeks of promo (save the date, join, cities, tracks, partners) | **Campaign set** | See [campaign set](campaign-set.md): site art on every poster, a sponsor strip at the foot | Hack the North, nwPlus, DeltaHacks |

Only the livestream poster is built into `assets/template/index.html`, with art alone or with a duotone
photo panel (a photo theme). To add another format,
copy the template, change the markup and `SIZES`, and keep the report and checks unchanged.

## Contact sheet

Collect the images on an X search page and lay them out in one grid, then screenshot it.
Run this with the browser tool's JavaScript runner after scrolling the results:

```js
const seen = new Map();
for (let i = 0; i < 8; i++) {
  document.querySelectorAll('article').forEach((a) => {
    const img = a.querySelector('img[src*="pbs.twimg.com/media"]'); if (!img || seen.has(img.src)) return;
    seen.set(img.src, (a.querySelector('[data-testid="User-Name"]')?.innerText || '').split('\n')[1]);
  });
  scrollBy(0, 2200); await new Promise((r) => setTimeout(r, 1300));
}
const d = document.createElement('div');
d.style.cssText = 'position:fixed;inset:0;z-index:99999;background:#222;display:grid;grid-template-columns:repeat(4,1fr);gap:6px;padding:6px';
[...seen.keys()].slice(0, 16).forEach((u, i) => { const im = new Image(); im.src = u.replace(/name=\w+/, 'name=small');
  im.style.cssText = 'width:100%;height:180px;object-fit:contain;background:#000'; im.title = i; d.append(im); });
document.body.append(d); [...seen.values()].slice(0, 16).map((who, i) => `${i} ${who}`).join('\n');
```

Then screenshot. Swap in `name=medium` and two columns to read a few closely. Reload the page to remove the grid.

## What made the first draft fail

It started from the site's share card and added a pill with the news. In the feed the news was the
smallest line, and the image read as a repost of the site card. The livestream poster fixed it: the hosts
are the first thing you read, then "Livestream" and the time, then the event.
