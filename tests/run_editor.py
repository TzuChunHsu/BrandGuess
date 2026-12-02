"""Question editor: search Commons for a brand, pick a photo, set the focus point, preview,
add it, add a new brand, export custom.js; then the game uses the exported question first."""
import os, sys, time, re
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness.py"), encoding="utf-8").read())

with sync_playwright() as p:
    b = launch(p)
    c = b.new_context(viewport={"width": 1200, "height": 900})
    c.route(re.compile(r"https://commons\.wikimedia\.org/w/api\.php.*"), commons)
    c.route(re.compile(r"https://upload\.wikimedia\.org/.*"), image)
    pg = c.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(f"{BASE}/editor.html?fb={BASE}")
    pg.wait_for_selector("#blist button")
    check("brand list renders", pg.locator("#blist button").count() == len(BRANDS))
    pg.fill("#bq", "全家"); pg.locator("#blist button").first.click()
    pg.click("#srch-photo"); pg.wait_for_selector(".th button", timeout=8000)
    check("commons thumbnails", pg.locator(".th").count() == 4)
    pg.locator(".th button").nth(1).click(); pg.wait_for_selector("#edit:not([hidden])")
    box = pg.locator("#fimg").bounding_box()
    pg.mouse.click(box["x"] + box["width"] * 0.25, box["y"] + box["height"] * 0.2)
    pg.select_option("#mt", "zoom"); pg.click("#prev"); time.sleep(1.5)
    pg.screenshot(path=str(SHOTS / "30-editor.png"))
    pg.click("#addq")
    # new brand
    pg.click("#newb"); pg.fill("#nb-id", "testbrand"); pg.fill("#nb-n", "測試牌"); pg.fill("#nb-a", "測試, testy")
    pg.locator(".ckb input[value=cvs]").check(); pg.click("#m-acts .primary")
    pg.click("[data-tab=out]")
    out = pg.input_value("#out")
    check("export has question with focus", '"b": "fami"' in out and '"fx": 0.25' in out and '"t": "zoom"' in out, out[-300:])
    check("export has new brand", '"id": "testbrand"' in out)
    js = out
    c.close()
    # put the export in place and check the game prefers it
    path = ROOT / "data" / "custom.js"; orig = path.read_text(encoding="utf-8")
    try:
        path.write_text(js, encoding="utf-8")
        c2, g = new_page(b)
        r = g.evaluate("""async () => {
          const { resolveQ } = await import('./js/questions.js');
          const { byId } = await import('./js/data.js');
          const q = await resolveQ({ b: 'fami', want: 'img' }, Math.random, {});
          return [q.t, q.fx, q.fy, q.img && q.img.u, !!byId.get('testbrand')];
        }""")
        check("game uses curated question first", r[0] == "zoom" and r[1] == 0.25 and "fami-photo-1" in (r[3] or ""), str(r))
        check("custom brand loaded", r[4])
        c2.close()
    finally:
        path.write_text(orig, encoding="utf-8")
    b.close()
bad = [e for e in errors if "ERR_" not in e]
print("errors:", bad[:5]); check("no page errors", not bad)
print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
