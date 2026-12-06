/* 眼熟能詳：畫面切換、地區與模式、單人玩法（主題闖關／每日一招／生存／60 秒衝刺）、圖鑑、設定 */
import { brands, byId, themes, regions, modes, themeById, modeById, regionThemes, poolFor, LEVELS, levelOf, planGame, chooseType, freshOrder, lastType, markAsked, photoAge, rng, shuffle, aliasIndex, TYPE_NAME, PHOTO_TYPES, currentType, diffOf, dispName, subName, themeName, sloganFor, emojiFor, emojiEx } from './data.js';
import { judge, judgeVoice, suggest } from './match.js';
import { prof, saveProf, resetProf, twDate, pid, store } from './store.js';
import { hasUsablePhoto, resolveQ } from './questions.js';
import { makeStage } from './stage.js';
import { sfx, vib, confetti, pop, shake, audioUnlock } from './fx.js';
import { loadStats, bump, getStat, rarityText, reportBad, postDaily, dailyBoard, submitPhoto } from './stats.js';
import { markBad } from './img.js';
import * as MP from './mp.js';
import { initVoice, voiceOn, voiceSupported, stopVoice, restartVoice } from './voice.js';

export const $ = s => document.querySelector(s);
export const $$ = s => [...document.querySelectorAll(s)];
export const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const AVATARS = ['🐶', '🐱', '🦊', '🐻', '🐼', '🐨', '🐯', '🦁', '🐸', '🐵', '🐧', '🐰'];
const fmt = n => Math.round(n).toLocaleString('en-US');
const RG = () => prof.rg === 'us' ? 'us' : 'tw';
const regionOf = id => regions.find(r => r.id === id);

/* ───────── 版面 ─────────
   --vh：現在看得到的高度（手機鍵盤打開時變矮）；--vvt：鍵盤打開時 iPhone 把畫面往上推了多少，遊戲畫面跟著移，圖片才不會跑出畫面
   --stage-h：題目區的高度，只看螢幕大小（不看鍵盤、不看題目、不看答錯幾次），所以每一題大小都一樣
   body.kb：手機鍵盤打開中，收起次要的東西，把空間留給圖片 */
const touch = matchMedia('(pointer:coarse)');
let stableW = innerWidth, stableH = innerHeight;
function setVh() {
  const vv = window.visualViewport;
  if (vv && (vv.scale || 1) > 1.05) return;              // 使用者自己放大畫面時不動版面
  const h = vv ? vv.height : innerHeight, root = document.documentElement.style;
  root.setProperty('--vh', h + 'px');
  root.setProperty('--vvt', Math.max(0, vv ? vv.offsetTop : 0) + 'px');
  if (stableW !== innerWidth) { stableW = innerWidth; stableH = innerHeight; }
  const answering = document.activeElement?.id === 'g-in';
  const kb = touch.matches && (innerHeight - h > 110 || (answering && stableH - h > 80));
  document.body.classList.toggle('kb', kb);
  if (!kb) stableH = h;
  sizeStage();
}
/* 題目區高度：直向手機用螢幕寬度的正方形，扣掉上下的按鈕放不下時再縮；橫向和電腦版由 CSS 排成左右兩欄 */
function sizeStage() {
  const g = $('#s-game'), wrap = $('#stage-wrap');
  let other = 296;
  if (g && g.classList.contains('active') && wrap && !wrap.classList.contains('zoomed') && !document.body.classList.contains('kb')) {
    const cs = getComputedStyle(g), gap = parseFloat(cs.rowGap) || 8;
    let sum = parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom), n = 0;
    for (const c of g.children) {
      if (c === wrap || c.hidden || getComputedStyle(c).position === 'absolute' || getComputedStyle(c).display === 'none') continue;
      sum += c.id === 'g-feed' ? 34 : c.offsetHeight; n++;
    }
    other = sum + gap * n;
  }
  const w = Math.min(innerWidth, 520) - 32;
  document.documentElement.style.setProperty('--stage-h', Math.round(Math.max(170, Math.min(w, stableH - other, 640))) + 'px');
}
setVh();
addEventListener('resize', setVh);
if (window.visualViewport) visualViewport.addEventListener('resize', setVh);
if (window.visualViewport) visualViewport.addEventListener('scroll', setVh);
addEventListener('orientationchange', () => setTimeout(setVh, 300));
document.addEventListener('pointerdown', audioUnlock, { passive: true });
document.addEventListener('keydown', audioUnlock);

let cur = 's-home';
const backStack = [];
export function show(id, push = true) {
  if (id === cur) return;
  if (push) backStack.push(cur);
  if (cur === 's-game') { stopVoice(); UI.input.blur(); lockInput(); }
  $$('.screen').forEach(s => s.classList.toggle('active', s.id === id));
  cur = id;
  window.scrollTo(0, 0);
  if (id === 's-game') { lockInput(); requestAnimationFrame(sizeStage); paintVLang(); }
  if (id === 's-home') { backStack.length = 0; renderHome(); }
}
export const curScreen = () => cur;
function goBack() { const to = backStack.pop() || 's-home'; show(to, false); if (to === 's-mode') renderMode(); }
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

/* ───────── 進度存檔（依地區、模式分開） ───────── */
if (typeof prof.surv !== 'object' || prof.surv === null) prof.surv = {};
if (typeof prof.sprint !== 'object' || prof.sprint === null) prof.sprint = {};
if (!prof.streak || prof.streak.last !== undefined) prof.streak = {};
const key3 = (mode, theme, rg = RG()) => `${rg}|${mode}|${theme}`;
const starsOf = (mode, theme, rg = RG()) => +prof.stars[key3(mode, theme, rg)] || 0;
const regionStars = (rg = RG()) => Object.entries(prof.stars).filter(([k]) => k.startsWith(rg + '|')).reduce((s, [, v]) => s + (+v || 0), 0);
const modeStars = (mode, rg = RG()) => Object.entries(prof.stars).filter(([k]) => k.startsWith(`${rg}|${mode}|`)).reduce((s, [, v]) => s + (+v || 0), 0);
const isUnlocked = (t, rg = RG()) => regionStars(rg) >= (t.u || 0);
const dailyKey = (rg = RG()) => rg + ':' + twDate();
const streakOf = rg => prof.streak[rg] || { last: '', n: 0 };

