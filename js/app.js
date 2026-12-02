/* 眼熟能詳：畫面切換、單人模式（主題闖關／每日一招／生存／60 秒衝刺）、圖鑑、設定 */
import { brands, byId, themes, themeById, themeBrands, planGame, chooseWant, rng, shuffle, aliasIndex, TYPE_NAME, diffOf } from './data.js';
import { judge, suggest } from './match.js';
import { prof, saveProf, resetProf, totalStars, twDate, pid, store } from './store.js';
import { resolveQ } from './questions.js';
import { makeStage } from './stage.js';
import { sfx, vib, confetti, pop, shake, audioUnlock } from './fx.js';
import { loadStats, bump, getStat, rarityText, reportBad, postDaily, dailyBoard, submitPhoto } from './stats.js';
import { markBad } from './img.js';
import * as MP from './mp.js';

export const $ = s => document.querySelector(s);
export const $$ = s => [...document.querySelectorAll(s)];
export const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const AVATARS = ['🐶', '🐱', '🦊', '🐻', '🐼', '🐨', '🐯', '🦁', '🐸', '🐵', '🐧', '🐰'];
const fmt = n => Math.round(n).toLocaleString('en-US');

/* ───────── 版面 ───────── */
function setVh() {
  const h = window.visualViewport ? window.visualViewport.height : innerHeight;
  document.documentElement.style.setProperty('--vh', h + 'px');
}
setVh();
(window.visualViewport || window).addEventListener('resize', setVh);
document.addEventListener('pointerdown', audioUnlock, { passive: true });
document.addEventListener('keydown', audioUnlock);

let cur = 's-home';
const backStack = [];
export function show(id, push = true) {
  if (id === cur) return;
  if (push) backStack.push(cur);
  $$('.screen').forEach(s => s.classList.toggle('active', s.id === id));
  cur = id;
  window.scrollTo(0, 0);
  if (id === 's-home') { backStack.length = 0; renderHome(); }
}
export const curScreen = () => cur;
function goBack() { show(backStack.pop() || 's-home', false); if (cur === 's-home') renderHome(); if (cur === 's-themes') renderThemes(); }
$$('[data-back]').forEach(b => b.addEventListener('click', goBack));

let toastT = 0;
export function toast(msg, ms = 1800) {
  const t = $('#toast'); t.textContent = msg; t.classList.add('on');
  clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), ms);
}
let modalOpts = {};
export function modal(title, html, acts = [{ label: '好' }], opts = {}) {
  modalOpts = opts;
  $('#m-title').textContent = title;
  $('#m-body').innerHTML = html;
  const box = $('#m-acts'); box.innerHTML = '';
  acts.forEach(a => {
    const b = document.createElement('button');
    b.className = a.primary ? 'primary' : (a.ghost ? 'ghost' : 'secondary');
    b.textContent = a.label;
    b.onclick = () => { if (a.keep) { a.fn && a.fn(); return; } closeModal(); a.fn && a.fn(); };
    box.appendChild(b);
  });
  $('#modal').hidden = false;
}
export function closeModal() { $('#modal').hidden = true; }
$('#modal').addEventListener('click', e => { if (e.target.id === 'modal' && !modalOpts.sticky) closeModal(); });

/* ───────── 首頁 ───────── */
const regularThemes = () => themes;
const isUnlocked = t => totalStars() >= (t.u || 0);
function renderHome() {
  const d = prof.daily[twDate()];
  $('#daily-card').classList.toggle('done', !!d);
  $('#dc-sub').textContent = d ? `今天 ${d.c}/5 題・${fmt(d.s)} 分・${d.g}` : '今天的 5 題，全台同一份';
  $('#dc-go').textContent = d ? '看結果' : '挑戰 ▶';
  const st = prof.streak, alive = st.last === twDate() || st.last === twDate(-1);
  $('#dc-streak').textContent = '🔥 ' + (alive ? st.n : 0);
  const ts = totalStars(), mx = themes.length * 3;
  $('#m-stars').textContent = `⭐ ${ts} / ${mx}・集星星解鎖新主題`;
  $('#m-surv').textContent = prof.surv ? `最佳 ${prof.surv} 題` : '3 條命，撐越久越好';
  $('#m-sprint').textContent = prof.sprint ? `最佳 ${fmt(prof.sprint)} 分` : '60 秒能答幾題？';
  $('#m-col').textContent = `${Object.keys(prof.col).filter(id => byId.has(id)).length} / ${brands.length}`;
}
$$('[data-go]').forEach(b => b.addEventListener('click', () => {
  const g = b.dataset.go;
  if (g === 'themes') { renderThemes(); show('s-themes'); }
  else if (g === 'col') { renderCol(); show('s-col'); }
  else if (g === 'set') openSettings();
  else if (g === 'mp') MP.openEntry();
}));
$$('[data-mode]').forEach(b => b.addEventListener('click', () => startGame(b.dataset.mode)));
$('#daily-card').addEventListener('click', () => {
  const d = prof.daily[twDate()];
  if (d) showDailyDone(d); else startGame('daily');
});
$('#about-link').addEventListener('click', e => { e.preventDefault(); openAbout(); });

