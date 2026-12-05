"""Shared test setup: the fake Firebase server (also serves the game), a mocked Wikimedia Commons
API with generated images, and a Chrome launcher.

    exec(open('tests/harness.py').read())   # from another test script
"""
import io, json, os, pathlib, re, subprocess, sys, time, urllib.parse
from playwright.sync_api import sync_playwright
KIT = pathlib.Path(__file__).resolve().parent
ROOT = KIT.parent
sys.path.insert(0, str(KIT))
import fake_firebase as FF
from PIL import Image, ImageDraw, ImageFont

BRANDS = json.loads(subprocess.check_output(["node", "--input-type=module", "-e",
    "import {BRANDS} from '" + str(ROOT / "data/brands.js") + "'; console.log(JSON.stringify(BRANDS))"]))
BY = {b["id"]: b for b in BRANDS}
srv = FF.start(str(ROOT))
BASE = f"http://127.0.0.1:{srv.server_address[1]}"
URL = f"{BASE}/index.html?fb={BASE}"
errors, COMMONS = [], {"calls": 0, "empty": set()}

def norm(s): return re.sub(r"[\W_]+", "", (s or "").lower())
def brand_for(q):
    nq = norm(q); best = None
    for b in BRANDS:
        for k in [b.get("en"), b["n"]]:
            if k and norm(k) and norm(k) in nq and (best is None or len(norm(k)) > best[1]): best = (b, len(norm(k)))
    return best[0] if best else None

def commons(route):
    COMMONS["calls"] += 1
    qs = urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query)
    q = qs.get("gsrsearch", [""])[0]; b = brand_for(q); pages = []
    if b and b["id"] not in COMMONS["empty"]:
        logo = "filetype:drawing" in q
        for i in range(2 if logo else 4):
            name = f'{b.get("en") or b["n"]} {"logo" if logo else "store Taipei"} {i}.{"svg" if logo else "jpg"}'
            pages.append({"pageid": hash(name) & 0xffff, "ns": 6, "title": "File:" + name, "index": i + 1, "imageinfo": [{
                "thumburl": f'https://upload.wikimedia.org/mock/{b["id"]}-{"logo" if logo else "photo"}-{i}.png',
                "thumbwidth": 640 if logo else 960, "thumbheight": 320 if logo else 640, "width": 2000, "height": 1000 if logo else 1333,
                "url": "https://upload.wikimedia.org/x", "descriptionurl": "https://commons.wikimedia.org/wiki/File:" + name.replace(" ", "_"),
                "mime": "image/svg+xml" if logo else "image/jpeg",
                "extmetadata": {"Artist": {"value": '<a href="//x">Tester ' + str(i) + '</a>'}, "LicenseShortName": {"value": "CC BY-SA 4.0"}}}]})
    route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps({"batchcomplete": True, "query": {"pages": pages}} if pages else {"batchcomplete": True}))

FONT = None
for f in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"]:
    if os.path.exists(f): FONT = ImageFont.truetype(f, 72); break
IMG_CACHE = {}
def image(route):
    m = re.search(r"/mock/([^/]+)-(photo|logo)-(\d)\.png", route.request.url)
    if not m: return route.fulfill(status=404, body="")
    key = m.groups()
    if key not in IMG_CACHE:
        bid, kind, i = key; b = BY.get(bid, {"n": bid})
        cols = [c[0] for c in b.get("c", [])] or ["#336699", "#FFCC00"]
        w, h = (640, 320) if kind == "logo" else (960, 640)
        im = Image.new("RGBA" if kind == "logo" else "RGB", (w, h), (0, 0, 0, 0) if kind == "logo" else "#556677")
        d = ImageDraw.Draw(im)
        if kind == "photo":
            for k, c in enumerate(cols): d.rectangle([0, k * h // len(cols) // 3, w, (k + 1) * h // len(cols) // 3], fill=c)
            d.rectangle([60, h // 2, w - 60, h - 40], fill="#222")
        d.text((40, 30 if kind == "photo" else 110), (b.get("en") or bid)[:18], fill=cols[0] if kind == "logo" else "#FFFFFF", font=FONT)
        bio = io.BytesIO(); im.save(bio, "PNG"); IMG_CACHE[key] = bio.getvalue()
    route.fulfill(status=200, content_type="image/png", body=IMG_CACHE[key], headers={"Access-Control-Allow-Origin": "*"})

def new_page(b, w=390, h=844, url=URL, mobile=True, init=None):
    c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=mobile, has_touch=mobile)
    if init: c.add_init_script(init)
    c.route(re.compile(r"https://commons\.wikimedia\.org/w/api\.php.*"), commons)
    c.route(re.compile(r"https://upload\.wikimedia\.org/.*"), image)
    pg = c.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "favicon" not in m.text else None)
    pg.goto(url)
    pg.wait_for_function("window.__bg")
    return c, pg

def launch(p):
    return p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])

results = []
def check(name, ok, info=""):
    results.append(ok); print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info else "")); sys.stdout.flush()

SHOTS = KIT / "shots"; SHOTS.mkdir(exist_ok=True)
def shot(pg, name): pg.screenshot(path=str(SHOTS / (name + ".png")))

def answer_of(pg): return pg.evaluate("__bg.byId.get(__bg.G.q.b).n")
def wait_live(pg, t=20000): pg.wait_for_function("__bg.G && __bg.G.live", timeout=t)
def guess(pg, text):
    pg.fill("#g-in", text); pg.click("#g-send")
