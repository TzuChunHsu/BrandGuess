/* 題目編輯器：挑 Commons 圖片或自己的圖、設定焦點、預覽、新增品牌、看玩家投稿、匯出 data/custom.js */
import { brands, byId, themes } from './data.js';
import { CUSTOM } from '../data/custom.js';
import { commonsList, imgKey, preload } from './img.js';
import { makeStage } from './stage.js';
import { prepBrand } from './match.js';
import { fb, FB } from './fb.js';
import { store } from './store.js';

const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
let draft = store.get('editor', null) || { brands: (CUSTOM.brands || []).slice(), questions: (CUSTOM.questions || []).slice() };
const save = () => { store.set('editor', draft); renderOut(); $('#qn').textContent = `(${draft.questions.length})`; };
let cur = null, img = null, bad = {};

function toast(m) { const t = $('#toast'); t.textContent = m; t.classList.add('on'); setTimeout(() => t.classList.remove('on'), 1800); }
function allBrands() {
  const extra = draft.brands.filter(b => !byId.has(b.id)).map(b => prepBrand(Object.assign({ th: [] }, b)));
  return brands.concat(extra);
}
const findBrand = id => allBrands().find(b => b.id === id);

/* 品牌清單 */
function renderList() {
  const q = $('#bq').value.trim().toLowerCase();
  const box = $('#blist'); box.innerHTML = '';
  for (const b of allBrands()) {
    if (q && !(b.n + ' ' + (b.en || '') + ' ' + (b.a || []).join(' ')).toLowerCase().includes(q)) continue;
    const n = draft.questions.filter(x => x.b === b.id).length;
    const el = document.createElement('button');
    el.className = cur && cur.id === b.id ? 'on' : '';
    el.innerHTML = `<span>${esc(b.n)}</span><small>${n ? '📷' + n : ''} ${b.noimg ? '無圖' : ''}</small>`;
    el.onclick = () => selectBrand(b);
    box.appendChild(el);
  }
}
$('#bq').addEventListener('input', renderList);
function selectBrand(b) {
  cur = b; img = null; $('#edit').hidden = true; $('#thumbs').innerHTML = '';
  $('#bt').textContent = b.n + (b.en ? '・' + b.en : '');
  $('#binfo').textContent = `${b.cat || ''}・${b.cty || ''}・難度 ${b.d || '?'}・搜尋字串：${b.q || b.en || b.n}`;
  renderList(); tab('pick');
}

/* Commons 搜尋 */
async function search(kind) {
  if (!cur) return toast('先選品牌');
  $('#thumbs').innerHTML = '<p class="note">搜尋中…</p>';
  store.del('img_' + cur.id + ':' + kind);
  const list = await commonsList(cur, kind);
  if (!list.length) { $('#thumbs').innerHTML = '<p class="note">Commons 上找不到合適的圖。可以自己拍一張，或改品牌的 q 搜尋字串。</p>'; return; }
  $('#thumbs').innerHTML = '';
  for (const x of list) {
    const d = document.createElement('div'); d.className = 'th' + (kind === 'logo' ? ' logo' : '');
    const nb = +bad[imgKey(x)] || 0;
    d.innerHTML = `<img src="${esc(x.u)}" referrerpolicy="no-referrer" loading="lazy"><div>${esc(x.f)}<br>📷 ${esc(x.a)}・${esc(x.l)}${nb ? `<br><span class="bad">被回報 ${nb} 次</span>` : ''}</div><button>用這張</button>`;
    d.querySelector('button').onclick = () => loadImg(Object.assign({}, x));
    $('#thumbs').appendChild(d);
  }
}
$('#srch-photo').onclick = () => search('photo');
$('#srch-logo').onclick = () => search('logo');