/* ───────── 主題格 ───────── */
function renderThemes() {
  const ts = totalStars();
  $('#t-stars').textContent = '⭐ ' + ts;
  const seenU = new Set(store.get('seenUnlock', []));
  const g = $('#theme-grid'); g.innerHTML = '';
  for (const t of regularThemes()) {
    const tile = document.createElement('button');
    tile.className = 'tile'; tile.style.setProperty('--tc', t.col);
    const pool = themeBrands(t.id);
    const got = pool.filter(b => prof.col[b.id]).length;
    if (!isUnlocked(t)) {
      tile.classList.add('locked');
      tile.innerHTML = `<div class="ti">${t.hidden ? '❓' : t.i}</div><div class="tn">${t.hidden ? '？？？' : esc(t.n)}</div><div class="lock">🔒 需要 ⭐ ${t.u}</div>`;
      tile.onclick = () => { shake(tile); toast(`再拿 ${t.u - ts} 顆星就能解鎖！`); };
    } else {
      const s = +prof.stars[t.id] || 0;
      const pct = pool.length ? Math.round(100 * got / pool.length) : 0;
      tile.innerHTML = `<div class="ring" style="--p:${pct}%" data-t="${pct}%"></div><div class="ti">${t.i}</div><div class="tn">${esc(t.n)}</div>` +
        `<div class="tcol">圖鑑 ${got}/${pool.length}${prof.best[t.id] ? '・最高 ' + fmt(prof.best[t.id]) : ''}</div>` +
        `<div class="tst">${[0, 1, 2].map(i => `<span class="${i < s ? '' : 'off'}">⭐</span>`).join('')}</div>`;
      if ((t.u || 0) > 0 && !seenU.has(t.id)) tile.classList.add('new');
      tile.onclick = () => { seenU.add(t.id); store.set('seenUnlock', [...seenU]); startGame('theme', { theme: t.id }); };
    }
    g.appendChild(tile);
  }
}

/* ───────── 單人遊戲 ───────── */
const UI = {
  stage: $('#stage'), bar: $('#g-bar'), prog: $('#g-prog'), score: $('#g-score'), lives: $('#g-lives'),
  combo: $('#g-combo'), type: $('#g-type'), feed: $('#g-feed'), sugg: $('#g-sugg'), form: $('#g-form'), input: $('#g-in'),
  hintBtn: $('#g-hintbtn'), skip: $('#g-skip'), ovl: $('#g-ovl'), reveal: $('#reveal')
};
export { UI };
let G = null;
export const singleActive = () => !!G;

const MODE = {
  theme: { n: 10, rv: 3000, name: t => themeById.get(t).n },
  daily: { n: 5, rv: 3600, name: () => '每日一招' },
  surv: { n: Infinity, rv: 2400, name: () => '生存模式', dur: 18 },
  sprint: { n: Infinity, rv: 900, name: () => '60 秒衝刺', maxDur: 12, total: 60 }
};

export function comboMult(k) { return k >= 8 ? 2 : k >= 5 ? 1.5 : k >= 3 ? 1.2 : 1; }
export function calcPoints(el, dur, combo, gold, hints, easy) {
  const base = 1000 * (1 - Math.min(1, Math.max(0, el / dur)) / 2);
  return Math.round(base * comboMult(combo) * (gold ? 2 : 1) * Math.max(0.4, 1 - 0.2 * hints) * (easy ? 0.8 : 1));
}

function unlockedPool() {
  const ok = themes.filter(t => isUnlocked(t) && !t.only).map(t => t.id);
  return brands.filter(b => b.th.some(x => ok.includes(x)));
}

function startGame(mode, opt = {}) {
  audioUnlock();
  if (MP.active()) return;
  const M = MODE[mode];
  const seed = mode === 'daily' ? 'daily-' + twDate() : null;
  const r = rng(seed);
  G = {
    mode, theme: opt.theme, M, r, i: -1, score: 0, combo: 0, bestCombo: 0, correct: 0, done: 0,
    lives: mode === 'surv' ? 3 : 0, items: [], qs: [], res: [], newCol: [], used: new Set(),
    goldLeft: mode === 'daily' ? 0 : 2, live: false, token: {}, times: [], unlockBefore: totalStars()
  };
  if (mode === 'theme') {
    const t = themeById.get(opt.theme);
    G.items = planGame(themeBrands(t.id), M.n, r, { only: t.only });
  } else if (mode === 'daily') {
    const pool = brands.filter(b => (b.d || 3) <= 3 && b.th.some(x => ['cvs', 'drink', 'food', 'cafe', 'life', 'tech', 'bank', 'move', 'world'].includes(x)));
    const tiers = [[1], [1, 2], [2], [2, 3], [3]];
    const usedB = new Set();
    for (const tier of tiers) {
      const cands = shuffle(pool.filter(b => tier.includes(b.d || 3) && !usedB.has(b.id)), r);
      const b = cands[0]; usedB.add(b.id);
      G.items.push({ b: b.id, want: chooseWant(b, r) });
    }
  }
  if (mode === 'sprint') G.endAt = performance.now() + M.total * 1000 + 1500;
  prof.plays++; saveProf();
  UI.score.textContent = '0';
  UI.combo.textContent = '';
  UI.feed.className = 'g-feed'; UI.feed.innerHTML = '';
  $('#mp-mini').hidden = true;
  UI.hintBtn.hidden = false; UI.skip.hidden = false;
  renderLives();
  show('s-game');
  nextQ();
}

