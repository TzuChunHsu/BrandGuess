/* 圖片來源：
   1. data/custom.js 裡自己挑好的圖（優先）
   2. Wikimedia Commons（自由授權圖庫）：在玩家的瀏覽器裡即時搜尋店面照片和 logo，
      揭曉時顯示作者和授權。結果在本機快取 7 天。
   被回報有問題的圖片：本機直接不再出現；全站被回報 2 次以上也不再出現。 */
import { customQs } from './data.js';
import { norm } from './match.js';
import { store } from './store.js';

export const COMMONS_API = 'https://commons.wikimedia.org/w/api.php';
const TTL = 7 * 864e5;
const mem = new Map();
let localBad = new Set(store.get('bad', []));
let globalBad = new Set();
export function setGlobalBad(obj) {
  globalBad = new Set(Object.entries(obj || {}).filter(([, v]) => (+v || 0) >= 2).map(([k]) => k));
}
export function imgKey(img) {
  const s = img.f || img.u; let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return 'h' + (h >>> 0).toString(36);
}
export function markBad(img) {
  const k = imgKey(img);
  localBad.add(k); store.set('bad', [...localBad].slice(-500));
  for (const [, v] of mem) if (v && v.list) v.list = v.list.filter(x => imgKey(x) !== k);
  return k;
}
const isBad = img => { const k = imgKey(img); return localBad.has(k) || globalBad.has(k); };

const stripHtml = s => String(s || '').replace(/<[^>]*>/g, ' ').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#0?39;/g, "'").replace(/\s+/g, ' ').trim();

function keysOf(b) {
  const ks = new Set();
  for (const s of [b.en, b.n, ...(b.a || [])]) {
    const k = norm(s);
    if (k && ([...k].length >= 3 || (/[㐀-鿿]/.test(k) && [...k].length >= 2))) ks.add(k);
  }
  return [...ks];
}
const BAD_PHOTO = /logo|wordmark|map|地圖|diagram|chart|receipt|發票|收據|ticket|coupon|screenshot|截圖|icon|stamp|郵票|certificate|banknote|flag|seal|coat.of.arms|\.pdf|\.tif/i;
const OLD_LOGO = /\b(old|former|historic|historical|1[89]\d\d|200\d)\b|舊/i;

function buildQuery(b, kind) {
  const base = b.q || ('"' + (b.en || b.n) + '"');
  return kind === 'logo' ? `"${b.en || b.n}" logo filetype:drawing` : `${base} filetype:bitmap`;
}

async function fetchJSON(url, ms = 7000) {
  const ac = typeof AbortController !== 'undefined' ? new AbortController() : null;
  const t = setTimeout(() => ac && ac.abort(), ms);
  try {
    const r = await fetch(url, ac ? { signal: ac.signal } : {});
    if (!r.ok) throw new Error('http ' + r.status);
    return await r.json();
  } finally { clearTimeout(t); }
}

export async function commonsList(b, kind) {
  const key = b.id + ':' + kind;
  const hit = mem.get(key);
  if (hit && Date.now() - hit.ts < TTL) return hit.list.filter(x => !isBad(x));
  const cached = store.get('img_' + key, null);
  if (cached && Date.now() - cached.ts < TTL && Array.isArray(cached.list)) { mem.set(key, cached); return cached.list.filter(x => !isBad(x)); }
  const p = new URLSearchParams({
    action: 'query', format: 'json', formatversion: '2', origin: '*',
    generator: 'search', gsrnamespace: '6', gsrlimit: '40', gsrsearch: buildQuery(b, kind),
    prop: 'imageinfo', iiprop: 'url|size|mime|extmetadata', iiurlwidth: kind === 'logo' ? '500' : '960',
    iiextmetadatafilter: 'Artist|LicenseShortName'
  });
  let list = [];
  try {
    const j = await fetchJSON(COMMONS_API + '?' + p.toString());
    const pages = (j && j.query && j.query.pages) || [];
    const ks = keysOf(b);
    pages.sort((x, y) => (x.index || 0) - (y.index || 0));
    for (const pg of pages) {
      const ii = pg.imageinfo && pg.imageinfo[0];
      if (!ii || !ii.thumburl) continue;
      const title = String(pg.title || '').replace(/^File:/, '');
      const nt = norm(title);
      if (!ks.some(k => nt.includes(k))) continue;
      const mime = String(ii.mime || '');
      if (kind === 'photo') {
        if (!/jpeg|png|webp/.test(mime) || BAD_PHOTO.test(title)) continue;
        if ((ii.width || 0) < 500 || (ii.height || 0) < 340) continue;
        const ar = ii.width / ii.height; if (ar < 0.6 || ar > 2.3) continue;
      } else {
        if (!/svg|png/.test(mime) || !/logo|wordmark|標誌|標志/i.test(title) || OLD_LOGO.test(title)) continue;
      }
      const em = ii.extmetadata || {};
      list.push({
        u: ii.thumburl, w: ii.thumbwidth || ii.width, h: ii.thumbheight || ii.height, m: mime, k: kind, f: title,
        a: stripHtml(em.Artist && em.Artist.value).slice(0, 80) || '未具名',
        l: stripHtml(em.LicenseShortName && em.LicenseShortName.value) || 'Wikimedia Commons',
        d: ii.descriptionurl || ''
      });
      if (list.length >= 14) break;
    }
  } catch (e) {
    if (hit) return hit.list.filter(x => !isBad(x));
    return [];                              // 不快取失敗結果：下次再試
  }
  const v = { ts: Date.now(), list };
  mem.set(key, v); store.set('img_' + key, v);
  return list.filter(x => !isBad(x));
}

/* 某品牌可用的所有圖片（自訂優先） */
export async function imagesFor(b, prefer) {
  const own = customQs.filter(q => q.b === b.id).map(q => ({ u: q.u, w: q.w || 0, h: q.h || 0, m: q.m || (/\.svg/i.test(q.u) ? 'svg' : ''), k: q.k || 'photo', f: q.u, a: q.a || '', l: q.l || '', d: q.d || '', fx: q.fx, fy: q.fy, t: q.t, own: 1 })).filter(x => !isBad(x));
  if (b.noimg) return own;
  const kinds = prefer === 'logo' ? ['logo', 'photo'] : ['photo', 'logo'];
  let out = own.slice();
  for (const k of kinds) {
    if (k === 'logo' && !b.lg && out.length) continue;
    out = out.concat(await commonsList(b, k));
    if (out.length >= 3) break;
  }
  return out;
}

/* 等圖片真的載完；失敗就回傳 false */
export function preload(url, ms = 9000) {
  return new Promise(res => {
    const im = new Image();
    let done = false;
    const fin = ok => { if (!done) { done = true; clearTimeout(t); res(ok ? im : false); } };
    const t = setTimeout(() => fin(false), ms);
    im.onload = () => fin(im.naturalWidth > 0);
    im.onerror = () => fin(false);
    im.referrerPolicy = 'no-referrer';
    im.src = url;
  });
}
