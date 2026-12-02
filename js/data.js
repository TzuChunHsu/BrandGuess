/* 題庫：品牌、主題、出題規劃 */
import { BRANDS } from '../data/brands.js';
import { THEMES } from '../data/themes.js';
import { CUSTOM } from '../data/custom.js';
import { prepBrand } from './match.js';
import { prof } from './store.js';

export const brands = [];
export const byId = new Map();
export const aliasIndex = new Map();
for (const b of [...BRANDS, ...((CUSTOM && CUSTOM.brands) || [])]) {
  if (!b || !b.id || byId.has(b.id)) continue;
  b.th = b.th || [];
  prepBrand(b); brands.push(b); byId.set(b.id, b);
}
for (const b of brands) for (const a of b._al) if (!aliasIndex.has(a)) aliasIndex.set(a, b.id);
export const themes = THEMES;
export const themeById = new Map(THEMES.map(t => [t.id, t]));
export const customQs = ((CUSTOM && CUSTOM.questions) || []).filter(q => q && byId.has(q.b) && q.u);

export function themeBrands(tid) {
  const t = themeById.get(tid);
  if (!t) return [];
  if (t.only === 'slogan') return brands.filter(b => b.s);
  if (t.only === 'emoji') return brands.filter(b => b.e);
  return brands.filter(b => b.th.includes(tid));
}

/* 亂數：可以給種子（每日挑戰、多人同步） */
export function rng(seed) {
  if (seed == null) return Math.random;
  let h = 1779033703 ^ String(seed).length;
  for (const c of String(seed)) { h = Math.imul(h ^ c.charCodeAt(0), 3432918353); h = (h << 13) | (h >>> 19); }
  let a = h >>> 0;
  return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
export function shuffle(arr, r = Math.random) {
  const a = arr.slice();
  for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  return a;
}
function pickW(items, r) {
  const tot = items.reduce((s, x) => s + x[1], 0);
  let v = r() * tot;
  for (const [it, w] of items) { if ((v -= w) <= 0) return it; }
  return items[items.length - 1][0];
}

export const TEXT_TYPES = ['pal', 'slogan', 'emoji', 'clue'];
export const IMG_TYPES = ['zoom', 'tiles', 'pixel', 'sil'];
export const TYPE_NAME = { zoom: '特寫拉遠', tiles: '九宮格翻牌', pixel: '馬賽克', sil: 'Logo 剪影', pal: '色票', slogan: '廣告詞', emoji: 'Emoji 謎題', clue: '線索' };

export function canText(b, t) {
  if (t === 'pal') return !!(b.pal && b.c && b.c.length >= 2);
  if (t === 'slogan') return !!b.s;
  if (t === 'emoji') return !!b.e;
  if (t === 'clue') return true;
  return false;
}
export const canImg = b => !b.noimg || customQs.some(q => q.b === b.id);

/* 依據全站答對率修正難度（有足夠資料時） */
let STATS = {};
export function setStats(s) { STATS = s || {}; }
export function statOf(key) { return STATS[key] || null; }
export function diffOf(b) {
  let n = 0, c = 0;
  for (const k in STATS) if (k.startsWith(b.id + '_')) { n += +STATS[k].n || 0; c += +STATS[k].c || 0; }
  if (n >= 20) return Math.max(1, Math.min(5, 0.4 * (b.d || 3) + 0.6 * (1 + 4 * (1 - c / n))));
  return b.d || 3;
}

/* 決定這題要出什麼題型（圖片題的實際樣式等找到圖再決定） */
export function chooseWant(b, r, { only, mix = 'mix' } = {}) {
  if (only) return only;
  const texts = ['pal', 'slogan', 'emoji'].filter(t => canText(b, t));
  const opts = [];
  if (mix !== 'text' && canImg(b)) opts.push(['img', mix === 'img' ? 10 : 6]);
  if (mix !== 'img') { texts.forEach(t => opts.push([t, 1.5])); opts.push(['clue', texts.length ? 0.6 : 1.2]); }
  if (!opts.length) opts.push(['clue', 1]);
  return pickW(opts, r);
}

/* 出一局題目：挑品牌（優先還沒收進圖鑑的）→ 由簡單到難排好 */
export function planGame(pool, n, r, opt = {}) {
  const scored = pool.map(b => {
    const seen = prof.seen[b.id] || 0, got = prof.col[b.id] ? 1 : 0;
    const w = (opt.daily ? 1 : (1 + (got ? 0 : 1.2)) / (1 + seen * 0.35)) * (0.6 + r());
    return [b, w];
  });
  const chosen = [];
  const left = scored.slice();
  while (chosen.length < n && left.length) {
    const tot = left.reduce((s, x) => s + x[1], 0);
    let v = r() * tot, i = 0;
    for (; i < left.length - 1; i++) { if ((v -= left[i][1]) <= 0) break; }
    chosen.push(left[i][0]); left.splice(i, 1);
  }
  chosen.sort((a, b) => diffOf(a) - diffOf(b) + (r() - 0.5) * 0.8);
  if (chosen.length >= 6) {                         // 難題之間插一題簡單的喘口氣
    const k = Math.floor(chosen.length * 0.6);
    const easy = chosen.splice(1, 1)[0];
    chosen.splice(k, 0, easy);
  }
  return chosen.map(b => ({ b: b.id, want: chooseWant(b, r, opt) }));
}

export function letterBoxes(name) {
  return [...String(name).normalize('NFKC')].map(c => /[\p{L}\p{N}]/u.test(c) ? '□' : (c === ' ' ? '　' : c)).join('');
}
