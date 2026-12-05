/* 本機存檔（localStorage）：進度、圖鑑、設定 */
const K = 'bg1_';
export const store = {
  get(k, d) { try { const v = localStorage.getItem(K + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(K + k, JSON.stringify(v)); } catch (e) {} },
  del(k) { try { localStorage.removeItem(K + k); } catch (e) {} }
};

const DEF = () => ({
  name: '', av: Math.floor(Math.random() * 12),
  stars: {}, best: {}, col: {}, seen: {},
  daily: {}, streak: { last: '', n: 0 },
  surv: 0, survScore: 0, sprint: 0, plays: 0, lv: 'all',
  set: { sound: true, vib: true, easy: false, vzh: false, ven: false }
});

export const prof = Object.assign(DEF(), store.get('prof', {}));
prof.set = Object.assign(DEF().set, prof.set || {});
delete prof.set.voice;  // 舊版自動開啟麥克風的設定已停用
export function saveProf() { store.set('prof', prof); }
export function resetProf() { const keep = { name: prof.name, av: prof.av }; Object.keys(prof).forEach(k => delete prof[k]); Object.assign(prof, DEF(), keep); saveProf(); }

export function pid() {
  let p = store.get('pid', '');
  if (!/^[a-z0-9]{10}$/.test(p)) { p = rid(10); store.set('pid', p); }
  return p;
}
export function rid(n, abc = 'abcdefghijkmnpqrstuvwxyz23456789') {
  const a = new Uint32Array(n); crypto.getRandomValues(a);
  return [...a].map(x => abc[x % abc.length]).join('');
}
export const totalStars = () => Object.values(prof.stars).reduce((s, x) => s + (+x || 0), 0);

/* 台灣時間的日期字串，每日挑戰用 */
export function twDate(off = 0) {
  return new Date(Date.now() + 8 * 3600e3 + off * 864e5).toISOString().slice(0, 10);
}
