/* 好友對戰
   房間資料（bg/rooms/房號）：
     v, host（房主 id）, st（lobby | play | end）, ts, cfg { th 主題, n 題數, t 秒數, ty 題型 mix|img|text, tv 大螢幕 }
     gk 這局的代號, plan [{b, want}], tvId（當大螢幕的裝置，不算玩家）
     cur 第幾題, at 這題開始的伺服器時間, end 這題結束的伺服器時間
     q/nI 題目內容, a/nI/玩家 { ts 答對的伺服器時間, h 用了幾次提示 }, r/nI/玩家 { p 得分, f 最快, el 秒數 }
     f/nI/推送id { p 玩家, x 文字, k  w 猜錯 | c 答對 | m 聊天, ts }
     p/玩家 { n 暱稱, e 頭像, j 加入時間, hb 心跳, s 分數, c 答對數, k 目前連對, bk 最多連對, fs 最快次數, ld 已載好第幾題 }
   計分：和單人一樣（越快越高、連對加成、黃金題 ×2、提示扣分），每題最快答對的人 +200。
   房主的裝置負責出題、宣布開始和結算；房主斷線 20 秒，最早加入的人自動接手。 */
import { fb, FB, listen, srvNow, clockSample, SV_TS, sleep, retry } from './fb.js';
import { brands, byId, regions, modes, modeById, themeById, regionThemes, themeName, poolFor, LEVELS, levelOf, planGame, rng, aliasIndex, TYPE_NAME, PHOTO_TYPES, currentType, emojiFor, dispName, markAsked, photoAge } from './data.js';
import { judge, judgeVoice, leaks, norm } from './match.js';
import { prof, saveProf, pid, rid } from './store.js';
import { hasUsablePhoto, resolveQ } from './questions.js';
import { makeStage } from './stage.js';
import { sfx, vib, confetti, pop, shake, audioUnlock } from './fx.js';
import { bump, getStat } from './stats.js';
import { preload } from './img.js';

const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const ME = pid();
const CODE_ABC = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
const REVEAL_MS = 5200;
const FAST_BONUS = 200;
const MAX_PLAYERS = 16;
let X = null;
const S = { once: new Set(), on: false, code: '', room: null, sub: null, net: 'open', timers: [], hostBusy: false, used: new Set(), qKey: '', stage: null, cd: -1, revealed: '', ld: -1, pre: new Set(), myDone: false, hints: 0, feedN: -1, endKey: '', leaving: false, prepAt: {}, prepping: new Set(), lastTick: -1, estPts: 0 };

export function init(ctx) { X = ctx; }
export const active = () => S.on && X.curScreen() === 's-game';
const fmt = n => Math.round(n).toLocaleString('en-US');
const roomPath = (p = '') => 'rooms/' + S.code + (p ? '/' + p : '');
const fresh = (p, now = srvNow()) => p && typeof p.hb === 'number' && now - p.hb < 25000;
const playersOf = R => Object.entries((R && R.p) || {}).map(([id, p]) => Object.assign({ id }, p)).sort((a, b) => (a.j || 0) - (b.j || 0));
const activePlayers = R => playersOf(R).filter(p => p.id !== R.tvId && fresh(p));
const isTV = () => S.room && S.room.tvId === ME;
const av = p => X.AVATARS[(+p.e || 0) % X.AVATARS.length];

/* ───────── 入口 ───────── */
export function openEntry(code) {
  if (S.on) { X.show(S.room && S.room.st === 'play' ? 's-game' : 's-lobby'); return; }
  $('#mp-name').value = prof.name || '';
  renderAvs();
  $('#mp-msg').textContent = ''; $('#mp-msg').className = 'mp-msg';
  if (code) $('#mp-code').value = code;
  X.show('s-mp');
  if (!FB) msg('這個網址沒有設定線上資料庫，好友對戰暫時不能用。');
}
function renderAvs() {
  const box = $('#mp-avs'); box.innerHTML = '';
  X.AVATARS.forEach((a, i) => {
    const b = document.createElement('button'); b.textContent = a; b.type = 'button';
    if (i === (+prof.av || 0)) b.classList.add('on');
    b.onclick = () => { prof.av = i; saveProf(); renderAvs(); };
    box.appendChild(b);
  });
}
function msg(t, info) { const m = $('#mp-msg'); m.textContent = t; m.className = 'mp-msg' + (info ? ' info' : ''); }
function myName() {
  const n = $('#mp-name').value.trim().slice(0, 12) || prof.name || ('玩家' + ME.slice(0, 3).toUpperCase());
  prof.name = n; saveProf(); return n;
}
const newPlayer = () => ({ n: prof.name || '玩家', e: +prof.av || 0, j: SV_TS, hb: SV_TS, s: 0, c: 0, k: 0, bk: 0, fs: 0, ld: -1 });
const DEF_CFG = () => ({ rg: (X && X.RG()) || 'tw', mode: 'mix', th: ['all'], lv: 'all', n: 10, t: 20, tv: false });
function cfgOf(R) {
  const cfg = { ...DEF_CFG(), ...R?.cfg };
  cfg.mode = currentType(cfg.mode);
  if (!modeById.has(cfg.mode)) cfg.mode = 'mix';
  if (!Array.isArray(cfg.th) || !cfg.th.length) cfg.th = ['all'];
  return cfg;
}
const canPlayEmoji = (bid, rg) => byId.has(bid) && !!emojiFor(byId.get(bid), rg);
const unavailable = q => q.unavailable || (q.t === 'emoji' && !canPlayEmoji(q.b, q.rg));
const cfgPool = c => { const set = new Set(); for (const t of c.th) for (const b of poolFor(c.rg, c.mode, t, c.lv)) set.add(b); return [...set]; };

