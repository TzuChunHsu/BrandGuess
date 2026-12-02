/* 答案判定：
   1. 正規化：全形轉半形、大小寫、去掉空白與標點、去掉重音符號、簡體轉繁體
   2. 完全相同（含別名）→ 對
   3. 剛好是「另一個品牌」的名字 → 錯（不會被當成很接近）
   4. 英文拼錯一兩個字母 → 對；中文同音字（全佳 → 全家）→ 對；多打幾個字（全家便利商店）→ 對
   5. 相似度夠高 → 「差一點！」 */
import { PY } from './pinyin-map.js';
import { S2T_FROM, S2T_TO } from './s2t-map.js';

let PYMAP = null, S2T = null;
function pyMap() {
  if (PYMAP) return PYMAP;
  PYMAP = new Map();
  for (const part of PY.split('|')) {
    const i = part.indexOf(':'), s = part.slice(0, i);
    for (const ch of part.slice(i + 1)) {
      const a = PYMAP.get(ch);
      if (a) a.push(s); else PYMAP.set(ch, [s]);
    }
  }
  return PYMAP;
}
function s2t() {
  if (S2T) return S2T;
  S2T = new Map();
  const a = [...S2T_FROM], b = [...S2T_TO];
  a.forEach((c, i) => S2T.set(c, b[i]));
  return S2T;
}

const CJK = /[㐀-鿿豈-﫿]/;
export const isCJK = s => CJK.test(s);

export function norm(s) {
  let t = String(s == null ? '' : s).normalize('NFKC').toLowerCase()
    .normalize('NFD').replace(/\p{M}/gu, '')
    .replace(/[\s\p{P}\p{S}]/gu, '');
  if (CJK.test(t)) { const m = s2t(); t = [...t].map(c => m.get(c) || c).join(''); }
  return t;
}

function homoChar(a, b) {
  if (a === b) return true;
  const m = pyMap(), x = m.get(a), y = m.get(b);
  if (!x || !y) return false;
  return x.some(s => y.includes(s));
}

function lev(a, b, eq = (x, y) => x === y) {
  const n = a.length, m = b.length;
  if (!n) return m; if (!m) return n;
  let prev = Array.from({ length: m + 1 }, (_, j) => j), cur = new Array(m + 1);
  for (let i = 1; i <= n; i++) {
    cur[0] = i;
    for (let j = 1; j <= m; j++) {
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (eq(a[i - 1], b[j - 1]) ? 0 : 1));
    }
    [prev, cur] = [cur, prev];
  }
  return prev[m];
}

/* 預先算好每個品牌的所有可接受答案 */
export function prepBrand(b) {
  const names = [b.n, b.en, ...(b.a || [])].filter(Boolean);
  b._al = [...new Set(names.map(norm).filter(Boolean))];
  return b;
}

/* index：正規化後的名字 → 品牌 id（用來判斷「這是別的品牌」） */
export function judge(guess, b, index) {
  const g = norm(guess);
  if (!g) return { ok: false, empty: true };
  if (b._al.includes(g)) return { ok: true, how: 'exact' };
  const other = index && index.get(g);
  if (other && other !== b.id) return { ok: false, other };
  const gc = [...g];
  let best = 0;
  for (const a of b._al) {
    const ac = [...a], cjk = CJK.test(a);
    if (!cjk && ac.length >= 4) {
      const tol = ac.length >= 9 ? 2 : ac.length >= 5 ? 1 : 0;
      if (lev(gc, ac) <= tol) return { ok: true, how: 'typo' };
    }
    if (cjk && ac.length >= 2 && gc.length === ac.length) {
      let exact = 0, okAll = true;
      for (let i = 0; i < ac.length; i++) {
        if (gc[i] === ac[i]) exact++;
        else if (!homoChar(gc[i], ac[i])) { okAll = false; break; }
      }
      if (okAll && exact >= 1) return { ok: true, how: 'homophone' };
    }
    if (ac.length >= (cjk ? 2 : 4) && gc.length <= ac.length + 4 && g.includes(a)) return { ok: true, how: 'contain' };
    const d = lev(gc, ac, cjk ? homoChar : undefined);
    best = Math.max(best, 1 - d / Math.max(gc.length, ac.length));
  }
  return { ok: false, close: best >= 0.5 && gc.length >= 2, sim: best };
}

/* 聊天訊息裡有沒有洩漏答案 */
export function leaks(text, b) {
  const g = norm(text);
  if (!g) return false;
  if (judge(text, b).ok) return true;
  return b._al.some(a => [...a].length >= 2 && g.includes(a));
}

/* 輕鬆模式的候選字：從整個品牌庫找，不會只列出答案 */
export function suggest(text, brands, max = 6) {
  const g = norm(text);
  if (!g || (!CJK.test(g) && g.length < 2)) return [];
  const out = [];
  for (const b of brands) {
    let score = -1;
    for (const a of b._al) {
      if (a.startsWith(g)) { score = Math.max(score, 2); }
      else if (a.includes(g)) { score = Math.max(score, 1); }
    }
    if (score >= 0) out.push([score, b]);
  }
  out.sort((x, y) => y[0] - x[0] || x[1].n.length - y[1].n.length);
  return out.slice(0, max).map(x => x[1]);
}

/* 顯示用：答案字數（中文算字、英文算字母） */
export function letterCount(name) {
  return [...String(name).normalize('NFKC')].filter(c => /[\p{L}\p{N}]/u.test(c)).length;
}
