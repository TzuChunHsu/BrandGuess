"""Question editor: pick a brand, load a storefront photo, drag boxes over the sign text (colour is
sampled from around the box), set the focus point, preview, add, add a new brand, export
custom.js; then the game picks up the exported photo and brand."""
import os, sys, time, re, json
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness.py"), encoding="utf-8").read())
first = json.loads(subprocess.check_output(["node", "--input-type=module", "-e",
    "import {PHOTOS} from '" + str(ROOT / "data/photos.js") + "'; console.log(JSON.stringify(PHOTOS[0]))"]))
with sync_playwright() as p:
    b = launch(p)
    c = b.new_context(viewport={"width": 1200, "height": 900})
    pg = c.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(f"{BASE}/editor.html?fb={BASE}")
    pg.wait_for_selector("#blist button")
    check("brand list renders", pg.locator("#blist button").count() == len(BRANDS))
    pg.fill("#bq", "全家"); pg.locator("#blist button").first.click()
    pg.fill("#mu", first["u"]); pg.fill("#ma", "我"); pg.fill("#ml", "CC0"); pg.click("#mload")
    pg.wait_for_selector("#edit:not([hidden])"); pg.wait_for_function("document.querySelector('#fimg').naturalWidth > 0")
    time.sleep(1.2)                                      # smooth scroll into view finishes first
    box = pg.locator("#fimg").bounding_box()
    pg.mouse.move(box["x"] + box["width"] * 0.2, box["y"] + box["height"] * 0.1); pg.mouse.down()
    pg.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.2, steps=5); pg.mouse.up()
    check("drag adds a mask with sampled colour", pg.locator("#mlayer i").count() == 1 and re.match(r"#[0-9a-f]{6}", pg.evaluate("document.querySelector('#mlayer i').style.background") or "") is None and "rgb" in pg.evaluate("document.querySelector('#mlayer i').style.background"))
    pg.click("#tool [data-t=focus]"); pg.mouse.click(box["x"] + box["width"] * 0.3, box["y"] + box["height"] * 0.15)
    pg.click("#prev"); time.sleep(1.5)
    pg.screenshot(path=str(SHOTS / "30-editor.png"))
    pg.click("#addq")
    pg.click("#newb"); pg.fill("#nb-id", "testbrand"); pg.fill("#nb-n", "測試牌"); pg.fill("#nb-a", "測試, testy")
    pg.locator(".nb-th[value=cvs]").check(); pg.click("#m-acts .primary")
    pg.click(".tabs [data-tab=out]")
    out = pg.input_value("#out")
    check("export has the photo with mask and focus", '"b": "fami"' in out and '"m": [' in out and '"fx": 0.3' in out, out[-400:])
    check("export has new brand", '"id": "testbrand"' in out)
    c.close()
    path = ROOT / "data" / "custom.js"; orig = path.read_text(encoding="utf-8")
    try:
        path.write_text(out, encoding="utf-8")
        c2, g = new_page(b)
        r = g.evaluate("""async () => {
          const d = await import('./js/data.js');
          return [d.photosFor('fami', 'tw').some(p => p.a === '我' && p.m.length === 1), !!d.byId.get('testbrand')];
        }""")
        check("game reads custom photo", r[0], str(r))
        check("custom brand loaded", r[1])
        c2.close()
    finally:
        path.write_text(orig, encoding="utf-8")
    b.close()
bad = [e for e in errors if "ERR_" not in e]
print("errors:", bad[:5]); check("no page errors", not bad)
print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
