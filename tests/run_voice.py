"""Voice answers: the 🎤 button (only where the browser has speech recognition), listening starts on tap,
the language follows the region (and the setting), words heard mid-sentence are checked right away,
a finished sentence that is still wrong counts as one wrong guess, alternatives are tried, listening
stops between questions and restarts by itself, the quit dialog pauses it, permission errors, and
voice answers in an online room. A stand-in SpeechRecognition lets the test "speak"."""
import os, sys, time
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness.py"), encoding="utf-8").read())

FAKE_SR = """(() => {
  class FakeSR {
    constructor() { this.lang = ''; this.continuous = false; this.interimResults = false; this.maxAlternatives = 1; }
    start() {
      window.__srStarts = (window.__srStarts || 0) + 1;
      if (window.__srFlaky) { setTimeout(() => this.onend && this.onend(), 20); return; }
      if (window.__srDeny) { setTimeout(() => { this.onerror && this.onerror({ error: window.__srDeny }); this.onend && this.onend(); }, 10); return; }
      window.__sr = this; setTimeout(() => this.onstart && this.onstart(), 10);
    }
    abort() { if (window.__sr === this) window.__sr = null; setTimeout(() => this.onend && this.onend(), 5); }
    stop() { this.abort(); }
  }
  window.SpeechRecognition = FakeSR; window.webkitSpeechRecognition = FakeSR;
  window.__say = (alts, final) => {
    const r = window.__sr; if (!r) return false;
    const res = Object.assign(alts.map(t => ({ transcript: t, confidence: 0.9 })), { isFinal: !!final });
    r.onresult({ resultIndex: 0, results: [res] }); return true;
  };
  window.__srSilence = () => { const r = window.__sr; if (!r) return; window.__sr = null; r.onend && r.onend(); };
})();"""
NO_SR = "delete window.SpeechRecognition; delete window.webkitSpeechRecognition;"

def dismiss(pg):
    time.sleep(0.6)
    if pg.is_visible("#modal"): pg.click("#m-acts .primary")
def start_sign(pg):
    pg.locator("#mode-grid .mode-card").first.click(); pg.wait_for_selector("#s-mode.active")
    pg.locator("#theme-grid .tile").first.click()
def say(pg, alts, final=False): return pg.evaluate("([a, f]) => window.__say(a, f)", [alts, final])
def listening(pg, t=3000): pg.wait_for_function("window.__sr && document.querySelector('#g-mic').classList.contains('live')", timeout=t)
def stopped(pg, t=3000): pg.wait_for_function("!window.__sr", timeout=t)
def sr(pg): return pg.evaluate("({ lang: __sr.lang, c: __sr.continuous, i: __sr.interimResults, m: __sr.maxAlternatives })")
def focused(pg): return pg.evaluate("document.activeElement === document.querySelector('#g-in')")

