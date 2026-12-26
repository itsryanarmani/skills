// Render the campaign set (posters.html and sponsors.html) to PNG and fail on any problem a page or the layout checks report.
// node render-campaign.mjs <kit-dir> <out-dir> [filter]
//   filter: comma-separated parts of the file name, e.g. "welcome,badge" or "save-the-date-dark".
// File names, themes, tracks, partners and countdown days all come from <kit-dir>/campaign.json.
// posters.html, sponsors.html and layout-check.js are served from the kit when it has its own copy, else from assets/campaign.
// NOCHECK=1 skips layout-check.js (the in-page checks still run). Exits 1 if any frame has a problem or the filter matches nothing.
// Needs Google Chrome, or `npx playwright install chromium` and CHROME_CHANNEL=chromium.
import { chromium } from 'playwright';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const [kit, out, filter] = process.argv.slice(2);
if (!kit || !out) { console.error('usage: node render-campaign.mjs <kit-dir> <out-dir> [filter]'); process.exit(2); }
const root = path.resolve(kit), assets = fileURLToPath(new URL('../assets/campaign/', import.meta.url));
const types = { '.html': 'text/html', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const own = (name) => fs.existsSync(path.join(root, name)) ? path.join(root, name) : path.join(assets, name);

// fetch() of campaign.json is blocked on file://, so serve the kit over http, on this machine only.
const server = http.createServer((q, s) => {
  let p; try { p = path.join(root, decodeURIComponent(new URL(q.url, 'http://x').pathname)); } catch { p = ''; }
  if (['posters.html', 'sponsors.html'].includes(path.basename(p)) && path.dirname(p) === root) p = own(path.basename(p));
  else if (!(p === root || p.startsWith(root + path.sep))) p = '';
  if (!p || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { s.writeHead(404); return s.end(); }
  s.writeHead(200, { 'content-type': types[path.extname(p)] ?? 'application/octet-stream' }); fs.createReadStream(p).pipe(s);
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const base = `http://127.0.0.1:${server.address().port}/`;
const CHECK = fs.readFileSync(own('layout-check.js'), 'utf8');
let D; try { D = JSON.parse(fs.readFileSync(path.join(root, 'campaign.json'), 'utf8')); }
catch (e) { console.error(`cannot read ${path.join(root, 'campaign.json')}: ${e.code === 'ENOENT' ? 'no such file' : e.message.split('\n')[0]}`); process.exit(2); }

// Every job: page, folder, file stem, query. Feed and story for posters, square for badges, every theme in brand.themes.
const jobs = [], FT = ['feed', 'story'], TH = Object.keys(D.brand.themes);
const add = (page, dir, stem, q, sizes = FT) => { for (const th of TH) for (const sz of sizes) jobs.push({ page, dir, stem, q: { ...q, size: sz, theme: th } }); };
const M = (...a) => add('posters.html', 'marketing', ...a), SP = (...a) => add('sponsors.html', 'sponsors', ...a);
M(D.save.slug, { g: 'save' });
M(D.join.slug, { g: 'join' });
D.tracks.forEach((t, i) => M(`track-${i + 1}-${t.id}`, { g: 'track', id: t.id }));
M(D.hybrid.slug, { g: 'hybrid' });
M(D.facts.slug, { g: 'facts' });
for (const n of D.countdown.days) M(`${D.countdown.slug}-${String(n).padStart(2, '0')}`, { g: 'countdown', n });
D.partners.forEach((p) => SP(`${D.welcome.slug}-${p.id}`, { g: 'welcome', id: p.id }));
SP(D.wall.slug, { g: 'wall' });
D.partners.forEach((p) => SP(`${D.badge.slug}-${p.id}`, { g: 'badge', id: p.id }, ['square']));
// Two jobs with one file name would overwrite each other: slugs and ids must differ.
const names = jobs.map((j) => `${j.dir}/${j.stem}-${j.q.theme}-${j.q.size}`), dup = names.find((n, i) => names.indexOf(n) !== i);
if (dup) { console.error(`two graphics would both be written to ${dup}: make the slugs and ids unique`); process.exit(2); }

const browser = await chromium.launch({ channel: process.env.CHROME_CHANNEL ?? 'chrome' });
let failed = 0, done = 0;
for (const j of jobs) {
  const name = `${j.stem}-${j.q.theme}-${j.q.size}`;
  if (filter && !filter.split(',').some((f) => name.includes(f))) continue;
  // The page owns the frame size; a tall viewport fits every size, and only #f is captured.
  // A frame that errors fails alone: its problems are reported and the run goes on.
  const page = await browser.newPage({ viewport: { width: 1200, height: 2000 }, deviceScaleFactor: 1 }), errs = [];
  page.on('pageerror', (e) => errs.push(String(e.message).split('\n')[0]));
  let report, file = null, kb = 0;
  try {
    const res = await page.goto(`${base}${j.page}?${new URLSearchParams(j.q)}`);
    if (!res.ok()) throw new Error(`HTTP ${res.status()} for ${j.page}`);
    await page.waitForSelector('body[data-ready="1"]', { state: 'attached', timeout: 20000 });
    report = await page.evaluate(() => window.__report);
    if (process.env.NOCHECK !== '1' && report.w) report.problems.push(...await page.evaluate(`(async () => { ${CHECK}; return await layoutCheck(); })()`));
    if (report.w) {
      fs.mkdirSync(path.join(out, j.dir), { recursive: true });
      file = path.join(out, j.dir, `${name}-${report.w}x${report.h}.png`);
      await page.locator('#f').screenshot({ path: file });
      kb = Math.round(fs.statSync(file).size / 1024);
      if (kb > 5120) report.problems.push(`${(kb / 1024).toFixed(1)} MB is over 5 MB`);
    }
  } catch (e) {
    report = { problems: errs.length ? errs : [String(e.message).split('\n')[0]] };
  } finally { await page.close(); }
  const ok = report.problems.length === 0; if (!ok) failed++;
  console.log(JSON.stringify({ ok, name, file, kb, problems: report.problems }));
  done++;
}
console.log(`${done} rendered, ${failed} with problems`);
await browser.close(); server.close();
if (!done) console.log(`the filter "${filter}" matches no graphic`);
process.exit(failed || !done ? 1 : 0);