/* ───────── 首頁 ───────── */
function renderRegionSwitch(box, val, onPick) {
  box.innerHTML = regions.map(r => `<button data-rg="${r.id}" class="${r.id === val ? 'on' : ''}" role="tab"><span class="fl">${r.flag}</span>${esc(r.n)}</button>`).join('');
  box.querySelectorAll('button').forEach(b => b.onclick = () => onPick(b.dataset.rg));
}
function renderHome() {
  const rg = RG(), R = regionOf(rg);
  renderRegionSwitch($('#rg-switch'), rg, v => { if (v !== prof.rg) { prof.rg = v; saveProf(); sfx.pop(); renderHome(); } });
  document.body.dataset.rg = rg;
  const d = prof.daily[dailyKey()];
  $('#daily-card').classList.toggle('done', !!d);
  $('#dc-sub').textContent = d ? `今天 ${d.c}/5 題・${fmt(d.s)} 分・${d.g}` : `${R.flag} ${R.n}版：今天的 5 題，大家都一樣`;
  $('#dc-go').textContent = d ? '看結果' : '挑戰 ▶';
  const st = streakOf(rg), alive = st.last === twDate() || st.last === twDate(-1);
  $('#dc-streak').textContent = '🔥 ' + (alive ? st.n : 0);
  $('#m-stars').textContent = `⭐ ${regionStars()}`;
  const g = $('#mode-grid'); g.innerHTML = '';
  for (const m of modes) {
    const n = poolFor(rg, m.id).length;
    const c = document.createElement('button');
    c.className = 'mode-card' + (n < 4 ? ' soon' : '') + (m.id === 'mix' ? ' wide' : '');
    c.style.setProperty('--mc', m.col);
    const s = modeStars(m.id);
    c.innerHTML = `<span class="mi">${m.i}</span><span class="mt"><b>${esc(m.n)}</b><small>${esc(m.d)}</small></span>` +
      `<span class="mn">${n < 4 ? '準備中' : n + ' 題'}${s ? '・⭐' + s : ''}</span>`;
    c.onclick = () => { if (n < 4) { shake(c); toast('這個地區的題目還在準備中'); return; } openMode(m.id); };
    g.appendChild(c);
  }
  $('#m-col').textContent = `${brands.filter(b => b.rg.includes(rg) && prof.col[b.id]).length} / ${brands.filter(b => b.rg.includes(rg)).length}`;
}
$$('[data-go]').forEach(b => b.addEventListener('click', () => {
  const g = b.dataset.go;
  if (g === 'col') { colRg = RG(); renderCol(); show('s-col'); }
  else if (g === 'set') openSettings();
  else if (g === 'mp') MP.openEntry();
}));
$('#daily-card').addEventListener('click', () => { const d = prof.daily[dailyKey()]; if (d) showDailyDone(d); else startGame('daily', { mode: 'mix' }); });
$('#about-link').addEventListener('click', e => { e.preventDefault(); openAbout(); });
$('#howto-link').addEventListener('click', e => { e.preventDefault(); openHowto(); });

/* ───────── 模式頁 ───────── */
let curMode = 'sign';
function openMode(id) { curMode = currentType(id); renderMode(); show('s-mode'); }
function renderMode() {
  const m = modeById.get(curMode), rg = RG(), R = regionOf(rg);
  $('#md-title').textContent = m.i + ' ' + m.n;
  $('#md-rg').textContent = R.flag + ' ' + R.n;
  const lv = levelOf(prof.lv).id;
  const total = poolFor(rg, m.id, 'all', lv).length;
  $('#md-hero').style.setProperty('--mc', m.col);
  $('#md-hero').innerHTML = `<span class="mi">${m.i}</span><div><b>${esc(m.n)}</b><p>${esc(m.d)}</p><small>${R.flag} ${R.n}・${total} 個品牌${lv === 'all' ? '' : '（' + levelOf(lv).n + '）'}</small></div>`;
  $('#md-lv').innerHTML = '<span class="lt">難度</span>' + LEVELS.map(L => {
    const n = poolFor(rg, m.id, 'all', L.id).length;
    return `<button data-lv="${L.id}" class="${L.id === lv ? 'on' : ''}"${n < 5 ? ' disabled' : ''}>${L.i} ${L.n}<small>${L.d}・${n}</small></button>`;
  }).join('');
  $$('#md-lv [data-lv]').forEach(b => b.onclick = () => { prof.lv = b.dataset.lv; saveProf(); renderMode(); });
  const k = rg + '|' + m.id + recSuffix(lv);
  $('#md-surv').textContent = prof.surv[k] ? `最佳 ${prof.surv[k]} 題` : '3 條命，撐越久越好';
  $('#md-sprint').textContent = prof.sprint[k] ? `最佳 ${fmt(prof.sprint[k])} 分` : '60 秒能答對幾題？';
  $('#md-stars').textContent = `⭐ ${modeStars(m.id)}`;
  const g = $('#theme-grid'); g.innerHTML = '';
  const seenU = new Set(store.get('seenUnlock', []));
  const list = [{ id: 'all', n: '全部主題', i: '🎲', col: m.col, u: 0 }, ...regionThemes(rg)];
  for (const t of list) {
    const full = poolFor(rg, m.id, t.id);
    if (t.id !== 'all' && full.length < 5) continue;
    const pool = poolFor(rg, m.id, t.id, lv);
    const tile = document.createElement('button');
    tile.className = 'tile'; tile.style.setProperty('--tc', t.col);
    const got = pool.filter(b => prof.col[b.id]).length;
    const name = t.id === 'all' ? t.n : themeName(t, rg);
    if (!isUnlocked(t)) {
      tile.classList.add('locked');
      tile.innerHTML = `<div class="ti">${t.hidden ? '❓' : t.i}</div><div class="tn">${t.hidden ? '？？？' : esc(name)}</div><div class="lock">🔒 ${R.n}累積 ⭐ ${t.u} 解鎖</div>`;
      tile.onclick = () => { shake(tile); toast(`在${R.n}再拿 ${t.u - regionStars()} 顆星就能解鎖！`); };
    } else {
      const s = starsOf(m.id, t.id);
      const pct = full.length ? Math.round(100 * full.filter(b => prof.col[b.id]).length / full.length) : 0;
      tile.innerHTML = `<div class="ring" style="--p:${pct}%" data-t="${pct}%"></div><div class="ti">${t.i}</div><div class="tn">${esc(name)}</div>` +
        `<div class="tcol">${pool.length} 個品牌・收集 ${got}</div>` +
        `<div class="tst">${[0, 1, 2].map(i => `<span class="${i < s ? '' : 'off'}">⭐</span>`).join('')}</div>`;
      const uk = rg + ':' + t.id;
      if ((t.u || 0) > 0 && !seenU.has(uk)) tile.classList.add('new');
      if (pool.length < 5) {
        tile.classList.add('thin');
        tile.onclick = () => { shake(tile); toast(`「${levelOf(lv).n}」難度的題目不夠，換個難度試試`); };
      } else tile.onclick = () => { seenU.add(uk); store.set('seenUnlock', [...seenU]); startGame('theme', { mode: m.id, theme: t.id }); };
    }
    g.appendChild(tile);
  }
}
$$('[data-play]').forEach(b => b.addEventListener('click', () => {
  if (poolFor(RG(), curMode, 'all', levelOf(prof.lv).id).length < 5) { shake(b); toast('這個難度的題目不夠，換個難度試試'); return; }
  startGame(b.dataset.play, { mode: curMode });
}));
/* 生存、衝刺的紀錄依難度分開記（不限＝原本的紀錄） */
function recSuffix(lv) { return lv && lv !== 'all' ? '|' + lv : ''; }

