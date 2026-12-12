// Layout checks, run inside each rendered page by scripts/render-campaign.mjs (page.evaluate).
// Reads window.__frame = { W, H, P, ST?, SL?, SB? } from the page. Roles come from class names:
//   .mark = brand lockup; .sl .tag .plate .field .tile .bar .band .onband = plates (copy on its own ground);
//   other .t = plain text; .art = placed art (data-under="1": plates may sit on it); .world = full-bleed capture;
//   .bnd = full-bleed colour band; .sp = partner strip; .cur.pin = a cursor pointing at one item;
//   [data-even] = a stack whose gaps must match; [data-onband] = copy that belongs on a band or the strip;
//   [data-rg] = the poster's vertical rhythm (with data-rg-strip on #f the strip edge is the last stop).
// Each check is one named function; every threshold is here.
const CHECK = {
  LOCKUP_ART_GAP: 12,   // px of clear space between art ink and the lockup
  ART_GAP: 8,           // px of clear space between art ink and text or plates
  WORLD_LOCKUP_GAP: 12, // px between the lockup and the top of a full-bleed capture
  NEAR_MISS: 8,         // px: two boxes closer than this (but not touching) is a flaw
  STRIP_GAP: 16,        // px of clear space above the partner strip
  SLIVER_MIN: 0.004,    // cuts under this share of the art are treated as no cut
  SLIVER_MAX: 0.15,     // a cut by an edge or the strip must hide at least this share, or none
  MARGIN_TOL: 8,        // px a glyph may pass the side margin (plus MARGIN_TOL_EM of its size)
  MARGIN_TOL_EM: 0.05,
  TIP_LINE: 68,         // px: slanted plate tips (skew included) stay inside this line
  SKEW: 0.125,          // tan of the plate skew, for the tip overhang
  STACK_SPREAD: 4,      // px: largest minus smallest gap in a [data-even] stack
  RHYTHM_SPREAD: 12,    // px: largest minus smallest gap between [data-rg] stops
  ALPHA: 40,            // alpha above which an art pixel counts as ink
};

async function layoutCheck() {
  const L = window.__frame, f = document.getElementById('f'), F = f.getBoundingClientRect();
  if (!L) return ['page did not publish its frame'];
  const ctx = { L, f, F, out: [] };
  ctx.rel = (r) => ({ l: r.left - F.left, t: r.top - F.top, r: r.right - F.left, b: r.bottom - F.top });
  ctx.label = (el) => `${(el.getAttribute('class') || el.tagName).split(' ')[0]} "${(el.getAttribute('aria-label') || el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 22)}"`;
  ctx.stripY = (x) => L.ST == null ? Infinity : L.ST + L.SL * (1 - Math.min(Math.max(x, 0), L.W) / L.W);
  ctx.textRects = (el) => { const res = [], tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let nd; (nd = tw.nextNode());) { if (!nd.data.trim()) continue; const rg = document.createRange(); rg.selectNodeContents(nd);
      res.push(...[...rg.getClientRects()].map(ctx.rel).filter((q) => q.r - q.l > 1).map((q) => ({ ...q, px: parseFloat(getComputedStyle(nd.parentElement).fontSize) }))); }
    return res; };
  ctx.arts = await collectArts(ctx);
  ctx.items = collectItems(ctx);
  for (const check of [checkArtOverlap, checkWorldUnderLockup, checkBoxOverlap, checkBandStraddle, checkStripGap,
    checkArtSlivers, checkCanvasCuts, checkSideMargins, checkPlateTips, checkPinEdges, checkStackGaps, checkRhythm, checkOrphans]) check(ctx);
  return [...new Set(ctx.out)];
}

