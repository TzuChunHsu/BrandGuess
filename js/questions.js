/* 把「這題出哪個品牌、什麼題型」變成一題可以直接顯示的題目（招牌照片會先載好） */
import { byId, canType, photosFor, shuffle, PHOTO_TYPES } from './data.js';
import { preload, imgKey, isBad } from './img.js';

export const DUR = { sign: 20, tiles: 20, pixel: 20, pal: 15, slogan: 15, emoji: 15, clue: 22 };
const failed = new Set();

function textFallback(b, rg, r) {
  const t = ['pal', 'slogan', 'emoji'].filter(x => canType(b, x, rg));
  return t.length ? t[Math.floor(r() * t.length)] : 'clue';
}

/* item: { b, want }；opt: { rg, used: Set, dur, gold, maxDur, age(photo) → 上次出這張是第幾題（沒出過 -1） }
   同一個品牌有好幾張照片時，先用這局還沒用過的，再挑沒出過、或最久以前出過的那張 */
export async function resolveQ(item, r, opt = {}) {
  const b = byId.get(item.b), rg = opt.rg || 'tw';
  const used = opt.used || new Set();
  let q = null;
  if (PHOTO_TYPES.includes(item.want)) {
    const age = opt.age || (() => -1);
    const cands = shuffle(photosFor(b.id, rg), r).filter(p => !isBad(p) && !failed.has(p.u)).sort((x, y) => (used.has(imgKey(x)) - used.has(imgKey(y))) || (age(x) - age(y)));
    for (const ph of cands.slice(0, 3)) {
      const im = await preload(ph.q || ph.u);
      if (!im) { failed.add(ph.u); continue; }
      q = { b: b.id, t: item.want, ph: { u: ph.u, q: ph.q || '', w: ph.w || im.naturalWidth, h: ph.h || im.naturalHeight, m: ph.m || [], a: ph.a || '', l: ph.l || '', d: ph.d || '' }, fx: ph.fx != null ? ph.fx : 0.5, fy: ph.fy != null ? ph.fy : 0.35 };
      used.add(imgKey(ph));
      if (ph.q) preload(ph.u);                      // 原圖先載好，揭曉時才不會等
      break;
    }
  }
  if (!q) q = { b: b.id, t: !PHOTO_TYPES.includes(item.want) && canType(b, item.want, rg) ? item.want : textFallback(b, rg, r) };
  q.rg = rg;
  q.dur = Math.min(opt.maxDur || 99, opt.dur || DUR[q.t]);
  q.gold = !!opt.gold;
  q.seed = Math.floor(r() * 1e9);
  return q;
}