/* ───────── 單人遊戲 ───────── */
const UI = {
  stage: $('#stage'), bar: $('#g-bar'), prog: $('#g-prog'), score: $('#g-score'), lives: $('#g-lives'),
  combo: $('#g-combo'), type: $('#g-type'), feed: $('#g-feed'), sugg: $('#g-sugg'), form: $('#g-form'), input: $('#g-in'),
  hintBtn: $('#g-hintbtn'), skip: $('#g-skip'), ovl: $('#g-ovl'), reveal: $('#reveal')
};
export { UI };
let G = null;

const PLAY = {
  theme: { n: 10, rv: 3000 },
  daily: { n: 5, rv: 3600 },
  surv: { n: Infinity, rv: 2400, dur: 18 },
  sprint: { n: Infinity, rv: 900, maxDur: 12, total: 60 }
};
const lvTag = g => g.lv && g.lv !== 'all' ? `・${levelOf(g.lv).i} ${levelOf(g.lv).n}` : '';
const playName = g => g.play === 'daily' ? `${regionOf(g.rg).flag} 每日一招` : g.play === 'surv' ? `${modeById.get(g.mode).n}・生存模式${lvTag(g)}` : g.play === 'sprint' ? `${modeById.get(g.mode).n}・60 秒衝刺${lvTag(g)}` :
  `${modeById.get(g.mode).n}・${g.theme === 'all' ? '全部主題' : themeName(themeById.get(g.theme), g.rg)}${lvTag(g)}`;

export function comboMult(k) { return k >= 8 ? 2 : k >= 5 ? 1.5 : k >= 3 ? 1.2 : 1; }
export function calcPoints(el, dur, combo, gold, hints, easy) {
  const base = 1000 * (1 - Math.min(1, Math.max(0, el / dur)) / 2);
  return Math.round(base * comboMult(combo) * (gold ? 2 : 1) * Math.max(0.4, 1 - 0.2 * hints) * (easy ? 0.8 : 1));
}

function startGame(play, opt = {}) {
  audioUnlock();
  if (MP.active()) return;
  stopVoice();
  const rg = RG(), P = PLAY[play];
  const r = rng(play === 'daily' ? `daily-${rg}-${twDate()}` : null);
  G = {
    play, rg, mode: currentType(opt.mode) || 'mix', theme: opt.theme || 'all', lv: play === 'daily' ? 'all' : levelOf(opt.lv || prof.lv).id, P, r, i: -1, score: 0, combo: 0, bestCombo: 0, correct: 0,
    lives: play === 'surv' ? 3 : 0, items: [], qs: [], res: [], newCol: [], used: new Set(),
    goldLeft: play === 'daily' ? 0 : 2, live: false, token: {}, times: [], starsBefore: regionStars(rg)
  };
  if (PHOTO_TYPES.includes(G.mode)) {
    G.photoPool = poolFor(rg, G.mode, G.theme, G.lv);
    G.reserved = new Set();
    if (!G.photoPool.some(b => hasUsablePhoto(b.id, rg))) return noPhotoGame();
  }
  if (play === 'theme') {
    const pool = G.photoPool ? G.photoPool.filter(b => hasUsablePhoto(b.id, rg)) : poolFor(rg, G.mode, G.theme, G.lv);
    G.items = planGame(pool, Math.min(P.n, pool.length), r, { mode: G.mode, rg });
    if (G.reserved) for (const it of G.items) G.reserved.add(it.b);
  } else if (play === 'daily') {
    const pool = poolFor(rg, 'mix').filter(b => (b.d || 3) <= 3);
    const usedB = new Set();
    for (const tier of [[1], [1, 2], [2], [2, 3], [3]]) {
      const cands = shuffle(pool.filter(b => tier.includes(b.d || 3) && !usedB.has(b.id)), r);
      const photo = cands.filter(b => poolFor(rg, 'sign').includes(b));
      const b = (G.items.length % 2 === 0 && photo.length ? photo : cands)[0] || shuffle(pool.filter(x => !usedB.has(x.id)), r)[0];
      usedB.add(b.id);
      G.items.push({ b: b.id, want: chooseType(b, 'mix', rg, r) });
    }
  }
  if (play === 'sprint') G.endAt = performance.now() + P.total * 1000 + 1500;
  prof.plays++; saveProf();
  UI.score.textContent = '0'; UI.combo.textContent = '';
  UI.feed.className = 'g-feed'; UI.feed.innerHTML = '';
  $('#mp-mini').hidden = true;
  UI.hintBtn.hidden = false; UI.skip.hidden = false;
  document.body.classList.remove('tv');
  renderLives();
  show('s-game');
  nextQ();
}

