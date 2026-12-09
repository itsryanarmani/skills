---
name: deslop-ui
description: "Remove AI-default design from web pages, app UI and slide decks. Grep checks and a review gate for the convergent look: indigo-violet gradients, gradient headline text, default type stacks, kickers over every heading, emoji feature grids, three equal cards, glowing pricing tier, glassmorphism, invented logos and stats, and deck tells such as title-plus-bullets on every slide. Use before you ship a landing page, dashboard, component or deck. Routes deeper craft work to design-taste, impeccable and ui-craft-review. Part of the deslop family."
---

# deslop-ui

Models pick the most probable output, and most tools assemble from the same kit
(Tailwind, shadcn/ui, Lucide, Inter). So generated pages converge. The fix is a
decision per element that you can state. A tell you chose and can defend stays.

Siblings: `deslop` (router), `deslop-writing` (all page and slide copy), `deslop-image`.
Deeper craft: `design-taste`, `impeccable` (critique, audit, polish), `ui-craft-review`
(the craft floor), `better-design`, `slides`, `dataviz`.
Upstream scanners: yetone/kill-ai-slop (`scan.mjs`), Nutlope/hallmark (`sloplint`), or
`npx impeccable detect`.

## Before you build

1. State the page's job and where the category puts the main action.
2. Read the repo first: fonts, palette, tokens, `design.md`, `.agents/context.yaml`.
3. Pick the typeface, one accent, radius and shadow tokens. Do not accept framework defaults.
4. Collect real screenshots, photos, numbers and quotes. Invent nothing.
5. Pick each section's layout by its job, not by a template.
6. Build the hero, render it, look at it cold, then build the rest.

## Page tells

| Tell | Check | Fix |
|---|---|---|
| Indigo-to-violet gradient | `rg -i 'from-(indigo\|violet\|purple)-[0-9]+'` and `rg -i '#6366f1\|#8b5cf6\|#7c3aed'` | One accent with a reason |
| Gradient headline text | `rg 'bg-clip-text.*text-transparent\|background-clip:\s*text'` | Solid color; hierarchy by size and space |
| Default type stack | `rg -i 'font-family'` and the Tailwind config | A face chosen for the brand; also avoid the newer defaults (Space Grotesk, Geist, Instrument Serif, Fraunces) |
| Kicker over every heading | `rg -i 'uppercase.*tracking-(wide\|wider\|widest)'` | Delete kickers that restate the heading |
| Full-sentence display headline | `rg 'text-(5\|6\|7\|8\|9)xl'`; more than six words at that size? | A few words; the sentence goes in the subline |
| Emoji feature grid | `rg -P '[\x{1F300}-\x{1FAFF}\x{2600}-\x{27BF}]'` in markup | One icon set, or none |
| Three equal feature cards | Three same-size cards with icon, title and two lines? | Let content set the shape: table, list, annotated screenshot |
| Glowing middle pricing tier | Is the middle card scaled, glowing and badged by default? | A compare table from the real offer |
| Glassmorphism everywhere | `rg -c 'backdrop-blur\|backdrop-filter'` | Flat surfaces, hairline borders |
| Radial glow and colored shadows | `rg 'radial-gradient\|shadow-(purple\|violet\|indigo)'` | One flat background; a glow must point at something |
| Pulsing "Now live" pill | `rg 'animate-pulse\|animate-ping'` | A flat dot and a word, only for a real state |
| Colored left border on every card | `rg -c 'border-l-4'` | Whitespace and alignment |
| Untouched component defaults | Same radius and shadow on every element? | Radius and shadow tokens by role |
| Centered everything, blob hero art | Is every block centered? Is the hero a 3D blob? | Left-align body text; a real product screenshot |
| Invented logos, testimonials, stats | Can you trace each number and quote? | Remove, or mark `[DATA NEEDED]` |
| Form that thanks without sending | Trace the submit handler to an endpoint | Wire it, or remove it |
| Broken floor: phone layout, contrast, focus | Screenshots at 360, 768, 1280; contrast at least 4.5:1; tab through | Floor failures always block shipping |

## Slide tells

| Tell | Check | Fix |
|---|---|---|
| Something above the title (kicker, pill) | Is the title the first element? | Open with the title |
| Overlaps, overflow, placeholder text | Render each slide at full size; OCR for "Click to add" | Fix each slide |
| Title plus bullets on every slide | Slide-sorter view | Pick a layout per slide's job; no two in a row alike |
| Generic titles ("Overview", "Key insights") | Read the titles alone. Do they tell the story? | Sentence titles that state the takeaway |
| Takeaway banner at the bottom, colored edge strip | Look at each slide | Put the takeaway in the title; drop the strip |
| Accent color on everything | Count accent uses per slide | Accent only on the one key item |
| Chart junk and stat tiles | 3D pies, full gridlines, tiles without context? | Gray context, accent on the point, a label (`dataviz`) |
| Tidy future-outlook ending | What does the last slide ask for? | End on the decision or the ask, with a date |
| Regenerating to fix sameness | Did you regenerate the deck? | Edit the layouts; regeneration returns the same ones |

## Review gate

Ship only when every box is true:

- [ ] A scanner ran, and you confirmed or defended each hit in writing.
- [ ] Screenshots at 360, 768 and 1280 show no horizontal scroll and no clipped hero.
- [ ] Body contrast is at least 4.5:1, focus is visible, reduced motion is honored.
- [ ] Copy passes `deslop-writing/scripts/slop_check.py`, and no fact is invented.
- [ ] Every style value comes from a token. One accent, two typefaces at most.
- [ ] A fresh-context reviewer looked at the screenshots.
- [ ] Cover the logo. If the page could be a competitor's, redo it.

Sources: yetone/kill-ai-slop, Nutlope/hallmark, funboy322/avoid-ai-design, and the
Analyst Academy study of AI deck tells (aa-not-ai-decks.vercel.app).
