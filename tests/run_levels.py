"""Difficulty picker: the mode screen offers 不限 / 入門 / 一般 / 進階, each filters the brand pool by difficulty,
theme runs and survival only ask brands of that level, scores and records follow the level, and the choice is
remembered. Daily challenge ignores it."""
import os, sys, time
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness.py"), encoding="utf-8").read())

def dismiss(pg):
    time.sleep(0.6)
    if pg.is_visible("#modal"): pg.click("#m-acts .primary")

LV_OK = {"easy": lambda d: d <= 2, "mid": lambda d: d <= 3, "hard": lambda d: d >= 3, "all": lambda d: True}

with sync_playwright() as p:
    b = launch(p)
    c, pg = new_page(b)
    dismiss(pg)
    pg.evaluate("__bg.openMode('clue')"); time.sleep(0.3)
    btns = pg.locator("#md-lv [data-lv]")
    check("4 difficulty buttons", btns.count() == 4, str(btns.count()))
    check("不限 selected by default", pg.get_attribute("#md-lv [data-lv=all]", "class") == "on")
    counts = {}
    for lv in ["all", "easy", "mid", "hard"]:
        t = pg.inner_text(f"#md-lv [data-lv={lv}]")
        counts[lv] = int(t.split("・")[-1])
    exp = {lv: sum(1 for x in BRANDS if "tw" in x["rg"] and LV_OK[lv](x.get("d", 3))) for lv in counts}
    check("each button shows its pool size", counts == exp, f"{counts} vs {exp}")
    check("入門 < 一般 < 不限", counts["easy"] < counts["mid"] < counts["all"], str(counts))

    pg.click("#md-lv [data-lv=easy]"); time.sleep(0.3)
    check("入門 selected and remembered", pg.get_attribute("#md-lv [data-lv=easy]", "class") == "on" and pg.evaluate("__bg.prof.lv") == "easy")
    check("hero shows the level", "入門" in pg.inner_text("#md-hero"), pg.inner_text("#md-hero"))
    shot(pg, "L1-mode-easy")
    pg.locator("#theme-grid .tile:not(.locked):not(.thin)").first.click()
    wait_live(pg)
    ds = pg.evaluate("__bg.G.items.map(x => __bg.byId.get(x.b).d || 3)")
    check("theme run (入門) only asks d<=2 brands", len(ds) > 0 and all(d <= 2 for d in ds), str(ds))
    check("game remembers its level", pg.evaluate("__bg.G.lv") == "easy")
    guess(pg, answer_of(pg)); pg.wait_for_selector("#reveal:not([hidden])", timeout=6000)
    sc = pg.evaluate("__bg.G.score")
    check("入門 score is scaled ×0.8 (≤ 800 + combo)", 0 < sc <= 800, str(sc))
    pg.click("#g-quit"); time.sleep(0.4)
    if pg.is_visible("#modal"): pg.click("#m-acts .primary"); time.sleep(0.4)

    # 進階 survival: generated questions stay d>=3
    pg.evaluate("__bg.openMode('clue')"); time.sleep(0.3)
    pg.click("#md-lv [data-lv=hard]"); time.sleep(0.2)
    pg.click("[data-play=surv]")
    seen = []
    for i in range(4):
        wait_live(pg)
        seen.append(pg.evaluate("__bg.byId.get(__bg.G.q.b).d || 3"))
        guess(pg, answer_of(pg)); pg.wait_for_selector("#reveal:not([hidden])", timeout=6000)
        pg.click("#rv-next")
    check("survival (進階) only asks d>=3 brands", all(d >= 3 for d in seen), str(seen))
    for i in range(3):
        wait_live(pg); pg.click("#g-skip"); pg.wait_for_selector("#reveal:not([hidden])", timeout=6000)
        time.sleep(0.3)
        if pg.is_visible("#rv-next"): pg.click("#rv-next")
    pg.wait_for_selector("#s-result.active", timeout=8000); time.sleep(0.5)
    check("result title names the level", "進階" in pg.inner_text("#res-title"), pg.inner_text("#res-title"))
    recs = pg.evaluate("__bg.prof.surv")
    check("survival record kept per level", "tw|clue|hard" in recs and "tw|clue" not in recs, str(recs))
    shot(pg, "L2-result-hard")

    # daily ignores the level
    pg.evaluate("__bg.prof.lv = 'hard'")
    pg.evaluate("__bg.startGame('daily', { mode: 'mix' })"); wait_live(pg)
    check("daily ignores the level", pg.evaluate("__bg.G.lv") == "all")
    pg.click("#g-quit"); time.sleep(0.4)
    if pg.is_visible("#modal"): pg.click("#m-acts .primary")

    # themes with too few brands for a level are dimmed, not hidden
    pg.evaluate("__bg.openMode('sign')"); time.sleep(0.3)
    pg.click("#md-lv [data-lv=hard]"); time.sleep(0.3)
    n_all = pg.locator("#theme-grid .tile").count()
    pg.click("#md-lv [data-lv=all]"); time.sleep(0.3)
    check("theme tiles stay listed in every level", pg.locator("#theme-grid .tile").count() == n_all)
    check("back to 不限", pg.evaluate("__bg.prof.lv") == "all")

    check("no page errors", not errors, str(errors[:3]))
    b.close()
print(f"{sum(results)}/{len(results)} passed")
srv.shutdown()
sys.exit(0 if all(results) else 1)