$('#mp-create').addEventListener('click', async () => {
  audioUnlock();
  if (!FB) return;
  myName();
  const btn = $('#mp-create'); btn.disabled = true; msg('建立中…', true);
  try {
    let code = '';
    for (let i = 0; i < 6 && !code; i++) {
      const c = rid(4, CODE_ABC);
      const ex = await fb.get('rooms/' + c);
      const busy = ex && playersOf(ex).some(p => Date.now() - (+p.hb || 0) < 2 * 3600e3);
      if (!busy) code = c;
    }
    if (!code) throw new Error('no code');
    const t0 = Date.now();
    const v = await fb.put('rooms/' + code, { v: 1, host: ME, st: 'lobby', ts: SV_TS, cfg: (() => { const c = cfgOf({ cfg: { ...prof.mpCfg, rg: X.RG() } }); if (poolFor(c.rg, c.mode).length < 4) c.mode = 'mix'; c.th = (c.th || []).filter(t => t === 'all' || poolFor(c.rg, c.mode, t).length >= 5); if (!c.th.length) c.th = ['all']; return c; })(), p: { [ME]: newPlayer() } });
    clockSample(t0, Date.now(), v && v.ts);
    enter(code);
  } catch (e) { msg(e.status === 401 || e.status === 403 ? '線上資料庫拒絕存取：Firebase 規則還沒加上 bg/ 的設定（見 README）。' : '建立失敗，請檢查網路後再試一次。'); }
  btn.disabled = false;
});
$('#mp-join').addEventListener('click', () => joinCode($('#mp-code').value));
$('#mp-code').addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) joinCode($('#mp-code').value); });
async function joinCode(raw) {
  audioUnlock();
  if (!FB) return;
  const code = String(raw || '').toUpperCase().replace(/[^A-Z0-9]/g, '');
  if (!/^[A-Z2-9]{4}$/.test(code)) { msg('房號是 4 個英文字母或數字'); return; }
  myName(); msg('加入中…', true);
  try {
    const R = await fb.get('rooms/' + code);
    if (!R || !R.p) { msg('找不到這個房間，確認一下房號？'); return; }
    if (!R.p[ME] && playersOf(R).filter(p => fresh(p, Date.now())).length >= MAX_PLAYERS) { msg('房間滿了（最多 16 人）'); return; }
    const t0 = Date.now();
    const v = R.p[ME] ? await fb.patch('rooms/' + code + '/p/' + ME, { n: prof.name, e: +prof.av || 0, hb: SV_TS }) : await fb.put('rooms/' + code + '/p/' + ME, newPlayer());
    clockSample(t0, Date.now(), v && v.hb);
    enter(code);
  } catch (e) { msg(e.status === 401 || e.status === 403 ? '線上資料庫拒絕存取：Firebase 規則還沒加上 bg/ 的設定（見 README）。' : '加入失敗，請檢查網路後再試一次。'); }
}

function enter(code) {
  cleanup();
  S.on = true; S.code = code; S.room = null; S.leaving = false;
  S.qKey = ''; S.revealed = ''; S.endKey = ''; S.ld = -1; S.pre = new Set(); S.feedN = -1; S.plHtml = ''; S.cfgKey = '';
  try { history.replaceState(null, '', location.pathname + '?room=' + code + (new URLSearchParams(location.search).get('fb') ? '&fb=' + encodeURIComponent(new URLSearchParams(location.search).get('fb')) : '')); } catch (e) {}
  $('#lb-code').textContent = code; $('#lb-code2').textContent = code;
  drawQR(code);
  S.sub = listen(roomPath(), onRoom, onNet);
  S.timers.push(setInterval(heartbeat, 8000));
  S.timers.push(setInterval(hostTick, 300));
  S.timers.push(setInterval(checkHost, 2000));
  heartbeat();
  requestAnimationFrame(loop);
  X.show('s-lobby');
}
function cleanup() {
  if (S.sub) S.sub.close();
  S.sub = null;
  S.timers.forEach(clearInterval); S.timers = [];
  S.on = false;
  document.body.classList.remove('tv');
}
async function heartbeat() {
  if (!S.on) return;
  const t0 = Date.now();
  try { const v = await fb.patch(roomPath('p/' + ME), { hb: SV_TS }); clockSample(t0, Date.now(), v && v.hb); } catch (e) {}
}
document.addEventListener('visibilitychange', () => { if (!document.hidden && S.on) heartbeat(); });
function onNet(st) {
  S.net = st;
  const el = $('#lb-net');
  el.textContent = st === 'open' ? '' : st === 'polling' ? '連線較慢' : st === 'denied' ? '無法連線' : '重新連線中…';
  el.className = 'net' + (st === 'open' || st === 'polling' ? '' : ' bad');
  if (st === 'denied' && S.on) {
    X.modal('連不上房間', '<p>線上資料庫拒絕存取。房主需要在 Firebase 規則加上 bg/ 的設定（見 README）。</p>');
  }
}
function drawQR(code) {
  const box = $('#lb-qr'); box.innerHTML = '';
  const link = inviteLink(code);
  try { const q = qrcode(0, 'M'); q.addData(link); q.make(); box.innerHTML = q.createSvgTag({ cellSize: 4, margin: 0, scalable: true }); } catch (e) {}
}
function inviteLink(code) {
  const fbq = new URLSearchParams(location.search).get('fb');
  return location.origin + location.pathname + '?room=' + code + (fbq ? '&fb=' + encodeURIComponent(fbq) : '');
}
$('#lb-copy').addEventListener('click', async () => {
  const link = inviteLink(S.code);
  try { if (navigator.share && matchMedia('(pointer:coarse)').matches) { await navigator.share({ text: `來玩「眼熟能詳」猜品牌！房號 ${S.code}`, url: link }); return; } } catch (e) { if (e && e.name === 'AbortError') return; }
  try { await navigator.clipboard.writeText(link); X.toast('邀請連結已複製'); } catch (e) { X.toast(link, 4000); }
});