/* 焦點與預覽 */
async function loadImg(x) {
  if (!cur) return toast('先選品牌');
  const im = await preload(x.u);
  if (!im) return toast('圖片載不到，換一張');
  img = Object.assign({ fx: x.k === 'logo' ? 0.5 : 0.5, fy: x.k === 'logo' ? 0.5 : 0.35 }, x, { w: im.naturalWidth, h: im.naturalHeight });
  $('#fimg').src = x.u; $('#edit').hidden = false; dot();
  $('#mt').value = '';
  $('#edit').scrollIntoView({ behavior: 'smooth' });
}
$('#mload').onclick = () => {
  const u = $('#mu').value.trim();
  if (!u) return toast('貼上圖片網址');
  loadImg({ u, k: $('#mk').value, a: $('#ma').value.trim(), l: $('#ml').value.trim(), d: $('#md').value.trim(), f: u, m: /\.svg/i.test(u) ? 'image/svg+xml' : '' });
};
function dot() { const d = $('#fdot'); d.style.left = img.fx * 100 + '%'; d.style.top = img.fy * 100 + '%'; }
$('#focus').addEventListener('click', e => {
  if (!img) return;
  const r = $('#fimg').getBoundingClientRect();
  img.fx = Math.round(Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * 100) / 100;
  img.fy = Math.round(Math.max(0, Math.min(1, (e.clientY - r.top) / r.height)) * 100) / 100;
  dot();
});
let pvRaf = 0;
$('#prev').onclick = () => {
  if (!img) return;
  cancelAnimationFrame(pvRaf);
  const t = $('#mt').value || 'zoom';
  const q = { b: cur.id, t, img: { u: img.u, w: img.w, h: img.h, k: img.k, m: img.m || '' }, fx: img.fx, fy: img.fy, seed: 7, dur: 4 };
  const st = makeStage($('#pvs'), q, {});
  const t0 = performance.now();
  const f = () => { const p = (performance.now() - t0) / 4000; st.set(Math.min(1, p)); if (p < 1) pvRaf = requestAnimationFrame(f); else st.reveal(); };
  f();
};
$('#addq').onclick = () => {
  if (!img || !cur) return;
  const q = { b: cur.id, u: img.u, k: img.k || 'photo', fx: img.fx, fy: img.fy };
  if ($('#mt').value) q.t = $('#mt').value;
  if (img.m) q.m = img.m;
  if (img.w) { q.w = img.w; q.h = img.h; }
  if (img.a) q.a = img.a; if (img.l) q.l = img.l; if (img.d) q.d = img.d;
  draft.questions = draft.questions.filter(x => !(x.b === q.b && x.u === q.u));
  draft.questions.push(q); save(); renderList();
  toast('已加入（記得到「匯出」複製）');
};

/* 自訂題目清單 */
function renderQs() {
  const box = $('#qlist');
  if (!draft.questions.length) { box.innerHTML = '<p class="note">還沒有自訂題目。</p>'; return; }
  box.innerHTML = '';
  draft.questions.forEach((q, i) => {
    const b = findBrand(q.b);
    const r = document.createElement('div'); r.className = 'qrow';
    r.innerHTML = `<img src="${esc(q.u)}" referrerpolicy="no-referrer"><span><b>${esc(b ? b.n : q.b)}</b>・${esc(q.k)}${q.t ? '・' + esc(q.t) : ''}・焦點 ${q.fx},${q.fy}<br><small>${esc(q.u)}</small></span><button class="ghost small">刪除</button>`;
    r.querySelector('button').onclick = () => { draft.questions.splice(i, 1); save(); renderQs(); renderList(); };
    box.appendChild(r);
  });
}

