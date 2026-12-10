# Performance

Measured on the second run (December 2026) with A/B builds served side by side on the same machine. Lighthouse and long-task
rows are medians of 5 runs on mobile emulation with the CPU slowed 4×. Forced layout was measured over one full scroll at
20×, because 4× barely loads a fast laptop. "After" is every rule below applied.

| | Before | After |
|---|---|---|
| Mobile TBT | 50 ms | 0 ms |
| Mobile FCP | 1229 ms | 1062 ms |
| Startup long tasks (4× CPU) | 145 ms build + 45 ms shader stall | none |
| Forced layout during one full scroll (20×) | 707 ms | 372 ms |

## Rules

- **Never build a WebGL scene in one task.** Use a `static async create()` that yields between parts (renderer, each mesh
  group, each object), then `await renderer.compileAsync(scene, camera)` before the first frame. Start any entrance
  animation's clock on the first rendered frame, not in the constructor, so the slices don't eat into it.
- Load the 3D chunk after first paint, and fetch its data in parallel with the chunk, passing the promise in.
- Never build or warm up a canvas world inside an IntersectionObserver or scroll callback. Start it in idle-time slices
  about two screens ahead, and finish it at once only if the visitor arrives first. Worst phone frame at 20× CPU: 172 ms to 58 ms.
- Keep `public/` to files the page references. It's copied into every deploy; leftovers from a rejected design added 297 KB.
- Don't call `getBoundingClientRect` inside a render loop. Read it only while a pointer is over the canvas.
- In scroll handlers, do every read before any write, and skip writes whose value hasn't changed.
- Build for `es2022` with `modulePreload: { polyfill: false }`. Every es2022 browser supports modulepreload, so Vite's polyfill is dead weight.
- Generate textures with `toBlob` and a `blob:` URL, never `toDataURL` into a CSS variable (that is a large base64 string
  encoded on the main thread and stored as a style value).
- Cloudflare static assets revalidate on every request by default. Give every unhashed file in `public/` a `Cache-Control`
  in `_headers` (fonts 30 days, art 7 days, sprites 1 day), and hashed `/assets/*` `public, max-age=31536000, immutable`.
- Import `three` from npm as usual. A custom from-source build for tree-shaking came out larger (594 KB against 588 KB).
- Pause render loops off screen, cap the device pixel ratio at about 1.5–1.75, and lower the resolution when frames run slow.
- Self-host one variable font file and preload it with `crossorigin`.