function genItem() {                                  // 生存、衝刺：邊玩邊出題，越後面越難
  const pool = G.photoPool ? G.photoPool.filter(b => hasUsablePhoto(b.id, G.rg)) : poolFor(G.rg, G.mode, null, G.lv);
  if (!pool.length) return null;
  const k = G.items.length, asked = G.reserved || new Set(G.items.map(x => x.b));
  const want = G.play === 'surv' ? Math.min(5, 1 + Math.floor(k / 4)) : 2;
  let cands = pool.filter(b => !asked.has(b.id) && Math.abs(diffOf(b) - want) <= 1.2);
  if (cands.length < 3) cands = pool.filter(b => !asked.has(b.id));
  if (!cands.length) cands = pool;
  const b = freshOrder(cands, G.rg, G.r)[0];                // 這個難度裡，先出沒出過、或最久以前出過的
  return { b: b.id, want: chooseType(b, G.mode, G.rg, G.r, lastType(b, G.rg)) };
}
function prep(i) {
  if (G.qs[i]) return G.qs[i];
  while (G.items.length <= i) {
    if (G.P.n !== Infinity) return null;
    const it = genItem();
    if (!it) return null;
    G.items.push(it);
    G.reserved?.add(it.b);
  }
  const gold = G.goldLeft > 0 && i > 0 && G.r() < 0.13;
  if (gold) G.goldLeft--;
  G.qs[i] = resolveQ(G.items[i], G.r, { rg: G.rg, used: G.used, gold, dur: G.P.dur, maxDur: G.P.maxDur, age: G.play === 'daily' ? null : photoAge, photoPool: G.photoPool, reserved: G.reserved });
  return G.qs[i];
}
function renderLives() { UI.lives.textContent = G && G.play === 'surv' ? '❤️'.repeat(G.lives) + '🤍'.repeat(Math.max(0, 3 - G.lives)) : ''; }
function setProg() {
  if (G.play === 'sprint') { const left = Math.max(0, Math.ceil((G.endAt - performance.now() - 1500) / 1000)); UI.prog.textContent = `⏱ ${Math.min(60, left)} 秒・${G.correct} 題`; }
  else if (G.play === 'surv') UI.prog.textContent = `第 ${G.i + 1} 題`;
  else UI.prog.textContent = `${G.i + 1} / ${G.items.length}`;
}
export function overlay(html, ms) { UI.ovl.innerHTML = html; UI.ovl.hidden = false; if (ms) setTimeout(() => { UI.ovl.hidden = true; }, ms); }

/* 換題時只鎖送出，保留手機鍵盤及輸入法狀態。 */
let inputLocked = true, composing = false;
const sendBtn = $('#g-send');
function lockInput() {
  inputLocked = true;
  sendBtn.disabled = true;
}
function unlockInput() { inputLocked = false; sendBtn.disabled = false; }
function focusAnswer() { if (!touch.matches && !voiceOn()) UI.input.focus({ preventScroll: true }); }
/* 按提示、跳過、下一題時不要把焦點從輸入框搶走（手機鍵盤才不會收起來） */
for (const id of ['g-hintbtn', 'g-skip', 'rv-next', 'g-mic', 'g-vlang']) {
  const el = $('#' + id);
  if (el) el.addEventListener('pointerdown', e => { if (document.activeElement === UI.input && e.pointerType !== 'mouse') e.preventDefault(); });
}

function noPhotoGame() {
  UI.ovl.hidden = true;
  toast('這個範圍暫時沒有可載入的招牌照');
  if (G.res.length) return endGame();
  G = null;
  show('s-home', false);
}

async function nextQ() {
  if (!G) return;
  G.i++;
  if (G.P.n !== Infinity && G.i >= G.items.length) return G.res.length || !G.photoPool ? endGame() : noPhotoGame();
  if (G.play === 'sprint' && performance.now() >= G.endAt - 1500 && G.i > 0) return endGame();
  const tok = G.token = {};
  UI.reveal.hidden = true; UI.feed.innerHTML = ''; UI.sugg.innerHTML = '';
  UI.input.value = ''; lockInput(); UI.form.classList.remove('ok');
  setProg();
  UI.bar.style.transform = 'scaleX(1)'; UI.bar.className = '';
  const p = prep(G.i);
  const spinT = setTimeout(() => { if (G && G.token === tok) overlay('<div class="spin"></div><div class="t" style="margin-top:12px">出題中…</div>'); }, 120);
  const t0 = performance.now();
  const q = await p;
  clearTimeout(spinT);
  if (!G || G.token !== tok) return;
  if (!q) {
    if (!p) return noPhotoGame();
    G.items.splice(G.i, 1);
    G.qs.splice(G.i, 1);
    G.i--;
    return nextQ();
  }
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
  UI.ovl.hidden = true; unlockInput(); focusAnswer();
  G.qStart = performance.now(); G.live = true; G.lastTick = -1;
  requestAnimationFrame(loop);
}

function loop() {
  if (!G || !G.live) return;
  const now = performance.now(), el = (now - G.qStart) / 1000, q = G.q;
  const p = Math.min(1, el / q.dur);
  G.stage.set(p);
  UI.bar.style.transform = `scaleX(${1 - p})`;
  UI.bar.className = p > 0.8 ? 'low' : p > 0.55 ? 'mid' : '';
  const left = Math.ceil(q.dur - el);
  if (left <= 5 && left !== G.lastTick && left > 0) { G.lastTick = left; sfx.tick(); }
  if (G.play === 'sprint') { setProg(); if (now >= G.endAt - 1500) return finishQ({ ok: false, timeout: true, sprintOver: true }); }
  if (el >= q.dur) return finishQ({ ok: false, timeout: true });
  requestAnimationFrame(loop);
}