/* 新增品牌 */
$('#newb').onclick = () => {
  $('#m-title').textContent = '＋ 新增品牌';
  $('#m-body').innerHTML = `<div class="row"><input id="nb-id" placeholder="代號（英數，例如 laya2）"><input id="nb-n" placeholder="正式答案（例如 拉亞漢堡）"></div>
    <div class="row" style="margin-top:6px"><input id="nb-en" placeholder="英文名（搜尋圖片用）"><input id="nb-a" placeholder="其他答案，用逗號分隔"></div>
    <div class="row3" style="margin-top:6px"><input id="nb-cat" placeholder="類別（例如 早餐店）"><input id="nb-cty" placeholder="國家（例如 台灣）"><select id="nb-d">${[1, 2, 3, 4, 5].map(d => `<option value="${d}"${d === 3 ? ' selected' : ''}>難度 ${d}</option>`).join('')}</select></div>
    <p class="note" style="margin:8px 0 4px">主題</p><div class="ckb">${themes.filter(t => !t.only).map(t => `<label><input type="checkbox" value="${t.id}">${t.i} ${esc(t.n)}</label>`).join('')}</div>
    <input id="nb-s" style="margin-top:8px" placeholder="廣告標語（選填，品牌名的位置寫 {}）">
    <input id="nb-e" style="margin-top:6px" placeholder="Emoji 謎題（選填）">
    <input id="nb-f" style="margin-top:6px" placeholder="冷知識（選填）">`;
  $('#m-acts').innerHTML = '<button class="ghost">取消</button><button class="primary">新增</button>';
  $('#m-acts .ghost').onclick = () => { $('#modal').hidden = true; };
  $('#m-acts .primary').onclick = () => {
    const id = $('#nb-id').value.trim(), n = $('#nb-n').value.trim();
    if (!/^[a-z0-9_-]{2,20}$/i.test(id) || !n) return toast('代號要英數 2～20 字，答案不能空白');
    if (findBrand(id)) return toast('代號重複了');
    const b = { id, n, en: $('#nb-en').value.trim() || n, a: $('#nb-a').value.split(/[,，]/).map(s => s.trim()).filter(Boolean), th: $$('.ckb input:checked').map(x => x.value), d: +$('#nb-d').value, cat: $('#nb-cat').value.trim(), cty: $('#nb-cty').value.trim() };
    if ($('#nb-s').value.trim()) b.s = $('#nb-s').value.trim();
    if ($('#nb-e').value.trim()) b.e = $('#nb-e').value.trim();
    if ($('#nb-f').value.trim()) b.f = $('#nb-f').value.trim();
    if (!b.th.length) return toast('至少選一個主題');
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
      r.innerHTML = `<img src="${esc(s.u)}" referrerpolicy="no-referrer"><span><b>${esc(b ? b.n : s.b)}</b>・${esc(s.n || '匿名')}・${new Date(s.ts || 0).toLocaleDateString('zh-TW')}<br><small>${esc(s.u)}</small></span><button class="secondary small">用這張</button><button class="ghost small">已處理</button>`;
      r.querySelector('.secondary').onclick = () => { if (b) selectBrand(b); $('#mu').value = s.u; $('#ma').value = s.n || ''; $('#ml').value = '投稿者授權'; tab('pick'); $('#mload').click(); };
      r.querySelector('.ghost').onclick = () => { done.add(s.k); store.set('subDone', [...done]); r.style.opacity = .45; };
      box.appendChild(r);
    }
  } catch (e) { box.innerHTML = '<p class="note">載入失敗（確認 Firebase 規則有 bg/sub 的讀取權限）。</p>'; }
};

/* 匯出 */
function renderOut() {
  const head = $('#out').dataset.head || '';
  $('#out').value = `/* 自訂題目（用 editor.html 產生，貼回這個檔案後 commit）
   brands:    新增的品牌，欄位跟 data/brands.js 一樣
   questions: 自己挑過的圖片題，會優先出現
     b      品牌 id
     u      圖片網址（放在 img/ 資料夾就寫 'img/xxx.jpg'，或完整 https 網址）
     k      'photo'（店面照片）或 'logo'（透明背景 logo）
     t      指定題型 'zoom' | 'tiles' | 'pixel' | 'sil'（不填就隨機）
     fx,fy  特寫拉遠的焦點（0～1，從左上角算）
     a      圖片作者　l 授權　d 來源網址
*/
export const CUSTOM = ${JSON.stringify(draft, null, 2)};
` + head;
}
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText($('#out').value); toast('已複製'); } catch (e) { $('#out').select(); document.execCommand('copy'); toast('已複製'); } };
$('#dl').onclick = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([$('#out').value], { type: 'text/javascript' })); a.download = 'custom.js'; a.click(); };
$('#reset').onclick = () => { if (!confirm('確定捨棄這個瀏覽器裡的草稿？')) return; store.del('editor'); draft = { brands: (CUSTOM.brands || []).slice(), questions: (CUSTOM.questions || []).slice() }; save(); renderList(); renderQs(); };

function tab(t) {
  $$('.tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === t));
  ['pick', 'list', 'sub', 'out'].forEach(x => { $('#tab-' + x).hidden = x !== t; });
  if (t === 'list') renderQs();
  if (t === 'out') renderOut();
}
$$('.tabs button').forEach(b => b.onclick = () => tab(b.dataset.tab));
if (FB) fb.get('bad').then(v => { bad = v || {}; }).catch(() => {});
save(); renderList();