/* ───────── 收到房間更新 ───────── */
function onRoom(R) {
  if (!S.on) return;
  S.room = R;
  if (!R || !R.p) { if (!S.leaving) { cleanup(); X.show('s-home'); X.toast('房間已經關閉了'); } return; }
  if (!R.p[ME] && !S.leaving) {                       // 被移除（例如重新整理太久）：自動補回來
    fb.put(roomPath('p/' + ME), newPlayer()).catch(() => {});
    return;
  }
  document.body.classList.toggle('tv', isTV());
  if (R.st === 'lobby') { if (X.curScreen() !== 's-lobby') X.show('s-lobby'); renderLobby(R); }
  else if (R.st === 'play') { renderGame(R); }
  else if (R.st === 'end') { renderEnd(R); }
}

/* ───────── 大廳 ───────── */
function renderLobby(R) {
  S.qKey = ''; S.revealed = ''; S.endKey = '';
  const ps = playersOf(R);
  const host = R.host === ME;
  $('#lb-count').textContent = `（${ps.filter(p => fresh(p)).length} 人）`;
  const plHtml = ps.map(p => `<span class="pl${p.id === R.host ? ' host' : ''}${p.id === ME ? ' me' : ''}${fresh(p) ? '' : ' off'}"><span class="av">${av(p)}</span>${X.esc(p.n)}</span>`).join('');
  if (plHtml !== S.plHtml) { S.plHtml = plHtml; $('#lb-players').innerHTML = plHtml; }
  const cfg = cfgOf(R);
  const box = $('#lb-cfg');
  const cfgKey = JSON.stringify([host, cfg]);
  const reg = regions.find(x => x.id === cfg.rg), md = modeById.get(cfg.mode);
  const thList = [{ id: 'all', n: '全部', i: '🎲' }, ...regionThemes(cfg.rg).filter(t => poolFor(cfg.rg, cfg.mode, t.id, cfg.lv).length >= 5)];
  if (cfgKey === S.cfgKey) { /* 設定沒變：不重畫，避免按鈕閃爍 */ }
  else if (host) {
    S.cfgKey = cfgKey;
    const chip = (v, l, on, dis) => `<button data-v="${v}" class="${on ? 'on' : ''}"${dis ? ' disabled' : ''}>${l}</button>`;
    box.innerHTML = `<div class="ct">地區</div><div class="chips" data-k="rg">${regions.map(x => chip(x.id, x.flag + ' ' + x.n, cfg.rg === x.id)).join('')}</div>
      <div class="ct">模式</div><div class="chips" data-k="mode">${modes.map(m => chip(m.id, m.i + ' ' + X.esc(m.n), cfg.mode === m.id, poolFor(cfg.rg, m.id).length < 4)).join('')}</div>
      <div class="ct">主題（可複選）</div><div class="chips" data-k="th">${thList.map(t => chip(t.id, t.i + ' ' + X.esc(t.id === 'all' ? t.n : themeName(t, cfg.rg)), cfg.th.includes(t.id))).join('')}</div>
      <div class="ct">難度</div><div class="chips" data-k="lv">${LEVELS.map(L => chip(L.id, L.i + ' ' + L.n, levelOf(cfg.lv).id === L.id, poolFor(cfg.rg, cfg.mode, 'all', L.id).length < 5)).join('')}</div>
      <div class="ct">題數</div><div class="chips" data-k="n">${[5, 10, 15, 20].map(v => chip(v, v + ' 題', cfg.n === v)).join('')}</div>
      <div class="ct">每題秒數</div><div class="chips" data-k="t">${[10, 15, 20, 30].map(v => chip(v, v + ' 秒', cfg.t === v)).join('')}</div>
      <div class="ct">這台裝置</div><div class="chips" data-k="tv">${[[false, '一起玩'], [true, '📺 當大螢幕（不作答）']].map(([v, l]) => chip(v, l, cfg.tv === v)).join('')}</div>
      <div class="cfg-sum">題庫：${cfgPool(cfg).length} 個品牌</div>`;
    box.querySelectorAll('.chips').forEach(ch => ch.querySelectorAll('button').forEach(b => b.onclick = () => {
      const k = ch.dataset.k, c = cfgOf(S.room);
      if (k === 'th') {
        const v = b.dataset.v;
        if (v === 'all') c.th = ['all'];
        else { const set = new Set(c.th.filter(x => x !== 'all')); if (set.has(v)) set.delete(v); else set.add(v); c.th = set.size ? [...set] : ['all']; }
      } else if (k === 'rg') { c.rg = b.dataset.v; c.th = ['all']; if (poolFor(c.rg, c.mode).length < 4) c.mode = 'mix'; if (poolFor(c.rg, c.mode, 'all', c.lv).length < 5) c.lv = 'all'; }
      else if (k === 'mode') { c.mode = b.dataset.v; c.th = c.th.filter(t => t === 'all' || poolFor(c.rg, c.mode, t, c.lv).length >= 5); if (!c.th.length) c.th = ['all']; if (poolFor(c.rg, c.mode, 'all', c.lv).length < 5) c.lv = 'all'; }
      else if (k === 'lv') { c.lv = b.dataset.v; c.th = c.th.filter(t => t === 'all' || poolFor(c.rg, c.mode, t, c.lv).length >= 5); if (!c.th.length) c.th = ['all']; }
      else if (k === 'tv') c.tv = b.dataset.v === 'true';
      else c[k] = +b.dataset.v;
      prof.mpCfg = c; saveProf();
      S.cfgKey = '';
      fb.put(roomPath('cfg'), c).catch(() => X.toast('設定沒存到，再按一次'));
    }));
  } else {
    S.cfgKey = cfgKey;
    const tn = cfg.th.map(id => id === 'all' ? '全部主題' : (themeById.get(id) ? themeName(themeById.get(id), cfg.rg) : '')).filter(Boolean).join('、');
    const L = levelOf(cfg.lv);
    box.innerHTML = `<div class="ct">房主的設定</div><div class="cfg-sum">${reg.flag} ${reg.n}・${md.i} ${X.esc(md.n)}<br>${X.esc(tn)}${L.id === 'all' ? '' : '・' + L.i + ' ' + L.n}<br>${cfg.n} 題・每題 ${cfg.t} 秒${cfg.tv ? '・房主用大螢幕' : ''}</div>`;
  }
  const st = $('#lb-start');
  st.hidden = !host;
  const nPlay = ps.filter(p => fresh(p) && !(cfg.tv && p.id === R.host)).length;
  st.disabled = nPlay < 1;
  $('#lb-wait').className = 'mp-msg info';
  $('#lb-wait').textContent = host ? (cfg.tv && nPlay < 1 ? '大螢幕模式需要至少一位玩家用手機加入' : '人到齊就按開始！') : '等房主開始…';
}