/* 送出答案（單人與對戰共用輸入框）。中文輸入法選字時按 Enter 不會誤送 */
UI.input.addEventListener('focus', stopVoice);
UI.input.addEventListener('blur', () => { composing = false; });
UI.input.addEventListener('compositionstart', () => { composing = true; });
UI.input.addEventListener('compositionend', () => { composing = false; });
UI.input.addEventListener('keydown', e => { if (e.key === 'Enter' && (composing || e.isComposing || e.keyCode === 229)) e.preventDefault(); });
UI.form.addEventListener('submit', e => {
  e.preventDefault();
  if (inputLocked || composing || cur !== 's-game' || !$('#modal').hidden) return;
  const text = UI.input.value.trim();
  if (!text) return;
  if (MP.active()) { MP.submit(text); return; }
  onGuess(text);
});
UI.input.addEventListener('input', () => {
  if (MP.active() || !G || !prof.set.easy) { UI.sugg.innerHTML = ''; return; }
  UI.sugg.innerHTML = '';
  suggest(UI.input.value, brands.filter(b => b.rg.includes(G.rg)), 5).forEach(b => {
    const s = document.createElement('button'); s.type = 'button'; s.textContent = dispName(b, G.rg);
    s.onclick = () => { UI.input.value = s.textContent; UI.sugg.innerHTML = ''; onGuess(s.textContent); };
    UI.sugg.appendChild(s);
  });
});

export function addChip(text, cls) {
  const c = document.createElement('span'); c.className = 'chip ' + cls; c.textContent = text;
  UI.feed.appendChild(c); UI.feed.scrollTop = UI.feed.scrollHeight;
}
function onGuess(text, voiceOk = false) {
  if (!G || !G.live) return;
  const r = voiceOk ? { ok: true } : judge(text, byId.get(G.q.b), aliasIndex);
  UI.input.value = ''; UI.sugg.innerHTML = '';
  if (r.empty) return;
  if (r.ok) return finishQ({ ok: true });
  G.wrong.push(text);
  if (r.close) { addChip(text + '・差一點！', 'close'); sfx.close(); vib(20); pop('差一點！', UI.input, 'close'); }
  else { addChip(text, 'x'); sfx.wrong(); vib(40); shake(UI.form); }
}
/* 點照片放大（全螢幕），再點一下或按 Esc 縮回去 */
const wrapEl = $('#stage-wrap');
wrapEl.addEventListener('click', () => {
  if (!wrapEl.classList.contains('ph')) return;
  const on = !wrapEl.classList.contains('zoomed');
  wrapEl.classList.toggle('zoomed', on);
  if (on) UI.input.blur(); else requestAnimationFrame(sizeStage);
});
addEventListener('keydown', e => { if (e.key === 'Escape' && wrapEl.classList.contains('zoomed')) wrapEl.classList.remove('zoomed'); });
/* 語音辨識語言：台灣題目預設中文、美國題目預設英文；按「🗣️」可以切換（各地區分開記住） */
const curRegion = () => (MP.active() ? MP.curRg() : G && G.rg) || RG();
function voiceLang() { return curRegion() === 'us' ? (prof.set.vzh ? 'zh' : 'en') : (prof.set.ven ? 'en' : 'zh'); }
function paintVLang() { $('#g-vlang').textContent = voiceLang() === 'en' ? '🗣️ English' : '🗣️ 中文'; }
$('#g-vlang').addEventListener('click', () => {
  if (curRegion() === 'us') prof.set.vzh = !prof.set.vzh; else prof.set.ven = !prof.set.ven;
  saveProf(); paintVLang(); restartVoice();
  toast(voiceLang() === 'en' ? '🗣️ 改用英文辨識：念英文品牌名' : '🗣️ 改用中文辨識：念中文品牌名');
});
/* 語音作答：聽到的字一出來就比對，對了直接算答對；整句講完還不對才算猜錯一次 */
initVoice({
  btn: $('#g-mic'), input: UI.input, toast,
  lang: () => voiceLang() === 'en' ? 'en-US' : 'zh-TW',
  canListen: () => cur === 's-game' && !inputLocked && $('#modal').hidden && !document.body.classList.contains('tv') &&
    (MP.active() ? !UI.form.classList.contains('ok') : !!(G && G.live)),
  heard: (alts, final) => {
    if (MP.active()) { if (!final) UI.input.value = alts[0]; MP.voiceGuess(alts, final); return; }
    if (!G || !G.live) return;
    const v = judgeVoice(alts, byId.get(G.q.b), aliasIndex);   // 語音比較寬鬆：聽起來對就算對
    if (v.ok) onGuess(v.text, true);
    else if (final) onGuess(alts[0]);
    else UI.input.value = alts[0];
  }
});
UI.hintBtn.addEventListener('click', () => {
  if (MP.active()) { MP.hint(); return; }
  if (!G || !G.live || G.hints >= 2) return;
  G.hints++; G.stage.hint(G.hints); sfx.hint();
  if (G.hints >= 2) UI.hintBtn.disabled = true;
  focusAnswer();
});
UI.skip.addEventListener('click', () => { if (!MP.active() && G && G.live) finishQ({ ok: false, skip: true }); });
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
  const canEnd = G.res.length && G.play !== 'daily';
  modal('要離開這局嗎？', G.play === 'daily' ? '<p>每日一招中途離開，今天就不能再挑戰了喔。</p>' : '<p>這局還沒結束。</p>', [
    { label: '繼續玩', fn: resume },
    { label: canEnd ? '結算這局' : '離開', primary: true, fn: () => { if (!G) return; if (canEnd || G.play === 'daily') endGame(); else { G = null; goBack(); } } }
  ], { sticky: true });
});