function genItem() {                               // 生存、衝刺：邊玩邊出題
  const pool = unlockedPool();
  const k = G.items.length;
  const askedB = new Set(G.items.map(x => x.b));
  let want = G.mode === 'surv' ? Math.min(5, 1 + Math.floor(k / 4)) : 2;
  let cands = pool.filter(b => !askedB.has(b.id) && Math.abs(diffOf(b) - want) <= 1.2);
  if (cands.length < 3) cands = pool.filter(b => !askedB.has(b.id));
  if (!cands.length) cands = pool;
  const b = cands[Math.floor(G.r() * cands.length)];
  return { b: b.id, want: chooseWant(b, G.r) };
}
function prep(i) {
  if (G.qs[i]) return G.qs[i];
  if (!G.items[i]) {
    if (G.M.n !== Infinity) return null;
    while (G.items.length <= i) G.items.push(genItem());
  }
  const gold = G.goldLeft > 0 && i > 0 && G.r() < 0.13;
  if (gold) G.goldLeft--;
  G.qs[i] = resolveQ(G.items[i], G.r, { used: G.used, gold, dur: G.M.dur, maxDur: G.M.maxDur });
  return G.qs[i];
}

function renderLives() {
  UI.lives.textContent = G && G.mode === 'surv' ? '❤️'.repeat(G.lives) + '🤍'.repeat(Math.max(0, 3 - G.lives)) : '';
}
function setProg() {
  if (G.mode === 'sprint') { const left = Math.max(0, Math.ceil((G.endAt - performance.now() - 1500) / 1000)); UI.prog.textContent = `⏱ ${Math.min(60, left)} 秒・${G.correct} 題`; }
  else if (G.mode === 'surv') UI.prog.textContent = `第 ${G.i + 1} 題`;
  else UI.prog.textContent = `${G.i + 1} / ${G.items.length}`;
}

export function overlay(html, ms) {
  UI.ovl.innerHTML = html; UI.ovl.hidden = false;
  if (ms) setTimeout(() => { UI.ovl.hidden = true; }, ms);
}

async function nextQ() {
  if (!G) return;
  G.i++;
  if (G.M.n !== Infinity && G.i >= G.items.length) return endGame();
  if (G.mode === 'sprint' && performance.now() >= G.endAt - 1500 && G.i > 0) return endGame();
  const tok = G.token = {};
  UI.reveal.hidden = true;
  UI.feed.innerHTML = ''; UI.sugg.innerHTML = '';
  UI.input.value = ''; UI.input.disabled = true;
  UI.form.classList.remove('ok');
  setProg();
  UI.bar.style.transform = 'scaleX(1)'; UI.bar.className = '';
  const p = prep(G.i);
  const spinT = setTimeout(() => { if (G && G.token === tok) overlay('<div class="spin"></div><div class="t" style="margin-top:12px">出題中…</div>'); }, 120);
  const t0 = performance.now();
  const q = await p;
  clearTimeout(spinT);
  if (!G || G.token !== tok) return;
  prep(G.i + 1); prep(G.i + 2);
  G.q = q; G.hints = 0; G.wrong = [];
  UI.stage.innerHTML = '';
  G.stage = makeStage(UI.stage, q, { onFlip: () => sfx.flip() });
  G.stage.set(0);
  UI.type.textContent = q.gold ? '✨ 黃金題 ×2 ✨' : TYPE_NAME[q.t];
  UI.type.className = 'g-type' + (q.gold ? ' gold' : '');
  UI.hintBtn.disabled = false; UI.skip.disabled = false;
  if (q.gold) {
    overlay('<div class="gold-b">✨ 黃金題 ✨</div><div class="t">這題分數 ×2</div>');
    sfx.gold(); vib([30, 40, 30]);
    await new Promise(r => setTimeout(r, 1300));
    if (!G || G.token !== tok) return;
  } else if (G.i === 0) {
    overlay('<div class="n">GO!</div>'); sfx.go();
    await new Promise(r => setTimeout(r, Math.max(0, 650 - (performance.now() - t0))));
    if (!G || G.token !== tok) return;
  }
  UI.ovl.hidden = true;
  UI.input.disabled = false;
  if (!matchMedia('(pointer:coarse)').matches || G.i > 0 || document.activeElement === UI.input) UI.input.focus({ preventScroll: true });
  G.qStart = performance.now(); G.live = true; G.lastTick = -1;
  requestAnimationFrame(loop);
}

