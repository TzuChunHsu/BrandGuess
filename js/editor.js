/* 題目編輯器：找店面照片 → 框出招牌上的字（自動塗成旁邊的底色）→ 設焦點 → 預覽 → 匯出 data/custom.js */
import { brands, byId, themes, dispName } from './data.js';
import { CUSTOM } from '../data/custom.js';
import { PHOTOS } from '../data/photos.js';
import { preload } from './img.js';
import { makeStage } from './stage.js';
import { prepBrand } from './match.js';
import { fb, FB } from './fb.js';
import { store } from './store.js';

const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const API = 'https://commons.wikimedia.org/w/api.php';
let draft = store.get('editor2', null) || { brands: (CUSTOM.brands || []).slice(), photos: (CUSTOM.photos || []).slice() };
const save = () => { store.set('editor2', draft); renderOut(); $('#qn').textContent = `(${draft.photos.length})`; };
let cur = null, img = null, tool = 'mask';

function toast(m) { const t = $('#toast'); t.textContent = m; t.classList.add('on'); setTimeout(() => t.classList.remove('on'), 1800); }
const allBrands = () => brands.concat(draft.brands.filter(b => !byId.has(b.id)).map(b => prepBrand(Object.assign({ th: [], rg: ['tw'] }, b))));
const findBrand = id => allBrands().find(b => b.id === id);
const r4 = v => Math.round(v * 10000) / 10000;

/* 品牌清單 */
function renderList() {
  const q = $('#bq').value.trim().toLowerCase(), box = $('#blist');
  box.innerHTML = '';
  for (const b of allBrands()) {
    if (q && !(b.n + ' ' + (b.en || '') + ' ' + (b.a || []).join(' ')).toLowerCase().includes(q)) continue;
    const n = PHOTOS.filter(x => x.b === b.id).length + draft.photos.filter(x => x.b === b.id).length;
    const el = document.createElement('button');
    el.className = cur && cur.id === b.id ? 'on' : '';
    el.innerHTML = `<span>${esc(b.n)} <small>${b.rg.map(r => r === 'tw' ? '🇹🇼' : '🇺🇸').join('')}</small></span><small>${n ? '📷' + n : ''}</small>`;
    el.onclick = () => selectBrand(b);
    box.appendChild(el);
  }
}
$('#bq').addEventListener('input', renderList);
function selectBrand(b) {
  cur = b; img = null; $('#edit').hidden = true; $('#thumbs').innerHTML = '';
  $('#bt').textContent = b.n + (b.en ? '・' + b.en : '');
  $('#rg').value = b.rg.includes('tw') ? 'tw' : 'us';
  $('#binfo').textContent = `${b.cat || ''}・${b.cty || ''}・難度 ${b.d || '?'}・地區 ${b.rg.join('、')}`;
  renderList(); tab('pick');
}

