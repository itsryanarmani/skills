// Render every size of the kit to PNG and fail on any problem the page reports.
// node render.mjs <kit-dir> <out-dir> [size,size,...]
import { chromium } from 'playwright';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const [kit, out, only] = process.argv.slice(2);
if (!kit || !out) { console.error('usage: node render.mjs <kit-dir> <out-dir> [portrait,square,landscape,wide]'); process.exit(2); }
const list = only ? only.split(',') : ['portrait', 'square', 'landscape', 'wide'];
const root = path.resolve(kit), types = { '.html': 'text/html', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };

// fetch() of config.json is blocked on file://, so serve the folder over http.
const server = http.createServer((q, s) => {
  let p; try { p = path.join(root, decodeURIComponent(new URL(q.url, 'http://x').pathname)); } catch { p = ''; }
  if (!(p === root || p.startsWith(root + path.sep)) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { s.writeHead(404); return s.end(); }
  s.writeHead(200, { 'content-type': types[path.extname(p)] ?? 'application/octet-stream' }); fs.createReadStream(p).pipe(s);
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok)); // never serve the kit beyond this machine
const base = `http://127.0.0.1:${server.address().port}/index.html`;

fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ channel: process.env.CHROME_CHANNEL ?? 'chrome' });
let failed = 0;
// Every theme in config.json, or one default.
const cfg = JSON.parse(fs.readFileSync(path.join(root, 'config.json'), 'utf8')), themes = Object.keys(cfg.themes ?? { dark: 0 });
for (const theme of themes) for (const key of list) {
  // The page owns the sizes; a big viewport fits any of them, and only #f is captured.
  const page = await browser.newPage({ viewport: { width: 2000, height: 1400 }, deviceScaleFactor: 1 });
  await page.goto(`${base}?size=${key}&theme=${theme}`);
  await page.waitForSelector('body[data-ready="1"]', { timeout: 15000 });
  const report = await page.evaluate(() => window.__report);
  const file = path.join(out, `${theme}-${key}-${report.w}x${report.h}.png`);
  await page.locator('#f').screenshot({ path: file });
  const kb = Math.round(fs.statSync(file).size / 1024);
  if (kb > 5000) report.problems.push(`${kb} KB is over 5 MB`);
  report.ok = report.problems.length === 0; if (!report.ok) failed++;
  console.log(JSON.stringify({ ...report, file, kb }));
  await page.close();
}
await browser.close(); server.close();
process.exit(failed ? 1 : 0);