function loop() {
  if (!G || !G.live) return;
  const now = performance.now();
  const el = (now - G.qStart) / 1000, q = G.q;
  const p = Math.min(1, el / q.dur);
  G.stage.set(p);
  UI.bar.style.transform = `scaleX(${1 - p})`;
  UI.bar.className = p > 0.8 ? 'low' : p > 0.55 ? 'mid' : '';
  const left = Math.ceil(q.dur - el);
  if (left <= 5 && left !== G.lastTick && left > 0) { G.lastTick = left; sfx.tick(); }
  if (G.mode === 'sprint') {
    setProg();
    if (now >= G.endAt - 1500) return finishQ({ ok: false, timeout: true, sprintOver: true });
  }
  if (el >= q.dur) return finishQ({ ok: false, timeout: true });
  requestAnimationFrame(loop);
}

/* 送出答案（單人與對戰共用輸入框） */
let composing = false, compEnd = 0;
UI.input.addEventListener('compositionstart', () => { composing = true; });
UI.input.addEventListener('compositionend', () => { composing = false; compEnd = Date.now(); });
UI.input.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.isComposing || e.keyCode === 229)) e.preventDefault(); });
UI.form.addEventListener('submit', e => {
  e.preventDefault();
  const viaButton = e.submitter && e.submitter.id === 'g-send';
  if (!viaButton && (composing || Date.now() - compEnd < 80)) return;
  const text = UI.input.value.trim();
  if (!text) return;
  if (MP.active()) { MP.submit(text); return; }
  onGuess(text);
});
UI.input.addEventListener('input', () => {
  if (MP.active() || !G || !prof.set.easy) { UI.sugg.innerHTML = ''; return; }
  const list = suggest(UI.input.value, brands, 5);
  UI.sugg.innerHTML = '';
  list.forEach(b => {
    const s = document.createElement('button'); s.type = 'button'; s.textContent = b.n;
    s.onclick = () => { UI.input.value = b.n; UI.sugg.innerHTML = ''; onGuess(b.n); };
    UI.sugg.appendChild(s);
  });
});

export function addChip(text, cls) {
  const c = document.createElement('span'); c.className = 'chip ' + cls; c.textContent = text;
  UI.feed.appendChild(c); UI.feed.scrollTop = UI.feed.scrollHeight;
}

function onGuess(text) {
  if (!G || !G.live) return;
  const b = byId.get(G.q.b);
  const r = judge(text, b, aliasIndex);
  UI.input.value = ''; UI.sugg.innerHTML = '';
  if (r.empty) return;
  if (r.ok) return finishQ({ ok: true });
  G.wrong.push(text);
  if (r.close) {
    addChip(text + '・差一點！', 'close'); sfx.close(); vib(20);
    pop('差一點！', UI.input, 'close');
  } else {
    addChip(text, 'x'); sfx.wrong(); vib(40); shake(UI.form);
  }
}

UI.hintBtn.addEventListener('click', () => {
  if (MP.active()) { MP.hint(); return; }
  if (!G || !G.live || G.hints >= 2) return;
  G.hints++; G.stage.hint(G.hints); sfx.hint();
  if (G.hints >= 2) UI.hintBtn.disabled = true;
  UI.input.focus({ preventScroll: true });
});
UI.skip.addEventListener('click', () => {
  if (MP.active()) return;
  if (!G || !G.live) return;
  finishQ({ ok: false, skip: true });
});
$('#g-quit').addEventListener('click', () => {
  if (MP.active()) { MP.confirmLeave(); return; }
  if (!G) return show('s-home');
  const wasLive = G.live, wasReveal = !UI.reveal.hidden, pausedAt = performance.now();
  G.live = false; clearTimeout(autoT);
  const resume = () => {
    if (!G) return;
    if (wasLive) { const d = performance.now() - pausedAt; G.qStart += d; if (G.endAt) G.endAt += d; G.live = true; requestAnimationFrame(loop); }
    else if (wasReveal) $('#rv-next').click();
  };
  const canEnd = G.res.length && G.mode !== 'daily';
  modal('要離開這局嗎？', G.mode === 'daily' ? '<p>每日一招中途離開，今天就不能再挑戰了喔。</p>' : '<p>這局還沒結束。</p>', [
    { label: '繼續玩', fn: resume },
    { label: canEnd ? '結算這局' : '離開', primary: true, fn: () => { if (!G) return; if (canEnd) endGame(); else { if (G.mode === 'daily') { G.live = false; endGame(); return; } G = null; show('s-home'); } } }
  ], { sticky: true });
});