/* placed art: its ink box and a pixel hit test (an art with no visible pixel is reported and skipped) */
async function collectArts({ f, rel, out }) {
  const arts = [];
  for (const el of f.querySelectorAll('.art')) {
    const url = (getComputedStyle(el).backgroundImage.match(/url\("?(.*?)"?\)/) || [])[1]; if (!url) continue;
    const img = new Image(); img.src = url; await img.decode();
    const b = rel(el.getBoundingClientRect()), w = Math.max(1, Math.round(b.r - b.l)), h = Math.max(1, Math.round(b.b - b.t));
    const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const x = cv.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0, w, h);
    const d = x.getImageData(0, 0, w, h).data; let l = w, t = h, r = -1, bb = -1;
    for (let i = 3, n = 0; i < d.length; i += 4, n++) if (d[i] > CHECK.ALPHA) { const X = n % w, Y = (n / w) | 0; if (X < l) l = X; if (X > r) r = X; if (Y < t) t = Y; if (Y > bb) bb = Y; }
    if (r < 0) { out.push(`art ${url.split('/').pop()} is empty`); continue; } // no pixel above ALPHA: nothing to measure
    const ink = { l: b.l + l, t: b.t + t, r: b.l + r + 1, b: b.t + bb + 1 };
    const hit = (q, m) => { const L0 = Math.max(Math.floor(q.l - m - b.l), 0), T0 = Math.max(Math.floor(q.t - m - b.t), 0), R0 = Math.min(Math.ceil(q.r + m - b.l), w), B0 = Math.min(Math.ceil(q.b + m - b.t), h);
      if (R0 <= L0 || B0 <= T0) return 0; const dd = x.getImageData(L0, T0, R0 - L0, B0 - T0).data; let k = 0; for (let i = 3; i < dd.length; i += 4) if (dd[i] > CHECK.ALPHA) k++; return k; };
    arts.push({ el, ink, hit, under: el.dataset.under === '1', name: url.split('/').pop() });
  }
  return arts;
}

/* every box that matters, with its role */
function collectItems({ f, rel }) {
  const PLATE = '.sl,.tag,.plate,.field,.tile,.bar,.band,.onband', inside = (el, sel) => !!el.parentElement?.closest(sel);
  const locks = [...f.querySelectorAll('.mark')];
  const plates = [...f.querySelectorAll(PLATE)].filter((el) => !inside(el, `.mark,.sp,${PLATE}`));
  const texts = [...f.querySelectorAll('.t')].filter((el) => !el.matches(`.mark,${PLATE}`) && !inside(el, `.mark,.sp,${PLATE}`));
  const strip = [...f.querySelectorAll('.sp .lab, .sp canvas')], pins = [...f.querySelectorAll('.cur.pin')];
  return [...locks.map((el) => ['lockup', el]), ...plates.map((el) => ['plate', el]), ...texts.map((el) => ['text', el]), ...strip.map((el) => ['strip', el]), ...pins.map((el) => ['pin', el])]
    .map(([kind, el]) => ({ kind, el, r: rel(el.getBoundingClientRect()) }));
}

/* (a) art ink against the lockup, text lines, plates (unless the art sits under them) and pointer cursors */
function checkArtOverlap({ arts, items, out, label, textRects }) {
  for (const a of arts) for (const it of items) {
    if (it.kind === 'strip') continue;
    const m = it.kind === 'lockup' ? CHECK.LOCKUP_ART_GAP : CHECK.ART_GAP, boxes = it.kind === 'text' ? textRects(it.el) : [it.r];
    if (!(boxes.length ? boxes : [it.r]).reduce((s, q) => s + a.hit(q, m), 0)) continue;
    if (it.kind === 'lockup') out.push(`art ${a.name} touches the lockup`);
    else if (it.kind === 'text' || (it.kind === 'plate' && !a.under)) out.push(`${label(it.el)} sits on or within ${CHECK.ART_GAP}px of art ${a.name}`);
    else if (it.kind === 'pin') out.push(`a pointer cursor touches art ${a.name}`);
  }
}

/* a full-bleed capture never runs under the lockup */
function checkWorldUnderLockup({ f, items, out, rel }) {
  const world = f.querySelector('.world'); if (!world) return;
  const w = rel(world.getBoundingClientRect());
  for (const it of items) if (it.kind === 'lockup' && w.t < it.r.b + CHECK.WORLD_LOCKUP_GAP) out.push('the world art runs under the lockup');
}

