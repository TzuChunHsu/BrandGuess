"""Layout: the question area keeps the same size from question to question (photo or text, wrong guesses
piling up) on phones held upright, phones held sideways, tablets and computers; tapping the photo
enlarges it to the whole screen and tapping again shrinks it back; with the phone keyboard open the
photo shrinks to fit but stays on screen above the answer box."""
import os, sys, time
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness.py"), encoding="utf-8").read())

def rect(pg, sel):
    return pg.evaluate(f"(() => {{ const r = document.querySelector('{sel}').getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)] }})()")

with sync_playwright() as p:
    b = launch(p)
    for name, w, h, mob in [("phone", 390, 844, True), ("small phone", 375, 667, True), ("phone sideways", 844, 390, True), ("tablet", 1024, 768, True), ("computer", 1280, 800, False)]:
        c, pg = new_page(b, w, h, mobile=mob)
        time.sleep(0.6)
        if pg.is_visible("#modal"): pg.click("#m-acts .primary")
        pg.evaluate("__bg.startGame('theme', { mode: 'mix', theme: 'all' })")
        sizes, kinds = set(), set()
        for i in range(6):
            wait_live(pg); time.sleep(0.2)
            kinds.add(pg.evaluate("__bg.G.q.ph ? 'photo' : 'text'"))
            sizes.add(tuple(rect(pg, "#stage-wrap")))
            if i == 1:
                for g in ["亂猜", "不知道啦", "麥當勞", "肯德基", "星巴克", "全聯"]: guess(pg, g); time.sleep(0.08)
                sizes.add(tuple(rect(pg, "#stage-wrap")))
            pg.click("#g-skip"); pg.wait_for_selector("#reveal:not([hidden])", timeout=6000); pg.click("#rv-next")
        check(f"{name}: same question-area size every question ({'/'.join(sorted(kinds))})", len(sizes) == 1, str(sizes))
        s = list(sizes)[0]
        form = rect(pg, "#g-form")
        check(f"{name}: answer box fully on screen", form[1] + form[3] <= h + 1, str(form))
        if w > h:
            check(f"{name}: photo on the left, answers on the right", form[0] > s[0] + s[2] - 1, f"stage {s} form {form}")
        # tap to enlarge (a photo game)
        pg.evaluate("__bg.startGame('theme', { mode: 'sign', theme: 'all' })"); wait_live(pg)
        check(f"{name}: photo game keeps the same question-area size", tuple(rect(pg, "#stage-wrap")) == s)
        pg.click("#stage-wrap"); time.sleep(0.3)
        z = rect(pg, "#stage-wrap")
        check(f"{name}: tapping the photo fills the screen", z[2] >= w - 1 and z[3] >= h - 2, str(z))
        if name == "phone": shot(pg, "70-zoom")
        pg.click("#stage-wrap"); time.sleep(0.3)
        check(f"{name}: tapping again shrinks it back", tuple(rect(pg, "#stage-wrap")) == s)
        if name == "phone":
            pg.click("#stage-wrap"); time.sleep(0.2)
            pg.evaluate("__bg.G.qStart -= 1e6"); pg.wait_for_selector("#reveal:not([hidden])", timeout=6000); time.sleep(0.2)
            check("phone: time's up closes the enlarged photo so the answer shows", not pg.evaluate("document.querySelector('#stage-wrap').classList.contains('zoomed')"))
            pg.click("#rv-next"); wait_live(pg)
            # keyboard open (simulated): photo shrinks but stays visible, answer box stays on screen
            pg.evaluate("document.body.classList.add('kb'); document.documentElement.style.setProperty('--vh', '430px')"); time.sleep(0.3)
            k, f = rect(pg, "#stage-wrap"), rect(pg, "#g-form")
            check("phone keyboard open: photo stays on screen above the answer box", k[1] >= 0 and k[3] >= 200 and k[1] + k[3] <= f[1] and f[1] + f[3] <= 430, f"stage {k} form {f}")
            shot(pg, "71-keyboard")
        c.close()
    b.close()

print("errors:", errors)
check("no page errors", not errors, str(errors[:3]))
print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