$('#lb-start').addEventListener('click', async () => {
  const R = S.room; if (!R || R.host !== ME) return;
  audioUnlock();
  const cfg = cfgOf(R);
  const gk = Date.now().toString(36) + rid(4);
  const r = rng(gk);
  const photoOnly = PHOTO_TYPES.includes(cfg.mode);
  const pool = cfgPool(cfg).filter(b => !photoOnly || hasUsablePhoto(b.id, cfg.rg));
  if (pool.length < 3) { X.toast(photoOnly ? '這個範圍的可用招牌照不足，換個主題或難度' : '這個組合的題目太少，換個主題或模式'); return; }
  const plan = planGame(pool, Math.min(cfg.n, pool.length), r, { mode: cfg.mode, rg: cfg.rg });
  const upd = { st: 'play', cfg, gk, plan, cur: 0, at: null, end: null, q: null, a: null, f: null, r: null, tvId: cfg.tv ? ME : null };
  for (const p of playersOf(R)) Object.assign(upd, { [`p/${p.id}/s`]: 0, [`p/${p.id}/c`]: 0, [`p/${p.id}/k`]: 0, [`p/${p.id}/bk`]: 0, [`p/${p.id}/fs`]: 0, [`p/${p.id}/ld`]: -1 });
  S.used = new Set(); S.prepAt = {}; S.prepping = new Set();
  $('#lb-start').disabled = true;
  try { await retry(() => fb.patch(roomPath(), upd)); } catch (e) { X.toast('開始失敗，再按一次'); }
  $('#lb-start').disabled = false;
});
$('#lb-leave').addEventListener('click', () => leave());

