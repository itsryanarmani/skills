// Capture the hero art from your own live site as a transparent, cropped PNG.
// node capture-art.mjs --url https://<site>/ --out art.png [--hide ".copy,.nav"] [--css "..."]
//   [--block "**/api/**"] [--viewport 1800x1100] [--scale 2] [--wait 3500] [--key "#0b0a0d"] [--clear "#808080"] [--pad 20]
// --clear repaints a WebGL canvas's clear colour and the page background, then keys on it. Neutral grey keeps dark outlines
// and white strokes, so one art file works on dark, light and photo backgrounds.
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const url = arg('url'), out = arg('out', 'art.png');
const clear = arg('clear'), key = clear ?? arg('key', '#0b0a0d');
if (!url || !/^#[0-9a-f]{6}$/i.test(key)) { console.error('usage: node capture-art.mjs --url <page> --out art.png [--hide sel] [--css css] [--block glob|none] [--viewport WxH] [--scale n] [--wait ms] [--key #rrggbb] [--clear #rrggbb] [--pad px]'); process.exit(2); }
const [w, h] = arg('viewport', '1800x1100').split('x').map(Number), scale = Number(arg('scale', 2));

const browser = await chromium.launch({ channel: process.env.CHROME_CHANNEL ?? 'chrome' });
// The site's CSP blocks injected styles, so bypass it for this capture only.
const page = await browser.newPage({ bypassCSP: true, viewport: { width: w, height: h }, deviceScaleFactor: scale });
if (clear) await page.addInitScript((hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  for (const C of [window.WebGLRenderingContext, window.WebGL2RenderingContext]) { const orig = C.prototype.clearColor; C.prototype.clearColor = function () { return orig.call(this, r, g, b, 1); }; }
}, clear);
// Block the API and its WebSockets so the capture never counts as a visit, a vote or a live cursor.
const block = arg('block', '**/api/**');
if (block !== 'none') { await page.route(block, (r) => r.abort()); await page.routeWebSocket(block, (ws) => ws.close()); }
await page.goto(url, { waitUntil: 'networkidle' });
const hide = arg('hide'), css = arg('css', '');
// With --clear, the page around the canvas takes the key colour too.
const paint = clear ? `html,body,main,section,header,div:not(:has(canvas)){background:${clear}!important;background-image:none!important}` : '';
await page.addStyleTag({ content: `${paint}${hide ? `${hide}{display:none!important}` : ''}${css}` });
await page.evaluate(() => dispatchEvent(new Event('resize')));
await page.waitForTimeout(Number(arg('wait', 3500)));
const shot = (await page.screenshot()).toString('base64');

// Key out the background colour and crop to what is left, inside the browser.
const result = await page.evaluate(async ({ shot, key, pad }) => {
  const img = new Image(); img.src = 'data:image/png;base64,' + shot; await img.decode();
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const x = c.getContext('2d'); x.drawImage(img, 0, 0);
  const d = x.getImageData(0, 0, c.width, c.height), p = d.data, [kr, kg, kb] = [1, 3, 5].map((i) => parseInt(key.slice(i, i + 2), 16));
  let L = c.width, T = c.height, R = 0, B = 0;
  for (let i = 0; i < p.length; i += 4) {
    const diff = Math.max(Math.abs(p[i] - kr), Math.abs(p[i + 1] - kg), Math.abs(p[i + 2] - kb));
    const a = diff < 6 ? 0 : Math.min(1, (diff - 6) / 42);
    // Edge pixels are a mix of art and key: take the key back out so no fringe of its colour remains.
    if (a > 0 && a < 1) { p[i] = Math.max(0, Math.min(255, (p[i] - (1 - a) * kr) / a)); p[i + 1] = Math.max(0, Math.min(255, (p[i + 1] - (1 - a) * kg) / a)); p[i + 2] = Math.max(0, Math.min(255, (p[i + 2] - (1 - a) * kb) / a)); }
    p[i + 3] = Math.round(a * 255);
    if (diff > 24) { const n = i / 4, X = n % c.width, Y = (n / c.width) | 0; if (X < L) L = X; if (X > R) R = X; if (Y < T) T = Y; if (Y > B) B = Y; }
  }
  if (R < L) return { error: 'nothing but background: check --hide and --key' };
  x.putImageData(d, 0, 0);
  const edges = { left: L <= 2, top: T <= 2, right: R >= c.width - 3, bottom: B >= c.height - 3 };
  L = Math.max(0, L - pad); T = Math.max(0, T - pad); R = Math.min(c.width - 1, R + pad); B = Math.min(c.height - 1, B + pad);
  const o = document.createElement('canvas'); o.width = R - L + 1; o.height = B - T + 1; o.getContext('2d').drawImage(c, L, T, o.width, o.height, 0, 0, o.width, o.height);
  return { png: o.toDataURL('image/png').split(',')[1], w: o.width, h: o.height, edges };
}, { shot, key, pad: Number(arg('pad', 20)) });
await browser.close();

if (result.error) { console.error(result.error); process.exit(1); }
fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
fs.writeFileSync(out, Buffer.from(result.png, 'base64'));
const cut = Object.entries(result.edges).filter(([, v]) => v).map(([k]) => k);
console.log(JSON.stringify({ out, width: result.w, height: result.h, ratio: +(result.w / result.h).toFixed(4), touches: cut }));
// Art that touches the frame edge was probably clipped by its canvas: widen the stage with --css and run again.
if (cut.length) { console.error(`art touches the ${cut.join(', ')} edge: it may be clipped`); process.exit(1); }
