/* Firebase Realtime Database：只用 REST API（fetch 寫入、EventSource 即時監聽），不用 SDK、不用登入。
   單人模式不會建立長連線；只有好友對戰時才監聽自己的房間。
   資料都放在 bg/ 底下：bg/rooms/房號、bg/board（每日排行）、bg/stats（答對率）、bg/bad（回報壞圖）、bg/sub（投稿） */

// 線上資料庫網址：猜品牌自己的 Firebase 專案（brandguess-7f5c0），規則在 firebase-rules.json
export const FB_DEFAULT = 'https://brandguess-7f5c0-default-rtdb.firebaseio.com';

export const FB = (() => {
  const ok = u => /^https:\/\/[a-z0-9-]+(\.[a-z0-9-]+)*\.(firebaseio\.com|firebasedatabase\.app)$/i.test(u) || /^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(u);
  let q = ''; try { q = new URLSearchParams(location.search).get('fb') || ''; } catch (e) {}
  return [q, FB_DEFAULT].map(u => String(u || '').trim().replace(/\/+$/, '')).find(ok) || '';
})();
export const ROOT = 'bg';
export const SV_TS = { '.sv': 'timestamp' };
export const SV_INC = { '.sv': { increment: 1 } };

const url = p => FB + '/' + ROOT + '/' + p + '.json';
async function req(method, p, body, qs = '') {
  if (!FB) throw new Error('no db');
  const init = { method, cache: 'no-store' };
  if (body !== undefined) init.body = JSON.stringify(body);
  const r = await fetch(url(p) + qs, init);
  if (!r.ok) { const e = new Error('http ' + r.status); e.status = r.status; throw e; }
  const t = await r.text();
  return t ? JSON.parse(t) : null;
}
export const fb = {
  get: (p, qs) => req('GET', p, undefined, qs),
  put: (p, v) => req('PUT', p, v),
  patch: (p, v) => req('PATCH', p, v),
  post: (p, v) => req('POST', p, v),
  del: p => req('DELETE', p),
  url
};
export const sleep = ms => new Promise(r => setTimeout(r, ms));
export async function retry(fn, n = 3) {
  for (let i = 0; ; i++) {
    try { return await fn(); } catch (e) { if (i >= n - 1 || e.status === 401 || e.status === 403) throw e; await sleep(600 * (i + 1)); }
  }
}

/* 伺服器時鐘：每台裝置用同一個時間倒數 */
export const clock = { off: 0, rtt: 1e9 };
export function clockSample(t0, t1, server) {
  if (typeof server !== 'number') return;
  const rtt = t1 - t0;
  if (rtt <= clock.rtt * 1.5 || rtt < 400) {
    const off = server - (t0 + t1) / 2;
    clock.off = clock.rtt === 1e9 ? off : clock.off * 0.5 + off * 0.5;
    clock.rtt = Math.min(clock.rtt, rtt);
  }
}
export const srvNow = () => Date.now() + clock.off;

/* 在 JSON 樹裡設定一個路徑的值（null = 刪除） */
export function treeSet(root, path, val) {
  const parts = String(path).split('/').filter(Boolean);
  if (!parts.length) return val == null ? null : val;
  if (root == null || typeof root !== 'object') root = {};
  let o = root;
  for (let i = 0; i < parts.length - 1; i++) {
    if (o[parts[i]] == null || typeof o[parts[i]] !== 'object') o[parts[i]] = {};
    o = o[parts[i]];
  }
  const k = parts[parts.length - 1];
  if (val == null) delete o[k]; else o[k] = val;
  return root;
}

/* 即時監聽一個路徑。有些網路會擋串流：7 秒內沒資料就改成每秒查詢一次 */
export function listen(path, onData, onState = () => {}) {
  let tree = null, es = null, closed = false, got = false, poll = 0, watchdog = 0, fails = 0, retryT = 0;
  const startPolling = () => {
    if (closed || poll) return;
    if (es) { es.close(); es = null; }
    onState('polling');
    const tick = async () => {
      if (closed) return;
      try { tree = await fb.get(path); fails = 0; onState('open'); onData(tree); }
      catch (e) { if (e.status === 401 || e.status === 403) onState('denied'); else if (++fails >= 3) onState('error'); }
    };
    tick(); poll = setInterval(tick, 1000);
  };
  const open = () => {
    if (closed || poll) return;
    try { es = new EventSource(url(path)); } catch (e) { return startPolling(); }
    clearTimeout(watchdog);
    watchdog = setTimeout(() => { if (!got) startPolling(); }, 7000);
    es.addEventListener('put', e => {
      let m; try { m = JSON.parse(e.data); } catch (err) { return; }
      got = true; fails = 0; onState('open');
      tree = m.path === '/' ? m.data : treeSet(tree, m.path, m.data);
      onData(tree);
    });
    es.addEventListener('patch', e => {
      let m; try { m = JSON.parse(e.data); } catch (err) { return; }
      got = true;
      for (const [k, v] of Object.entries(m.data || {})) tree = treeSet(tree, (m.path === '/' ? '' : m.path) + '/' + k, v);
      onData(tree);
    });
    es.addEventListener('cancel', () => { onState('denied'); });
    es.addEventListener('auth_revoked', () => { onState('denied'); });
    es.onerror = () => {
      if (closed) return;
      onState('reconnecting');
      if (es && es.readyState === 2) {               // 關掉了：自己重連
        es = null; fails++;
        if (fails >= 4) return startPolling();
        clearTimeout(retryT); retryT = setTimeout(open, 800 * fails);
      }
    };
  };
  open();
  return {
    close() { closed = true; clearTimeout(watchdog); clearTimeout(retryT); if (es) es.close(); if (poll) clearInterval(poll); },
    get tree() { return tree; }
  };
}