/* ───────── 房主：出題、開始、結算 ───────── */
async function prepQ(R, i) {
  const key = R.gk + ':' + i;
  if (S.prepping.has(key)) return;
  S.prepping.add(key);
  try {
    const plan = R.plan || [];
    if (!plan[i]) return;
    const r = rng(R.gk + ':' + i);
    const goldSoFar = Object.values(R.q || {}).filter(q => q && q.gold).length;
    const gold = i > 0 && r() < 0.13 && goldSoFar < 2;
    const cfg = cfgOf(R);
    const photoPool = PHOTO_TYPES.includes(cfg.mode) ? cfgPool(cfg) : undefined;
    const reserved = photoPool && new Set([...plan.map(it => it.b), ...Object.values(R.q || {}).map(q => q?.b)]);
    const q = cfg.mode === 'emoji' && !canPlayEmoji(plan[i].b, cfg.rg) ? null :
      await resolveQ(plan[i], r, { rg: cfg.rg, used: S.used, gold, dur: cfg.t, age: photoAge, photoPool, reserved });
    const now = S.room;
    if (!now || now.gk !== R.gk || now.host !== ME) return;
    await retry(() => fb.patch(roomPath('q'), { ['n' + i]: q || { unavailable: true } }));
    S.prepAt[i] = Date.now();
  } catch (e) { S.prepping.delete(key); }
}
async function hostTick() {
  const R = S.room;
  if (!S.on || !R || R.host !== ME || R.st !== 'play' || S.hostBusy) return;
  S.hostBusy = true;
  try {
    const i = +R.cur || 0, qk = 'n' + i, plan = R.plan || [];
    const cfg = cfgOf(R);
    const q = R.q && R.q[qk];
    if (!q) { await prepQ(R, i); return; }
    if (unavailable(q)) {
      if (i + 1 >= plan.length) await fb.patch(roomPath(), { st: 'end' });
      else await fb.patch(roomPath(), { cur: i + 1, at: null, end: null });
      return;
    }
    if (R.at == null) {
      if (!S.prepAt[i]) S.prepAt[i] = Date.now();
      const act = activePlayers(R);
      const loaded = act.every(p => (+p.ld) >= i);
      const k = 'at:' + R.gk + ':' + i;
      if ((loaded || Date.now() - S.prepAt[i] > 5000) && !S.once.has(k)) { S.once.add(k); await fb.patch(roomPath(), { at: Math.round(srvNow() + 3300) }); }
      return;
    }
    if (R.end == null) {
      const ans = (R.a && R.a[qk]) || {};
      const act = activePlayers(R);
      const allDone = act.length > 0 && act.every(p => ans[p.id]);
      const k = 'fin:' + R.gk + ':' + i;
      if ((allDone || srvNow() >= R.at + cfg.t * 1000 + 400) && !S.once.has(k)) { S.once.add(k); try { await finalize(R, i, cfg); } catch (e) { S.once.delete(k); } return; }
      if (i + 1 < plan.length && !(R.q && R.q['n' + (i + 1)])) prepQ(R, i + 1);
      return;
    }
    const k = 'adv:' + R.gk + ':' + i;
    if (srvNow() >= R.end + REVEAL_MS && !S.once.has(k)) {
      S.once.add(k);
      try {
        if (i + 1 >= plan.length) await fb.patch(roomPath(), { st: 'end' });
        else await fb.patch(roomPath(), { cur: i + 1, at: null, end: null });
      } catch (e) { S.once.delete(k); }
    }
  } catch (e) {} finally { S.hostBusy = false; }
}
async function finalize(R, i, cfg) {
  const qk = 'n' + i, q = R.q[qk], ans = (R.a && R.a[qk]) || {};
  const ents = Object.entries(ans).filter(([id]) => R.p[id] && id !== R.tvId)
    .map(([id, a]) => ({ id, el: Math.max(0, Math.min(cfg.t, ((+a.ts || 0) - R.at) / 1000)), h: +a.h || 0 }))
    .sort((a, b) => a.el - b.el);
  const players = playersOf(R).filter(p => p.id !== R.tvId);
  const fastest = ents.length && players.length > 1 ? ents[0].id : null;
  const upd = { end: SV_TS };
  for (const p of players) {
    const e = ents.find(x => x.id === p.id);
    if (e) {
      const k = (+p.k || 0) + 1;
      const pts = X.calcPoints(e.el, cfg.t, k, q.gold, e.h, false) + (e.id === fastest ? FAST_BONUS : 0);
      Object.assign(upd, {
        [`p/${p.id}/s`]: (+p.s || 0) + pts, [`p/${p.id}/c`]: (+p.c || 0) + 1, [`p/${p.id}/k`]: k,
        [`p/${p.id}/bk`]: Math.max(+p.bk || 0, k), [`p/${p.id}/fs`]: (+p.fs || 0) + (e.id === fastest ? 1 : 0),
        [`r/${qk}/${p.id}`]: { p: pts, f: e.id === fastest ? 1 : 0, el: Math.round(e.el * 10) / 10 }
      });
    } else {
      Object.assign(upd, { [`p/${p.id}/k`]: 0, [`r/${qk}/${p.id}`]: { p: 0 } });
    }
  }
  await retry(() => fb.patch(roomPath(), upd));
}
async function checkHost() {
  const R = S.room;
  if (!S.on || !R || !R.p || R.host === ME) return;
  const h = R.p[R.host];
  if (h && fresh(h) ) return;
  if (h && srvNow() - (+h.hb || 0) < 20000) return;
  const cands = playersOf(R).filter(p => fresh(p));
  if (cands.length && cands[0].id === ME) {
    try { await fb.patch(roomPath(), { host: ME }); X.toast('原房主離線了，你現在是房主 👑'); } catch (e) {}
  }
}

/* ───────── 遊戲畫面 ───────── */
function preloadAhead(R) {
  const i = +R.cur || 0;
  for (const idx of [i, i + 1]) {
    const q = R.q && R.q['n' + idx];
    const key = R.gk + ':' + idx;
    if (!q || unavailable(q) || S.pre.has(key)) continue;
    S.pre.add(key);
    const done = () => {
      if (!S.on || !S.room || S.room.gk !== R.gk) return;
      if (idx > S.ld) { S.ld = idx; fb.patch(roomPath('p/' + ME), { ld: idx }).catch(() => {}); }
    };
    if (q.ph) preload(q.ph.q || q.ph.u).then(done); else done();
  }
}

function renderGame(R) {
  if (X.curScreen() !== 's-game') { X.show('s-game'); }
  const UI = X.UI;
  if (R.gk !== S.gkSeen) { S.gkSeen = R.gk; S.ld = -1; S.pre = new Set(); S.qKey = ''; S.revealed = ''; }
  preloadAhead(R);
  const i = +R.cur || 0, qk = 'n' + i, q = R.q && R.q[qk];
  const me = (R.p || {})[ME] || {};
  UI.prog.textContent = `第 ${i + 1} / ${(R.plan || []).length} 題`;
  UI.lives.textContent = '';
  UI.score.textContent = isTV() ? '' : fmt(+me.s || 0);
  UI.skip.hidden = true; UI.hintBtn.hidden = isTV();
  $('#mp-mini').hidden = false;
  renderMini(R);
  if (!q || unavailable(q)) {
    const key = R.gk + ':' + i + (q ? ':unavailable' : ':wait');
    if (S.qKey !== key) {
      S.qKey = key; S.stage = null; UI.stage.innerHTML = ''; UI.reveal.hidden = true;
      $('#stage-wrap').classList.remove('ph', 'zoomed');
      X.lockInput();
      X.overlay(q ? '<div class="t">這題暫時無法使用，跳到下一題…</div>' : '<div class="spin"></div><div class="t" style="margin-top:12px">房主出題中…</div>');
    }
    return;
  }
  const key = R.gk + ':' + i;
  if (S.qKey !== key) {
    S.qKey = key; S.cd = -1; S.myDone = !!(R.a && R.a[qk] && R.a[qk][ME]); S.hints = 0; S.feedN = -1; S.lastTick = -1; S.estPts = 0;
    UI.reveal.hidden = true;
    UI.stage.innerHTML = '';
    const type = currentType(q.t);
    S.stage = makeStage(UI.stage, { ...q, t: type }, { onFlip: () => sfx.flip() });
    S.stage.set(0);
    UI.type.textContent = q.gold ? '✨ 黃金題 ×2 ✨' : TYPE_NAME[type];
    UI.type.className = 'g-type' + (q.gold ? ' gold' : '');
    UI.combo.textContent = (+me.k || 0) >= 2 ? `🔥 ${me.k} 連對中` : '';
    UI.feed.className = 'g-feed chat'; UI.feed.innerHTML = '';
    UI.form.classList.toggle('ok', S.myDone);
    UI.input.value = ''; X.lockInput();
    UI.input.placeholder = '打出品牌名稱…';
    UI.hintBtn.disabled = true;
    UI.bar.style.transform = 'scaleX(1)'; UI.bar.className = '';
    X.overlay(q.gold ? '<div class="gold-b">✨ 黃金題 ✨</div><div class="t">這題分數 ×2</div>' : '<div class="spin"></div><div class="t" style="margin-top:12px">等大家載入題目…</div>');
    if (q.gold) { sfx.gold(); }
  }
  renderFeed(R, qk);
  if (R.end != null && S.revealed !== key) { S.revealed = key; showReveal(R, i, q); }
}

