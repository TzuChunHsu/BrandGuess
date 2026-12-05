/* 語音作答：用瀏覽器內建的語音辨識（Android 的 Chrome、iPhone 的 Safari 都有），
   按一下麥克風之後，念出品牌名稱就直接判斷，不用打字。
   - 還沒講完、字一出來就先比對，對了立刻算答對；整句講完還是不對，才算猜錯一次
   - 一題結束就停止收音，下一題開始自動再聽；Chrome 安靜幾秒會自己停，這裡會自動重開
   - 不支援的瀏覽器（例如 Firefox）不會出現麥克風按鈕 */
const SR = typeof window !== 'undefined' ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null;
export const voiceSupported = !!SR;

const LISTEN_PH = '🎤 說出品牌名稱…';
let O = null;            // { btn, input, lang(), canListen(), heard(alts, final), toast(msg, ms) }
let on = false;          // 玩家打開了語音作答
let rec = null;          // 目前這一段收音
let running = false;     // 已呼叫 start()，還沒結束
let listening = false;   // 真的開始收音了（onstart）
let everStarted = false; // 這次打開後至少成功收音過一次
let needTap = false;     // 瀏覽器不讓我們自動重開，要玩家再按一下
let timer = 0, quick = 0, savedPh = '';

export const voiceOn = () => on;

export function initVoice(opts) {
  O = opts;
  if (!SR) { O.btn.hidden = true; return; }
  O.btn.hidden = false;
  O.btn.addEventListener('click', () => {
    if (on && needTap) { needTap = false; quick = 0; sync(); return; }
    setOn(!on);
    if (on) O.toast('🎤 說出品牌名稱就能作答');
  });
  document.addEventListener('visibilitychange', sync);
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
      O.toast(err === 'service-not-allowed' ? '這個瀏覽器不能用語音辨識（iPhone 要先在「設定」打開「聽寫」）' : '沒有麥克風權限，請在瀏覽器設定裡允許這個網站使用麥克風', 3600);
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
  b.setAttribute('aria-label', !on ? '語音作答' : needTap ? '點一下繼續收音' : '關閉語音作答');
  const inp = O.input;
  if (live && inp.placeholder !== LISTEN_PH) { savedPh = inp.placeholder; inp.placeholder = LISTEN_PH; }
  else if (!live && inp.placeholder === LISTEN_PH) inp.placeholder = savedPh || '打出品牌名稱…';
}
