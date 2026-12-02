"""Single player: home, theme game with every question type, wrong / close / correct answers,
hints, skip, reveal + credits, results with stars and collection, unlocks, daily challenge with
share grid and leaderboard, survival, sprint, settings and easy-mode suggestions."""
import os, sys, time
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness.py"), encoding="utf-8").read())

with sync_playwright() as p:
    b = launch(p)
    c, pg = new_page(b)
    shot(pg, "01-home")
    check("home shows brand count", "/ 191" in pg.inner_text("#m-col") or "/ " in pg.inner_text("#m-col"), pg.inner_text("#m-col"))
    pg.click("[data-go=themes]"); pg.wait_for_selector("#s-themes.active")
    shot(pg, "02-themes")
    locked = pg.locator(".tile.locked").count()
    check("some themes locked at start", locked >= 8, str(locked))
    pg.locator(".tile").first.click()
    types, n = set(), 0
    for i in range(10):
        wait_live(pg)
        q = pg.evaluate("__bg.G.q")
        types.add(q["t"])
        if i == 0: shot(pg, "03-q-start")
        ans = answer_of(pg)
        if i == 1:
            guess(pg, "完全不對的答案"); time.sleep(0.2)
            check("wrong guess shows struck chip", pg.locator(".chip.x").count() == 1)
        if i == 2:
            pg.click("#g-hintbtn"); time.sleep(0.15); pg.click("#g-hintbtn"); time.sleep(0.2)
            check("two hints shown", pg.evaluate("__bg.G.hints") == 2 and pg.is_disabled("#g-hintbtn"))
            shot(pg, "04-hints")
        if i == 3:
            time.sleep(3.2); shot(pg, f"05-mid-{q['t']}")
        if i == 9:
            pg.click("#g-skip")
        else:
            guess(pg, ans)
        pg.wait_for_selector("#reveal:not([hidden])", timeout=5000)
        if i == 0:
            time.sleep(0.4); shot(pg, "06-reveal")
            check("reveal shows brand name", pg.inner_text("#rv-name") == ans, pg.inner_text("#rv-name"))
            if q.get("img"):
                check("photo credit shown", "CC BY-SA" in pg.inner_text("#rv-credit"), pg.inner_text("#rv-credit"))
        pg.click("#rv-next")
    pg.wait_for_selector("#s-result.active", timeout=8000)
    time.sleep(1.3)
    shot(pg, "07-result")
    check("result: 9 correct", "答對 9 / 10" in pg.inner_text("#res-stats"), pg.inner_text("#res-stats"))
    check("2 stars for 9/10", pg.locator("#res-stars span:not(.off)").count() == 2)
    check("new collection listed", pg.locator("#res-new .nl span").count() == 9, str(pg.locator("#res-new .nl span").count()))
    check("score counted up", int(pg.inner_text("#res-score").replace(",", "")) > 4000, pg.inner_text("#res-score"))
    print("types seen:", types)
    stats = FF.get_at(["bg", "stats"]) or {}
    check("stats bumped to db", sum(int(v.get("n", 0)) for v in stats.values()) == 10, str(len(stats)))

    # force each question type and screenshot it
    for t in ["zoom", "tiles", "pixel", "sil", "pal", "slogan", "emoji", "clue"]:
        pg.evaluate("""async t => {
          const { resolveQ } = await import('./js/questions.js');
          const { makeStage } = await import('./js/stage.js');
          const { brands } = await import('./js/data.js');
          const b = t === 'slogan' ? brands.find(x => x.id === 'fami') : t === 'emoji' ? brands.find(x => x.id === 'bk') : brands.find(x => x.id === (t === 'pal' ? 'ikea' : '711'));
          let q = await resolveQ({ b: b.id, want: ['zoom','tiles','pixel','sil'].includes(t) ? 'img' : t }, Math.random, {});
          if (q.img) { q.t = t; if (t === 'sil') { q.img.k = 'logo'; } }
          document.querySelector('#s-result').classList.remove('active'); document.querySelector('#s-game').classList.add('active');
          document.querySelector('#reveal').hidden = true; document.querySelector('#g-ovl').hidden = true;
          const st = makeStage(document.querySelector('#stage'), q, {}); window.__st = st; st.set(0.45); setTimeout(() => st.set(0.45), 300);
        }""", t)
        time.sleep(0.9)
        shot(pg, f"10-type-{t}")
    pg.evaluate("location.reload()"); pg.wait_for_function("window.__bg")

    # unlock: give stars and check themes
    pg.evaluate("__bg.prof.stars = {cvs:3, drink:3}; localStorage.setItem('bg1_prof', JSON.stringify(__bg.prof))")
    pg.evaluate("location.reload()"); pg.wait_for_function("window.__bg")
    pg.click("[data-go=themes]")
    check("cafe+life+slogan unlocked with 6 stars", pg.locator(".tile.new").count() >= 3, str(pg.locator(".tile.new").count()))

    # daily
    pg.click("[data-back]")
    pg.click("#daily-card")
    for i in range(5):
        wait_live(pg)
        if i == 4: guess(pg, "錯的")
        if i < 4: guess(pg, answer_of(pg))
        else: pg.evaluate("__bg.G.qStart -= 60000")
        pg.wait_for_selector("#reveal:not([hidden])", timeout=8000); pg.click("#rv-next")
    pg.wait_for_selector("#s-result.active", timeout=8000)
    pg.wait_for_selector("#res-board li", timeout=8000)
    time.sleep(1)
    shot(pg, "08-daily-result")
    grid = pg.inner_text("#res-grid")
    check("daily grid 4 green + 1 red", grid.count("🟩") == 4 and grid.count("🟥") == 1, grid)
    check("daily board has me", pg.locator("#res-board li.me").count() == 1)
    pg.click("#res-again")
    check("home daily card done", "done" in pg.get_attribute("#daily-card", "class"))
    check("streak 1", "1" in pg.inner_text("#dc-streak"), pg.inner_text("#dc-streak"))

    # survival: three skips end the run
    pg.click("[data-mode=surv]")
    wait_live(pg); guess(pg, answer_of(pg)); pg.wait_for_selector("#reveal:not([hidden])"); pg.click("#rv-next")
    for k in range(3):
        wait_live(pg); pg.click("#g-skip"); pg.wait_for_selector("#reveal:not([hidden])"); pg.click("#rv-next")
    pg.wait_for_selector("#s-result.active", timeout=8000)
    check("survival ends after 3 lives", "撐了 1 題" in pg.inner_text("#res-stars"), pg.inner_text("#res-stars"))

    # sprint ends on time
    pg.click("#res-home"); pg.click("[data-mode=sprint]")
    wait_live(pg); guess(pg, answer_of(pg)); pg.wait_for_selector("#reveal:not([hidden])"); pg.click("#rv-next")
    wait_live(pg); pg.evaluate("__bg.G.endAt = performance.now() + 1600")
    pg.wait_for_selector("#s-result.active", timeout=10000)
    check("sprint result", "60 秒答對 1 題" in pg.inner_text("#res-stars"), pg.inner_text("#res-stars"))

    # easy mode suggestions + close guess
    pg.click("#res-home"); pg.click("[data-go=set]"); pg.click("[data-sw=easy]"); pg.click("#m-acts .primary")
    pg.click("[data-go=themes]"); pg.locator(".tile:not(.locked)").nth(2).click()
    wait_live(pg)
    ans = answer_of(pg)
    pg.fill("#g-in", ans[:2]); pg.dispatch_event("#g-in", "input"); time.sleep(0.2)
    check("easy mode suggestions appear", pg.locator("#g-sugg button").count() >= 1)
    shot(pg, "09-easy")
    pg.click("#g-quit"); time.sleep(0.2); pg.click("#m-acts .primary")
    c.close()
    b.close()
print("errors:", errors[:10])
check("no page errors", not [e for e in errors if "ERR_" not in e], str(errors[:3]))
print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
