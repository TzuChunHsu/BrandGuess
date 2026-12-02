"""Photo pipeline for 眼熟能詳 (runs in GitHub Actions, which can reach Wikimedia Commons).

phase "candidates": search Commons for each brand's storefront photos, save metadata and
                    contact sheets (numbered thumbnails) so a person can pick the good ones.
phase "select":     download the picked photos at 960px, run OCR (EasyOCR) to find text boxes,
                    and draw review composites with the text painted over in the sign's colour.
Results go to pipeline/out/ and are committed back to this branch.
"""
import io, json, os, re, sys, time, unicodedata
import requests
from PIL import Image, ImageDraw, ImageFont

UA = {'User-Agent': 'BrandGuessGame/1.0 (https://github.com/TzuChunHsu/BrandGuess; hello@codegi.org) python-requests'}
API = 'https://commons.wikimedia.org/w/api.php'
OUT = 'pipeline/out'
REQ = json.load(open('pipeline/request.json', encoding='utf-8'))


def font(size):
    for f in ['/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def norm(s):
    s = unicodedata.normalize('NFKC', str(s or '')).lower()
    s = ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')
    return re.sub(r'[\W_]+', '', s)


def api(params):
    params = dict(params, action='query', format='json', formatversion='2')
    for i in range(5):
        try:
            r = requests.get(API, params=params, headers=UA, timeout=40)
            if r.status_code == 200:
                return r.json()
        except Exception as e:
            print('api error', e)
        time.sleep(4 * (i + 1))
    return {}


def get(url):
    for i in range(5):
        try:
            r = requests.get(url, headers=UA, timeout=60)
            if r.status_code == 200:
                return r.content
            print('get', r.status_code, url)
        except Exception as e:
            print('get error', e)
        time.sleep(4 * (i + 1))
    return None


def strip(s):
    s = re.sub(r'<[^>]*>', ' ', str(s or ''))
    return re.sub(r'\s+', ' ', s.replace('&nbsp;', ' ').replace('&amp;', '&')).strip()


BAD = re.compile(r'發票|收據|證明聯|禮券|商品券|便當|飯糰|飲料|機器人|價格|標籤|冰箱|廁所|貼紙|菜單|receipt|voucher|sticker|price|toilet|robot|logo|wordmark|\bmap\b|地圖|diagram|chart|receipt|發票|收據|ticket|coupon|screenshot|icon|stamp|郵票|banknote|\bflag\b|menu|菜單|interior|inside|店內|product|packag|bottle|\bcups?\b|\bbags?\b|uniform|\bcards?\b|truck|lorry|\bvan\b|\bbus\b|\btrains?\b|aircraft|airplane|\bcars?\b|vehicle|crowd|people|protest|parade|festival|concert|selfie|portrait|meeting|ceremony|press conference', re.I)


def candidates():
    os.makedirs(OUT + '/cand', exist_ok=True)
    os.makedirs(OUT + '/sheets', exist_ok=True)
    per = REQ.get('per', 6)
    rows = []
    for b in REQ['brands']:
        kws = [norm(k) for k in b['kw'] if len(norm(k)) >= 2]
        seen, picked = set(), []
        for q in b['queries']:
            j = api({'generator': 'search', 'gsrnamespace': '6', 'gsrlimit': '50', 'gsrsearch': q + ' filetype:bitmap',
                     'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': '330',
                     'iiextmetadatafilter': 'Artist|LicenseShortName|Categories|DateTimeOriginal'})
            pages = sorted(j.get('query', {}).get('pages', []), key=lambda p: p.get('index', 0))
            for p in pages:
                t = p.get('title', '')
                if t in seen:
                    continue
                seen.add(t)
                ii = (p.get('imageinfo') or [{}])[0]
                if not ii.get('thumburl') or not re.search(r'jpeg|png', ii.get('mime', '')):
                    continue
                w, h = ii.get('width', 0), ii.get('height', 0)
                if w < 800 or h < 500 or not (0.65 <= w / max(h, 1) <= 2.1):
                    continue
                em = ii.get('extmetadata', {})
                cats = strip((em.get('Categories') or {}).get('value'))
                if BAD.search(t):
                    continue
                hay = norm(t) + ' ' + norm(cats)
                if not any(k in hay for k in kws):
                    continue
                lic = strip((em.get('LicenseShortName') or {}).get('value'))
                if re.search(r'\bNC\b|ND\b|non-free|fair use', lic, re.I):
                    continue
                picked.append({'title': t, 'thumb': ii['thumburl'], 'w': w, 'h': h, 'mime': ii.get('mime'),
                               'artist': strip((em.get('Artist') or {}).get('value'))[:100], 'license': lic,
                               'desc': ii.get('descriptionurl', ''), 'date': strip((em.get('DateTimeOriginal') or {}).get('value'))[:20]})
                if len(picked) >= per:
                    break
            if len(picked) >= per:
                break
            time.sleep(0.4)
        for i, c in enumerate(picked):
            c['i'] = i
        json.dump(picked, open(f"{OUT}/cand/{b['id']}.json", 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        rows.append((b, picked))
        print(b['id'], len(picked))
    # contact sheets: N brands per sheet, one row each, numbered thumbnails
    TW, TH, LW = 220, 165, 150
    n = REQ.get('sheet', 5)
    f1, f2 = font(22), font(30)
    index = {}
    for s in range(0, len(rows), n):
        chunk = rows[s:s + n]
        sheet = Image.new('RGB', (LW + per * (TW + 6), len(chunk) * (TH + 10)), '#FFFFFF')
        d = ImageDraw.Draw(sheet)
        for r, (b, picked) in enumerate(chunk):
            y = r * (TH + 10)
            d.text((6, y + 10), b['id'], fill='#000', font=f1)
            d.text((6, y + 44), b.get('label', '')[:8], fill='#444', font=f1)
            d.text((6, y + 80), f"{len(picked)} 張", fill='#888', font=f1)
            for i, c in enumerate(picked):
                raw = get(c['thumb'])
                if not raw:
                    continue
                try:
                    im = Image.open(io.BytesIO(raw)).convert('RGB')
                except Exception:
                    continue
                im.thumbnail((TW, TH))
                x = LW + i * (TW + 6)
                d.rectangle([x, y, x + TW, y + TH], fill='#222')
                sheet.paste(im, (x + (TW - im.width) // 2, y + (TH - im.height) // 2))
                d.rectangle([x, y, x + 34, y + 36], fill='#FFD400')
                d.text((x + 8, y + 1), str(i), fill='#000', font=f2)
                time.sleep(0.15)
        name = f"sheet_{s // n:02d}.jpg"
        sheet.save(f"{OUT}/sheets/{name}", quality=82)
        index[name] = [b['id'] for b, _ in chunk]
    json.dump(index, open(f"{OUT}/sheets/index.json", 'w'), indent=1)


def median_color(px, w, h, box):
    import numpy as np
    x0, y0, x1, y1 = box
    bh = max(4, y1 - y0)
    ring = max(3, int(bh * 0.22))
    X0, Y0, X1, Y1 = max(0, x0 - ring), max(0, y0 - ring), min(w, x1 + ring), min(h, y1 + ring)
    region = px[Y0:Y1, X0:X1].reshape(-1, 3)
    inner = px[max(0, y0):min(h, y1), max(0, x0):min(w, x1)].reshape(-1, 3)
    # pixels in the ring = region minus inner (approximate by taking the four edge strips)
    strips = [px[Y0:max(Y0 + 1, y0), X0:X1], px[min(h - 1, y1):Y1, X0:X1], px[Y0:Y1, X0:max(X0 + 1, x0)], px[Y0:Y1, min(w - 1, x1):X1]]
    ringpx = np.concatenate([s.reshape(-1, 3) for s in strips if s.size]) if any(s.size for s in strips) else region
    return tuple(int(v) for v in np.median(ringpx, axis=0))


def select():
    import numpy as np
    os.makedirs(OUT + '/full', exist_ok=True)
    os.makedirs(OUT + '/comp', exist_ok=True)
    readers = {}

    def reader(langs):
        k = ','.join(langs)
        if k not in readers:
            import easyocr
            readers[k] = easyocr.Reader(langs, gpu=False, verbose=False)
        return readers[k]

    done = []
    for p in REQ['picks']:
        key = p['key']
        j = api({'titles': p['title'], 'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': '960',
                 'iiextmetadatafilter': 'Artist|LicenseShortName|LicenseUrl'})
        pg = (j.get('query', {}).get('pages') or [{}])[0]
        ii = (pg.get('imageinfo') or [{}])[0]
        url = ii.get('thumburl') or ii.get('url')
        raw = get(url) if url else None
        if not raw:
            print('MISSING', key, p['title'])
            continue
        im = Image.open(io.BytesIO(raw)).convert('RGB')
        if im.width > 960:
            im = im.resize((960, round(im.height * 960 / im.width)), Image.LANCZOS)
        path = f"{OUT}/full/{key}.jpg"
        im.save(path, quality=86)
        em = ii.get('extmetadata', {})
        boxes = []
        try:
            res = reader(['ch_tra', 'en'] if p.get('rg') == 'tw' else ['en']).readtext(path, text_threshold=0.6, low_text=0.35)
            for pts, text, conf in res:
                xs, ys = [q[0] for q in pts], [q[1] for q in pts]
                if conf < 0.15:
                    continue
                boxes.append([int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys)), text, round(float(conf), 2)])
        except Exception as e:
            print('ocr fail', key, e)
        meta = {'key': key, 'id': p['id'], 'rg': p.get('rg'), 'title': p['title'], 'w': im.width, 'h': im.height,
                'artist': strip((em.get('Artist') or {}).get('value'))[:100], 'license': strip((em.get('LicenseShortName') or {}).get('value')),
                'desc': ii.get('descriptionurl', ''), 'boxes': boxes}
        json.dump(meta, open(f"{OUT}/full/{key}.json", 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        done.append(meta)
        print(key, len(boxes))
    # review composites: 4 per image, OCR boxes painted with the surrounding colour + numbered outlines + 10% grid
    fnt, fsm = font(26), font(16)
    for s in range(0, len(done), 4):
        comp = Image.new('RGB', (1300, 1000), '#FFFFFF')
        d = ImageDraw.Draw(comp)
        for k, m in enumerate(done[s:s + 4]):
            im = Image.open(f"{OUT}/full/{m['key']}.jpg").convert('RGB')
            px = np.asarray(im)
            dr = ImageDraw.Draw(im)
            for bi, b in enumerate(m['boxes']):
                x0, y0, x1, y1 = b[:4]
                pad = max(2, int((y1 - y0) * 0.12))
                box = (max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad))
                c = median_color(px, im.width, im.height, box)
                dr.rectangle(box, fill=c)
            for bi, b in enumerate(m['boxes']):
                dr.rectangle(b[:4], outline='#FF0000', width=2)
                dr.text((b[0] + 2, b[1] + 1), str(bi), fill='#FF0000', font=fnt)
            for g in range(1, 10):
                dr.line([(im.width * g // 10, 0), (im.width * g // 10, im.height)], fill=(0, 255, 255), width=1)
                dr.line([(0, im.height * g // 10), (im.width, im.height * g // 10)], fill=(0, 255, 255), width=1)
            im.thumbnail((640, 460))
            x, y = (k % 2) * 655, (k // 2) * 500
            comp.paste(im, (x, y + 30))
            d.text((x, y), m['key'], fill='#000', font=fnt)
        comp.save(f"{OUT}/comp/comp_{s // 4:02d}.jpg", quality=85)
        json.dump([m['key'] for m in done[s:s + 4]], open(f"{OUT}/comp/comp_{s // 4:02d}.json", 'w'))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    {'candidates': candidates, 'select': select}[REQ['phase']]()
    print('done')
