/* 題目畫面：每種題型怎麼「慢慢揭露」
   api.set(p)    p = 0～1，目前時間進度
   api.hint(n)   手動提示：1 = 字數，2 = 第一個字
   api.reveal()  公布答案：招牌上的字重新出現、畫面完整打開 */
import { byId, rng, shuffle, letterBoxes, themeById, dispName, sloganFor, emojiFor } from './data.js';

const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const isWhite = c => /^#?f{3}(f{3})?$/i.test(String(c).replace('#', '')) || /^#?(f[a-f0-9]){3}$/i.test(String(c).replace('#', ''));

function hintBar(el, b, rg) {
  const box = document.createElement('div'); box.className = 'hints';
  el.appendChild(box);
  const shown = new Set(), name = dispName(b, rg);
  const add = (key, html) => {
    if (shown.has(key)) return;
    shown.add(key);
    const s = document.createElement('span'); s.className = 'hint-chip pop-in'; s.innerHTML = html;
    box.appendChild(s);
  };
  return {
    cat: () => add('cat', '🏷️ ' + esc(b.cat || '品牌')),
    count: () => add('count', '<b class="boxes">' + esc(letterBoxes(name)) + '</b>'),
    first: () => add('first', '首字：<b>' + esc([...name][0]) + '</b>')
  };
}

/* 房間同步（Firebase）會把空陣列變成 null 或 {}，統一成陣列 */
const masksOf = ph => Array.isArray(ph && ph.m) ? ph.m : (ph && ph.m && typeof ph.m === 'object' ? Object.values(ph.m) : []);

/* 照片：出題圖（招牌上的字已抹成招牌底色）＋原圖（揭曉時淡入）。
   pbox 負責裁切和比例，pin 是放大／模糊的對象，所以放大時不會跑出照片範圍 */
function photoBox(frame, ph) {
  const box = document.createElement('div'); box.className = 'pbox';
  box.style.setProperty('--ar', ((ph.w || 4) / (ph.h || 3)).toFixed(4));
  const pin = document.createElement('div'); pin.className = 'pin';
  const img = document.createElement('img');
  img.className = 'pic'; img.alt = ''; img.draggable = false; img.decoding = 'async';
  img.src = ph.q || ph.u;
  pin.appendChild(img);
  if (ph.q) {
    const o = document.createElement('img');
    o.className = 'pic orig'; o.alt = ''; o.draggable = false; o.decoding = 'async'; o.loading = 'eager';
    o.src = ph.u;
    pin.appendChild(o);
  }
  for (const [x0, y0, x1, y1, c] of masksOf(ph)) {       // 編輯器做的題目：用色塊遮字
    const m = document.createElement('i'); m.className = 'mask';
    Object.assign(m.style, { left: x0 * 100 + '%', top: y0 * 100 + '%', width: (x1 - x0) * 100 + '%', height: (y1 - y0) * 100 + '%', background: c, color: c });
    pin.appendChild(m);
  }
  box.appendChild(pin);
  frame.appendChild(box);
  return { box, pin, img };
}