function finishQ(res) {
  if (!G || !G.live) return;
  G.live = false;
  const q = G.q, b = byId.get(q.b);
  const el = Math.min(q.dur, (performance.now() - G.qStart) / 1000);
  const before = getStat(q);
  lockInput(); UI.hintBtn.disabled = true; UI.skip.disabled = true;
  let pts = 0;
  if (res.ok) {
    G.combo++; G.bestCombo = Math.max(G.bestCombo, G.combo); G.correct++;
    pts = Math.round(calcPoints(el, q.dur, G.combo, q.gold, G.hints, prof.set.easy) * levelOf(G.lv).x);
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
    if (G.play === 'surv' && !res.sprintOver) { G.lives--; renderLives(); shake(UI.lives); }
  }
  prof.seen[b.id] = (prof.seen[b.id] || 0) + 1; markAsked(q); saveProf();
  G.res.push({ ok: res.ok, pts, el, dur: q.dur, hints: G.hints, b: b.id, t: q.t });
  bump(q, res.ok);
  G.stage.reveal();
  UI.bar.style.transform = 'scaleX(0)';
  const over = res.sprintOver || (G.play === 'surv' && G.lives <= 0);
  setTimeout(() => showReveal(q, res, pts, before, over), res.ok ? 450 : 250);
}

export function fillReveal(q, head, headCls, before, correct) {
  const b = byId.get(q.b), rg = q.rg || 'tw';
  $('#rv-head').textContent = head;
  $('#rv-head').className = 'rv-head ' + headCls;
  $('#rv-name').textContent = dispName(b, rg);
  $('#rv-en').textContent = subName(b, rg);
  $('#rv-rare').textContent = rarityText(q, correct, before);
  const sl = sloganFor(b, rg);
  const ex = q.t === 'emoji' ? emojiEx(b, rg) : '';
  $('#rv-fact').textContent = ex ? '🧩 ' + emojiFor(b, rg) + ' ＝ ' + ex : b.f ? '💡 ' + b.f : (sl && q.t !== 'slogan' ? '📺 「' + sl.replace(/\{\}/g, dispName(b, rg)) + '」' : '');
  const cr = $('#rv-credit');
  if (q.ph && (q.ph.a || q.ph.l || q.ph.d)) {
    cr.innerHTML = '📷 ' + esc(q.ph.a || '') + (q.ph.l ? '・' + esc(q.ph.l) : '') + (q.ph.d ? `・<a href="${esc(q.ph.d)}" target="_blank" rel="noopener">${/wikimedia/.test(q.ph.d) ? 'Wikimedia Commons' : '來源'}</a>` : '') + (q.ph.q || (q.ph.m && Object.keys(q.ph.m).length) ? '（出題時抹掉了招牌上的字）' : '');
  } else cr.innerHTML = '';
  const bad = $('#rv-bad');
  bad.hidden = !q.ph; bad.disabled = false; bad.textContent = '🚩 照片怪怪的';
  bad.onclick = () => { reportBad(markBad(q.ph)); bad.disabled = true; bad.textContent = '已回報，謝謝！'; };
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
  const last = over || (G.P.n !== Infinity && G.i + 1 >= G.items.length);
  nextBtn.firstChild.textContent = last ? '看結果 ▶' : '下一題 ▶';
  const ms = G.P.rv + ($('#rv-fact').textContent.length > 26 ? 900 : 0) + (q.ph ? 700 : 0) + (over ? 600 : 0);
  const bar = $('#rv-auto');
  bar.style.transition = 'none'; bar.style.width = '0'; void bar.offsetWidth;
  bar.style.transition = `width ${ms}ms linear`; bar.style.width = '100%';
  clearTimeout(autoT);
  const go = () => { clearTimeout(autoT); if (!G) return; UI.reveal.hidden = true; if (over) endGame(); else nextQ(); };
  nextBtn.onclick = go;
  autoT = setTimeout(go, ms);
}

function stars(correct, n) { return correct >= n ? 3 : correct >= Math.ceil(n * 0.8) ? 2 : correct >= Math.ceil(n * 0.5) ? 1 : 0; }

