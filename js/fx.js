/* 手感：音效（Web Audio 即時合成，不用音檔）、震動、彩帶、跳分數、畫面震動 */
import { prof } from './store.js';

let ac = null, master = null;
export function audioUnlock() {
  if (!ac) {
    try {
      ac = new (window.AudioContext || window.webkitAudioContext)();
      master = ac.createGain(); master.gain.value = 0.9; master.connect(ac.destination);
    } catch (e) { ac = null; }
  }
  if (ac && ac.state === 'suspended') ac.resume().catch(() => {});
}
function tone(f, at = 0, dur = 0.12, type = 'sine', vol = 0.16, f2) {
  if (!ac || !prof.set.sound) return;
  const t0 = ac.currentTime + at;
  const o = ac.createOscillator(), g = ac.createGain();
  o.type = type; o.frequency.setValueAtTime(f, t0);
  if (f2) o.frequency.exponentialRampToValueAtTime(f2, t0 + dur);
  g.gain.setValueAtTime(0.0001, t0);
  g.gain.exponentialRampToValueAtTime(vol, t0 + 0.012);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
  o.connect(g); g.connect(master);
  o.start(t0); o.stop(t0 + dur + 0.02);
}
const N = n => 440 * Math.pow(2, (n - 69) / 12);

export const sfx = {
  correct(combo = 1) {                          // 連對越多，音越高
    const up = Math.min(combo - 1, 9) * 2;
    [72, 76, 79, 84].forEach((n, i) => tone(N(n + up), i * 0.07, 0.18, 'triangle', 0.17));
    if (combo >= 3) tone(N(96 + up), 0.3, 0.25, 'sine', 0.08);
  },
  wrong() { tone(196, 0, 0.16, 'square', 0.05, 150); tone(147, 0.09, 0.2, 'square', 0.05, 110); },
  close() { tone(N(76), 0, 0.09, 'triangle', 0.13); tone(N(75), 0.1, 0.12, 'triangle', 0.12); },
  flip() { tone(N(84 + Math.floor(Math.random() * 6)), 0, 0.06, 'triangle', 0.07); },
  tick() { tone(1200, 0, 0.035, 'square', 0.035); },
  count() { tone(N(76), 0, 0.12, 'sine', 0.14); },
  go() { tone(N(88), 0, 0.28, 'sine', 0.16); tone(N(83), 0, 0.28, 'triangle', 0.08); },
  timeup() { [79, 75, 72, 67].forEach((n, i) => tone(N(n), i * 0.09, 0.16, 'sawtooth', 0.05)); },
  gold() { [84, 88, 91, 96, 100, 103].forEach((n, i) => tone(N(n), i * 0.055, 0.2, 'sine', 0.1)); },
  hint() { tone(N(81), 0, 0.1, 'sine', 0.1); tone(N(86), 0.08, 0.14, 'sine', 0.08); },
  rankUp() { tone(N(79), 0, 0.1, 'triangle', 0.12); tone(N(86), 0.08, 0.18, 'triangle', 0.12); },
  fanfare() { [[72, 0], [76, .12], [79, .24], [84, .36], [79, .5], [84, .62]].forEach(([n, t]) => tone(N(n), t, 0.26, 'triangle', 0.15)); tone(N(60), 0, 0.9, 'sine', 0.08); },
  pop() { tone(N(91), 0, 0.05, 'sine', 0.08); }
};

export function vib(p) { if (prof.set.vib && navigator.vibrate) { try { navigator.vibrate(p); } catch (e) {} } }

/* 彩帶 */
let parts = [], raf = 0;
const COLS = ['#FF8A3D', '#A8E01B', '#3D7BFF', '#FF4D8D', '#FFD23F', '#14C9A0'];
export function confetti(n = 90, x = 0.5, y = 0.35, power = 1) {
  const cv = document.getElementById('fx');
  if (!cv) return;
  const W = cv.width = innerWidth * (devicePixelRatio || 1), H = cv.height = innerHeight * (devicePixelRatio || 1);
  for (let i = 0; i < n; i++) {
    const a = Math.random() * Math.PI * 2, s = (4 + Math.random() * 9) * power * (devicePixelRatio || 1);
    parts.push({ x: W * x, y: H * y, vx: Math.cos(a) * s, vy: Math.sin(a) * s - 6 * (devicePixelRatio || 1), r: Math.random() * 6.28, vr: (Math.random() - 0.5) * 0.4, w: (5 + Math.random() * 6) * (devicePixelRatio || 1), c: COLS[i % COLS.length], life: 90 + Math.random() * 50 });
  }
  if (!raf) loop();
}
function loop() {
  const cv = document.getElementById('fx'), ctx = cv.getContext('2d');
  ctx.clearRect(0, 0, cv.width, cv.height);
  const g = 0.35 * (devicePixelRatio || 1);
  parts = parts.filter(p => p.life-- > 0 && p.y < cv.height + 40);
  for (const p of parts) {
    p.vy += g; p.vx *= 0.985; p.x += p.vx; p.y += p.vy; p.r += p.vr;
    ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.r); ctx.fillStyle = p.c;
    ctx.globalAlpha = Math.min(1, p.life / 30);
    ctx.fillRect(-p.w / 2, -p.w / 4, p.w, p.w / 2); ctx.restore();
  }
  raf = parts.length ? requestAnimationFrame(loop) : 0;
  if (!raf) ctx.clearRect(0, 0, cv.width, cv.height);
}

/* 跳出來的分數 */
export function pop(text, anchor, cls = '') {
  const d = document.createElement('div');
  d.className = 'float-pop ' + cls; d.textContent = text;
  const r = anchor && anchor.getBoundingClientRect ? anchor.getBoundingClientRect() : { left: innerWidth / 2, top: innerHeight / 2, width: 0, height: 0 };
  d.style.left = (r.left + r.width / 2) + 'px'; d.style.top = (r.top + r.height / 2) + 'px';
  document.body.appendChild(d);
  setTimeout(() => d.remove(), 1300);
}
export function shake(el, cls = 'shake') {
  if (!el) return;
  el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls);
  setTimeout(() => el.classList.remove(cls), 500);
}
