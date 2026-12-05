/* 語音作答：用瀏覽器內建的語音辨識（Android 的 Chrome、iPhone 的 Safari 都有），
   按一下麥克風之後，念出品牌名稱就直接判斷，不用打字。
   - 還沒講完、字一出來就先比對，對了立刻算答對；整句講完還是不對，才算猜錯一次
   - 一題結束就停止收音，下一題開始自動再聽；Chrome 安靜幾秒會自己停，這裡會自動重開
   - 按鈕一直都在；不支援的瀏覽器（LINE／FB 內建瀏覽器、Firefox…）按下去會說明要換哪個瀏覽器
   - 開或關會記住（onChange），下一局自動照上次的設定
   - 切到別的 App、鎖螢幕再回來，會自動重新收音；瀏覽器不讓自動重開（iPhone）時，點一下畫面任何地方就恢復
   - 網路或麥克風一時中斷不會把語音關掉，只會等你點一下再繼續 */
const SR = typeof window !== 'undefined' ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null;
export const voiceSupported = !!SR;

const LISTEN_PH = '🎤 說出品牌名稱…';
let O = null;            // { btn, input, lang(), canListen(), heard(alts, final), toast(msg, ms), onChange(on) }
let on = false;          // 玩家打開了語音作答
let rec = null;          // 目前這一段收音
let running = false;     // 已呼叫 start()，還沒結束
let listening = false;   // 真的開始收音了（onstart）
let everStarted = false; // 這次打開後至少成功收音過一次
let needTap = false;     // 瀏覽器不讓我們自動重開，要玩家再按一下
let timer = 0, quick = 0, savedPh = '', startAt = 0, tapToastAt = 0;

export const voiceOn = () => on;

/* 不支援時，告訴玩家換哪個瀏覽器 */
export function voiceHelp() {
  const ua = navigator.userAgent || '';
  const ios = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  const inApp = /Line\/|FBAN|FBAV|FB_IAB|Instagram|MicroMessenger|Threads/i.test(ua);
  if (inApp) return `這是 App 裡的內建瀏覽器，不能用語音。請點右上角「⋯」選「用瀏覽器開啟」，改用 ${ios ? 'Safari' : 'Chrome'} 開這個網站。`;
  if (ios) return '這個瀏覽器不能用語音，請改用 Safari 開這個網站（iPhone 還要在「設定」打開「聽寫」）。';
  return '這個瀏覽器不能用語音，請改用 Chrome 或 Edge 開這個網站。';
}

export function initVoice(opts) {
  O = opts;
  O.btn.hidden = false;
  O.btn.classList.toggle('na', !SR);
  O.btn.addEventListener('click', () => {
    if (!SR) { O.toast(voiceHelp(), 4200); return; }
    if (on && needTap) { needTap = false; quick = 0; sync(); return; }
    setOn(!on);
    if (O.onChange) O.onChange(on);
    if (on) O.toast('🎤 說出品牌名稱就能作答');
  });
  // 回到這個頁面（切 App、鎖螢幕、切分頁回來）：清掉失敗紀錄，馬上重新收音
  const back = () => { if (document.hidden || !on) return; needTap = false; quick = 0; stop(); sync(); };
  document.addEventListener('visibilitychange', () => { if (document.hidden) sync(); else back(); });
  addEventListener('pageshow', back);
  addEventListener('focus', back);
  // 瀏覽器要「使用者點過」才肯開麥克風時：點畫面任何地方（不含麥克風鍵，它自己會處理）就恢復
  document.addEventListener('pointerdown', e => {
    if (on && needTap && !O.btn.contains(e.target)) { needTap = false; quick = 0; sync(); }
  }, true);
  paint();
}

/* 換辨識語言之後重新開始收音 */
export function restartVoice() { if (on) { stop(); needTap = false; quick = 0; sync(); } }

function waitTap(msg) {
  needTap = true; stop(); paint();
  if (Date.now() - tapToastAt > 8000) { tapToastAt = Date.now(); O.toast(msg || '🎤 收音暫停了，點一下畫面就繼續', 2600); }
}

export function setVoice(v) { if (SR && O && v !== on) setOn(v); }