function endGame() {
  if (!G) return;
  clearTimeout(autoT);
  const g = G; G = null;
  UI.reveal.hidden = true;
  const n = g.res.length;
  $('#res-title').textContent = playName(g);
  $('#res-score').textContent = '0';
  $('#res-stars').innerHTML = ''; $('#res-grid').textContent = ''; $('#res-board').innerHTML = ''; $('#res-new').innerHTML = '';
  $('#res-share').hidden = true; $('#res-next').hidden = true;
  const avg = g.times.length ? (g.times.reduce((a, b) => a + b, 0) / g.times.length).toFixed(1) : '-';
  const bits = [`✅ 答對 ${g.correct} / ${n}`, `🔥 最多連對 ${g.bestCombo}`, `⚡ 平均 ${avg} 秒`];
  let celebrate = g.correct >= Math.max(1, n * 0.7);
  const mk = g.rg + '|' + g.mode + recSuffix(g.lv);
  if (g.play === 'theme') {
    const s = stars(g.correct, n), k = key3(g.mode, g.theme, g.rg);
    if (s > (+prof.stars[k] || 0)) prof.stars[k] = s;
    const prevBest = prof.best[k] || 0;
    if (g.score > prevBest) { prof.best[k] = g.score; if (prevBest) bits.push('🏅 新紀錄！'); }
    $('#res-stars').innerHTML = [0, 1, 2].map(i => `<span class="${i < s ? '' : 'off'}" style="animation-delay:${0.3 + i * 0.25}s">⭐</span>`).join('');
    if (s > 0) setTimeout(() => sfx.pop(), 300);
    const after = regionStars(g.rg);
    const newly = regionThemes(g.rg).filter(t => (t.u || 0) > g.starsBefore && (t.u || 0) <= after);
    if (newly.length) { bits.push('🔓 解鎖：' + newly.map(t => themeName(t, g.rg)).join('、')); celebrate = true; }
    const next = regionThemes(g.rg).filter(t => isUnlocked(t, g.rg) && t.id !== g.theme && poolFor(g.rg, g.mode, t.id, g.lv).length >= 5)
      .sort((a, b) => starsOf(g.mode, a.id, g.rg) - starsOf(g.mode, b.id, g.rg))[0];
    if (next) { const nb = $('#res-next'); nb.hidden = false; nb.textContent = `下一關：${next.i} ${themeName(next, g.rg)}`; nb.onclick = () => startGame('theme', { mode: g.mode, theme: next.id }); }
  } else if (g.play === 'daily') {
    const grid = g.res.map(r => r.ok ? (r.el <= r.dur / 2 ? '🟩' : '🟨') : '🟥').join('');
    $('#res-grid').textContent = grid;
    prof.daily[dailyKey(g.rg)] = { s: g.score, c: g.correct, g: grid };
    const st = streakOf(g.rg);
    if (st.last !== twDate()) { st.n = st.last === twDate(-1) ? st.n + 1 : 1; st.last = twDate(); }
    prof.streak[g.rg] = st;
    bits.push(`🔥 連續 ${st.n} 天`);
    const sh = $('#res-share'); sh.hidden = false; sh.onclick = () => shareDaily(prof.daily[dailyKey(g.rg)], g.rg);
    postDaily(pid(), g.rg, prof.name || '玩家', g.score, grid).then(() => showBoard(g.rg));
  } else if (g.play === 'surv') {
    if (g.correct > (prof.surv[mk] || 0)) { if (prof.surv[mk]) bits.push('🏅 新紀錄！'); prof.surv[mk] = g.correct; celebrate = true; }
    $('#res-stars').textContent = '❤️ 撐了 ' + g.correct + ' 題';
  } else if (g.play === 'sprint') {
    if (g.score > (prof.sprint[mk] || 0)) { if (prof.sprint[mk]) bits.push('🏅 新紀錄！'); prof.sprint[mk] = g.score; celebrate = true; }
    $('#res-stars').textContent = '⏱️ 60 秒答對 ' + g.correct + ' 題';
  }
  saveProf();
  $('#res-stats').innerHTML = bits.map(s => `<span>${esc(s)}</span>`).join('');
  if (g.newCol.length) $('#res-new').innerHTML = `<div class="nt">📖 新收錄 ${g.newCol.length} 個品牌！</div><div class="nl">${g.newCol.map((id, i) => `<span style="animation-delay:${0.6 + i * 0.08}s">${esc(dispName(byId.get(id), g.rg))}</span>`).join('')}</div>`;
  $('#res-again').onclick = () => { if (g.play === 'daily') show('s-home'); else startGame(g.play, { mode: g.mode, theme: g.theme }); };
  $('#res-again').textContent = g.play === 'daily' ? '回首頁' : '再來一局 🔁';
  $('#res-home').hidden = g.play === 'daily';
  $('#res-home').textContent = '回到「' + modeById.get(g.mode).n + '」';
  $('#res-home').onclick = () => { curMode = g.mode; renderMode(); backStack.length = 0; backStack.push('s-home'); show('s-mode', false); };
  show('s-result', false);
  countUp($('#res-score'), g.score, 900);
  if (celebrate) setTimeout(() => { sfx.fanfare(); confetti(160, 0.5, 0.3, 1.3); }, 350);
}
function countUp(el, to, ms) {
  const t0 = performance.now();
  const f = () => { const k = Math.min(1, (performance.now() - t0) / ms); el.textContent = fmt(to * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(f); };
  requestAnimationFrame(f);
}
async function showBoard(rg) {
  try {
    const list = await dailyBoard(rg);
    if (!list.length) return;
    const me = pid(), myRank = list.findIndex(x => x.pid === me);
    $('#res-board').innerHTML = `<div class="bt">🏆 今日排行（${list.length} 人挑戰）${myRank >= 0 ? `・你是第 ${myRank + 1} 名` : ''}</div><ol>` +
      list.slice(0, 10).map((x, i) => `<li class="${x.pid === me ? 'me' : ''}"><span>${i + 1}. ${esc(x.n)} ${esc(x.g || '')}</span><b>${fmt(x.s)}</b></li>`).join('') + '</ol>';
  } catch (e) {}
}
async function shareDaily(d, rg) {
  const R = regionOf(rg), st = streakOf(rg);
  const text = `眼熟能詳 每日一招 ${R.flag} ${twDate()}\n${d.g} ${d.c}/5・${fmt(d.s)} 分\n🔥 連續 ${st.n} 天\n${location.origin + location.pathname}`;
  try { if (navigator.share) { await navigator.share({ text }); return; } } catch (e) { if (e && e.name === 'AbortError') return; }
  try { await navigator.clipboard.writeText(text); toast('已複製，貼給朋友吧！'); } catch (e) { modal('分享成績', `<textarea style="width:100%;height:110px">${esc(text)}</textarea>`); }
}
function showDailyDone(d) {
  const rg = RG();
  modal('今天已經挑戰過了', `<p style="font-size:28px;letter-spacing:3px;margin:4px 0">${esc(d.g)}</p><p>答對 ${d.c}/5・<b>${fmt(d.s)}</b> 分</p><p>台灣時間午夜 12 點換新題目。也可以切換地區，玩另一份。</p><div id="m-board"></div>`, [
    { label: '分享', fn: () => shareDaily(d, rg) }, { label: '好', primary: true }
  ]);
  dailyBoard(rg).then(list => {
    const box = $('#m-board'); if (!box || !list.length) return;
    const me = pid();
    box.innerHTML = `<p><b>🏆 今日排行（${list.length} 人）</b></p>` + list.slice(0, 8).map((x, i) => `<div class="set-row" style="padding:5px 0"><span>${i + 1}. ${esc(x.n)} ${esc(x.g || '')}${x.pid === me ? ' 👈' : ''}</span><b>${fmt(x.s)}</b></div>`).join('');
  }).catch(() => {});
}

/* ───────── 圖鑑 ───────── */
let colRg = 'tw';
function renderCol() {
  renderRegionSwitch($('#col-tabs'), colRg, v => { colRg = v; renderCol(); });
  const body = $('#col-body'); body.innerHTML = '';
  const all = brands.filter(b => b.rg.includes(colRg));
  $('#col-count').textContent = `${all.filter(b => prof.col[b.id]).length} / ${all.length}`;
  const shown = new Set();
  for (const t of regionThemes(colRg)) {
    const list = all.filter(b => b.th.includes(t.id) && !shown.has(b.id));
    list.forEach(b => shown.add(b.id));
    if (!list.length) continue;
    const hidden = t.hidden && !isUnlocked(t, colRg);
    const sec = document.createElement('div'); sec.className = 'col-sec';
    sec.innerHTML = `<h3><span>${hidden ? '❓ ？？？' : t.i + ' ' + esc(themeName(t, colRg))}</span><span>${list.filter(b => prof.col[b.id]).length} / ${list.length}</span></h3>`;
    const grid = document.createElement('div'); grid.className = 'col-grid';
    for (const b of list) {
      const c = document.createElement('button');
      if (prof.col[b.id]) {
        c.className = 'cb';
        c.innerHTML = `<span>${esc(dispName(b, colRg))}</span>` + (b.c ? `<span class="cc">${b.c.map(([x]) => `<i style="background:${esc(x)}"></i>`).join('')}</span>` : '');
        const sl = sloganFor(b, colRg);
        c.onclick = () => modal(dispName(b, colRg), `<p><b>${esc(subName(b, colRg))}</b> ${esc(b.cat || '')}・${esc(b.cty || '')}</p>` + (b.k ? `<p>✨ ${esc(b.k)}</p>` : '') + (sl ? `<p>📺 「${esc(sl.replace(/\{\}/g, dispName(b, colRg)))}」</p>` : '') + (b.f ? `<p>💡 ${esc(b.f)}</p>` : '') + `<p style="color:#9A8F84;font-size:13px">收錄於 ${new Date(prof.col[b.id]).toLocaleDateString('zh-TW')}</p>`);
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
  modal('📸 投稿招牌照片', `<p>拍到很有代表性的店面招牌？投稿給我們，審核後會加進題庫。</p>
    <label class="lab">品牌</label><input id="sb-b" list="sb-list" placeholder="例如：50嵐"><datalist id="sb-list">${brands.map(b => `<option value="${esc(b.n)}">`).join('')}</datalist>
    <label class="lab">照片網址</label><input id="sb-u" placeholder="https://…（可先上傳到 imgur）">
    <label class="lab">你的暱稱（選填）</label><input id="sb-n" maxlength="20" value="${esc(prof.name)}">
    <p style="font-size:12px;color:#9A8F84;margin-top:8px">請投稿自己拍的照片：整個店面＋招牌，最好不要拍到路人的臉。</p>`, [
    { label: '取消', ghost: true },
    { label: '送出', primary: true, keep: true, fn: async () => {
      const bn = $('#sb-b').value.trim(), u = $('#sb-u').value.trim();
      if (!bn || !/^https?:\/\/\S+$/i.test(u)) { toast('請填品牌和照片網址'); return; }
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
    (voiceSupported ? sw('vzh', '🎤 美國題目也用中文語音（預設用英文辨識）') : '') +
    `<div class="set-row"><span>🗑️ 清除所有進度</span><button class="ghost small" id="st-reset">清除</button></div>`, [
    { label: '完成', primary: true, fn: () => { prof.name = $('#st-name').value.trim().slice(0, 12); saveProf(); renderHome(); } }
  ]);
  $$('[data-sw]').forEach(b => b.onclick = () => { const k = b.dataset.sw; prof.set[k] = !prof.set[k]; b.classList.toggle('on', prof.set[k]); saveProf(); if (k === 'sound' && prof.set.sound) { audioUnlock(); sfx.correct(1); } });
  $('#st-reset').onclick = () => modal('確定要清除？', '<p>星星、圖鑑、最佳紀錄和每日連續天數都會歸零。</p>', [
    { label: '取消' }, { label: '清除', primary: true, fn: () => { resetProf(); prof.surv = {}; prof.sprint = {}; prof.streak = {}; prof.rg = 'tw'; saveProf(); renderHome(); toast('已清除'); } }
  ]);
}
function openAbout() {
  modal('照片來源', `<p>招牌照片來自 <a href="https://commons.wikimedia.org/" target="_blank" rel="noopener">Wikimedia Commons</a> 自由授權圖庫，以及經授權使用的照片，每題揭曉時會標出作者或來源，以及授權方式。出題時把招牌上的文字塗成招牌底色，揭曉時才顯示原本的照片。</p>
    <p>商標屬於各品牌所有，本遊戲只用來辨認品牌，和這些品牌沒有合作或贊助關係。</p>
    <p>看到不適合的照片，請在揭曉時按「🚩 照片怪怪的」；權利人如需下架，請來信 <a href="mailto:hello@codegi.org">hello@codegi.org</a>，我們會立即處理。</p>`);
}
function openHowto() {
  modal('👀 怎麼玩', `<p><b>1. 先選地區</b>：🇹🇼 台灣或 🇺🇸 美國，兩邊的品牌完全分開。</p>
    <p><b>2. 再選模式</b>：招牌猜猜（招牌上的字被塗掉了）、九宮格翻牌、品牌配色、廣告台詞、Emoji 謎題、線索推理，或全部混在一起的綜合挑戰。</p>
    <p><b>3. 打字作答</b>：中文、英文、簡稱都可以，打錯一兩個字或同音字也算對。看到 🎤 按鈕的話，也可以直接念出品牌名稱。越快答對分數越高，連續答對還有加成。</p>
    <p>每個模式都有主題闖關（集星星解鎖新主題）、生存模式、60 秒衝刺。每天還有一份「每日一招」，也能開房間跟朋友對戰。</p>`, [{ label: '開始玩！', primary: true, fn: () => store.set('howto', 1) }]);
}

/* ───────── 啟動 ───────── */
MP.init({ show, toast, modal, closeModal, overlay, addChip, fillReveal, calcPoints, comboMult, UI, esc, AVATARS, curScreen, RG, lockInput, unlockInput, focusAnswer, inputLocked: () => inputLocked });
if (!prof.rg) { prof.rg = 'tw'; saveProf(); }
renderHome();
loadStats();
const roomParam = new URLSearchParams(location.search).get('room');
if (roomParam) MP.openEntry(roomParam.toUpperCase());
else if (!store.get('howto', 0)) setTimeout(openHowto, 400);
window.__bg = { get G() { return G; }, MP, prof, saveProf, byId, openMode, startGame };
