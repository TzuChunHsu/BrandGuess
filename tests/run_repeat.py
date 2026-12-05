"""No repeats: every brand in a pool is asked once before any comes back, then the ones asked longest ago
come first; a played game is remembered (next game in the theme has none of its brands, survival starts
with brands not seen yet); a brand's photos rotate; mix mode avoids the type it had last time; online
games are remembered too; the daily challenge stays the same for everyone."""
import os, sys, time
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness.py"), encoding="utf-8").read())

SIM = """async () => {
  const D = await import('./js/data.js');
  const pool = D.poolFor('tw', 'sign', 'all');
  const games = Math.floor(pool.length / 10), seen = new Set(); let dup = 0;
  for (let g = 0; g < games; g++) {
    for (const it of D.planGame(pool, 10, Math.random, { mode: 'sign', rg: 'tw' })) {
      if (seen.has(it.b)) dup++; seen.add(it.b);
      D.markAsked({ b: it.b, t: it.want, rg: 'tw' });
    }
  }
  const next = D.planGame(pool, 10, Math.random, { mode: 'sign', rg: 'tw' }).map(it => (__bg.prof.hist.tw[it.b] || [-1])[0]);
  return { pool: pool.length, games, distinct: seen.size, dup, next };
}"""

with sync_playwright() as p:
    b = launch(p)
    c, pg = new_page(b)
    time.sleep(0.6)
    if pg.is_visible("#modal"): pg.click("#m-acts .primary")

    r = pg.evaluate(SIM)
    check("whole pool asked once before any repeat", r["dup"] == 0 and r["distinct"] == r["games"] * 10, f'{r["games"]} games, {r["distinct"]} brands, {r["dup"]} repeats')
    left = r["pool"] - r["games"] * 10
    check("next game: the last unasked ones, then the ones asked longest ago", r["next"].count(-1) == min(10, left) and max(r["next"]) <= 30, str(sorted(r["next"])))
    check("US history kept apart", pg.evaluate("!__bg.prof.hist.us"))

    # a real theme game is remembered
    pg.evaluate("__bg.prof.hist = {}; __bg.prof.qn = 0; __bg.prof.seen = {}")
    th = pg.evaluate("""(async () => { const D = await import('./js/data.js');
      return D.regionThemes('tw').map(t => [t.id, D.poolFor('tw', 'sign', t.id, 'all').length])
        .sort((a, b) => b[1] - a[1])[0] })()""")
    pg.evaluate(f"__bg.startGame('theme', {{ mode: 'sign', theme: '{th[0]}' }})")
    first = []
    for i in range(10):
        wait_live(pg)
        first.append(pg.evaluate("__bg.G.q.b"))
        pg.click("#g-skip"); pg.wait_for_selector("#reveal:not([hidden])", timeout=6000); pg.click("#rv-next")
    pg.wait_for_selector("#s-result.active", timeout=8000)
    pg.evaluate(f"__bg.startGame('theme', {{ mode: 'sign', theme: '{th[0]}' }})")
    second = pg.evaluate("__bg.G.items.map(x => x.b)")
    repeated = set(first) & set(second)
    expected = max(0, len(first) + len(second) - th[1])
    check(f"next game in the same theme ({th[1]} brands) uses all remaining brands first", len(repeated) == expected, str(repeated))
    wait_live(pg)
    pg.evaluate("__bg.startGame('surv', { mode: 'sign' })"); wait_live(pg)
    sb = pg.evaluate("__bg.G.items.slice(0, 2).map(x => x.b)")
    check("survival starts with brands not seen yet", not set(sb) & set(first), str(sb))

    # a brand's photos rotate
    rot = pg.evaluate("""(async () => {
      const D = await import('./js/data.js'), Q = await import('./js/questions.js');
      const b = D.brands.find(b => D.photosFor(b.id, 'tw').length >= 2);
      const n = D.photosFor(b.id, 'tw').length, got = [];
      for (let k = 0; k < n; k++) {
        const q = await Q.resolveQ({ b: b.id, want: 'sign' }, Math.random, { rg: 'tw', used: new Set(), age: D.photoAge });
        got.push(q.ph.u); D.markAsked(q);
      }
      return { b: b.id, n, distinct: new Set(got).size };
    })()""")
    check("each photo of a brand shown once before any repeats", rot["distinct"] == rot["n"], str(rot))

    # mix mode: avoid last type
    ty = pg.evaluate("""(async () => {
      const D = await import('./js/data.js');
      const b = D.brands.find(b => D.canType(b, 'sign', 'tw') && D.canType(b, 'emoji', 'tw'));
      let a = 0, z = 0;
      for (let k = 0; k < 3000; k++) { if (D.chooseType(b, 'mix', 'tw', Math.random) === 'sign') a++; if (D.chooseType(b, 'mix', 'tw', Math.random, 'sign') === 'sign') z++; }
      return [a, z];
    })()""")
    check("mix mode rarely repeats a brand's last type", ty[1] < ty[0] * 0.3, str(ty))

    # the daily challenge doesn't depend on history
    d1 = pg.evaluate("(async () => { __bg.startGame('daily'); const q = await __bg.G.qs[0]; return [__bg.G.items.map(x => x.b + x.want).join(), q.ph ? q.ph.u : q.t] })()")
    pg.evaluate("(() => { for (const it of __bg.G.items) { __bg.prof.hist.tw[it.b] = [1e6, 'sign']; } __bg.prof.phist = {}; })()")
    d2 = pg.evaluate("(async () => { __bg.startGame('daily'); const q = await __bg.G.qs[0]; return [__bg.G.items.map(x => x.b + x.want).join(), q.ph ? q.ph.u : q.t] })()")
    check("daily challenge identical whatever you've seen", d1 == d2, f"{d1} / {d2}")
    c.close()

    # online room: questions are remembered on every player's device
    c1, h = new_page(b, 1280, 760, mobile=False); c2, a = new_page(b)
    for pg_, name in [(h, "房主"), (a, "阿明")]:
        time.sleep(0.6)
        if pg_.is_visible("#modal"): pg_.click("#m-acts .primary")
        pg_.click("[data-go=mp]"); pg_.fill("#mp-name", name)
    h.click("#mp-create"); h.wait_for_selector("#s-lobby.active", timeout=10000)
    a.fill("#mp-code", h.inner_text("#lb-code2")); a.click("#mp-join"); a.wait_for_selector("#s-lobby.active", timeout=10000)
    h.wait_for_function("document.querySelectorAll('#lb-players .pl').length === 2", timeout=10000)
    h.click("#lb-cfg [data-k=n] [data-v='5']"); time.sleep(0.3); h.click("#lb-cfg [data-k=t] [data-v='10']"); time.sleep(0.3)
    h.click("#lb-start")
    a.wait_for_function("(() => { const R = __bg.MP.state.room; return R && R.r && R.r.n0 })()", timeout=40000)
    a.wait_for_selector("#reveal:not([hidden])", timeout=5000)
    q0 = a.evaluate("__bg.MP.state.room.q.n0.b")
    check("online question remembered on a guest's device", a.evaluate(f"!!(__bg.prof.hist.tw && __bg.prof.hist.tw['{q0}'])"))
    c1.close(); c2.close()
    b.close()

print("errors:", errors)
bad = [e for e in errors if "ERR_" not in e]
check("no page errors", not bad, str(bad[:3]))
print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