/* Commons 搜尋 */
const strip = s => String(s || '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
$('#srch').onclick = async () => {
  if (!cur) return toast('先選品牌');
  const rg = $('#rg').value, name = rg === 'us' ? (cur.en || cur.n) : cur.n;
  const qs = rg === 'us' ? [`intitle:"${cur.en || cur.n}" store`] : [`intitle:"${cur.n}"`, `intitle:"${cur.en || cur.n}" Taiwan`];
  $('#thumbs').innerHTML = '<p class="note">搜尋中…</p>';
  const out = [], seen = new Set();
  for (const q of qs) {
    const p = new URLSearchParams({ action: 'query', format: 'json', formatversion: '2', origin: '*', generator: 'search', gsrnamespace: '6', gsrlimit: '30', gsrsearch: q + ' filetype:bitmap', prop: 'imageinfo', iiprop: 'url|size|extmetadata', iiurlwidth: '960', iiextmetadatafilter: 'Artist|LicenseShortName' });
    try {
      const j = await (await fetch(API + '?' + p)).json();
      for (const pg of (j.query && j.query.pages) || []) {
        const ii = pg.imageinfo && pg.imageinfo[0];
        if (!ii || seen.has(pg.title) || (ii.width || 0) < 700) continue;
        seen.add(pg.title);
        out.push({ u: ii.thumburl, f: pg.title, a: strip(ii.extmetadata && ii.extmetadata.Artist && ii.extmetadata.Artist.value).slice(0, 80), l: strip(ii.extmetadata && ii.extmetadata.LicenseShortName && ii.extmetadata.LicenseShortName.value), d: ii.descriptionurl });
      }
    } catch (e) {}
  }
  $('#thumbs').innerHTML = out.length ? '' : `<p class="note">找不到「${esc(name)}」的照片。</p>`;
  for (const x of out) {
    const d = document.createElement('div'); d.className = 'th';
    d.innerHTML = `<img src="${esc(x.u)}" loading="lazy"><div>${esc(x.f)}<br>📷 ${esc(x.a)}・${esc(x.l)}</div><button>用這張</button>`;
    d.querySelector('button').onclick = () => loadImg(x);
    $('#thumbs').appendChild(d);
  }
};

/* 載入照片、框字、焦點 */
async function loadImg(x) {
  if (!cur) return toast('先選品牌');
  const im = await preload(x.u);
  if (!im) return toast('照片載不到，換一張');
  img = { u: x.u, w: im.naturalWidth, h: im.naturalHeight, a: x.a || '', l: x.l || '', d: x.d || '', m: [], fx: 0.5, fy: 0.35 };
  const fi = $('#fimg'); fi.crossOrigin = 'anonymous'; fi.onerror = () => { fi.onerror = null; fi.removeAttribute('crossorigin'); fi.src = x.u + (x.u.includes('?') ? '&' : '?') + 'nocors=1'; }; fi.src = x.u;
  $('#edit').hidden = false; drawMasks();
  $('#edit').scrollIntoView({ behavior: 'smooth' });
}
$('#mload').onclick = () => {
  const u = $('#mu').value.trim();
  if (!u) return toast('貼上照片網址');
  loadImg({ u, a: $('#ma').value.trim(), l: $('#ml').value.trim(), d: $('#md').value.trim() });
};
$$('#tool [data-t]').forEach(b => b.onclick = () => { tool = b.dataset.t; $$('#tool [data-t]').forEach(x => x.classList.toggle('on', x === b)); });
$('#undo').onclick = () => { if (img && img.m.length) { img.m.pop(); drawMasks(); } };
$('#clear').onclick = () => { if (img) { img.m = []; drawMasks(); } };

function sampleColor(x0, y0, x1, y1) {
  try {
    const el = $('#fimg'), W = el.naturalWidth, H = el.naturalHeight;
    const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
    const ctx = cv.getContext('2d'); ctx.drawImage(el, 0, 0);
    const X0 = Math.round(x0 * W), Y0 = Math.round(y0 * H), X1 = Math.round(x1 * W), Y1 = Math.round(y1 * H);
    const ring = Math.max(3, Math.round((Y1 - Y0) * 0.22));
    const px = [];
    const grab = (x, y, w, h) => { if (w <= 0 || h <= 0) return; const d = ctx.getImageData(Math.max(0, x), Math.max(0, y), Math.min(w, W - x), Math.min(h, H - y)).data; for (let i = 0; i < d.length; i += 4) px.push([d[i], d[i + 1], d[i + 2]]); };
    grab(X0 - ring, Y0 - ring, X1 - X0 + 2 * ring, ring); grab(X0 - ring, Y1, X1 - X0 + 2 * ring, ring);
    grab(X0 - ring, Y0, ring, Y1 - Y0); grab(X1, Y0, ring, Y1 - Y0);
    if (!px.length) return '#888888';
    const med = k => { const a = px.map(p => p[k]).sort((p, q) => p - q); return a[a.length >> 1]; };
    return '#' + [0, 1, 2].map(k => med(k).toString(16).padStart(2, '0')).join('');
  } catch (e) { return prompt('這張照片的網站不允許讀取顏色，請輸入塗字顏色（例如 #FF0000）', '#888888') || '#888888'; }
}
function drawMasks() {
  const L = $('#mlayer'); L.innerHTML = '';
  for (const [x0, y0, x1, y1, c] of img.m) {
    const i = document.createElement('i');
    Object.assign(i.style, { left: x0 * 100 + '%', top: y0 * 100 + '%', width: (x1 - x0) * 100 + '%', height: (y1 - y0) * 100 + '%', background: c });
    L.appendChild(i);
  }
  $('#fdot').style.left = img.fx * 100 + '%'; $('#fdot').style.top = img.fy * 100 + '%';
  $('#mlist').innerHTML = img.m.length ? img.m.map(([, , , , c], k) => `<span class="sw2" style="background:${c}"></span> ${k + 1}`).join('　') : '還沒有塗字範圍。';
}
let start = null;
const rel = e => { const r = $('#fimg').getBoundingClientRect(); return [Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)), Math.max(0, Math.min(1, (e.clientY - r.top) / r.height))]; };
$('#focus').addEventListener('pointerdown', e => {
  if (!img) return;
  e.preventDefault();                                   // 不要觸發瀏覽器的拖曳圖片
  const p = rel(e);
  if (tool === 'focus') { img.fx = r4(p[0]); img.fy = r4(p[1]); drawMasks(); return; }
  start = p; $('#focus').setPointerCapture(e.pointerId);
});
$('#focus').addEventListener('pointermove', e => {
  if (!start) return;
  const p = rel(e), d = $('#drag');
  Object.assign(d.style, { display: 'block', left: Math.min(start[0], p[0]) * 100 + '%', top: Math.min(start[1], p[1]) * 100 + '%', width: Math.abs(p[0] - start[0]) * 100 + '%', height: Math.abs(p[1] - start[1]) * 100 + '%' });
});
$('#focus').addEventListener('pointerup', e => {
  if (!start) return;
  const p = rel(e), s = start; start = null; $('#drag').style.display = 'none';
  const x0 = Math.min(s[0], p[0]), y0 = Math.min(s[1], p[1]), x1 = Math.max(s[0], p[0]), y1 = Math.max(s[1], p[1]);
  if (x1 - x0 < 0.01 || y1 - y0 < 0.01) return;
  img.m.push([r4(x0), r4(y0), r4(x1), r4(y1), sampleColor(x0, y0, x1, y1)]);
  drawMasks();
});
let pvRaf = 0;
$('#prev').onclick = () => {
  if (!img || !cur) return;
  cancelAnimationFrame(pvRaf);
  const q = { b: cur.id, rg: $('#rg').value, t: $('#mt').value, ph: { u: img.u, w: img.w, h: img.h, m: img.m }, fx: img.fx, fy: img.fy, seed: 7, dur: 4 };
  const st = makeStage($('#pvs'), q, {});
  const t0 = performance.now();
  const f = () => { const p = (performance.now() - t0) / 4000; st.set(Math.min(1, p)); if (p < 1) pvRaf = requestAnimationFrame(f); else setTimeout(() => st.reveal(), 600); };
  f();
};
$('#addq').onclick = () => {
  if (!img || !cur) return;
  if (!img.m.length && !confirm('還沒有塗掉招牌上的字，確定要加入？')) return;
  const ph = { b: cur.id, rg: $('#rg').value, u: img.u, w: img.w, h: img.h, m: img.m, fx: img.fx, fy: img.fy };
  if (img.a) ph.a = img.a; if (img.l) ph.l = img.l; if (img.d) ph.d = img.d;
  draft.photos = draft.photos.filter(x => !(x.b === ph.b && x.u === ph.u));
  draft.photos.push(ph); save(); renderList();
  toast('已加入（記得到「匯出」複製）');
};