/* (a) boxes overlapping, or closer than NEAR_MISS without touching; stacks are left to checkStackGaps */
function checkBoxOverlap({ items, out, label }) {
  for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) {
    const A = items[i], B = items[j];
    if (A.el.contains(B.el) || B.el.contains(A.el)) continue;
    if (A.kind === 'strip' && B.kind === 'strip') continue;
    if ((A.kind === 'pin' && B.el.matches('.city')) || (B.kind === 'pin' && A.el.matches('.city'))) continue;
    if (A.el.parentElement === B.el.parentElement && A.el.parentElement.matches('.blk,.facts')) continue;
    const dx = Math.max(A.r.l - B.r.r, B.r.l - A.r.r), dy = Math.max(A.r.t - B.r.b, B.r.t - A.r.b);
    if (dx < 0 && dy < 0) out.push(`${label(A.el)} overlaps ${label(B.el)}`);
    else { const dist = dx < 0 ? dy : dy < 0 ? dx : Math.hypot(dx, dy); if (dist < CHECK.NEAR_MISS) out.push(`${label(A.el)} is ${dist.toFixed(0)}px from ${label(B.el)}`); }
  }
}

/* copy never straddles a colour band's slanted edge: all four corners in, or all out */
function checkBandStraddle({ f, items, out, label, rel, L }) {
  for (const b of f.querySelectorAll('.bnd')) {
    const br = rel(b.getBoundingClientRect()), v = (getComputedStyle(b).clipPath.match(/-?[\d.]+px|[\d.]+%/g) || []).map(parseFloat), sl = v[1] || 0, h = v[5] || (br.b - br.t);
    const inBand = (x, y) => y > br.t + sl * (1 - x / L.W) && y < br.t + h + sl * (1 - x / L.W);
    for (const it of items) {
      if (it.kind === 'strip' || it.kind === 'pin' || it.el.dataset.onband || it.el.matches('.onband,.plate')) continue;
      const r = it.r, c = [[r.l, r.t], [r.r, r.t], [r.l, r.b], [r.r, r.b]].filter(([x, y]) => inBand(x, y)).length;
      if (c > 0 && c < 4) out.push(`${label(it.el)} straddles the edge of a colour band`);
    }
  }
}

/* copy keeps STRIP_GAP clear above the partner strip */
function checkStripGap({ items, out, label, stripY }) {
  for (const it of items) if (it.kind !== 'strip' && !it.el.dataset.onband && it.r.b > Math.min(stripY(it.r.l), stripY(it.r.r)) - CHECK.STRIP_GAP) out.push(`${label(it.el)} is within ${CHECK.STRIP_GAP}px of the strip`);
}

/* (b) art cut by the canvas edge or the strip: no cut, or at least SLIVER_MAX hidden */
function checkArtSlivers({ arts, out, stripY, L }) {
  const sliver = (fr) => fr > CHECK.SLIVER_MIN && fr < CHECK.SLIVER_MAX;
  for (const a of arts) {
    const k = a.ink, w = k.r - k.l, h = k.b - k.t;
    for (const [side, fr] of Object.entries({ left: -k.l / w, right: (k.r - L.W) / w, top: -k.t / h, bottom: (k.b - L.H) / h }))
      if (sliver(fr)) out.push(`art ${a.name} is cut ${(fr * 100).toFixed(0)}% by the ${side} edge (a sliver)`);
    if (L.ST == null) continue;
    const e = Math.min(stripY(k.l), stripY(k.r)), sb = L.SB != null && L.SB < L.H ? Math.max(L.SB + L.SL * (1 - Math.max(k.l, 0) / L.W), L.SB + L.SL * (1 - Math.min(k.r, L.W) / L.W)) : Infinity;
    const below = (k.b - sb) / h, fr = (Math.min(k.b, sb) - e) / h;
    if (below > CHECK.SLIVER_MIN) { if (below < CHECK.SLIVER_MAX) out.push(`art ${a.name} shows a ${(below * 100).toFixed(0)}% sliver below the strip`); }
    else if (sliver(fr)) out.push(`art ${a.name} is cut ${(fr * 100).toFixed(0)}% by the strip (a sliver)`);
  }
}

