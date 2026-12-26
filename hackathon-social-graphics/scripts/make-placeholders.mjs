// Draw plain placeholder art and logos for every file campaign.json names, so the set renders before the real art exists.
// node make-placeholders.mjs <kit-dir>
// Writes only missing files, never over an existing one (delete a placeholder to redraw it): brand.art, countdown.art, tracks[].poster.world and .art (every {size}),
// and partners[].file for both {set} values. Shapes and flat colour only; replace every file before anything is posted.
// It never makes fonts: leave brand.font.file out to use an installed family.
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';

const [kit] = process.argv.slice(2);
if (!kit) { console.error('usage: node make-placeholders.mjs <kit-dir>'); process.exit(2); }
const root = path.resolve(kit);
let D; try { D = JSON.parse(fs.readFileSync(path.join(root, 'campaign.json'), 'utf8')); }
catch (e) { console.error(`cannot read ${path.join(root, 'campaign.json')}: ${e.code === 'ENOENT' ? 'no such file' : e.message.split('\n')[0]}`); process.exit(2); }
const PAL = D.brand.palette;
// Every file the config names must resolve inside the kit; a path that escapes it stops the run before anything is written.
const inKit = (file) => { const p = path.resolve(root, file); if (!p.startsWith(root + path.sep)) { console.error(`${file} resolves outside the kit`); process.exit(2); } return p; };
const col = (v) => PAL[v] ?? v, accents = Object.entries(PAL).filter(([k]) => !['ink', 'paper', 'white'].includes(k)).map(([, v]) => v);
const sizes = (src) => (typeof src === 'string' ? [src] : Object.values(src)).flatMap((s) => s.includes('{size}') ? ['feed', 'story'].map((z) => s.replace('{size}', z)) : [s]);
const jobs = [], want = (file, kind, o = {}) => { if (!fs.existsSync(inKit(file))) jobs.push({ file, kind, ...o }); };

if (D.brand.art) want(D.brand.art, 'hero');
const CD = D.countdown;
if (CD.art) for (const [th, f] of Object.entries(typeof CD.art === 'string' ? { dark: CD.art } : CD.art)) want(f, 'object', { rect: CD.plate?.rect ?? [0.21, 0.22, 0.58, 0.47], dark: th === 'dark' });
D.tracks.forEach((t, i) => {
  const P = t.poster ?? {}, c = col(P.bg ?? t.color);
  if (P.world) for (const f of sizes(P.world)) want(f, 'world', { c, story: f.includes('story'), i });
  if (P.art?.src) for (const f of sizes(P.art.src)) want(f, 'cutout', { c: accents[(i + 2) % accents.length], i });
});

// Logos: a symbol and the partner's name, as SVG. mono = white (for dark tiles), color = symbol in colour, name in ink.
let logos = 0;
D.partners.forEach((p, i) => {
  for (const set of ['mono', 'color']) {
    const file = p.file.replace('{set}', set); if (fs.existsSync(inKit(file))) continue;
    const sym = [`<circle cx="40" cy="50" r="34"/>`, `<rect x="8" y="18" width="64" height="64" rx="10"/>`, `<path d="M40 14 76 84H4z"/>`, `<path d="M40 12 78 50 40 88 2 50z"/>`][i % 4];
    const fg = set === 'mono' ? '#ffffff' : col('ink'), sc = set === 'mono' ? '#ffffff' : accents[i % accents.length];
    const w = 110 + Math.round(p.name.length * 34);
    fs.mkdirSync(path.dirname(path.join(root, file)), { recursive: true });
    fs.writeFileSync(path.join(root, file), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} 100"><g fill="${sc}">${sym}</g>` +
      `<text x="96" y="68" fill="${fg}" font-family="Helvetica, Arial, sans-serif" font-weight="700" font-size="52">${p.name.replace(/[<>&]/g, '')}</text></svg>\n`);
    logos++;
  }
});