/* 自訂照片清單 */
function renderQs() {
  const box = $('#qlist');
  if (!draft.photos.length) { box.innerHTML = '<p class="note">還沒有自訂照片。</p>'; return; }
  box.innerHTML = '';
  draft.photos.forEach((q, i) => {
    const b = findBrand(q.b);
    const r = document.createElement('div'); r.className = 'qrow';
    r.innerHTML = `<img src="${esc(q.u)}"><span><b>${esc(b ? b.n : q.b)}</b>・${q.rg === 'us' ? '🇺🇸' : '🇹🇼'}・塗字 ${q.m.length} 塊<br><small>${esc(q.u)}</small></span><button class="ghost small">刪除</button>`;
    r.querySelector('button').onclick = () => { draft.photos.splice(i, 1); save(); renderQs(); renderList(); };
    box.appendChild(r);
  });
}

/* 新增品牌 */
$('#newb').onclick = () => {
  $('#m-title').textContent = '＋ 新增品牌';
  $('#m-body').innerHTML = `<div class="row"><input id="nb-id" placeholder="代號（英數，例如 laya2）"><input id="nb-n" placeholder="正式答案（例如 拉亞漢堡）"></div>
    <div class="row" style="margin-top:6px"><input id="nb-en" placeholder="英文名"><input id="nb-a" placeholder="其他答案，用逗號分隔"></div>
    <div class="row3" style="margin-top:6px"><input id="nb-cat" placeholder="類別（例如 早餐店）"><input id="nb-cty" placeholder="國家（例如 台灣）"><select id="nb-d">${[1, 2, 3, 4, 5].map(d => `<option value="${d}"${d === 3 ? ' selected' : ''}>難度 ${d}</option>`).join('')}</select></div>
    <p class="note" style="margin:8px 0 4px">地區</p><div class="ckb"><label><input type="checkbox" class="nb-rg" value="tw" checked>🇹🇼 台灣</label><label><input type="checkbox" class="nb-rg" value="us">🇺🇸 美國</label></div>
    <p class="note" style="margin:8px 0 4px">主題</p><div class="ckb">${themes.map(t => `<label><input type="checkbox" class="nb-th" value="${t.id}">${t.i} ${esc(typeof t.n === 'string' ? t.n : t.n.tw || t.n.us)}</label>`).join('')}</div>
    <input id="nb-s" style="margin-top:8px" placeholder="廣告標語（選填，品牌名的位置寫 {}）">
    <input id="nb-e" style="margin-top:6px" placeholder="Emoji 謎題（選填）">
    <input id="nb-f" style="margin-top:6px" placeholder="冷知識（選填）">`;
  $('#m-acts').innerHTML = '<button class="ghost">取消</button><button class="primary">新增</button>';
  $('#m-acts .ghost').onclick = () => { $('#modal').hidden = true; };
  $('#m-acts .primary').onclick = () => {
    const id = $('#nb-id').value.trim(), n = $('#nb-n').value.trim();
    if (!/^[a-z0-9_-]{2,20}$/i.test(id) || !n) return toast('代號要英數 2～20 字，答案不能空白');
    if (findBrand(id)) return toast('代號重複了');
    const b = { id, n, en: $('#nb-en').value.trim() || n, a: $('#nb-a').value.split(/[,，]/).map(s => s.trim()).filter(Boolean), rg: $$('.nb-rg:checked').map(x => x.value), th: $$('.nb-th:checked').map(x => x.value), d: +$('#nb-d').value, cat: $('#nb-cat').value.trim(), cty: $('#nb-cty').value.trim() };
    if ($('#nb-s').value.trim()) b.s = $('#nb-s').value.trim();
    if ($('#nb-e').value.trim()) b.e = $('#nb-e').value.trim();
    if ($('#nb-f').value.trim()) b.f = $('#nb-f').value.trim();
    if (!b.th.length || !b.rg.length) return toast('至少選一個地區和一個主題');
    draft.brands.push(b); save(); $('#modal').hidden = true; renderList(); selectBrand(findBrand(id));
  };
  $('#modal').hidden = false;
};

