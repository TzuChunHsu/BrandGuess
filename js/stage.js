/* 題目畫面：每種題型怎麼「慢慢揭露」
   api.set(p)    p = 0～1，目前時間進度
   api.hint(n)   手動提示：1 = 字數，2 = 第一個字
   api.reveal()  公布答案時把畫面完整打開 */
import { byId, rng, shuffle, letterBoxes, themeById } from './data.js';

const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

function hintBar(el, b) {
  const box = document.createElement('div'); box.className = 'hints';
  el.appendChild(box);
  const shown = new Set();
  const add = (key, html) => {
    if (shown.has(key)) return false;
    shown.add(key);
    const s = document.createElement('span'); s.className = 'hint-chip pop-in'; s.innerHTML = html;
    box.appendChild(s); return true;
  };
  return {
    cat: () => add('cat', '🏷️ ' + esc(b.cat || '品牌')),
    count: () => add('count', '<b class="boxes">' + esc(letterBoxes(b.n)) + '</b>'),
    first: () => add('first', '首字：<b>' + esc([...b.n][0]) + '</b>'),
    cty: () => add('cty', '🌏 ' + esc(b.cty || '')),
    has: k => shown.has(k)
  };
}

export function makeStage(el, q, opts = {}) {
  const b = byId.get(q.b);
  el.innerHTML = '';
  el.className = 'stage t-' + q.t + (q.img ? ' k-' + q.img.k : ' txt');
  const r = rng(q.seed || 1);
  const onFlip = opts.onFlip || (() => {});
  const tcol = (themeById.get((b.th || [])[0]) || {}).col || '#FF8A3D';
  let api;

  if (q.img) {
    const frame = document.createElement('div'); frame.className = 'frame';
    const img = document.createElement('img');
    img.className = 'pic'; img.alt = ''; img.draggable = false; img.referrerPolicy = 'no-referrer'; img.decoding = 'async';
    img.src = q.img.u;
    frame.appendChild(img);
    el.appendChild(frame);
    const H = hintBar(el, b);
    const autoHints = p => { if (p > 0.7) H.cat(); };
    const fx = (q.fx != null ? q.fx : 0.5) * 100, fy = (q.fy != null ? q.fy : 0.5) * 100;
    img.style.transformOrigin = `${fx}% ${fy}%`;

    if (q.t === 'zoom' || q.t === 'sil') {
      const S = q.t === 'sil' ? 2.2 : (q.img.k === 'logo' ? 3.6 : 5);
      const span = q.t === 'sil' ? 0.6 : 0.85;
      if (q.t === 'sil') img.classList.add('sil');
      api = {
        set(p) {
          const k = Math.min(1, p / span);
          img.style.transform = `scale(${Math.pow(S, 1 - k).toFixed(4)})`;
          if (q.t === 'sil' && p >= 0.6) img.classList.remove('sil');
          autoHints(p);
        },
        reveal() { img.style.transition = 'transform .5s ease, filter .6s'; img.style.transform = 'scale(1)'; img.classList.remove('sil'); }
      };
    } else if (q.t === 'tiles') {
      const grid = document.createElement('div'); grid.className = 'tiles';
      const order = shuffle([0, 1, 2, 3, 4, 5, 6, 7, 8], r);
      const tiles = [];
      for (let i = 0; i < 9; i++) {
        const t = document.createElement('div'); t.className = 'tl';
        t.style.setProperty('--c', tcol);
        t.innerHTML = '<span>?</span>';
        grid.appendChild(t); tiles.push(t);
      }
      frame.appendChild(grid);
      let opened = 0;
      const openTo = n => {
        while (opened < n) { tiles[order[opened]].classList.add('open'); opened++; onFlip(); }
      };
      api = {
        set(p) { openTo(Math.min(8, 1 + Math.floor(p / 0.9 * 7.999))); autoHints(p); },
        reveal() { tiles.forEach(t => t.classList.add('open')); }
      };
    } else {                                         // pixel
      const cv = document.createElement('canvas'); cv.className = 'pix';
      frame.appendChild(cv);
      img.classList.add('hidden-pic');
      const small = document.createElement('canvas');
      const LV = [5, 7, 10, 14, 20, 28, 40, 58, 84];
      let lv = -1;
      const draw = blocks => {
        const W = cv.clientWidth || frame.clientWidth || 320, Hh = cv.clientHeight || frame.clientHeight || 240;
        const dpr = Math.min(2, window.devicePixelRatio || 1);
        if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(Hh * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(Hh * dpr); }
        const ctx = cv.getContext('2d');
        ctx.clearRect(0, 0, cv.width, cv.height);
        const iw = img.naturalWidth || q.img.w || 4, ih = img.naturalHeight || q.img.h || 3;
        const s = Math.min(cv.width / iw, cv.height / ih) * (q.img.k === 'logo' ? 0.86 : 1);
        const dw = iw * s, dh = ih * s, dx = (cv.width - dw) / 2, dy = (cv.height - dh) / 2;
        try {
          if (!blocks) { ctx.imageSmoothingEnabled = true; ctx.drawImage(img, dx, dy, dw, dh); return; }
          const sw = blocks, sh = Math.max(1, Math.round(blocks * dh / dw));
          small.width = sw; small.height = sh;
          const sc = small.getContext('2d'); sc.clearRect(0, 0, sw, sh); sc.drawImage(img, 0, 0, sw, sh);
          ctx.imageSmoothingEnabled = false; ctx.drawImage(small, 0, 0, sw, sh, dx, dy, dw, dh);
        } catch (e) {}
      };
      const redraw = () => { const want = lv >= LV.length ? 0 : LV[Math.max(0, lv)]; draw(want); };
      if (!img.complete) img.addEventListener('load', redraw, { once: true });
      api = {
        set(p) {
          const n = Math.min(LV.length - 1, Math.floor(p / 0.9 * LV.length));
          if (n !== lv) { lv = n; redraw(); if (n > 0) onFlip(); }
          autoHints(p);
        },
        reveal() { lv = LV.length; draw(0); },
        resize: redraw
      };
    }
    api.hint = n => { if (n >= 1) H.count(); if (n >= 2) H.first(); };
    return api;
  }

  // ───── 文字題 ─────
  const card = document.createElement('div'); card.className = 'card';
  el.appendChild(card);
  const H = hintBar(el, b);
  let marks = [];
  if (q.t === 'pal') {
    const cols = shuffle(b.c || [], r);
    card.innerHTML = '<div class="q-lab">🎨 哪個品牌的配色？</div><div class="pal">' +
      cols.map(([c, w]) => `<i style="flex:${w};background:${esc(c)}"${/^#?f{3,6}$/i.test(c.replace('#', '')) ? ' class="w"' : ''}></i>`).join('') + '</div>' +
      '<div class="dots">' + cols.map(([c]) => `<i style="background:${esc(c)}"${/^#?f{3,6}$/i.test(c.replace('#', '')) ? ' class="w"' : ''}></i>`).join('') + '</div>';
    marks = [[0.35, () => H.cat()], [0.65, () => H.count()], [0.85, () => H.first()]];
  } else if (q.t === 'slogan') {
    const parts = String(b.s).split('{}');
    const html = parts.map(esc).join('<b class="blank">＿＿＿</b>');
    card.innerHTML = '<div class="q-lab">📺 這句廣告詞是哪個品牌？</div><div class="quote">「' + html + '」</div>';
    marks = [[0.4, () => H.cat()], [0.7, () => H.count()]];
  } else if (q.t === 'emoji') {
    card.innerHTML = '<div class="q-lab">😂 Emoji 猜品牌</div><div class="emo">' + esc(b.e) + '</div>';
    marks = [[0.35, () => H.cat()], [0.65, () => H.count()], [0.85, () => H.first()]];
  } else {                                           // clue
    const lines = [`🏷️ ${esc(b.cat || '品牌')}・來自${esc(b.cty || '某個地方')}`];
    if (b.k) lines.push('✨ ' + esc(b.k));
    if (b.c && b.c.length) lines.push('🎨 ' + b.c.map(([c]) => `<i class="sw${/^#?f{3,6}$/i.test(c.replace('#', '')) ? ' w' : ''}" style="background:${esc(c)}"></i>`).join(''));
    lines.push('🔤 <b class="boxes">' + esc(letterBoxes(b.n)) + '</b>');
    lines.push('🔑 第一個字：<b>' + esc([...b.n][0]) + '</b>');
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
      if (q.t === 'clue') { const lis = [...card.querySelectorAll('li')]; const k = lis.length - 2 + Math.min(2, n); lis.slice(0, k).forEach(li => li.classList.add('on')); return; }
      if (n >= 1) H.count(); if (n >= 2) H.first();
    },
    reveal() {
      card.querySelectorAll('li').forEach(li => li.classList.add('on'));
      card.querySelectorAll('.blank').forEach(x => { x.textContent = b.n; x.classList.add('filled'); });
    }
  };
  return api;
}
