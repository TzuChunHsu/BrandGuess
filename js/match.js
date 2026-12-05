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
  if (other && other !== b.id) return { ok: false, other, close: !!(b.sib && b.sib.includes(other)) };   // 姊妹品牌（寶雅／寶家）算差一點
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

/* ───────── 語音作答專用：比打字寬鬆 ─────────
   語音辨識常常「音對字錯」（寶雅 → 保壓）、把數字念成國字（八五度C）、英文字母一個一個念（K F C、H and M），
   或把英文品牌聽成中文音譯（Zara → 薩拉）。這些只要「聽起來一樣」就算對；但剛好是別的品牌名字的，還是算錯。 */

// 台灣口音常混的音：zh/z、ch/c、sh/s、ing/in、eng/en、l/n、f/h（只用在語音）
function fuzzSyl(s) {
  return s.replace(/^zh/, 'z').replace(/^ch/, 'c').replace(/^sh/, 's').replace(/^n/, 'l').replace(/^f/, 'h')
    .replace(/ing$/, 'in').replace(/eng$/, 'en').replace(/^h(u)/, 'h$1');
}
function sylsOf(ch) { const m = pyMap().get(ch); return m ? m.map(fuzzSyl) : null; }
function soundChar(a, b) {
  if (a === b) return true;
  const x = sylsOf(a), y = sylsOf(b);
  return !!(x && y && x.some(s => y.includes(s)));
}

const CN_DIGIT = { 零: 0, 〇: 0, 一: 1, 壹: 1, 么: 1, 二: 2, 兩: 2, 两: 2, 貳: 2, 三: 3, 參: 3, 四: 4, 肆: 4, 五: 5, 伍: 5, 六: 6, 陸: 6, 七: 7, 柒: 7, 八: 8, 捌: 8, 九: 9, 玖: 9 };
/* 國字數字轉阿拉伯數字：八十五 → 85、二十一 → 21、八五 → 85、一百 → 100 */
export function cnNum(t) {
  return String(t).replace(/[零〇一壹么二兩两貳三參四肆五伍六陸七柒八捌九玖十百千]+/g, run => {
    if (!/[十百千]/.test(run)) return [...run].map(c => CN_DIGIT[c] ?? c).join('');
    let total = 0, cur = 0;
    for (const c of run) {
      if (c in CN_DIGIT) cur = CN_DIGIT[c];
      else { const u = c === '十' ? 10 : c === '百' ? 100 : 1000; total += (cur || 1) * u; cur = 0; }
    }
    return String(total + cur);
  });
}

/* 英文名字的「聲音骨架」：子音分組、母音合成一個，拿來比對中文音譯（Zara ≈ 薩拉 ≈ sala） */
function skel(latin, pinyin) {
  let t = latin.toLowerCase();
  t = pinyin ? t.replace(/sh|ch|zh|j|q|x|z|c/g, 's')                                   // 拼音的 j q x 都是「ㄐㄑㄒ」
             : t.replace(/ph/g, 'f').replace(/ck/g, 'k').replace(/qu/g, 'kw').replace(/q/g, 'k').replace(/x/g, 'ks').replace(/sh|ch|j|z|c(?=[eiy])/g, 's').replace(/c/g, 'k');
  return t
    .replace(/[bp]/g, 'P').replace(/[dt]/g, 'T').replace(/[gk]/g, 'K').replace(/[fvh]/g, 'F').replace(/s/g, 'S')
    .replace(/[lr]/g, 'L').replace(/m/g, 'M').replace(/n/g, 'N').replace(/[aeiouwy]+/g, 'V').replace(/[^PTKFSLMNV]/g, '');
}
function pinyinOf(t) {
  let out = '';
  for (const ch of t) { const m = pyMap().get(ch); out += m ? m[0] : (/[a-z0-9]/.test(ch) ? ch : ''); }
  return out;
}

function voiceVariants(text) {
  const raw = String(text || '');
  const v = new Set([raw, cnNum(raw)]);
  // 字母一個一個念：「H and M」「k f c」
  if (/\band\b/i.test(raw)) v.add(raw.replace(/\s+and\s+/gi, '&'));
  // 句子裡常見的贅字：「我覺得是全家」「應該是…吧」
  const trimmed = raw.replace(/^(我覺得|我猜|應該是|答案是|是不是|這是|好像是|可能是|是)+/, '').replace(/(吧|啊|嗎|耶|喔|哦|呢|啦)+$/, '');
  if (trimmed && trimmed !== raw) { v.add(trimmed); v.add(cnNum(trimmed)); }
  return [...v];
}

/* 單一句子用比較寬的標準比對 */
function voiceOk(text, b, index) {
  for (const t of voiceVariants(text)) {
    const r = judge(t, b, index);
    if (r.ok) return true;
    if (r.other) continue;                                   // 剛好說了別的品牌：不算
    const g = norm(t), gc = [...g];
    if (!g) continue;
    for (const a of b._al) {
      const ac = [...a], cjk = CJK.test(a);
      if (cjk && ac.length >= 2) {
        // 同音（含台灣口音）：長度一樣、每個字聽起來都一樣
        if (gc.length === ac.length && ac.every((c, i) => soundChar(gc[i], c))) return true;
        // 一句話裡有一段聽起來一樣：「我覺得是保壓吧」
        if (gc.length > ac.length && gc.length <= ac.length + 8) {
          for (let i = 0; i + ac.length <= gc.length; i++) if (ac.every((c, j) => soundChar(gc[i + j], c))) return true;
        }
      } else if (!cjk && ac.length >= 2) {
        // 英文：念出來的長度不一定準，容錯放寬一點；也接受一句話裡包含品牌名
        const tol = ac.length >= 8 ? 2 : ac.length >= 5 ? 1 : ac.length >= 4 ? 1 : 0;
        if (!CJK.test(g) && lev(gc, ac) <= tol) return true;
        if (!CJK.test(g) && ac.length >= 3 && g.includes(a) && gc.length <= ac.length + 10) return true;
        // 英文品牌被聽成中文音譯（Zara → 薩拉）：比聲音骨架
        if (CJK.test(g) && ac.length >= 4) {
          const s1 = skel(pinyinOf(g), true), s2 = skel(a);
          if (s1.length >= 3 && s2.length >= 3 && lev([...s1], [...s2]) <= (s2.length >= 6 ? 1 : 0)) return true;
        }
      }
    }
  }
  return false;
}

/* 語音辨識給的幾個候選（alts）：任何一個聽起來對就算對；回傳 { ok, text }，text 是要顯示的那一句 */
export function judgeVoice(alts, b, index) {
  for (const a of alts) if (judge(a, b, index).ok) return { ok: true, text: a };
  for (const a of alts) if (voiceOk(a, b, index)) return { ok: true, text: a };
  return { ok: false, text: alts[0] };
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
