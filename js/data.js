/* 題庫：品牌、地區、主題、模式、招牌照片、出題規劃 */
import { BRANDS } from '../data/brands.js';
import { THEMES, REGIONS, MODES } from '../data/themes.js';
import { PHOTOS } from '../data/photos.js';
import { CUSTOM } from '../data/custom.js';
import { prepBrand } from './match.js';
import { prof } from './store.js';

export const brands = [];
export const byId = new Map();
export const aliasIndex = new Map();
for (const b of [...BRANDS, ...((CUSTOM && CUSTOM.brands) || [])]) {
  if (!b || !b.id || byId.has(b.id)) continue;
  b.th = b.th || []; b.rg = b.rg || ['tw'];
  prepBrand(b); brands.push(b); byId.set(b.id, b);
}
for (const b of brands) for (const a of b._al) if (!aliasIndex.has(a)) aliasIndex.set(a, b.id);
export { THEMES as themes, REGIONS as regions, MODES as modes };
export const themeById = new Map(THEMES.map(t => [t.id, t]));
export const modeById = new Map(MODES.map(m => [m.id, m]));
export const photos = [...PHOTOS, ...((CUSTOM && CUSTOM.photos) || [])].filter(p => p && byId.has(p.b) && p.u);

const CJK = /[㐀-鿿]/;
/* 顯示名稱：美國模式用英文名當主名 */
export function dispName(b, rg) { return rg === 'us' && CJK.test(b.n) && b.en ? b.en : b.n; }
export function subName(b, rg) { const m = dispName(b, rg); const o = m === b.n ? b.en : b.n; return o && o.toLowerCase() !== m.toLowerCase() ? o : ''; }
export function themeName(t, rg) { return typeof t.n === 'string' ? t.n : (t.n[rg] || t.n.tw || Object.values(t.n)[0]); }
export function sloganFor(b, rg) {
  if (rg === 'us') return b.su || (b.s && !CJK.test(b.s) ? b.s : null);
  return b.s || null;
}
/* Emoji 題：美國區用 eu（沒有就用 e；eu 是空字串＝美國區不出）。ex 是揭曉時的拆字解說 */
export function emojiFor(b, rg) { return rg === 'us' && 'eu' in b ? b.eu : (b.e || ''); }
export function emojiEx(b, rg) { return rg === 'us' && 'eu' in b ? (b.exu || '') : (b.ex || ''); }
export const regionBrands = rg => brands.filter(b => b.rg.includes(rg));
export const regionThemes = rg => THEMES.filter(t => !t.rg || t.rg.includes(rg));
export function photosFor(bid, rg) { return photos.filter(p => p.b === bid && (p.rg || 'tw') === rg); }

/* 這個品牌在這個模式能不能出題 */
export const PHOTO_TYPES = ['sign', 'tiles', 'pixel'];
export function canType(b, t, rg) {
  if (PHOTO_TYPES.includes(t)) return photosFor(b.id, rg).length > 0;
  if (t === 'pal') return !!(b.pal && b.c && b.c.length >= 2);
  if (t === 'slogan') return !!sloganFor(b, rg);
  if (t === 'emoji') return !!emojiFor(b, rg);
  if (t === 'clue') return true;
  return false;
}
export function canMode(b, mode, rg) {
  if (!b.rg.includes(rg)) return false;
  if (mode === 'mix') return true;
  return canType(b, mode, rg);
}
/* 難度：依品牌的 d（1 最常見～5 最冷門）挑題。x = 分數倍率 */
export const LEVELS = [
  { id: 'all', n: '不限', i: '🎲', d: '全部品牌', x: 1 },
  { id: 'easy', n: '入門', i: '🌱', d: '最常見的', x: 0.8 },
  { id: 'mid', n: '一般', i: '🙂', d: '常見為主', x: 1 },
  { id: 'hard', n: '進階', i: '🔥', d: '冷門一點', x: 1.25 }
];
export const levelById = new Map(LEVELS.map(l => [l.id, l]));
export const levelOf = id => levelById.get(id) || LEVELS[0];
export function levelOk(b, lv) {
  const d = b.d || 3;
  return lv === 'easy' ? d <= 2 : lv === 'mid' ? d <= 3 : lv === 'hard' ? d >= 3 : true;
}
export function poolFor(rg, mode, theme, lv) {
  return brands.filter(b => canMode(b, mode, rg) && (!theme || theme === 'all' || b.th.includes(theme)) && levelOk(b, lv));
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

export const TYPE_NAME = { sign: '招牌猜猜', tiles: '九宮格翻牌', pixel: '馬賽克招牌', pal: '品牌配色', slogan: '廣告台詞', emoji: 'Emoji 謎題', clue: '線索推理' };

/* 依據全站答對率修正難度（有足夠資料時） */
let STATS = {};
export function setStats(s) { STATS = s || {}; }
export function diffOf(b) {
  let n = 0, c = 0;
  for (const k in STATS) if (k.startsWith(b.id + '_')) { n += +STATS[k].n || 0; c += +STATS[k].c || 0; }
  if (n >= 20) return Math.max(1, Math.min(5, 0.4 * (b.d || 3) + 0.6 * (1 + 4 * (1 - c / n))));
  return b.d || 3;
}

/* 決定這題的題型 */
export function chooseType(b, mode, rg, r) {
  if (mode !== 'mix') return mode;
  const opts = [];
  if (canType(b, 'sign', rg)) opts.push(['sign', 3], ['tiles', 2], ['pixel', 2]);
  for (const t of ['pal', 'slogan', 'emoji']) if (canType(b, t, rg)) opts.push([t, 1.6]);
  opts.push(['clue', opts.length ? 0.5 : 1]);
  return pickW(opts, r);
}

/* 出一局題目：挑品牌（優先還沒收進圖鑑的）→ 由簡單到難排好，中間插一題簡單的喘口氣 */
export function planGame(pool, n, r, { mode = 'mix', rg = 'tw', daily = false } = {}) {
  const scored = pool.map(b => {
    const seen = prof.seen[b.id] || 0, got = prof.col[b.id] ? 1 : 0;
    const w = (daily ? 1 : (1 + (got ? 0 : 1.2)) / (1 + seen * 0.35)) * (0.6 + r());
    return [b, w];
  });
  const chosen = [], left = scored.slice();
  while (chosen.length < n && left.length) {
    const tot = left.reduce((s, x) => s + x[1], 0);
    let v = r() * tot, i = 0;
    for (; i < left.length - 1; i++) { if ((v -= left[i][1]) <= 0) break; }
    chosen.push(left[i][0]); left.splice(i, 1);
  }
  chosen.sort((a, b) => diffOf(a) - diffOf(b) + (r() - 0.5) * 0.8);
  if (chosen.length >= 6) { const easy = chosen.splice(1, 1)[0]; chosen.splice(Math.floor(chosen.length * 0.6), 0, easy); }
  return chosen.map(b => ({ b: b.id, want: chooseType(b, mode, rg, r) }));
}

export function letterBoxes(name) {
  return [...String(name).normalize('NFKC')].map(c => /[\p{L}\p{N}]/u.test(c) ? '□' : (c === ' ' ? '　' : c)).join('');
}
