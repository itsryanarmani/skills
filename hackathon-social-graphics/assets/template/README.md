# Template

`index.html` draws the livestream poster, one frame per load (`?size=portrait|square|landscape|wide&theme=<name>`),
from `config.json` next to it. It sets `window.__report` with `ok`, `size`, `theme`, `w`, `h` and
`problems`, then marks `body[data-ready="1"]`. `scripts/render.mjs` waits for that, screenshots `#f`
to `<theme>-<size>-<w>x<h>.png` for every theme in the config, and exits 1 if any frame has a problem.

## Folder

```text
kit/
  index.html        copied from here
  config.json       from config.example.json
  art.png           from scripts/capture-art.mjs (transparent PNG)
  logos/            official logo files, light and dark variants, plus SOURCES.md
  photos/           only for photo themes, plus SOURCES.md
  fonts/head.woff2  heading font
  fonts/body.woff2  body font
```

No fonts, logos, photos or art ship with this skill. Use open-licensed fonts (an `@fontsource` package
has them under `files/`) or ones the brand owns, and keep the licence next to them. Logos come from
the company's brand kit or its own published file. Photos are owned by the organizers, with consent
from the people in them, or licensed stock.

## Config

| Field | Meaning |
|---|---|
| `hosts` | The top-left lockup, split by thin dividers. Each is `{ name, logo, scale, dy }`. `logo` is a file or `{ dark, light }`, picked by the theme's `base`; it is trimmed to its ink and drawn at the hosts' font size times `scale`. `dy` nudges it up (negative) or down, as a share of that font size. Without a logo the name is set as text. |
| `label`, `live` | The tag above the title, for example "Livestream". `live: true` adds the broadcast dot. |
| `when` | Date and time in the outlined chip. Keep it in `[brackets]` until confirmed; the render fails while any bracket remains. |
| `title` | A string, or an array of lines. |
| `band` | Short line in the slanted band under the title. |
| `sub` | One line under the band: what people do (for example, build with AI). |
| `lines` | At most two short facts, side by side. |
| `foot` | Optional bottom line, for a short URL. |
| `art` | Art file, or `{ dark, light }` picked by `base`. Its ratio is read from the file. |
| `themes` | One entry per output, keyed by name. See below. |

Each theme:

| Key | Meaning |
|---|---|
| `base` | `"dark"` or `"light"`: which logo and art variant to use. Defaults to the theme's own name, so set it on any theme not named `dark` or `light`. |
| `bg`, `text` | Frame background and main text colour. |
| `band`, `ink` | Band fill and the text on it. |
| `tag`, `tagText`, `dot` | Label fill, its text, and the broadcast dot. |
| `photo` | A photo file. Turns on the photo layout: the photo is drawn as a duotone inside a slanted (-14°) panel, the art moves to the panel's corner, and the text stays on solid colour. No scrims or feathering. |
| `photoStops` | Three colours for the duotone, dark to light. Default `["#2b0b73", "#7c34ff", "#efe6ff"]`. |
| `photoX`, `photoY` | Crop focus inside the panel, 0 to 1. Default 0.5. |
| `art` | Overrides the top-level `art` for this theme; `false` hides it. |
| `artScale` | Multiplies the art width for this theme. |

Every colour pair must reach 4.5:1: `text` on `bg`, `ink` on `band`, `tagText` on `tag`. On a photo theme,
`text` is also measured against the rendered pixels under every text box, the logo row included.

## Sizes

`SIZES` at the top of `index.html` holds one row per size, in px unless noted:

| Key | Meaning |
|---|---|
| `w`, `h`, `pad` | Frame size and the margin to its edge. |
| `art` | `[right, top, width]` of the art. `right` may be negative to bleed off the edge. |
| `panel` | `[x, y, w, h]` of the photo panel, as fractions of the frame. |
| `artPhoto` | `[right, top, width]` of the art on a photo theme. |
| `f` | Font sizes: `hosts`, `label`, `title`, `band`, `sub`, `line`, `foot`. |

The hosts sit top-left and the copy sits on the bottom margin, growing upward. To add a size, add a row here
and its name to `list` in `scripts/render.mjs`, then render, read the report, and adjust until it passes.
