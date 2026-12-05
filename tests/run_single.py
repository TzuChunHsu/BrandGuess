"""Single player: home with region switch and mode cards, every mode (storefront photos with the sign text erased,
tiles, pixel, palette, slogan, emoji, clue, mix), wrong / close / correct answers, hints, skip,
reveal (original photo fades in) + credits, results with stars, collection, unlocks, daily challenge per
region with share grid and leaderboard, survival, sprint, settings and easy-mode suggestions."""
import os, sys, time, re
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness.py"), encoding="utf-8").read())

def dismiss(pg):
    time.sleep(0.6)
    if pg.is_visible("#modal"): pg.click("#m-acts .primary")

def play_one(pg, answer=True, wrong=None):
    wait_live(pg)
    if wrong: guess(pg, wrong); time.sleep(0.15)
    if answer: guess(pg, answer_of(pg))
    else: pg.click("#g-skip")
    pg.wait_for_selector("#reveal:not([hidden])", timeout=6000)

with sync_playwright() as p:
    b = launch(p)
    c, pg = new_page(b)
    dismiss(pg)
    shot(pg, "01-home")
    cards = pg.locator("#mode-grid .mode-card").count()
    check("8 mode cards", cards == 8, str(cards))
    soon = pg.locator("#mode-grid .mode-card.soon").count()
    check("all TW modes playable (have photos)", soon == 0, str(soon))
    # sign mode, all themes
    pg.locator("#mode-grid .mode-card").first.click(); pg.wait_for_selector("#s-mode.active")
    shot(pg, "02-mode-sign")
    pg.locator("#theme-grid .tile").first.click()
    for i in range(10):
        wait_live(pg)
        q = pg.evaluate("__bg.G.q")
        if i == 0:
            check("sign question uses a local photo", q.get("ph") and q["ph"]["u"].startswith("img/tw/"), str(q.get("ph", {}).get("u")))
            check("question shows the text-erased photo", (q["ph"].get("q") or "").endswith("-q.jpg") and pg.evaluate("document.querySelector('#stage .pic').getAttribute('src')") == q["ph"]["q"], str(q["ph"].get("q")))
            box = pg.locator("#stage .pbox").bounding_box(); wrap = pg.locator("#stage-wrap").bounding_box()
            check("photo fits its space (no letterbox bars)", abs(box["width"] / box["height"] - q["ph"]["w"] / q["ph"]["h"]) < 0.03 and box["width"] <= wrap["width"] + 1 and box["height"] <= wrap["height"] + 1, f'{box} {wrap}')
            time.sleep(0.2); shot(pg, "03-sign-start")
            time.sleep(6); shot(pg, "04-sign-6s")
        if i == 1:
            guess(pg, "完全不對的答案"); time.sleep(0.2)
            check("wrong guess shows struck chip", pg.locator(".chip.x").count() == 1)
        if i == 2:
            pg.click("#g-hintbtn"); time.sleep(0.15); pg.click("#g-hintbtn"); time.sleep(0.2)
            check("two hints shown", pg.evaluate("__bg.G.hints") == 2)
        if i == 9: pg.click("#g-skip")
        else: guess(pg, answer_of(pg))
        pg.wait_for_selector("#reveal:not([hidden])", timeout=6000)
        if i == 0:
            time.sleep(1.2); shot(pg, "05-sign-reveal")
            time.sleep(1.2)
            check("original photo fades in on reveal", pg.evaluate("getComputedStyle(document.querySelector('#stage .orig')).opacity") == "1")
            credit = pg.locator("#rv-credit")
            photo = q["ph"]
            check("photo credit shown",
                  photo["a"] in credit.inner_text() and photo["l"] in credit.inner_text()
                  and credit.locator("a").get_attribute("href") == photo["d"],
                  credit.inner_text())
        pg.click("#rv-next")
    pg.wait_for_selector("#s-result.active", timeout=8000); time.sleep(1.3)
    shot(pg, "06-result")
    check("result: 9 correct", "答對 9 / 10" in pg.inner_text("#res-stats"), pg.inner_text("#res-stats"))
    check("2 stars for 9/10", pg.locator("#res-stars span:not(.off)").count() == 2)
    stats = FF.get_at(["bg", "stats"]) or {}
    check("stats bumped to db", sum(int(v.get("n", 0)) for v in stats.values()) == 10)
    # every other mode: one question each
    for mode in ["tiles", "pixel", "pal", "slogan", "emoji", "clue", "mix"]:
        pg.click("#res-home") if pg.is_visible("#res-home") else None
        pg.evaluate(f"__bg.startGame('theme', {{ mode: '{mode}', theme: 'all' }})")
        wait_live(pg); time.sleep(4 if mode in ("tiles", "pixel") else 2.5)
        shot(pg, f"10-mode-{mode}")
        t = pg.evaluate("__bg.G.q.t")
        check(f"{mode} mode question type", t == mode or mode == "mix", t)
        guess(pg, answer_of(pg)); pg.wait_for_selector("#reveal:not([hidden])", timeout=6000)
        if mode == "emoji":
            check("emoji reveal explains the pun", pg.inner_text("#rv-fact").startswith("🧩"), pg.inner_text("#rv-fact"))
            want_e = pg.evaluate("(() => { const b = __bg.byId.get(__bg.G.q.b); return b.e })()")
            check("emoji card shows the puzzle for the region", want_e in pg.inner_text("#rv-fact"), want_e)
        if mode == "tiles": time.sleep(0.8); shot(pg, "11-tiles-reveal")
        pg.evaluate("__bg.G && (__bg.G.items.length = __bg.G.i + 1)"); pg.click("#rv-next")
        pg.wait_for_selector("#s-result.active", timeout=8000)
    # phone with the keyboard open: the photo shrinks to the space left, no black bars
    pg.set_viewport_size({"width": 390, "height": 440}); pg.evaluate("window.dispatchEvent(new Event('resize'))")
    pg.evaluate("__bg.startGame('theme', { mode: 'sign', theme: 'all' })"); wait_live(pg); time.sleep(1.5)
    shot(pg, "12-keyboard-open")
    box = pg.locator("#stage .pbox").bounding_box(); wrap = pg.locator("#stage-wrap").bounding_box(); ph = pg.evaluate("__bg.G.q.ph")
    check("keyboard-open photo keeps its shape inside the stage", abs(box["width"] / box["height"] - ph["w"] / ph["h"]) < 0.03 and box["height"] <= wrap["height"] + 1 and box["height"] > 80, f'{box} {wrap}')
    pg.click("#g-quit"); time.sleep(0.2); pg.click("#m-acts .primary"); time.sleep(0.4)
    pg.set_viewport_size({"width": 390, "height": 844})
    # US region
    pg.click("#res-again") if False else None
    pg.goto(URL); pg.wait_for_function("window.__bg"); pg.click("#rg-switch [data-rg=us]"); time.sleep(0.3)
    shot(pg, "12-home-us")
    pg.locator("#mode-grid .mode-card").first.click(); pg.locator("#theme-grid .tile").first.click()
    wait_live(pg)
    q = pg.evaluate("__bg.G.q")
    check("US sign photo from img/us", q["ph"]["u"].startswith("img/us/"), q["ph"]["u"])
    bid = q["b"]; rgs = pg.evaluate(f"__bg.byId.get('{bid}').rg")
    check("US game only uses US brands", "us" in rgs, str(rgs))
    en = pg.evaluate(f"__bg.byId.get('{bid}').en || __bg.byId.get('{bid}').n")
    guess(pg, en); pg.wait_for_selector("#reveal:not([hidden])")
    time.sleep(1); shot(pg, "13-us-reveal")
    nm = pg.evaluate(f"__bg.byId.get('{bid}').n")
    want = nm if not re.search(r"[\u4e00-\u9fff]", nm) else en
    check("US reveal shows English name", pg.inner_text("#rv-name").strip().lower() == want.lower() and not re.search(r"[\u4e00-\u9fff]", pg.inner_text("#rv-name")), pg.inner_text("#rv-name"))
    pg.click("#g-quit"); time.sleep(0.2); pg.click("#m-acts .primary"); time.sleep(0.5)
    # US emoji puzzles use the English version (no Chinese puns)
    pg.evaluate("__bg.startGame('theme', { mode: 'emoji', theme: 'all' })"); wait_live(pg); time.sleep(0.4)
    eu = pg.evaluate("(() => { const b = __bg.byId.get(__bg.G.q.b); return 'eu' in b ? b.eu : b.e })()")
    check("US emoji card shows the US puzzle", pg.inner_text("#stage .emo").strip() == eu and eu != "", f'{pg.inner_text("#stage .emo")} vs {eu}')
    pg.click("#g-quit"); time.sleep(0.2); pg.click("#m-acts .primary"); time.sleep(0.5)
    # daily US
    pg.evaluate("__bg.MP && 0"); pg.goto(URL); pg.wait_for_function("window.__bg")
    pg.click("#daily-card")
    for i in range(5):
        wait_live(pg)
        if i < 4: guess(pg, answer_of(pg))
        else: pg.evaluate("__bg.G.qStart -= 60000")
        pg.wait_for_selector("#reveal:not([hidden])", timeout=8000); pg.click("#rv-next")
    pg.wait_for_selector("#res-board li", timeout=8000); time.sleep(0.8)
    shot(pg, "14-daily-us")
    grid = pg.inner_text("#res-grid")
    check("daily grid 4 green + 1 red", grid.count("🟩") == 4 and grid.count("🟥") == 1, grid)
    keys = list((FF.get_at(["bg", "board"]) or {}).keys())
    check("daily board keyed by region", any("_us_" in k for k in keys), str(keys))
    pg.click("#res-again")
    check("US daily done, TW daily still open", "done" in pg.get_attribute("#daily-card", "class"))
    pg.click("#rg-switch [data-rg=tw]")
    check("TW daily card separate", "done" not in (pg.get_attribute("#daily-card", "class") or ""))
    # survival & sprint in a mode
    pg.evaluate("__bg.openMode('emoji')"); pg.click("[data-play=surv]")
    play_one(pg); pg.click("#rv-next")
    for k in range(3): play_one(pg, answer=False); pg.click("#rv-next")
    pg.wait_for_selector("#s-result.active", timeout=8000)
    check("survival ends after 3 lives", "撐了 1 題" in pg.inner_text("#res-stars"), pg.inner_text("#res-stars"))
    pg.click("#res-home"); pg.wait_for_selector("#s-mode.active")
    check("survival record on mode page", "1 題" in pg.inner_text("#md-surv"), pg.inner_text("#md-surv"))
    pg.click("[data-play=sprint]")
    play_one(pg); pg.click("#rv-next")
    wait_live(pg); pg.evaluate("__bg.G.endAt = performance.now() + 1600")
    pg.wait_for_selector("#s-result.active", timeout=10000)
    check("sprint result", "60 秒答對 1 題" in pg.inner_text("#res-stars"), pg.inner_text("#res-stars"))
    # unlocks are per region
    pg.evaluate("__bg.prof.stars = {'tw|sign|all': 3, 'tw|pal|all': 3}; localStorage.setItem('bg1_prof', JSON.stringify(__bg.prof))")
    pg.evaluate("location.reload()"); pg.wait_for_function("window.__bg")
    pg.evaluate("__bg.openMode('sign')"); time.sleep(0.3)
    check("TW themes unlocked with 6 stars", pg.locator("#theme-grid .tile.new").count() >= 2, str(pg.locator("#theme-grid .tile.new").count()))
    shot(pg, "15-themes-unlocked")
    # easy mode
    pg.click("[data-back]"); pg.click("[data-go=set]"); pg.click("[data-sw=easy]"); pg.click("#m-acts .primary")
    pg.evaluate("__bg.startGame('theme', { mode: 'clue', theme: 'all' })"); wait_live(pg)
    pg.fill("#g-in", answer_of(pg)[:2]); pg.dispatch_event("#g-in", "input"); time.sleep(0.2)
    check("easy mode suggestions appear", pg.locator("#g-sugg button").count() >= 1)
    c.close(); b.close()
bad = [e for e in errors if "ERR_" not in e]
print("errors:", bad[:10])
check("no page errors", not bad, str(bad[:3]))
print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