function renderFeed(R, qk) {
  const f = (R.f && R.f[qk]) || {};
  const list = Object.values(f).filter(Boolean).sort((a, b) => (a.ts || 0) - (b.ts || 0));
  if (list.length === S.feedN) return;
  const added = list.slice(Math.max(0, S.feedN));
  S.feedN = list.length;
  const UI = X.UI;
  UI.feed.innerHTML = list.slice(-40).map(e => {
    const p = (R.p || {})[e.p] || { n: '?' };
    const who = `<span class="who">${av(p)} ${X.esc(p.n)}</span>`;
    if (e.k === 'c') return `<div class="fd c">${who}答對了！✅</div>`;
    if (e.k === 'm') return `<div class="fd m">${who}💬 ${X.esc(e.x)}</div>`;
    return `<div class="fd">${who}${X.esc(e.x)} ❌</div>`;
  }).join('');
  UI.feed.scrollTop = UI.feed.scrollHeight;
  for (const e of added) if (e.k === 'c' && e.p !== ME && S.feedN > 0) { sfx.pop(); }
}

function renderMini(R) {
  const i = +R.cur || 0, ans = (R.a && R.a['n' + i]) || {};
  const ps = playersOf(R).filter(p => p.id !== R.tvId).sort((a, b) => (+b.s || 0) - (+a.s || 0));
  $('#mp-mini').innerHTML = ps.slice(0, isTV() ? 16 : 5).map((p, k) => `<div class="${ans[p.id] ? 'done' : ''}">${k + 1}. ${av(p)} ${X.esc(p.n)} ${fmt(+p.s || 0)}${ans[p.id] ? ' ✅' : ''}</div>`).join('');
}

function loop() {
  if (!S.on) return;
  requestAnimationFrame(loop);
  const R = S.room, UI = X.UI;
  if (!R || R.st !== 'play' || !S.stage || X.curScreen() !== 's-game') return;
  const i = +R.cur || 0, q = R.q && R.q['n' + i];
  if (!q || S.qKey !== R.gk + ':' + i) return;
  const now = srvNow();
  if (R.at == null) return;
  if (now < R.at) {
    const n = Math.ceil((R.at - now) / 1000);
    if (n !== S.cd && n <= 3) { S.cd = n; X.overlay(`<div class="n">${n}</div><div class="t">第 ${i + 1} 題${q.gold ? '・✨ 黃金題' : ''}</div>`); sfx.count(); }
    return;
  }
  if (S.cd !== 0) {
    S.cd = 0; UI.ovl.hidden = true; sfx.go();
    if (!isTV() && R.end == null) {
      X.unlockInput(); UI.hintBtn.disabled = S.myDone;
      if (S.myDone) UI.input.placeholder = '已答對！可以聊天（不能說答案）';
      X.focusAnswer();
    }
  }
  const t = q.dur || (R.cfg && R.cfg.t) || 20;
  const el = (now - R.at) / 1000, p = Math.min(1, el / t);
  if (R.end == null) {
    S.stage.set(p);
    UI.bar.style.transform = `scaleX(${1 - p})`;
    UI.bar.className = p > 0.8 ? 'low' : p > 0.55 ? 'mid' : '';
    const left = Math.ceil(t - el);
    if (left <= 5 && left > 0 && left !== S.lastTick) { S.lastTick = left; sfx.tick(); }
    if (el >= t && !S.myDone && !X.inputLocked()) { X.lockInput(); UI.hintBtn.disabled = true; }
  }
}

