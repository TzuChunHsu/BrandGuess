/* 把「這題要出哪個品牌、想要什麼題型」變成一題可以直接顯示的題目（含已載好的圖片） */
import { byId, canText, shuffle } from './data.js';
import { imagesFor, preload, imgKey } from './img.js';

export const DUR = { zoom: 20, tiles: 20, pixel: 20, sil: 18, pal: 15, slogan: 15, emoji: 15, clue: 22 };
const failed = new Set();

function textFallback(b, r, avoid) {
  const t = ['pal', 'slogan', 'emoji'].filter(x => x !== avoid && canText(b, x));
  return t.length ? t[Math.floor(r() * t.length)] : 'clue';
}

/* item: { b, want }；opt: { used: Set, dur, gold, maxDur } */
export async function resolveQ(item, r, opt = {}) {
  const b = byId.get(item.b);
  const used = opt.used || new Set();
  let q = null;
  if (item.want === 'img') {
    let list = [];
    try { list = await imagesFor(b); } catch (e) { list = []; }
    const own = list.filter(x => x.own), rest = list.filter(x => !x.own);
    const cands = [...shuffle(own, r), ...shuffle(rest, r)].filter(x => !used.has(imgKey(x)) && !failed.has(x.u));
    for (const img of cands.slice(0, 3)) {
      const im = await preload(img.u);
      if (!im) { failed.add(img.u); continue; }
      const w = img.w || im.naturalWidth, h = img.h || im.naturalHeight;
      let types = ['zoom', 'tiles', 'pixel'];
      if (img.k === 'logo' && /svg/.test(img.m || '')) types = ['zoom', 'tiles', 'pixel', 'sil', 'sil'];
      const t = img.t && types.concat('sil').includes(img.t) ? img.t : types[Math.floor(r() * types.length)];
      const photo = img.k !== 'logo';
      q = {
        b: b.id, t,
        img: { u: img.u, w, h, k: img.k || 'photo', m: img.m || '', a: img.a || '', l: img.l || '', d: img.d || '', f: img.f || '' },
        fx: img.fx != null ? img.fx : (photo ? 0.3 + 0.4 * r() : 0.5),
        fy: img.fy != null ? img.fy : (photo ? 0.22 + 0.33 * r() : 0.5)
      };
      used.add(imgKey(img));
      break;
    }
  }
  if (!q) {
    const t = item.want !== 'img' && canText(b, item.want) ? item.want : textFallback(b, r);
    q = { b: b.id, t };
  }
  q.dur = Math.min(opt.maxDur || 99, opt.dur || DUR[q.t]);
  q.gold = !!opt.gold;
  q.seed = Math.floor(r() * 1e9);
  return q;
}