/* 玩家投稿 */
$('#loadsub').onclick = async () => {
  if (!FB) return toast('沒有設定線上資料庫');
  const box = $('#sublist'); box.innerHTML = '<p class="note">載入中…</p>';
  try {
    const v = await fb.get('sub');
    const list = Object.entries(v || {}).map(([k, x]) => Object.assign({ k }, x)).sort((a, b) => (b.ts || 0) - (a.ts || 0));
    const done = new Set(store.get('subDone', []));
    if (!list.length) { box.innerHTML = '<p class="note">目前沒有投稿。</p>'; return; }
    box.innerHTML = '';
    for (const s of list) {
      const b = findBrand(s.b);
      const r = document.createElement('div'); r.className = 'qrow'; if (done.has(s.k)) r.style.opacity = .45;
      r.innerHTML = `<img src="${esc(s.u)}"><span><b>${esc(b ? b.n : s.b)}</b>・${esc(s.n || '匿名')}・${new Date(s.ts || 0).toLocaleDateString('zh-TW')}<br><small>${esc(s.u)}</small></span><button class="secondary small">用這張</button><button class="ghost small">已處理</button>`;
      r.querySelector('.secondary').onclick = () => { if (b) selectBrand(b); $('#mu').value = s.u; $('#ma').value = s.n || ''; $('#ml').value = '投稿者授權'; tab('pick'); $('#mload').click(); };
      r.querySelector('.ghost').onclick = () => { done.add(s.k); store.set('subDone', [...done]); r.style.opacity = .45; };
      box.appendChild(r);
    }
  } catch (e) { box.innerHTML = '<p class="note">載入失敗（確認 Firebase 規則有 bg/sub 的讀取權限）。</p>'; }
};

/* 匯出 */
function renderOut() {
  $('#out').value = `/* 自訂題目（用 editor.html 產生，貼回這個檔案後 commit）
   brands: 新增的品牌，欄位跟 data/brands.js 一樣
   photos: 新增的招牌照片，欄位跟 data/photos.js 一樣
*/
export const CUSTOM = ${JSON.stringify(draft, null, 1)};
`;
}
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText($('#out').value); toast('已複製'); } catch (e) { $('#out').select(); document.execCommand('copy'); toast('已複製'); } };
$('#dl').onclick = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([$('#out').value], { type: 'text/javascript' })); a.download = 'custom.js'; a.click(); };
$('#reset').onclick = () => { if (!confirm('確定捨棄這個瀏覽器裡的草稿？')) return; store.del('editor2'); draft = { brands: (CUSTOM.brands || []).slice(), photos: (CUSTOM.photos || []).slice() }; save(); renderList(); renderQs(); };

function tab(t) {
  $$('.tabs [data-tab]').forEach(b => b.classList.toggle('on', b.dataset.tab === t));
  ['pick', 'list', 'sub', 'out'].forEach(x => { $('#tab-' + x).hidden = x !== t; });
  if (t === 'list') renderQs();
  if (t === 'out') renderOut();
}
$$('.tabs [data-tab]').forEach(b => b.onclick = () => tab(b.dataset.tab));
save(); renderList();