/* 作答（從 app.js 的輸入框轉過來） */
export async function submit(text, voiceOk = false) {
  const R = S.room, UI = X.UI;
  if (!R || R.st !== 'play' || isTV()) return;
  const i = +R.cur || 0, qk = 'n' + i, q = R.q && R.q[qk];
  if (!q || R.at == null || srvNow() < R.at || R.end != null) return;
  const t = q.dur || 20, el = (srvNow() - R.at) / 1000;
  const b = byId.get(q.b);
  UI.input.value = '';
  if (S.myDone) {                                    // 答對後可以聊天，但不能洩題
    if (leaks(text, b)) { X.toast('不能說出答案喔 🤫'); shake(UI.form); return; }
    fb.post(roomPath('f/' + qk), { p: ME, x: text.slice(0, 40), k: 'm', ts: SV_TS }).catch(() => {});
    return;
  }
  if (el > t) return;
  const r = voiceOk ? { ok: true } : judge(text, b, aliasIndex);
  if (r.empty) return;
  if (r.ok) {
    S.myDone = true;
    const me = R.p[ME] || {};
    const k = (+me.k || 0) + 1;
    S.estPts = X.calcPoints(el, t, k, q.gold, S.hints, false);
    UI.form.classList.add('ok'); UI.hintBtn.disabled = true;
    UI.input.placeholder = '已答對！可以聊天（不能說答案）';
    sfx.correct(k); vib([25, 30, 25]);
    pop('+' + S.estPts, $('#stage-wrap'), q.gold ? 'gold' : '');
    confetti(k >= 5 || q.gold ? 140 : 70);
    if (k >= 3) UI.combo.textContent = `🔥 ${k} 連對 ×${X.comboMult(k)}`;
    try {
      await retry(() => fb.patch(roomPath('a/' + qk + '/' + ME), { ts: SV_TS, h: S.hints }));
      fb.post(roomPath('f/' + qk), { p: ME, k: 'c', ts: SV_TS }).catch(() => {});
    } catch (e) { X.toast('網路不穩，答案可能沒送出'); }
    return;
  }
  if (r.close) { X.addChip(text + '・差一點！', 'close'); sfx.close(); pop('差一點！', UI.input, 'close'); vib(20); return; }
  sfx.wrong(); vib(40); shake(UI.form);
  fb.post(roomPath('f/' + qk), { p: ME, x: text.slice(0, 40), k: 'w', ts: SV_TS }).catch(() => {});
}
/* 語音作答：還沒講完就先比對，對了直接送出；整句講完還不對，才送出聽到的第一個結果 */
export function voiceGuess(alts, final) {
  const R = S.room;
  if (!R || S.myDone || R.st !== 'play') return;
  const q = R.q && R.q['n' + (+R.cur || 0)];
  if (!q) return;
  const v = judgeVoice(alts, byId.get(q.b), aliasIndex);
  if (v.ok) submit(v.text, true);
  else if (final) submit(alts[0]);
}
export function curRg() { const R = S.room; return R ? cfgOf(R).rg : null; }
export function hint() {
  const R = S.room;
  if (!R || S.myDone || isTV() || !S.stage || S.hints >= 2 || R.at == null || srvNow() < R.at || R.end != null) return;
  S.hints++; S.stage.hint(S.hints); sfx.hint();
  if (S.hints >= 2) X.UI.hintBtn.disabled = true;
}

/* 揭曉＋排名變化 */
function showReveal(R, i, q) {
  const UI = X.UI, qk = 'n' + i;
  if (!isTV()) { markAsked(q); saveProf(); }        // 對戰出過的題目也記下來，之後自己玩就先不出
  const res = ((R.r || {})[qk] || {});
  const mine = res[ME];
  const ok = !!(mine && mine.p > 0);
  X.lockInput(); UI.hintBtn.disabled = true;
  UI.bar.style.transform = 'scaleX(0)';
  S.stage.reveal();
  UI.ovl.hidden = true;
  const before = getStat(q);
  if (!isTV()) bump(q, ok);
  let head = isTV() ? '答案是…' : ok ? `答對了！ +${fmt(mine.p)}${mine.f ? '（最快 +' + FAST_BONUS + '）' : ''}` : '⏰ 沒答到';
  X.fillReveal(q, head, isTV() ? '' : ok ? 'ok' : 'no', before, ok);
  if (ok && mine.f) { X.toast('🥇 這題你最快！'); sfx.rankUp(); }
  if (!ok && !isTV()) { sfx.timeup(); UI.combo.textContent = ''; }
  const nAns = Object.values(res).filter(x => x && x.p > 0).length, nAll = Object.keys(res).length;
  $('#rv-rare').textContent = `這題 ${nAll} 人中有 ${nAns} 人答對` + ($('#rv-rare').textContent ? '・' + $('#rv-rare').textContent : '');
  // 排名：先照「這題之前」的順序擺，再滑到新位置
  const ps = playersOf(R).filter(p => p.id !== R.tvId);
  const after = ps.slice().sort((a, b) => (+b.s || 0) - (+a.s || 0) || (+b.c || 0) - (+a.c || 0));
  const prevScore = p => (+p.s || 0) - ((res[p.id] && res[p.id].p) || 0);
  const beforeOrd = ps.slice().sort((a, b) => prevScore(b) - prevScore(a));
  const rankB = new Map(beforeOrd.map((p, k) => [p.id, k]));
  const show = after.slice(0, isTV() ? 10 : 6);
  if (!isTV() && !show.find(p => p.id === ME)) { const m = after.find(p => p.id === ME); if (m) show.push(m); }
  const board = $('#rv-board');
  board.innerHTML = show.map(p => {
    const k = after.indexOf(p), d = rankB.get(p.id) - k, g = (res[p.id] && res[p.id].p) || 0;
    return `<div class="rb${p.id === ME ? ' me' : ''}" data-d="${d}"><span class="rk">${k + 1}</span><span class="av">${av(p)}</span><span class="nm">${X.esc(p.n)}${d > 0 ? `<span class="up">▲${d}</span>` : d < 0 ? `<span class="dn">▼${-d}</span>` : ''}</span><span class="gain${g ? '' : ' zero'}">+${fmt(g)}</span><span class="sc">${fmt(+p.s || 0)}</span></div>`;
  }).join('');
  const rows = [...board.querySelectorAll('.rb')];
  const hgt = rows[0] ? rows[0].getBoundingClientRect().height + 4 : 40;
  rows.forEach(rw => { const d = +rw.dataset.d; if (d) { rw.style.transition = 'none'; rw.style.transform = `translateY(${d * hgt}px)`; } });
  requestAnimationFrame(() => requestAnimationFrame(() => rows.forEach(rw => { rw.style.transition = ''; rw.style.transform = ''; })));
  const myD = rankB.get(ME) - after.findIndex(p => p.id === ME);
  if (myD > 0) setTimeout(() => sfx.rankUp(), 500);
  $('#rv-bad').hidden = !q.ph;
  const nb = $('#rv-next');
  nb.firstChild.textContent = i + 1 >= (R.plan || []).length ? '最終排名即將公布…' : '下一題即將開始…';
  nb.onclick = null;
  const bar = $('#rv-auto');
  const ms = Math.max(500, R.end + REVEAL_MS - srvNow());
  bar.style.transition = 'none'; bar.style.width = '0'; void bar.offsetWidth;
  bar.style.transition = `width ${ms}ms linear`; bar.style.width = '100%';
  UI.reveal.hidden = false;
  UI.score.textContent = isTV() ? '' : fmt(+((R.p || {})[ME] || {}).s || 0);
}