if (jobs.length) {
  const browser = await chromium.launch({ channel: process.env.CHROME_CHANNEL ?? 'chrome' }), page = await browser.newPage();
  for (const j of jobs) {
    const b64 = await page.evaluate(({ j, ink, paper, white, accents }) => {
      const dims = { hero: [1400, 1200], object: [1000, 820], world: [1200, j.story ? 1700 : 1300], cutout: [1000, 1000] }[j.kind];
      const c = document.createElement('canvas'); [c.width, c.height] = dims; const x = c.getContext('2d'), [W, H] = dims;
      const A = (k) => accents[k % accents.length];
      const disc = (cx, cy, r, fill, line = ink, lw = 14) => { x.beginPath(); x.arc(cx, cy, r, 0, 7); x.fillStyle = fill; x.fill(); x.lineWidth = lw; x.strokeStyle = line; x.stroke(); };
      if (j.kind === 'hero') { // a ringed planet with two moons, clear of every edge
        disc(700, 620, 380, A(0)); x.save(); x.beginPath(); x.ellipse(700, 620, 620, 150, -0.35, 0, 7); x.lineWidth = 44; x.strokeStyle = ink; x.stroke(); x.lineWidth = 26; x.strokeStyle = A(1); x.stroke(); x.restore();
        disc(250, 230, 90, A(2)); disc(1180, 1000, 70, A(3));
      } else if (j.kind === 'object') { // a screen on a stand; the screen is the plate rectangle
        const [rx, ry, rw, rh] = j.rect, body = j.dark ? paper : ink, edge = j.dark ? ink : white;
        x.fillStyle = body; x.strokeStyle = edge; x.lineWidth = 16; x.beginPath(); x.roundRect(60, 40, W - 120, H * 0.78, 48); x.fill(); x.stroke();
        x.fillStyle = A(1); x.fillRect(W * rx - 24, H * ry - 24, W * rw + 48, H * rh + 48);
        x.fillStyle = body; x.beginPath(); x.moveTo(W / 2 - 60, H * 0.78 + 40); x.lineTo(W / 2 + 60, H * 0.78 + 40); x.lineTo(W / 2 + 150, H - 12); x.lineTo(W / 2 - 150, H - 12); x.closePath(); x.fill(); x.stroke();
      } else if (j.kind === 'world') { // a full-bleed scene: the track colour with large soft shapes
        x.fillStyle = j.c; x.fillRect(0, 0, W, H);
        x.globalAlpha = 0.28; for (let k = 0; k < 7; k++) disc((k * 397 + j.i * 131) % W, 180 + ((k * 263 + j.i * 89) % (H - 200)), 110 + (k * 53) % 160, k % 2 ? white : ink, ink, 0);
        x.globalAlpha = 1; x.fillStyle = ink; x.globalAlpha = 0.18; x.fillRect(0, H * 0.82, W, H * 0.18); x.globalAlpha = 1;
      } else { // cut-out: a star, clear of every edge
        x.beginPath(); for (let k = 0; k < 10; k++) { const r = k % 2 ? 190 : 430, a = -Math.PI / 2 + k * Math.PI / 5; x.lineTo(500 + r * Math.cos(a), 500 + r * Math.sin(a)); }
        x.closePath(); x.fillStyle = j.c; x.fill(); x.lineWidth = 18; x.strokeStyle = ink; x.stroke();
      }
      return c.toDataURL('image/png').split(',')[1];
    }, { j, ink: col('ink'), paper: col('paper'), white: col('white') ?? '#ffffff', accents });
    fs.mkdirSync(path.dirname(path.join(root, j.file)), { recursive: true });
    fs.writeFileSync(path.join(root, j.file), Buffer.from(b64, 'base64'));
  }
  await browser.close();
}
console.log(JSON.stringify({ images: jobs.map((j) => j.file), logos, font: D.brand.font.file && !fs.existsSync(path.join(root, D.brand.font.file)) ? `missing ${D.brand.font.file}` : 'ok' }));