with sync_playwright() as p:
    b = launch(p)

    # no speech recognition in this browser → no button
    c0, pg = new_page(b, init=NO_SR)
    dismiss(pg); start_sign(pg); wait_live(pg)
    check("🎤 still shown without speech recognition", pg.is_visible("#g-mic") and pg.evaluate("document.querySelector('#g-mic').classList.contains('na')"))
    pg.click("#g-mic"); time.sleep(0.3)
    check("tapping it says which browser to use", "Chrome" in pg.inner_text("#toast") or "Safari" in pg.inner_text("#toast"), pg.inner_text("#toast"))
    c0.close()

    c, pg = new_page(b, init=FAKE_SR)
    dismiss(pg); start_sign(pg); wait_live(pg)
    check("🎤 button shown in the answer bar", pg.is_visible("#g-mic"))
    check("not listening before the tap", pg.evaluate("!window.__sr"))
    pg.click("#g-mic"); listening(pg)
    s = sr(pg)
    check("Taiwan questions listen in Chinese, continuous, interim, 5 alternatives", s == {"lang": "zh-TW", "c": True, "i": True, "m": 5}, str(s))
    check("placeholder says to speak", "說出品牌名稱" in pg.get_attribute("#g-in", "placeholder"))
    check("keyboard not pulled up while listening", not focused(pg))
    time.sleep(0.3); shot(pg, "60-voice-listening")
    say(pg, ["完全"]); time.sleep(0.15)
    check("words heard so far show in the box", pg.input_value("#g-in") == "完全" and pg.locator("#g-feed .chip").count() == 0)
    say(pg, ["完全不對的答案"], True); time.sleep(0.2)
    check("finished wrong sentence = one wrong guess", pg.locator("#g-feed .chip.x").count() == 1 and "完全不對的答案" in pg.inner_text("#g-feed"))
    ans = answer_of(pg)
    say(pg, [ans[:1]]); time.sleep(0.15)
    check("half a name isn't judged", pg.is_hidden("#reveal") and pg.locator("#g-feed .chip").count() == 1)
    say(pg, [ans]); pg.wait_for_selector("#reveal:not([hidden])", timeout=4000)
    check("right name counts before the sentence ends", "答對了" in pg.inner_text("#rv-head"), pg.inner_text("#rv-head"))
    stopped(pg)
    check("listening stops during the reveal", True)
    shot(pg, "61-voice-correct")
    pg.click("#rv-next"); wait_live(pg); listening(pg)
    check("listening restarts by itself on the next question", not focused(pg))
    ans = answer_of(pg)
    say(pg, ["亂講一通", "還是不對", ans + "便利商店" if len(ans) <= 3 else ans], True); pg.wait_for_selector("#reveal:not([hidden])", timeout=4000)
    check("any of the alternatives can be right", "答對了" in pg.inner_text("#rv-head") and pg.locator("#g-feed .chip").count() == 0)
    pg.click("#rv-next"); wait_live(pg); listening(pg)
    n0 = pg.evaluate("__srStarts")
    pg.evaluate("__srSilence()"); listening(pg)
    check("restarts after the browser stops on silence", pg.evaluate("__srStarts") == n0 + 1)
    # sound-alike characters (none the same) still count by voice
    pg.click("#rv-next") if pg.is_visible("#reveal:not([hidden])") else None
    wait_live(pg); listening(pg)
    alike = pg.evaluate("""(async () => {
      const { PY } = await import('./js/pinyin-map.js');
      const name = __bg.byId.get(__bg.G.q.b).n, groups = PY.split('|').map(p => p.slice(p.indexOf(':') + 1));
      let out = '', changed = 0;
      for (const ch of name) { const g = groups.find(x => x.includes(ch)); const o = g && [...g].find(c => c !== ch && !name.includes(c)); if (o) { out += o; changed++; } else out += ch; }
      return [name, out, changed];
    })()""")
    if alike[2] >= 1 and len(alike[0]) >= 2:
        say(pg, [alike[1]], True); pg.wait_for_selector("#reveal:not([hidden])", timeout=4000)
        check("voice: sound-alike characters count", "答對了" in pg.inner_text("#rv-head"), f"{alike[0]} said as {alike[1]}")
        pg.click("#rv-next"); wait_live(pg); listening(pg)
    # 中文／English switch
    check("language switch shown while voice is on", pg.is_visible("#g-vlang") and "中文" in pg.inner_text("#g-vlang"))
    pg.click("#g-vlang"); listening(pg); time.sleep(0.2)
    check("switch to English restarts listening in English", sr(pg)["lang"] == "en-US" and "English" in pg.inner_text("#g-vlang"), sr(pg)["lang"])
    pg.click("#g-vlang"); listening(pg); time.sleep(0.2)
    check("and back to Chinese", sr(pg)["lang"] == "zh-TW")
    # a hiccup (network) doesn't switch voice off; tapping anywhere resumes
    pg.evaluate("__sr.onerror({ error: 'network' })"); time.sleep(0.3)
    check("network hiccup: voice stays on, asks for a tap", pg.evaluate("document.querySelector('#g-mic').classList.contains('on') && document.querySelector('#g-mic').classList.contains('tap')") and "點一下" in pg.inner_text("#toast"), pg.inner_text("#toast"))
    pg.mouse.click(200, 30); listening(pg)
    check("tap anywhere: listening again", True)
    # coming back to the page (switched apps) after the browser blocked restarts
    pg.evaluate("__sr.onerror({ error: 'not-allowed' })"); time.sleep(0.3)
    check("blocked after switching away: waits for a tap", pg.evaluate("document.querySelector('#g-mic').classList.contains('tap')"))
    pg.evaluate("window.dispatchEvent(new Event('pageshow'))"); listening(pg)
    check("back on the page: listening again by itself", True)
    pg.click("#g-quit"); pg.wait_for_selector("#modal:not([hidden])"); stopped(pg)
    check("quit dialog pauses listening", True)
    pg.click("#m-acts button:not(.primary)"); listening(pg)
    check("listening resumes after 繼續玩", True)
    check("mic opt-in is not stored", pg.evaluate("!('voice' in __bg.prof.set)"))
    pg.click("#g-mic"); stopped(pg); time.sleep(0.2)
    check("tap again turns it off", not pg.evaluate("document.querySelector('#g-mic').classList.contains('on')") and pg.get_attribute("#g-in", "placeholder") == "打出品牌名稱…")
    guess(pg, answer_of(pg)); pg.wait_for_selector("#reveal:not([hidden])", timeout=4000)
    check("typing still works", "答對了" in pg.inner_text("#rv-head"))
    # A legacy setting must not enable the mic. US region: English by default.
    pg.evaluate("__bg.prof.set.voice = true; __bg.saveProf && __bg.saveProf()")
    pg.goto(URL); pg.wait_for_function("window.__bg"); dismiss(pg)
    pg.click("#rg-switch [data-rg=us]"); time.sleep(0.3)
    start_sign(pg); wait_live(pg)
    check("a legacy setting never activates the microphone", pg.evaluate("(window.__srStarts || 0) === 0 && !('voice' in __bg.prof.set)") and pg.get_attribute("#g-mic", "aria-pressed") == "false")
    pg.click("#g-mic"); listening(pg)
    check("US questions listen in English", sr(pg)["lang"] == "en-US", sr(pg)["lang"])
    say(pg, [answer_of(pg)], True); pg.wait_for_selector("#reveal:not([hidden])", timeout=4000)
    pg.evaluate("__bg.prof.set.vzh = true")
    pg.click("#rv-next"); wait_live(pg); listening(pg)
    check("setting switches US questions to Chinese", sr(pg)["lang"] == "zh-TW", sr(pg)["lang"])
    pg.evaluate("__bg.prof.set.vzh = false")
    pg.tap("#g-in"); stopped(pg)
    check("tapping the text box turns the microphone off and focuses the keyboard", focused(pg) and pg.get_attribute("#g-mic", "aria-pressed") == "false")
    pg.click("#g-mic"); listening(pg)
    pg.evaluate("__bg.startGame('theme', { mode: 'sign', theme: 'all' })"); wait_live(pg); stopped(pg)
    check("starting another game also resets mic opt-in", pg.get_attribute("#g-mic", "aria-pressed") == "false")
    pg.click("#rg-switch [data-rg=tw]") if pg.is_visible("#rg-switch") else None
    c.close()

    # microphone permission refused
    c, pg = new_page(b, init=FAKE_SR + "window.__srDeny = 'not-allowed';")
    dismiss(pg); start_sign(pg); wait_live(pg)
    pg.click("#g-mic"); time.sleep(0.4)
    check("permission refused: turns off and explains", not pg.evaluate("document.querySelector('#g-mic').classList.contains('on')") and "麥克風權限" in pg.inner_text("#toast"), pg.inner_text("#toast"))
    pg.evaluate("window.__srDeny = 'service-not-allowed'"); pg.click("#g-mic"); time.sleep(0.4)
    check("dictation off: says how to turn it on", "聽寫" in pg.inner_text("#toast"), pg.inner_text("#toast"))
    pg.evaluate("window.__srDeny = null; window.__srFlaky = true; window.__srStarts = 0"); pg.click("#g-mic"); time.sleep(1.5)
    n = pg.evaluate("__srStarts")
    check("keeps dropping at once: stops retrying and waits for a tap", n == 3 and pg.evaluate("document.querySelector('#g-mic').classList.contains('tap')"), str(n))
    shot(pg, "63-voice-tap-again")
    pg.evaluate("window.__srFlaky = false"); pg.click("#g-mic"); listening(pg)
    check("tap again listens again", pg.evaluate("document.querySelector('#g-mic').classList.contains('on')"))
    c.close()

    # online room: the guest answers by voice
    c1, h = new_page(b, 1280, 760, mobile=False); c2, a = new_page(b, init=FAKE_SR)
    for pg_, name in [(h, "房主"), (a, "阿明")]:
        dismiss(pg_); pg_.click("[data-go=mp]"); pg_.fill("#mp-name", name)
    h.click("#mp-create"); h.wait_for_selector("#s-lobby.active", timeout=10000)
    code = h.inner_text("#lb-code2")
    a.fill("#mp-code", code); a.click("#mp-join"); a.wait_for_selector("#s-lobby.active", timeout=10000)
    h.wait_for_function("document.querySelectorAll('#lb-players .pl').length === 2", timeout=10000)
    h.click("#lb-cfg [data-k=mode] [data-v='sign']"); time.sleep(0.3); h.click("#lb-cfg [data-k=n] [data-v='5']"); time.sleep(0.3)
    h.click("#lb-start")
    a.wait_for_function("(() => { const R = __bg.MP.state.room; return R && R.st === 'play' && R.at && R.end == null && !document.querySelector('#g-send').disabled })()", timeout=30000)
    a.click("#g-mic"); listening(a)
    say(a, ["亂猜一個"], True); time.sleep(0.8)
    feed = h.inner_text("#g-feed")
    check("room: a wrong spoken guess shows in everyone's feed", "亂猜一個" in feed, feed.replace("\n", " | "))
    ansm = a.evaluate("(() => { const R = __bg.MP.state.room; return __bg.byId.get(R.q['n' + R.cur].b).n })()")
    say(a, [ansm]); time.sleep(0.3)
    check("room: the right name counts mid-sentence", a.evaluate("__bg.MP.state.myDone") is True)
    stopped(a)
    check("room: stops listening after answering (chat stays typed)", True)
    h.wait_for_function("/答對了/.test(document.querySelector('#g-feed').textContent)", timeout=8000)
    check("room: host sees the voice answer as correct", True)
    shot(a, "62-voice-room")
    c1.close(); c2.close()
    b.close()

print("errors:", errors)
check("no page errors", not errors, str(errors[:3]))
print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
