/* 全站統計：每題的答對率（顯示「只有 12% 的人答對」）、每日排行、壞圖回報、玩家投稿 */
import { fb, FB, SV_TS, SV_INC } from './fb.js';
import { store, twDate } from './store.js';
import { setStats } from './data.js';
import { setGlobalBad } from './img.js';

let stats = store.get('stats', { ts: 0, v: {} });
setStats(stats.v);
export const statKey = q => q.b + '_' + q.t;

export async function loadStats(force) {
  if (!FB) return;
  if (!force && Date.now() - stats.ts < 30 * 60e3) return;
  try {
    const [v, bad] = await Promise.all([fb.get('stats'), fb.get('bad').catch(() => null)]);
    stats = { ts: Date.now(), v: v || {} };
    store.set('stats', stats); setStats(stats.v);
    if (bad) { setGlobalBad(bad); store.set('gbad', bad); }
  } catch (e) {}
}
setGlobalBad(store.get('gbad', {}));

export function getStat(q) { return stats.v[statKey(q)] || null; }

/* 回報這題的結果（不等它，失敗就算了） */
export function bump(q, correct) {
  const k = statKey(q);
  const cur = stats.v[k] || { n: 0, c: 0 };
  stats.v[k] = { n: (+cur.n || 0) + 1, c: (+cur.c || 0) + (correct ? 1 : 0) };
  store.set('stats', stats);
  if (!FB) return;
  const body = { [k + '/n']: SV_INC };
  if (correct) body[k + '/c'] = SV_INC;
  fb.patch('stats', body).catch(() => {});
}

/* 答對率說明文字 */
export function rarityText(q, correct, before) {
  const s = before || { n: 0, c: 0 };
  const n = +s.n || 0, c = +s.c || 0;
  if (n < 8) return correct ? `你是第 ${n + 1} 位挑戰這題的人` : '';
  const pct = Math.round(100 * c / n);
  if (correct) return pct <= 30 ? `🔥 只有 ${pct}% 的人答對這題！` : `${pct}% 的人答對這題`;
  return `${pct}% 的人答對這題`;
}

export function reportBad(key) {
  if (!FB) return;
  fb.patch('bad', { [key]: SV_INC }).catch(() => {});
}

export async function submitPhoto(o) {
  return fb.post('sub', { b: String(o.b).slice(0, 40), u: String(o.u).slice(0, 480), n: String(o.n || '').slice(0, 20), note: String(o.note || '').slice(0, 120), ts: SV_TS });
}

/* 每日排行（台灣、美國各一份） */
export async function postDaily(pid, rg, name, score, grid) {
  if (!FB) return;
  const k = twDate() + '_' + rg + '_' + pid;
  try { await fb.put('board/' + k, { n: String(name || '玩家').slice(0, 20), s: score, g: grid, ts: SV_TS }); } catch (e) {}
}
export async function dailyBoard(rg) {
  if (!FB) return [];
  const pre = twDate() + '_' + rg + '_';
  const qs = '?orderBy=' + encodeURIComponent('"$key"') + '&startAt=' + encodeURIComponent(JSON.stringify(pre)) + '&endAt=' + encodeURIComponent(JSON.stringify(pre + '\uf8ff'));
  const v = await fb.get('board', qs);
  return Object.entries(v || {}).map(([k, x]) => ({ pid: k.slice(pre.length), n: x.n, s: +x.s || 0, g: x.g || '', ts: x.ts })).sort((a, b) => b.s - a.s || a.ts - b.ts);
}
