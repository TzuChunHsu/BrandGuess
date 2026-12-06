"""A missing or reported photo must not create a text question in a photo-only mode.
Verify mobile focus and IME submission through an actual round transition."""
import os, sys

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness.py"), encoding="utf-8").read())

with sync_playwright() as p:
    browser = launch(p)
    context, page = new_page(browser, init="localStorage.setItem('bg1_howto', '1')")
    report = page.evaluate("""async () => {
      const D = await import('./js/data.js'), Q = await import('./js/questions.js'), I = await import('./js/img.js');
      const pool = D.poolFor('tw', 'sign', 'all');
      const [first, next] = pool.filter(brand => D.photosFor(brand.id, 'tw').length > 0);
      for (const photo of D.photosFor(first.id, 'tw')) I.markBad(photo);
      return await Promise.all(['sign', 'tiles'].map(async type => {
        const q = await Q.resolveQ({ b: first.id, want: type }, D.rng(type), { photoPool: [next] });
        const empty = await Q.resolveQ({ b: first.id, want: type }, D.rng(type), { photoPool: [] });
        const mixed = await Q.resolveQ({ b: first.id, want: type }, D.rng(type));
        return { expected: next.id, b: q?.b, t: q?.t, type, hasPhoto: !!q?.ph, empty, mixedPhoto: !!mixed.ph };
      }));
    }""")
    check("reported photos are replaced with the same photo mode or skipped when exhausted",
          all(r['b'] == r['expected'] and r['t'] == r['type'] and r['hasPhoto'] and
              r['empty'] is None and not r['mixedPhoto'] for r in report), str(report))

    modes = page.evaluate("""async () => {
      const D = await import('./js/data.js'), Q = await import('./js/questions.js');
      const mix = new Set();
      const random = D.rng('active-question-types');
      for (const rg of ['tw', 'us']) {
        for (const b of D.regionBrands(rg)) {
          for (let i = 0; i < 8; i++) mix.add(D.chooseType(b, 'mix', rg, random));
        }
      }
      const b = D.poolFor('tw', 'tiles').find(b => Q.hasUsablePhoto(b.id, 'tw'));
      const legacy = await Q.resolveQ({ b: b.id, want: 'pixel' }, random, { photoPool: [b] });
      return { photo: D.PHOTO_TYPES, mix: [...mix].sort(), legacy: legacy?.t };
    }""")
    check("mixed games use only active modes and an old photo plan resolves as tiles",
          modes == {'photo': ['sign', 'tiles'],
                    'mix': ['clue', 'emoji', 'pal', 'sign', 'slogan', 'tiles'],
                    'legacy': 'tiles'}, str(modes))

    page.evaluate("__bg.startGame('theme', { mode: 'sign', theme: 'all' })")
    wait_live(page)
    has_focus = "document.activeElement === document.querySelector('#g-in')"
    check("mobile does not autofocus the answer field", not page.evaluate(has_focus))
    page.tap("#g-in")
    full_view = page.viewport_size
    page.set_viewport_size({"width": full_view["width"], "height": 250})
    page.wait_for_function("document.body.classList.contains('kb')")
    form = page.locator("#g-form").bounding_box()
    check("the answer field stays above a keyboard that resizes the viewport",
          form['y'] >= 0 and form['y'] + form['height'] <= 250, str(form))
    page.set_viewport_size(full_view)
    page.fill("#g-in", answer_of(page))
    page.dispatch_event("#g-in", "compositionstart")
    page.press("#g-in", "Enter")
    check("Enter during composition does not submit", page.evaluate("__bg.G.live") and page.is_hidden("#reveal"))
    page.dispatch_event("#g-in", "compositionend")
    page.press("#g-in", "Enter")
    page.wait_for_selector("#reveal:not([hidden])")
    check("the next Enter submits the composed answer", "答對了" in page.inner_text("#rv-head"))
    check("reveal locks submission while keeping the mobile input editable and focused",
          page.is_disabled("#g-send") and page.is_editable("#g-in") and page.evaluate(has_focus))
    page.tap("#rv-next")
    wait_live(page)
    check("input focus and submission recover for the next round",
          page.evaluate(has_focus) and page.is_enabled("#g-send"))
    page.evaluate("document.querySelector('#g-in').blur()")
    page.click("#g-skip")
    page.wait_for_selector("#reveal:not([hidden])")
    page.tap("#rv-next")
    wait_live(page)
    check("next question leaves a manually dismissed keyboard closed", not page.evaluate(has_focus))
    context.close()

    context, page = new_page(browser, init="localStorage.setItem('bg1_howto', '1')")
    page.route("**/img/tw/**", lambda route: route.fulfill(status=404, body=""))
    page.evaluate("__bg.startGame('theme', { mode: 'sign', theme: 'all' })")
    page.wait_for_selector("#s-home.active", timeout=25000)
    check("a round with all image URLs unavailable exits without a text question",
          page.evaluate("__bg.G === null") and not page.locator("#stage.t-clue").count())
    context.close()
    browser.close()

check("no page errors", not [e for e in errors if "Failed to load resource" not in e], str(errors[:3]))
print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
