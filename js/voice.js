/* 語音作答：用瀏覽器內建的語音辨識（Android 的 Chrome、iPhone 的 Safari 都有），
   按一下麥克風之後，念出品牌名稱就直接判斷，不用打字。
   - 還沒講完、字一出來就先比對，對了立刻算答對；整句講完還是不對，才算猜錯一次
   - 一題結束就停止收音，下一題開始自動再聽；Chrome 安靜幾秒會自己停，這裡會自動重開
   - 按鈕一直都在；不支援的瀏覽器（LINE／FB 內建瀏覽器、Firefox…）按下去會說明要換哪個瀏覽器
   - 開或關會記住（onChange），下一局自動照上次的設定 */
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
let timer = 0, quick = 0, savedPh = '';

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
  document.addEventListener('visibilitychange', sync);
  paint();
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
  const want = !document.hidden && O.canListen();
  if (want && !running && !needTap) start();
  else if (!want && running) stop();
  paint();
}

function start() {
  const t0 = Date.now();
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
      if (everStarted) { needTap = true; stop(); paint(); return; }
      setOn(false);
      if (O.onChange) O.onChange(false);
      O.toast(err === 'service-not-allowed' ? (navigator.standalone ? '從主畫面打開的版本不能用語音，請改用 Safari 開這個網站。' : '這個瀏覽器不能用語音（iPhone 要先在「設定」→「一般」→「鍵盤」打開「聽寫」）。') : '沒有麥克風權限：請在瀏覽器的網站設定裡允許使用麥克風，再按一次 🎤。', 4200);
      return;
    }
    setOn(false);
    O.toast(err === 'audio-capture' ? '找不到麥克風' : err === 'network' ? '語音辨識需要網路連線' : err === 'language-not-supported' ? '這個瀏覽器不支援這個語言的語音辨識' : '語音辨識停止了，再按一次 🎤 試試', 3000);
  };
  r.onend = () => {
    if (r !== rec) return;
    rec = null; running = false; listening = false;
    // 一開就馬上斷、連續好幾次：別一直重開（Android 每次開始都會「叮」一聲），等玩家再按一下
    quick = Date.now() - t0 < 1500 ? quick + 1 : 0;
    if (quick >= 3) needTap = true;
    paint();
  };
  try { r.start(); running = true; }
  catch (e) { rec = null; running = false; if (++quick >= 3) needTap = true; }
}

function stop() {
  const r = rec;
  rec = null; running = false; listening = false;
  if (r) { try { r.abort(); } catch (e) {} }
}

function paint() {
  if (!O) return;
  const b = O.btn, live = on && listening;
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
