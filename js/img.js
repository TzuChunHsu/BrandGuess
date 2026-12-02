/* 圖片：預先載入、回報有問題的照片（本機不再出現；全站被回報 2 次以上也不再出現） */
import { store } from './store.js';

let localBad = new Set(store.get('bad', []));
let globalBad = new Set();
export function setGlobalBad(obj) {
  globalBad = new Set(Object.entries(obj || {}).filter(([, v]) => (+v || 0) >= 2).map(([k]) => k));
}
export function imgKey(ph) {
  const s = ph.u; let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return 'h' + (h >>> 0).toString(36);
}
export function markBad(ph) { const k = imgKey(ph); localBad.add(k); store.set('bad', [...localBad].slice(-500)); return k; }
export const isBad = ph => { const k = imgKey(ph); return localBad.has(k) || globalBad.has(k); };

export function preload(url, ms = 9000) {
  return new Promise(res => {
    const im = new Image();
    let done = false;
    const fin = ok => { if (!done) { done = true; clearTimeout(t); res(ok ? im : false); } };
    const t = setTimeout(() => fin(false), ms);
    im.onload = () => fin(im.naturalWidth > 0);
    im.onerror = () => fin(false);
    im.src = url;
  });
}