function setOn(v) {
  on = v; needTap = false; everStarted = false; quick = 0;
  clearInterval(timer);
  if (on) { O.input.blur(); timer = setInterval(sync, 300); sync(); }
  else stop();
  paint();
}

/* 該聽的時候聽、不該聽就停：每 300ms 對一次狀態，也在切換分頁時對一次 */
export function sync() {
  if (!on || !O) return;
  // 已經授權過、開始收音卻一直沒反應（iPhone 偶爾會卡住）：放棄這次，重新開
  if (running && !listening && everStarted && Date.now() - startAt > 5000) { stop(); if (++quick >= 3) { waitTap(); return; } }
  const want = !document.hidden && O.canListen();
  if (want && !running && !needTap) start();
  else if (!want && running) stop();
  paint();
}

function start() {
  const t0 = startAt = Date.now();
  const r = rec = new SR();
  r.lang = O.lang();
  r.continuous = true;
  r.interimResults = true;
  r.maxAlternatives = 5;
  r.onstart = () => { if (r !== rec) return; listening = true; everStarted = true; paint(); };
  r.onresult = e => {
    if (r !== rec) return;
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const res = e.results[i];
      const alts = Array.from(res, a => String(a.transcript || '').trim()).filter(Boolean);
      if (alts.length) O.heard(alts, !!res.isFinal);
      if (r !== rec || !on) return;
    }
  };
  r.onerror = e => {
    if (r !== rec) return;
    const err = e && e.error;
    if (err === 'no-speech' || err === 'aborted') return;
    if (err === 'not-allowed' || err === 'service-not-allowed') {
      if (everStarted) { waitTap(); return; }
      setOn(false);
      if (O.onChange) O.onChange(false);
      O.toast(err === 'service-not-allowed' ? (navigator.standalone ? '從主畫面打開的版本不能用語音，請改用 Safari 開這個網站。' : '這個瀏覽器不能用語音（iPhone 要先在「設定」→「一般」→「鍵盤」打開「聽寫」）。') : '沒有麥克風權限：請在瀏覽器的網站設定裡允許使用麥克風，再按一次 🎤。', 4200);
      return;
    }
    // 網路、麥克風一時被別的 App 佔用…：不關掉語音，等玩家點一下再繼續
    waitTap(err === 'audio-capture' ? '🎤 麥克風被別的程式用走了，點一下畫面再試' : err === 'network' ? '🎤 語音辨識需要網路，連上後點一下畫面繼續' : err === 'language-not-supported' ? '🎤 這個瀏覽器不支援這個語言，點「🗣️」換一種' : '🎤 收音中斷了，點一下畫面就繼續');
  };
  r.onend = () => {
    if (r !== rec) return;
    rec = null; running = false; listening = false;
    // 一開就馬上斷、連續好幾次：別一直重開（Android 每次開始都會「叮」一聲），等玩家再按一下
    quick = Date.now() - t0 < 1500 ? quick + 1 : 0;
    if (quick >= 3) { waitTap(); return; }
    paint();
  };
  try { r.start(); running = true; }
  catch (e) { rec = null; running = false; if (++quick >= 3) waitTap(); }
}

function stop() {
  const r = rec;
  rec = null; running = false; listening = false;
  if (r) { try { r.abort(); } catch (e) {} }
}

function paint() {
  if (!O) return;
  const b = O.btn, live = on && listening;
  document.body.classList.toggle('voice-on', on);
  b.classList.toggle('on', on);
  b.classList.toggle('live', live);
  b.classList.toggle('tap', on && needTap);
  b.setAttribute('aria-pressed', on ? 'true' : 'false');
  b.setAttribute('aria-label', !on ? '開啟語音作答' : needTap ? '點一下繼續收音' : '關閉語音作答');
  const lab = b.querySelector('.ml');
  if (lab) lab.textContent = !on ? '語音' : needTap ? '點我' : live ? '聽中' : '語音';
  const inp = O.input;
  if (live && inp.placeholder !== LISTEN_PH) { savedPh = inp.placeholder; inp.placeholder = LISTEN_PH; }
  else if (!live && inp.placeholder === LISTEN_PH) inp.placeholder = savedPh || '打出品牌名稱…';
}