export function makeStage(el, q, opts = {}) {
  const b = byId.get(q.b), rg = q.rg || 'tw';
  if (el._ro) { el._ro.disconnect(); el._ro = null; }
  el.innerHTML = '';
  el.className = 'stage t-' + q.t + (q.ph ? ' photo' : ' txt');
  const wrap = el.parentElement;
  const unzoom = () => { if (wrap) wrap.classList.remove('zoomed'); };   // 換題、公布答案時把放大的照片縮回去
  if (wrap && wrap.classList.contains('stage-wrap')) { wrap.classList.toggle('ph', !!q.ph); unzoom(); }
  const r = rng(q.seed || 1);
  const onFlip = opts.onFlip || (() => {});
  const tcol = (themeById.get((b.th || [])[0]) || {}).col || '#FF8A3D';
  let api;

  if (q.ph) {
    const frame = document.createElement('div'); frame.className = 'frame';
    el.appendChild(frame);
    const { box, pin, img } = photoBox(frame, q.ph);
    const H = hintBar(el, b, rg);
    const auto = p => { if (p > 0.55) H.cat(); if (p > 0.8) H.count(); };
    pin.style.transformOrigin = `${(q.fx != null ? q.fx : 0.5) * 100}% ${(q.fy != null ? q.fy : 0.4) * 100}%`;
    if (q.t === 'sign') {
      api = {                                          // 招牌猜猜：直接看去字的店面，提示照時間出現
        set(p) { auto(p); },
        reveal() { frame.classList.add('revealed'); }
      };
    } else if (q.t === 'tiles') {
      const grid = document.createElement('div'); grid.className = 'tiles';
      const order = shuffle([0, 1, 2, 3, 4, 5, 6, 7, 8], r);
      const tiles = [];
      for (let i = 0; i < 9; i++) {
        const t = document.createElement('div'); t.className = 'tl'; t.style.setProperty('--c', tcol);
        t.innerHTML = '<span>?</span>'; grid.appendChild(t); tiles.push(t);
      }
      box.appendChild(grid);
      let opened = 0;
      api = {
        set(p) { const n = Math.min(8, 1 + Math.floor(p / 0.9 * 7.999)); while (opened < n) { tiles[order[opened]].classList.add('open'); opened++; onFlip(); } auto(p); },
        reveal() { tiles.forEach(t => t.classList.add('open')); frame.classList.add('revealed'); }
      };
    } else {                                           // pixel：先畫照片和遮罩，再縮小放大變馬賽克
      const cv = document.createElement('canvas'); cv.className = 'pix';
      box.appendChild(cv);
      pin.classList.add('under');
      const small = document.createElement('canvas');
      const LV = [5, 7, 10, 14, 20, 28, 40, 58, 84];
      let lv = -1;
      const draw = (blocks, masks) => {
        const W = box.clientWidth || 320, Hh = box.clientHeight || 240;
        const dpr = Math.min(2, window.devicePixelRatio || 1);
        if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(Hh * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(Hh * dpr); }
        const ctx = cv.getContext('2d');
        ctx.clearRect(0, 0, cv.width, cv.height);
        const iw = img.naturalWidth || q.ph.w || 4, ih = img.naturalHeight || q.ph.h || 3;
        const s = Math.min(cv.width / iw, cv.height / ih);
        const dw = iw * s, dh = ih * s, dx = (cv.width - dw) / 2, dy = (cv.height - dh) / 2;
        const off = document.createElement('canvas'); off.width = Math.max(1, Math.round(dw)); off.height = Math.max(1, Math.round(dh));
        const oc = off.getContext('2d');
        try {
          oc.drawImage(img, 0, 0, off.width, off.height);
          if (masks) for (const [x0, y0, x1, y1, c] of masksOf(q.ph)) { oc.fillStyle = c; oc.fillRect(x0 * off.width, y0 * off.height, (x1 - x0) * off.width, (y1 - y0) * off.height); }
          if (!blocks) { ctx.drawImage(off, dx, dy); return; }
          const sw = blocks, sh = Math.max(1, Math.round(blocks * dh / dw));
          small.width = sw; small.height = sh;
          const sc = small.getContext('2d'); sc.imageSmoothingEnabled = true; sc.drawImage(off, 0, 0, sw, sh);
          ctx.imageSmoothingEnabled = false; ctx.drawImage(small, 0, 0, sw, sh, dx, dy, dw, dh);
        } catch (e) {}
      };
      const redraw = () => draw(lv >= LV.length ? 0 : LV[Math.max(0, lv)], true);
      if (!img.complete) img.addEventListener('load', redraw, { once: true });
      if (window.ResizeObserver) {                     // 放大、轉橫向時重畫，馬賽克才不會糊掉
        let last = '';
        el._ro = new ResizeObserver(() => { const k = box.clientWidth + 'x' + box.clientHeight; if (k !== last && lv >= 0 && lv < LV.length) { last = k; redraw(); } });
        el._ro.observe(box);
      }
      api = {
        set(p) { const n = Math.min(LV.length - 1, Math.floor(p / 0.9 * LV.length)); if (n !== lv) { lv = n; redraw(); if (n > 0) onFlip(); } auto(p); },
        reveal() { lv = LV.length; cv.style.transition = 'opacity .5s'; cv.style.opacity = '0'; pin.classList.remove('under'); frame.classList.add('revealed'); }
      };
    }
    api.hint = n => { if (n >= 1) H.count(); if (n >= 2) H.first(); };
    const rv = api.reveal;
    api.reveal = () => { unzoom(); rv(); };
    return api;
  }

  // ───── 文字題 ─────
  const card = document.createElement('div'); card.className = 'card';
  el.appendChild(card);
  const H = hintBar(el, b, rg);
  const name = dispName(b, rg);
  let marks = [];
  if (q.t === 'pal') {
    const cols = shuffle(b.c || [], r);
    card.innerHTML = '<div class="q-lab">🎨 哪個品牌的配色？</div><div class="pal">' +
      cols.map(([c, w]) => `<i style="flex:${w};background:${esc(c)}"${isWhite(c) ? ' class="w"' : ''}></i>`).join('') + '</div>' +
      '<div class="dots">' + cols.map(([c]) => `<i style="background:${esc(c)}"${isWhite(c) ? ' class="w"' : ''}></i>`).join('') + '</div>';
    marks = [[0.35, () => H.cat()], [0.65, () => H.count()], [0.85, () => H.first()]];
  } else if (q.t === 'slogan') {
    const parts = String(sloganFor(b, rg) || '').split('{}');
    card.innerHTML = '<div class="q-lab">📺 這句廣告詞是哪個品牌？</div><div class="quote">「' + parts.map(esc).join('<b class="blank">＿＿＿</b>') + '」</div>';
    marks = [[0.4, () => H.cat()], [0.7, () => H.count()]];
  } else if (q.t === 'emoji') {
    card.innerHTML = '<div class="q-lab">😂 Emoji 猜品牌</div><div class="emo">' + esc(emojiFor(b, rg)) + '</div><div class="emo-tip">' + (rg === 'us' ? '每個 emoji 是一個音節或一個字' : '每個 emoji 代表一個字：看字義，或用諧音') + '</div>';
    marks = [[0.35, () => H.cat()], [0.65, () => H.count()], [0.85, () => H.first()]];
  } else {                                             // clue
    const lines = [`🏷️ ${esc(b.cat || '品牌')}・來自${esc(b.cty || '某個地方')}`];
    if (b.k) lines.push('✨ ' + esc(b.k));
    if (b.c && b.c.length) lines.push('🎨 ' + b.c.map(([c]) => `<i class="sw${isWhite(c) ? ' w' : ''}" style="background:${esc(c)}"></i>`).join(''));
    lines.push('🔤 <b class="boxes">' + esc(letterBoxes(name)) + '</b>');
    lines.push('🔑 第一個字：<b>' + esc([...name][0]) + '</b>');
    card.innerHTML = '<div class="q-lab">🕵️ 看線索猜品牌</div><ol class="clues">' + lines.map(l => `<li>${l}</li>`).join('') + '</ol>';
    const lis = [...card.querySelectorAll('li')];
    lis[0].classList.add('on');
    const step = 0.85 / Math.max(1, lis.length - 1);
    marks = lis.slice(1).map((li, i) => [step * (i + 1), () => { if (!li.classList.contains('on')) { li.classList.add('on'); onFlip(); } }]);
  }
  let mi = 0;
  api = {
    set(p) { while (mi < marks.length && p >= marks[mi][0]) { marks[mi][1](); mi++; } },
    hint(n) {
      if (q.t === 'clue') { const lis = [...card.querySelectorAll('li')]; lis.slice(0, lis.length - 2 + Math.min(2, n)).forEach(li => li.classList.add('on')); return; }
      if (n >= 1) H.count(); if (n >= 2) H.first();
    },
    reveal() {
      card.querySelectorAll('li').forEach(li => li.classList.add('on'));
      card.querySelectorAll('.blank').forEach(x => { x.textContent = name; x.classList.add('filled'); });
    }
  };
  return api;
}