function finishQ(res) {
  if (!G || !G.live) return;
  G.live = false;
  const q = G.q, b = byId.get(q.b);
  const el = Math.min(q.dur, (performance.now() - G.qStart) / 1000);
  const before = getStat(q);
  UI.input.disabled = true; UI.hintBtn.disabled = true; UI.skip.disabled = true;
  let pts = 0;
  if (res.ok) {
    G.combo++; G.bestCombo = Math.max(G.bestCombo, G.combo); G.correct++;
    pts = calcPoints(el, q.dur, G.combo, q.gold, G.hints, prof.set.easy);
    G.score += pts; G.times.push(el);
    UI.score.textContent = fmt(G.score);
    UI.score.classList.remove('bump'); void UI.score.offsetWidth; UI.score.classList.add('bump');
    UI.form.classList.add('ok');
    sfx.correct(G.combo); vib(q.gold ? [30, 40, 60] : [25, 30, 25]);
    pop('+' + pts, $('#stage-wrap'), q.gold ? 'gold' : '');
    confetti(q.gold ? 160 : G.combo >= 5 ? 130 : 70, 0.5, 0.32, G.combo >= 5 || q.gold ? 1.3 : 1);
    if (G.combo >= 3) { UI.combo.textContent = `🔥 ${G.combo} 連對 ×${comboMult(G.combo)}`; UI.combo.classList.remove('on'); void UI.combo.offsetWidth; UI.combo.classList.add('on'); }
    if (!prof.col[b.id]) { prof.col[b.id] = Date.now(); G.newCol.push(b.id); }
  } else {
    if (G.combo >= 3) toast(`連對 ${G.combo} 中斷了 😢`);
    G.combo = 0; UI.combo.textContent = '';
    if (res.timeout) sfx.timeup(); else sfx.wrong();
    vib(60);
    if (G.mode === 'surv' && !res.sprintOver) { G.lives--; renderLives(); shake(UI.lives); }
  }
  prof.seen[b.id] = (prof.seen[b.id] || 0) + 1; saveProf();
  G.done++;
  G.res.push({ ok: res.ok, pts, el, dur: q.dur, hints: G.hints, b: b.id, t: q.t });
  bump(q, res.ok);
  G.stage.reveal();
  UI.bar.style.transform = 'scaleX(0)';
  const over = res.sprintOver || (G.mode === 'surv' && G.lives <= 0);
  setTimeout(() => showReveal(q, res, pts, before, over), res.ok ? 450 : 250);
}

export function fillReveal(q, head, headCls, before, correct) {
  const b = byId.get(q.b);
  $('#rv-head').textContent = head;
  $('#rv-head').className = 'rv-head ' + headCls;
  $('#rv-name').textContent = b.n;
  $('#rv-en').textContent = b.en && b.en.toLowerCase() !== b.n.toLowerCase() ? b.en : '';
  $('#rv-rare').textContent = rarityText(q, correct, before);
  $('#rv-fact').textContent = b.f ? '💡 ' + b.f : (b.s && q.t !== 'slogan' ? '📺 廣告詞：「' + b.s.replace(/\{\}/g, b.n) + '」' : '');
  const cr = $('#rv-credit');
  if (q.img && (q.img.a || q.img.l || q.img.d)) {
    cr.innerHTML = '📷 ' + esc(q.img.a || '') + (q.img.l ? '・' + esc(q.img.l) : '') + (q.img.d ? `・<a href="${esc(q.img.d)}" target="_blank" rel="noopener">${/wikimedia/.test(q.img.d) ? 'Wikimedia Commons' : '來源'}</a>` : '');
  } else cr.innerHTML = '';
  const bad = $('#rv-bad');
  bad.hidden = !q.img; bad.disabled = false; bad.textContent = '🚩 圖片怪怪的';
  bad.onclick = () => {
    const k = markBad(q.img); reportBad(k);
    bad.disabled = true; bad.textContent = '已回報，謝謝！';
  };
  $('#rv-board').innerHTML = '';
}

