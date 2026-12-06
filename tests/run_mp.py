"""Online battle with three players on the stand-in database: create a room, join by code and by
invite link, host settings, synced countdown, chat-feed guesses (wrong ones public, close ones
private, chat after a correct answer can't leak it), scoring (speed, fastest bonus) that agrees on
every device, reveal + ranking, podium + awards, play again, big-screen mode, host hand-over."""
import os, sys, time
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness.py"), encoding="utf-8").read())

def room(pg): return pg.evaluate("__bg.MP.state.room")
def cur_answer(pg): return pg.evaluate("(() => { const R = __bg.MP.state.room; const q = R.q['n' + R.cur]; return __bg.byId.get(q.b).n })()")
def cur_q(pg): return pg.evaluate("(() => { const R = __bg.MP.state.room; return R.q['n' + R.cur] })()")
def wait_q_live(pg, idx):
    pg.wait_for_function(f"(() => {{ const R = __bg.MP.state.room; return R && R.st === 'play' && +R.cur === {idx} && R.at && R.end == null && !document.querySelector('#g-send').disabled }})()", timeout=30000)

with sync_playwright() as p:
    b = launch(p)
    c1, h = new_page(b, 1280, 760, mobile=False); c2, a = new_page(b)
    for pg, name in [(h, "房主"), (a, "阿明")]:
        time.sleep(0.6)
        if pg.is_visible("#modal"): pg.click("#m-acts .primary")   # first-visit how-to
        pg.click("[data-go=mp]"); pg.fill("#mp-name", name)
    h.click("#mp-create"); h.wait_for_selector("#s-lobby.active", timeout=10000)
    code = h.inner_text("#lb-code2")
    check("room code shown", len(code) == 4, code)
    a.fill("#mp-code", code); a.click("#mp-join"); a.wait_for_selector("#s-lobby.active", timeout=10000)
    c3, z = new_page(b, url=f"{URL}&room={code}")
    z.wait_for_selector("#s-mp.active"); z.fill("#mp-name", "小華"); z.click("#mp-join"); z.wait_for_selector("#s-lobby.active", timeout=10000)
    h.wait_for_function("document.querySelectorAll('#lb-players .pl').length === 3", timeout=10000)
    check("3 players in lobby", True)
    check("guest sees host settings, no start button", a.is_hidden("#lb-start") and "題" in a.inner_text("#lb-cfg"))
    with FF.LOCK:
        cfg_mode = ["bg", "rooms", code, "cfg", "mode"]
        FF.set_at(cfg_mode, "pixel")
        FF.notify(cfg_mode)
    h.wait_for_selector("#lb-cfg [data-k=mode] [data-v='tiles'].on")
    a.wait_for_function("/九宮格/.test(document.querySelector('#lb-cfg').textContent)")
    check("legacy room selects tiles and retired mode is absent",
          h.locator("#lb-cfg [data-k=mode] [data-v='pixel']").count() == 0)
    h.click("#lb-cfg [data-k=mode] [data-v='sign']"); time.sleep(0.4)
    h.click("#lb-cfg [data-k=n] [data-v='5']"); time.sleep(0.3); h.click("#lb-cfg [data-k=t] [data-v='10']")
    a.wait_for_function("/5 題/.test(document.querySelector('#lb-cfg').textContent) && /招牌猜猜/.test(document.querySelector('#lb-cfg').textContent)", timeout=8000)
    h.click("#lb-cfg [data-k=lv] [data-v='hard']"); time.sleep(0.3)
    a.wait_for_function("/進階/.test(document.querySelector('#lb-cfg').textContent)", timeout=8000)
    check("guest sees the host's difficulty", "進階" in a.inner_text("#lb-cfg"))
    h.click("#lb-cfg [data-k=lv] [data-v='all']"); time.sleep(0.3)
    a.wait_for_function("!/進階/.test(document.querySelector('#lb-cfg').textContent)", timeout=8000)
    check("settings sync to guests", True)
    shot(a, "20-lobby")
    photo_brands = h.evaluate("""async () => Object.fromEntries((await import('./js/data.js')).photos
      .filter(p => p.rg === 'tw').flatMap(p => [p.u, p.q].filter(Boolean).map(u => [new URL(u, location.href).pathname, p.b])))""")
    blocked = []
    def fail_first_photo_brand(route):
        brand = photo_brands.get(urllib.parse.urlparse(route.request.url).path)
        if brand and not blocked: blocked.append(brand)
        if blocked and brand == blocked[0]: route.abort()
        else: route.continue_()
    h.route("**/img/tw/**", fail_first_photo_brand)
    h.click("#lb-start")
    for i in range(5):
        for pg in (h, a, z): wait_q_live(pg, i)
        ans = cur_answer(h)
        if i == 0:
            q0 = cur_q(h)
            check("room plays masked storefront photos", q0["t"] == "sign" and q0["ph"]["u"].startswith("img/tw/") and q0["ph"]["q"].endswith("-q.jpg"), str(q0.get("ph", {}).get("u")))
            check("missing photos in a photo-only room select a replacement shared by all players",
                  blocked == [room(h)["plan"][0]["b"]] and q0["b"] != blocked[0] and cur_q(a) == q0 and cur_q(z) == q0,
                  str(blocked))
            h.unroute("**/img/tw/**", fail_first_photo_brand)
            time.sleep(3); shot(a, "21-mp-q")
        # host right fast; A wrong then close-ish then right; Z: wrong then nothing
        guess(h, ans); time.sleep(0.4)
        guess(a, "亂猜一個"); time.sleep(0.3)
        guess(z, "不知道"); time.sleep(0.3)
        guess(a, ans); time.sleep(0.3)
        if i == 0:
            guess(h, "答案是" + ans); time.sleep(0.3)
            leaked = any(ans in (e.get("x") or "") for e in (room(h).get("f", {}).get("n0", {}) or {}).values())
            check("chat can't leak the answer", not leaked)
            guess(h, "好簡單"); time.sleep(0.5)
            feed = z.inner_text("#g-feed")
            check("feed shows wrong guesses + correct marks + chat", "亂猜一個" in feed and "答對了" in feed and "好簡單" in feed, feed.replace("\n", " | "))
            shot(z, "22-mp-feed")
        z.wait_for_function(f"(() => {{ const R = __bg.MP.state.room; return R.r && R.r['n{i}'] }})()", timeout=20000)
        z.wait_for_selector("#reveal:not([hidden])", timeout=5000)
        if i == 0:
            time.sleep(0.9); shot(a, "23-mp-reveal")
            r0 = room(h)["r"]["n0"]
            ids = {pid: room(h)["p"][pid]["n"] for pid in room(h)["p"]}
            byname = {ids[k]: v for k, v in r0.items()}
            check("fastest bonus to host", byname["房主"]["f"] == 1 and byname["房主"]["p"] > byname["阿明"]["p"], str(byname))
            check("no answer = 0 points", byname["小華"]["p"] == 0)
    for pg in (h, a, z): pg.wait_for_selector("#s-mpend.active", timeout=30000)
    time.sleep(2.2)
    shot(h, "24-podium")
    sc = [pg.evaluate("Object.values(__bg.MP.state.room.p).map(p => p.n + ':' + p.s).sort().join(',')") for pg in (h, a, z)]
    check("scores agree on every device", sc[0] == sc[1] == sc[2], sc[0])
    R = room(h); ps = sorted(R["p"].values(), key=lambda p: -p["s"])
    check("ranking: host > A > Z", [p["n"] for p in ps] == ["房主", "阿明", "小華"], str([(p['n'], p['s']) for p in ps]))
    check("host correct 5, fastest 5", ps[0]["c"] == 5 and ps[0]["fs"] == 5 and ps[0]["bk"] == 5)
    aw = h.inner_text("#awards")
    check("awards include speed + funniest answer", "閃電手" in aw and "最離譜答案" in aw, aw.replace("\n", " | "))
    check("guest can't restart", a.is_disabled("#pd-again"))
    # play again → lobby, then big-screen mode with host handing over
    h.click("#pd-again")
    for pg in (h, a, z): pg.wait_for_selector("#s-lobby.active", timeout=10000)
    check("play again returns everyone to lobby", True)
    h.click("#lb-cfg [data-k=tv] [data-v='true']"); time.sleep(0.4)
    h.click("#lb-start")
    a.wait_for_function("__bg.MP.state.room && __bg.MP.state.room.st === 'play'", timeout=10000)
    h.wait_for_function("document.body.classList.contains('tv')", timeout=10000)
    for pg in (a, z): wait_q_live(pg, 0)
    time.sleep(2.5); shot(h, "25-tv")
    check("tv device has no input", h.is_hidden("#g-form"))
    ans = cur_answer(a); guess(a, ans); guess(z, ans)
    a.wait_for_function("__bg.MP.state.room.end != null", timeout=8000)
    check("question ends early when all players answered", True)
    # host drops out: the earliest remaining player takes over
    h.evaluate("__bg.MP.state.timers.forEach(clearInterval); __bg.MP.state.sub.close(); __bg.MP.state.on = false")
    pid_h = h.evaluate("localStorage.getItem('bg1_pid')").strip('"')
    with FF.LOCK:
        FF.set_at(["bg", "rooms", code, "p", pid_h, "hb"], 1); FF.notify(["bg", "rooms", code, "p", pid_h, "hb"])
    a.wait_for_function("__bg.MP.state.room.host !== " + repr(pid_h) , timeout=15000)
    check("host hand-over", True)
    a.wait_for_function("+__bg.MP.state.room.cur >= 1", timeout=20000)
    check("game continues after hand-over", True)
    c1.close(); c2.close(); c3.close(); b.close()
bad = [e for e in errors if "ERR_" not in e]
print("errors:", bad[:8])
check("no page errors", not bad)
print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