/* (b) copy, plates and cursors never cut by the canvas edge */
function checkCanvasCuts({ f, items, out, label, rel, L }) {
  for (const it of items) { const r = it.r; if (r.l < 0 || r.t < 0 || r.r > L.W || r.b > L.H) out.push(`${label(it.el)} is cut by the canvas edge`); }
  for (const el of f.querySelectorAll('.cur')) { const r = rel(el.getBoundingClientRect()); if (r.l < 0 || r.r > L.W || r.t < 0 || r.b > L.H) out.push('a cursor is cut by the canvas edge'); }
}

/* glyphs stay inside the side margin */
function checkSideMargins({ items, out, label, textRects, L }) {
  for (const it of items) if (it.kind !== 'strip' && it.kind !== 'pin') for (const q of textRects(it.el)) {
    const tol = CHECK.MARGIN_TOL + q.px * CHECK.MARGIN_TOL_EM;
    if (q.l < L.P - tol || q.r > L.W - L.P + tol) { out.push(`${label(it.el)} breaks the ${L.P}px side margin`); break; }
  }
}

/* slanted plate tips (skew included) stay inside TIP_LINE */
function checkPlateTips({ f, out, label, rel, L }) {
  for (const el of f.querySelectorAll('.sl, .tag b, .bar, .band')) { if (el.closest('.mark,.sp')) continue;
    const r = rel(el.getBoundingClientRect()), o = CHECK.SKEW * (r.b - r.t);
    if (r.l - o < CHECK.TIP_LINE || r.r + o > L.W - CHECK.TIP_LINE) out.push(`${label(el.closest('.tag') || el)} plate tip is outside the ${CHECK.TIP_LINE}px line`); }
}

/* pointer cursors keep half a margin from the side edges */
function checkPinEdges({ items, out, L }) {
  for (const it of items) if (it.kind === 'pin' && (it.r.r > L.W - L.P / 2 || it.r.l < L.P / 2)) out.push('a pointer cursor crowds the side edge');
}

/* (c) equal gaps inside a [data-even] stack */
function checkStackGaps({ f, out, rel }) {
  for (const blk of f.querySelectorAll('[data-even]')) {
    const kids = [...blk.children].map((el) => rel(el.getBoundingClientRect())).sort((p, q) => p.t - q.t), gaps = kids.slice(1).map((k, i) => k.t - kids[i].b);
    if (gaps.length > 1 && Math.max(...gaps) - Math.min(...gaps) > CHECK.STACK_SPREAD) out.push(`uneven gaps in a stack: ${gaps.map((v) => v.toFixed(0)).join(', ')}px`);
  }
}

/* (c) equal vertical gaps between the poster's [data-rg] stops (and the strip, with data-rg-strip) */
function checkRhythm({ f, out, rel, stripY, L }) {
  const rg = [...f.querySelectorAll('[data-rg]')].map((el) => rel(el.getBoundingClientRect())).sort((p, q) => p.t - q.t);
  if (rg.length < 2) return;
  const gaps = rg.slice(1).map((k, i) => k.t - rg[i].b);
  if (f.dataset.rgStrip) gaps.push(stripY(L.P) - Math.max(...rg.map((k) => k.b)));
  if (Math.max(...gaps) - Math.min(...gaps) > CHECK.RHYTHM_SPREAD) out.push(`uneven vertical rhythm: ${gaps.map((v) => v.toFixed(0)).join(', ')}px`);
}

/* a wrapped line holding one word (headlines and the URL line excepted) */
function checkOrphans({ items, out, label }) {
  for (const { el, kind } of items) {
    if (kind !== 'text' && kind !== 'plate') continue;
    const words = [], tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let nd; (nd = tw.nextNode());) { if (nd.parentElement.closest('.url')) continue; const re = /\S+/g; let m; while ((m = re.exec(nd.data))) { const rg = document.createRange(); rg.setStart(nd, m.index); rg.setEnd(nd, m.index + m[0].length); const q = rg.getBoundingClientRect(); if (q.width) words.push(Math.round(q.top)); } }
    if (new Set(words.map((t) => Math.round(t / 6))).size < 2) continue;
    const last = Math.max(...words);
    if (words.filter((t) => Math.abs(t - last) < 6).length === 1 && !el.closest('h1')) out.push(`${label(el)} ends on an orphan word`);
  }
}
