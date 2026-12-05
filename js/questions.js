/* 把「這題出哪個品牌、什麼題型」變成一題可以直接顯示的題目（招牌照片會先載好） */
import { byId, canType, photosFor, shuffle, PHOTO_TYPES } from './data.js';
import { preload, imgKey, isBad } from './img.js';

export const DUR = { sign: 20, tiles: 20, pixel: 20, pal: 15, slogan: 15, emoji: 15, clue: 22 };
const failed = new Set();
const usablePhotos = (b, rg) => photosFor(b, rg).filter(p => !isBad(p) && !failed.has(p.u));
export const hasUsablePhoto = (b, rg) => usablePhotos(b, rg).length > 0;

function textFallback(b, rg, r) {
  const t = ['pal', 'slogan', 'emoji'].filter(x => canType(b, x, rg));
  return t.length ? t[Math.floor(r() * t.length)] : 'clue';
}

async function resolvePhoto(b, type, r, { rg, age, used, deadline }) {
  const cands = shuffle(usablePhotos(b, rg), r).sort((x, y) => (used.has(imgKey(x)) - used.has(imgKey(y))) || (age(x) - age(y)));
  for (const ph of cands.slice(0, 3)) {
    const remaining = deadline - performance.now();
    if (remaining <= 0) break;
    const im = await preload(ph.q || ph.u, Math.min(deadline === Infinity ? 9000 : 2200, remaining));
    if (!im) { failed.add(ph.u); continue; }
    used.add(imgKey(ph));
    if (ph.q) preload(ph.u);
    return { b, t: type, ph: { u: ph.u, q: ph.q || '', w: ph.w || im.naturalWidth, h: ph.h || im.naturalHeight, m: ph.m || [], a: ph.a || '', l: ph.l || '', d: ph.d || '' }, fx: ph.fx ?? 0.5, fy: ph.fy ?? 0.35 };
  }
  return null;
}

/* 有 photoPool 時只能出照片：同品牌的候選用完後，改從同一個主題與難度找替補。 */
export async function resolveQ(item, r, opt = {}) {
  const b = byId.get(item.b), rg = opt.rg || 'tw';
  if (!b || (opt.photoPool && !PHOTO_TYPES.includes(item.want))) return null;
  let q = null;
  if (PHOTO_TYPES.includes(item.want)) {
    const ctx = { rg, age: opt.age || (() => -1), used: opt.used || new Set(), deadline: opt.photoPool ? performance.now() + 6000 : Infinity };
    q = await resolvePhoto(b.id, item.want, r, ctx);
    if (!q && opt.photoPool) {
      const reserved = opt.reserved || new Set([b.id]);
      for (const other of shuffle(opt.photoPool, r)) {
        if (performance.now() >= ctx.deadline) break;
        if (reserved.has(other.id) || !hasUsablePhoto(other.id, rg)) continue;
        reserved.add(other.id);
        q = await resolvePhoto(other.id, item.want, r, ctx);
        if (q) break;
      }
      if (!q) return null;
    }
  }
  if (!q) q = { b: b.id, t: !PHOTO_TYPES.includes(item.want) && canType(b, item.want, rg) ? item.want : textFallback(b, rg, r) };
  q.rg = rg;
  q.dur = Math.min(opt.maxDur || 99, opt.dur || DUR[q.t]);
  q.gold = !!opt.gold;
  q.seed = Math.floor(r() * 1e9);
  return q;
}