/* ───────── 結算 ───────── */
function renderEnd(R) {
  X.UI.reveal.hidden = true;
  if (S.endKey === R.gk) { updateEndButtons(R); return; }
  S.endKey = R.gk;
  X.show('s-mpend');
  const ps = playersOf(R).filter(p => p.id !== R.tvId).sort((a, b) => (+b.s || 0) - (+a.s || 0) || (+b.c || 0) - (+a.c || 0));
  const top = [ps[1], ps[0], ps[2]];
  $('#podium').innerHTML = top.map((p, k) => p ? `<div class="pd p${[2, 1, 3][k]}"><div class="av">${av(p)}</div><div class="nm">${X.esc(p.n)}</div><div class="sc">${fmt(+p.s || 0)} 分</div><div class="blk">${[2, 1, 3][k]}</div></div>` : '<div class="pd"></div>').join('');
  $('#pd-rest').innerHTML = ps.slice(3).map((p, k) => `<div class="rb${p.id === ME ? ' me' : ''}"><span class="rk">${k + 4}</span><span class="av">${av(p)}</span><span class="nm">${X.esc(p.n)}</span><span></span><span class="sc">${fmt(+p.s || 0)}</span></div>`).join('');
  const aw = [];
  const best = (f, min = 1) => { const s = ps.slice().sort((a, b) => (+f(b) || 0) - (+f(a) || 0) || (+b.s || 0) - (+a.s || 0))[0]; return s && (+f(s) || 0) >= min ? s : null; };
  const fastP = best(p => p.fs);
  if (fastP) aw.push(['⚡ 閃電手', `${fastP.n}・最快答對 ${fastP.fs} 次`]);
  const comboP = best(p => p.bk, 2);
  if (comboP) aw.push(['🔥 連擊王', `${comboP.n}・連對 ${comboP.bk} 題`]);
  const accP = best(p => p.c);
  if (accP) aw.push(['🎯 神準', `${accP.n}・答對 ${accP.c} 題`]);
  const wrongs = [];
  for (const [qk, f] of Object.entries(R.f || {})) for (const e of Object.values(f || {})) if (e && e.k === 'w' && norm(e.x).length >= 2) wrongs.push([qk, e]);
  if (wrongs.length) {
    const [qk, e] = wrongs[Math.floor(rng(R.gk + 'lol')() * wrongs.length)];
    const p = (R.p || {})[e.p] || { n: '?' }, q = (R.q || {})[qk], b = q && byId.get(q.b);
    aw.push(['🤡 最離譜答案', `${p.n}：「${e.x}」${b ? '（答案是' + dispName(b, q.rg || cfgOf(R).rg) + '）' : ''}`]);
  }
  $('#awards').innerHTML = aw.map(([t, d], k) => `<div class="aw" style="animation-delay:${1.3 + k * 0.15}s"><b>${X.esc(t)}</b><span>${X.esc(d)}</span></div>`).join('');
  updateEndButtons(R);
  setTimeout(() => { sfx.fanfare(); confetti(200, 0.5, 0.3, 1.4); }, 900);
  const meRank = ps.findIndex(p => p.id === ME);
  if (meRank === 0 && ps.length > 1) setTimeout(() => X.toast('🏆 你是冠軍！'), 1400);
}
function updateEndButtons(R) {
  const host = R.host === ME;
  $('#pd-again').hidden = false;
  $('#pd-again').disabled = !host;
  $('#pd-again').textContent = host ? '再來一局 🔁' : '等房主開新的一局…';
}
$('#pd-again').addEventListener('click', async () => {
  const R = S.room; if (!R || R.host !== ME) return;
  const upd = { st: 'lobby', gk: null, plan: null, cur: null, at: null, end: null, q: null, a: null, f: null, r: null, tvId: null };
  try { await retry(() => fb.patch(roomPath(), upd)); } catch (e) { X.toast('網路不穩，再按一次'); }
});
$('#pd-leave').addEventListener('click', () => leave());

/* ───────── 離開 ───────── */
export function confirmLeave() {
  X.modal('要離開房間嗎？', '<p>離開後這局的分數會保留在房間裡，但你不能再作答。</p>', [{ label: '繼續玩' }, { label: '離開', primary: true, fn: () => leave() }]);
}
async function leave() {
  const R = S.room, code = S.code;
  S.leaving = true;
  cleanup();
  try {
    if (R && R.p) {
      const others = playersOf(R).filter(p => p.id !== ME && fresh(p));
      if (R.st === 'lobby' || !others.length) {
        if (!others.length) await fb.del('rooms/' + code);
        else {
          const upd = { ['p/' + ME]: null };
          if (R.host === ME) upd.host = others[0].id;
          await fb.patch('rooms/' + code, upd);
        }
      } else {
        const upd = { ['p/' + ME + '/hb']: 0 };
        if (R.host === ME) upd.host = others[0].id;
        await fb.patch('rooms/' + code, upd);
      }
    }
  } catch (e) {}
  S.room = null; S.code = '';
  try { const fbq = new URLSearchParams(location.search).get('fb'); history.replaceState(null, '', location.pathname + (fbq ? '?fb=' + encodeURIComponent(fbq) : '')); } catch (e) {}
  X.show('s-home');
}
export const state = S;