let autoT = 0;
function showReveal(q, res, pts, before, over) {
  if (!G) return;
  const head = res.ok ? `答對了！ +${fmt(pts)}` + (q.gold ? ' ✨' : '') : res.skip ? '⏭ 跳過' : res.sprintOver ? '⏱ 時間到！' : '⏰ 時間到';
  fillReveal(q, head, res.ok ? 'ok' : 'no', before, res.ok);
  if (!res.ok && G.wrong.length) $('#rv-head').textContent += `（猜了 ${G.wrong.length} 次）`;
  UI.reveal.hidden = false;
  const nextBtn = $('#rv-next');
  const last = over || (G.M.n !== Infinity && G.i + 1 >= G.items.length);
  nextBtn.firstChild.textContent = last ? '看結果 ▶' : '下一題 ▶';
  const ms = G.M.rv + ($('#rv-fact').textContent.length > 26 ? 900 : 0) + (over ? 600 : 0);
  const bar = $('#rv-auto');
  bar.style.transition = 'none'; bar.style.width = '0'; void bar.offsetWidth;
  bar.style.transition = `width ${ms}ms linear`; bar.style.width = '100%';
  clearTimeout(autoT);
  const go = () => { clearTimeout(autoT); if (!G) return; UI.reveal.hidden = true; if (over) endGame(); else nextQ(); };
  nextBtn.onclick = go;
  autoT = setTimeout(go, ms);
}

function stars(correct, n) { return correct >= n ? 3 : correct >= Math.ceil(n * 0.8) ? 2 : correct >= Math.ceil(n * 0.5) ? 1 : 0; }

async function endGame() {
  if (!G) return;
  clearTimeout(autoT);
  const g = G; G = null;
  UI.reveal.hidden = true;
  const n = g.res.length;
  $('#res-title').textContent = g.M.name(g.theme) + ' 結算';
  $('#res-score').textContent = '0';
  $('#res-stars').innerHTML = ''; $('#res-grid').textContent = ''; $('#res-board').innerHTML = ''; $('#res-new').innerHTML = '';
  $('#res-share').hidden = true; $('#res-next').hidden = true;
  const avg = g.times.length ? (g.times.reduce((a, b) => a + b, 0) / g.times.length).toFixed(1) : '-';
  const statBits = [`✅ 答對 ${g.correct} / ${n}`, `🔥 最多連對 ${g.bestCombo}`, `⚡ 平均 ${avg} 秒`];
  let celebrate = g.correct >= Math.max(1, n * 0.7);
  if (g.mode === 'theme') {
    const s = stars(g.correct, n);
    const prev = +prof.stars[g.theme] || 0;
    if (s > prev) prof.stars[g.theme] = s;
    const prevBest = prof.best[g.theme] || 0;
    if (g.score > prevBest) { prof.best[g.theme] = g.score; if (prevBest) statBits.push('🏅 新紀錄！'); }
    $('#res-stars').innerHTML = [0, 1, 2].map(i => `<span class="${i < s ? '' : 'off'}" style="animation-delay:${0.3 + i * 0.25}s">⭐</span>`).join('');
    if (s > 0) setTimeout(() => sfx.pop(), 300);
    const after = totalStars();
    const newly = themes.filter(t => (t.u || 0) > g.unlockBefore && (t.u || 0) <= after);
    if (newly.length) { statBits.push('🔓 解鎖：' + newly.map(t => t.n).join('、')); celebrate = true; }
    const next = themes.filter(t => isUnlocked(t) && t.id !== g.theme).sort((a, b) => (+prof.stars[a.id] || 0) - (+prof.stars[b.id] || 0) || (newly.includes(b) - newly.includes(a)))[0];
    if (next) { const nb = $('#res-next'); nb.hidden = false; nb.textContent = `下一個主題：${next.i} ${next.n}`; nb.onclick = () => startGame('theme', { theme: next.id }); }
  } else if (g.mode === 'daily') {
    const grid = g.res.map(r => r.ok ? (r.el <= r.dur / 2 ? '🟩' : '🟨') : '🟥').join('');
    $('#res-grid').textContent = grid;
    prof.daily[twDate()] = { s: g.score, c: g.correct, g: grid };
    const st = prof.streak;
    if (st.last !== twDate()) { st.n = st.last === twDate(-1) ? st.n + 1 : 1; st.last = twDate(); }
    statBits.push(`🔥 連續 ${st.n} 天`);
    const sh = $('#res-share'); sh.hidden = false; sh.onclick = () => shareDaily(prof.daily[twDate()]);
    postDaily(pid(), prof.name || '玩家', g.score, grid).then(() => showBoard());
  } else if (g.mode === 'surv') {
    if (g.correct > prof.surv) { if (prof.surv) statBits.push('🏅 新紀錄！'); prof.surv = g.correct; celebrate = true; }
    $('#res-stars').textContent = '❤️ 撐了 ' + g.correct + ' 題';
  } else if (g.mode === 'sprint') {
    if (g.score > prof.sprint) { if (prof.sprint) statBits.push('🏅 新紀錄！'); prof.sprint = g.score; celebrate = true; }
    $('#res-stars').textContent = '⏱️ 60 秒答對 ' + g.correct + ' 題';
  }
  saveProf();
  $('#res-stats').innerHTML = statBits.map(s => `<span>${esc(s)}</span>`).join('');
  if (g.newCol.length) {
    $('#res-new').innerHTML = `<div class="nt">📖 新收錄 ${g.newCol.length} 個品牌！</div><div class="nl">${g.newCol.map((id, i) => `<span style="animation-delay:${0.6 + i * 0.08}s">${esc(byId.get(id).n)}</span>`).join('')}</div>`;
  }
  $('#res-again').onclick = () => { if (g.mode === 'daily') { renderHome(); show('s-home'); } else startGame(g.mode, { theme: g.theme }); };
  $('#res-again').textContent = g.mode === 'daily' ? '回首頁' : '再來一局 🔁';
  $('#res-home').hidden = g.mode === 'daily';
  show('s-result', false);
  countUp($('#res-score'), g.score, 900);
  if (celebrate) { setTimeout(() => { sfx.fanfare(); confetti(160, 0.5, 0.3, 1.3); }, 350); }
}
$('#res-home').addEventListener('click', () => show('s-home'));

function countUp(el, to, ms) {
  const t0 = performance.now();
  const f = () => { const k = Math.min(1, (performance.now() - t0) / ms); el.textContent = fmt(to * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(f); };
  requestAnimationFrame(f);
}

async function showBoard() {
  try {
    const list = await dailyBoard();
    if (!list.length) return;
    const me = pid();
    const myRank = list.findIndex(x => x.pid === me);
    const top = list.slice(0, 10);
    $('#res-board').innerHTML = `<div class="bt">🏆 今日排行（${list.length} 人挑戰）${myRank >= 0 ? `・你是第 ${myRank + 1} 名` : ''}</div><ol>` +
      top.map((x, i) => `<li class="${x.pid === me ? 'me' : ''}"><span>${i + 1}. ${esc(x.n)} ${esc(x.g || '')}</span><b>${fmt(x.s)}</b></li>`).join('') + '</ol>';
  } catch (e) {}
}
function shareText(d) {
  const st = prof.streak;
  return `眼熟能詳 每日一招 ${twDate()}\n${d.g} ${d.c}/5・${fmt(d.s)} 分\n🔥 連續 ${st.n} 天\n${location.origin + location.pathname}`;
}
async function shareDaily(d) {
  const text = shareText(d);
  try { if (navigator.share) { await navigator.share({ text }); return; } } catch (e) { if (e && e.name === 'AbortError') return; }
  try { await navigator.clipboard.writeText(text); toast('已複製，貼給朋友吧！'); } catch (e) { modal('分享成績', `<textarea style="width:100%;height:110px">${esc(text)}</textarea>`); }
}
function showDailyDone(d) {
  modal('今天已經挑戰過了', `<p style="font-size:28px;letter-spacing:3px;margin:4px 0">${esc(d.g)}</p><p>答對 ${d.c}/5・<b>${fmt(d.s)}</b> 分</p><p>明天台灣時間 0 點會有新的 5 題。</p><div id="m-board"></div>`, [
    { label: '分享', fn: () => shareDaily(d) }, { label: '好', primary: true }
  ]);
  dailyBoard().then(list => {
    const box = $('#m-board'); if (!box || !list.length) return;
    const me = pid();
    box.innerHTML = `<p><b>🏆 今日排行（${list.length} 人）</b></p>` + list.slice(0, 8).map((x, i) => `<div class="set-row" style="padding:5px 0"><span>${i + 1}. ${esc(x.n)} ${esc(x.g || '')}${x.pid === me ? ' 👈' : ''}</span><b>${fmt(x.s)}</b></div>`).join('');
  }).catch(() => {});
}

/* ───────── 圖鑑 ───────── */
function renderCol() {
  const body = $('#col-body'); body.innerHTML = '';
  const have = Object.keys(prof.col).filter(id => byId.has(id)).length;
  $('#col-count').textContent = `${have} / ${brands.length}`;
  const shown = new Set();
  for (const t of themes.filter(t => !t.only)) {
    const list = themeBrands(t.id).filter(b => !shown.has(b.id));
    list.forEach(b => shown.add(b.id));
    if (!list.length) continue;
    const sec = document.createElement('div'); sec.className = 'col-sec';
    const hidden = t.hidden && !isUnlocked(t);
    const got = list.filter(b => prof.col[b.id]).length;
    sec.innerHTML = `<h3><span>${hidden ? '❓ ？？？' : t.i + ' ' + esc(t.n)}</span><span>${got} / ${list.length}</span></h3>`;
    const grid = document.createElement('div'); grid.className = 'col-grid';
    for (const b of list) {
      const c = document.createElement('button');
      if (prof.col[b.id]) {
        c.className = 'cb';
        c.innerHTML = `<span>${esc(b.n)}</span>` + (b.c ? `<span class="cc">${b.c.map(([x]) => `<i style="background:${esc(x)}"></i>`).join('')}</span>` : '');
        c.onclick = () => modal(b.n, `<p><b>${esc(b.en || '')}</b>・${esc(b.cat || '')}・${esc(b.cty || '')}</p>` + (b.k ? `<p>✨ ${esc(b.k)}</p>` : '') + (b.s ? `<p>📺 「${esc(b.s.replace(/\{\}/g, b.n))}」</p>` : '') + (b.f ? `<p>💡 ${esc(b.f)}</p>` : '') + `<p style="color:#9A8F84;font-size:13px">收錄於 ${new Date(prof.col[b.id]).toLocaleDateString('zh-TW')}</p>`);
      } else {
        c.className = 'cb no';
        c.innerHTML = `<span>？？？</span><span style="font-size:11px">${hidden ? '' : esc(b.cat || '')}</span>`;
      }
      grid.appendChild(c);
    }
    sec.appendChild(grid); body.appendChild(sec);
  }
}
$('#btn-submit').addEventListener('click', () => {
  modal('📸 投稿題目', `<p>拍到很有代表性的招牌或店面？投稿給我們，審核後會加進題庫。</p>
    <label class="lab">品牌</label><input id="sb-b" list="sb-list" placeholder="例如：50嵐"><datalist id="sb-list">${brands.map(b => `<option value="${esc(b.n)}">`).join('')}</datalist>
    <label class="lab">圖片網址</label><input id="sb-u" placeholder="https://…（可先上傳到 imgur）">
    <label class="lab">你的暱稱（選填）</label><input id="sb-n" maxlength="20" value="${esc(prof.name)}">
    <p style="font-size:12px;color:#9A8F84;margin-top:8px">請投稿自己拍的照片，或確定可以公開使用的圖片。</p>`, [
    { label: '取消', ghost: true },
    { label: '送出', primary: true, keep: true, fn: async () => {
      const bn = $('#sb-b').value.trim(), u = $('#sb-u').value.trim();
      if (!bn || !/^https?:\/\/\S+$/i.test(u)) { toast('請填品牌和圖片網址'); return; }
      const hit = brands.find(b => b.n === bn) || brands.find(b => judge(bn, b, aliasIndex).ok);
      try { await submitPhoto({ b: hit ? hit.id : bn, u, n: $('#sb-n').value.trim() }); closeModal(); toast('收到了，謝謝投稿！'); }
      catch (e) { toast('送出失敗，稍後再試'); }
    } }
  ]);
});

/* ───────── 設定、說明 ───────── */
function sw(key, label) { return `<div class="set-row"><span>${label}</span><button class="switch ${prof.set[key] ? 'on' : ''}" data-sw="${key}" aria-label="${label}"></button></div>`; }
function openSettings() {
  modal('⚙️ 設定', `<label class="lab">暱稱（排行榜、對戰用）</label><input id="st-name" maxlength="12" value="${esc(prof.name)}" placeholder="玩家">` +
    sw('sound', '🔊 音效') + sw('vib', '📳 震動（Android）') + sw('easy', '🧸 輕鬆模式：打字時跳出品牌候選（分數 ×0.8）') +
    `<div class="set-row"><span>🗑️ 清除所有進度</span><button class="ghost small" id="st-reset">清除</button></div>`, [
    { label: '完成', primary: true, fn: () => { prof.name = $('#st-name').value.trim().slice(0, 12); saveProf(); renderHome(); } }
  ]);
  $$('[data-sw]').forEach(b => b.onclick = () => { const k = b.dataset.sw; prof.set[k] = !prof.set[k]; b.classList.toggle('on', prof.set[k]); saveProf(); if (k === 'sound' && prof.set.sound) { audioUnlock(); sfx.correct(1); } });
  $('#st-reset').onclick = () => modal('確定要清除？', '<p>星星、圖鑑、最佳紀錄和每日連續天數都會歸零。</p>', [
    { label: '取消' }, { label: '清除', primary: true, fn: () => { resetProf(); renderHome(); toast('已清除'); } }
  ]);
}
function openAbout() {
  modal('圖片來源', `<p>題目裡的店面照片和 logo，來自 <a href="https://commons.wikimedia.org/" target="_blank" rel="noopener">Wikimedia Commons</a> 自由授權圖庫，每題揭曉時會標出作者和授權條款。</p>
    <p>商標屬於各品牌所有，本遊戲只用來辨認品牌，和這些品牌沒有合作或贊助關係。</p>
    <p>看到不適合的圖片，請在揭曉時按「🚩 圖片怪怪的」；權利人如需下架，請來信 <a href="mailto:hello@codegi.org">hello@codegi.org</a>，我們會立即處理。</p>`);
}

/* ───────── 啟動 ───────── */
MP.init({ show, toast, modal, closeModal, overlay, addChip, fillReveal, calcPoints, comboMult, UI, esc, AVATARS, curScreen });
renderHome();
loadStats();
const roomParam = new URLSearchParams(location.search).get('room');
if (roomParam) MP.openEntry(roomParam.toUpperCase());
window.__bg = { get G() { return G; }, MP, prof, byId };
