"""Photo pipeline for 眼熟能詳 (runs in GitHub Actions, which can reach Wikimedia Commons).

phase "candidates": search Commons for each brand's storefront photos, save metadata and
                    contact sheets (numbered thumbnails) so a person can pick the good ones.
phase "select":     download the picked photos at 960px, run OCR (EasyOCR) to find text boxes,
                    and draw review composites with the text painted over in the sign's colour.
                    A pick with "src": "file" reads a photo already in this branch (pipeline/user*/)
                    instead of downloading it.
Results go to pipeline/out/ and are committed back to this branch.
"""
import io, json, os, re, sys, time, unicodedata
import requests
from PIL import Image, ImageDraw, ImageFont

UA = {'User-Agent': 'BrandGuessGame/1.0 (https://github.com/TzuChunHsu/BrandGuess; hello@codegi.org) python-requests'}
API = 'https://commons.wikimedia.org/w/api.php'
OUT = 'pipeline/out'
REQ = json.load(open('pipeline/request.json', encoding='utf-8'))
# Optional isolated candidate output so new search batches do not overwrite previous reviews.
if REQ.get('phase') in ('candidates', 'cand2') and REQ.get('output_batch'):
    batch = REQ['output_batch']
    if not re.fullmatch(r'[A-Za-z0-9_-]+', batch):
        raise ValueError('Invalid output_batch')
    OUT = os.path.join(OUT, batch)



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


T0 = time.time()


def get(url, tries=5):
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=60)
            if r.status_code == 200:
                return r.content
            print('get', r.status_code, url)
            if r.status_code in (404, 403, 410):
                return None
        except Exception as e:
            print('get error', e)
        if i + 1 < tries:
            time.sleep(4 * (i + 1))
    return None


def strip(s):
    s = re.sub(r'<[^>]*>', ' ', str(s or ''))
    return re.sub(r'\s+', ' ', s.replace('&nbsp;', ' ').replace('&amp;', '&')).strip()


BAD = re.compile(r'發票|收據|證明聯|禮券|商品券|便當|飯糰|飲料|機器人|價格|標籤|冰箱|廁所|貼紙|菜單|receipt|voucher|sticker|price|toilet|robot|logo|wordmark|\bmap\b|地圖|diagram|chart|receipt|發票|收據|ticket|coupon|screenshot|icon|stamp|郵票|banknote|\bflag\b|menu|菜單|interior|inside|店內|product|packag|bottle|\bcups?\b|\bbags?\b|uniform|\bcards?\b|truck|lorry|\bvan\b|\bbus\b|\btrains?\b|aircraft|airplane|\bcars?\b|vehicle|crowd|people|protest|parade|festival|concert|selfie|portrait|meeting|ceremony|press conference', re.I)


OV = 'https://api.openverse.org/v1/images/'


def openverse(q, kws, seen, want):
    """Openverse：CC 授權照片的搜尋引擎（Flickr 等）。只要可商用、可改作的授權（CC0／PDM／BY／BY-SA）"""
    out = []
    for i in range(4):
        try:
            r = requests.get(OV, params={'q': q, 'license_type': 'commercial,modification', 'page_size': 40,
                                         'mature': 'false', 'size': 'large,medium'}, headers=UA, timeout=40)
            if r.status_code == 429:
                print('openverse 429, wait', flush=True); time.sleep(20 * (i + 1)); continue
            if r.status_code != 200:
                print('openverse', r.status_code, q); return out
            res = r.json().get('results', [])
            break
        except Exception as e:
            print('openverse error', e); time.sleep(5)
    else:
        return out
    for x in res:
        t = x.get('title') or ''
        key = 'ov:' + x['id']
        if key in seen or (x.get('foreign_landing_url') or '') in seen:
            continue
        seen.add(key)
        tags = ' '.join(tg.get('name', '') for tg in (x.get('tags') or []))
        if BAD.search(t) or BAD.search(tags):
            continue
        hay = norm(t) + ' ' + norm(tags)
        if not any(k in hay for k in kws):
            continue
        w, h = x.get('width') or 0, x.get('height') or 0
        if w and h and (w < 800 or not (0.65 <= w / max(h, 1) <= 2.1)):
            continue
        lic = x.get('license', '')
        if lic not in ('by', 'by-sa', 'cc0', 'pdm'):
            continue
        src = (x.get('source') or x.get('provider') or '').lower()
        if 'wikimedia' in src:                # Commons 已經直接搜過了
            continue
        url = x.get('url') or ''
        thumb = re.sub(r'_[a-z]\.jpg$', '.jpg', url).replace('.jpg', '_n.jpg') if 'staticflickr.com' in url else (x.get('thumbnail') or url)
        lname = {'cc0': 'CC0', 'pdm': 'Public domain'}.get(lic, f"CC {lic.upper()} {x.get('license_version') or ''}".strip())
        out.append({'title': t[:120], 'src': 'ov', 'ovid': x['id'], 'thumb': thumb, 'url': url,
                    'w': w, 'h': h, 'artist': (x.get('creator') or '')[:100], 'license': lname,
                    'desc': x.get('foreign_landing_url') or '', 'provider': x.get('source') or x.get('provider') or ''})
        if len(out) >= want:
            break
    return out


def candidates():
    os.makedirs(OUT + '/cand', exist_ok=True)
    os.makedirs(OUT + '/sheets', exist_ok=True)
    per = REQ.get('per', 6)
    tot = per + REQ.get('ovper', 0)
    rows = []
    for b in REQ['brands']:
        kws = [norm(k) for k in b['kw'] if len(norm(k)) >= 2]
        seen, picked = set(REQ.get('exclude', [])), []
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
        for q in (b.get('ov', []) if time.time() - T0 < REQ.get('ovbudget', 80) * 60 else []):   # 再到 Openverse 找（Flickr 等）
            if len(picked) >= per + REQ.get('ovper', 4):
                break
            picked += openverse(q, kws, seen, per + REQ.get('ovper', 4) - len(picked))
            time.sleep(1.2)
        for i, c in enumerate(picked):
            c['i'] = i
        json.dump(picked, open(f"{OUT}/cand/{b['id']}.json", 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        rows.append((b, picked))
        print(b['id'], len(picked), sum(1 for c in picked if c.get('src') == 'ov'), int(time.time() - T0), flush=True)
    # contact sheets: N brands per sheet, one row each, numbered thumbnails
    TW, TH, LW = 220, 165, 150
    n = REQ.get('sheet', 5)
    f1, f2 = font(22), font(30)
    index = {}
    for s in range(0, len(rows), n):
        chunk = rows[s:s + n]
        sheet = Image.new('RGB', (LW + tot * (TW + 6), len(chunk) * (TH + 10)), '#FFFFFF')
        d = ImageDraw.Draw(sheet)
        for r, (b, picked) in enumerate(chunk):
            y = r * (TH + 10)
            d.text((6, y + 10), b['id'], fill='#000', font=f1)
            d.text((6, y + 44), b.get('label', '')[:8], fill='#444', font=f1)
            d.text((6, y + 80), f"{len(picked)} 張", fill='#888', font=f1)
            for i, c in enumerate(picked):
                if time.time() - T0 > REQ.get('budget', 150) * 60:
                    break
                raw = get(c['thumb'], tries=2)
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
                d.rectangle([x, y, x + 34, y + 36], fill='#FFD400' if c.get('src') != 'ov' else '#7CFFB0')
                d.text((x + 8, y + 1), str(i), fill='#000', font=f2)
                time.sleep(0.15)
        name = f"sheet_{s // n:02d}.jpg"
        sheet.save(f"{OUT}/sheets/{name}", quality=82)
        index[name] = [b['id'] for b, _ in chunk]
    json.dump(index, open(f"{OUT}/sheets/index.json", 'w'), indent=1)


STORE = re.compile(r'店|門市|分店|分行|加油站|門口|外觀|招牌|街|路|store|shop|branch|outlet|restaurant|storefront|location|station|cafe|café|bank|pharmacy|market|mart|facade|façade|entrance|exterior|building', re.I)
TWRE = re.compile(r'taiwan|taipei|kaohsiung|taichung|tainan|taoyuan|hsinchu|keelung|chiayi|changhua|yilan|hualien|taitung|pingtung|miaoli|nantou|yunlin|penghu|kinmen|新北|台北|臺北|台中|臺中|台南|臺南|高雄|桃園|新竹|基隆|嘉義|彰化|宜蘭|花蓮|台東|臺東|屏東|苗栗|南投|雲林|澎湖|金門|台灣|臺灣|區|市|縣', re.I)
FOREIGN = re.compile(r'hong kong|\bHK\b|香港|kowloon|九龍|macau|澳門|japan|日本|tokyo|osaka|kyoto|東京|大阪|京都|prefecture|\bchina\b|中國|中国|shanghai|beijing|shenzhen|guangzhou|上海|北京|深圳|广州|廣州|singapore|malaysia|kuala lumpur|philippines|manila|thailand|bangkok|korea|seoul|vietnam|australia|canada|united kingdom|london|indonesia|jakarta', re.I)
USRE = re.compile(r'united states|\busa\b|\bu\.s\.|alabama|alaska|arizona|arkansas|california|colorado|connecticut|delaware|florida|georgia \(u|georgia$|hawaii|idaho|illinois|indiana|iowa|kansas|kentucky|louisiana|maine|maryland|massachusetts|michigan|minnesota|mississippi|missouri|montana|nebraska|nevada|new hampshire|new jersey|new mexico|new york|north carolina|north dakota|ohio|oklahoma|oregon|pennsylvania|rhode island|south carolina|south dakota|tennessee|texas|utah|vermont|virginia|washington|wisconsin|wyoming|\bd\.c\.|chicago|los angeles|san francisco|seattle|boston|houston|dallas|atlanta|miami|philadelphia|manhattan|brooklyn|queens', re.I)
BADCAT = re.compile(r'logo|products?\b|packag|vehicles?|trucks?|vans?\b|aircraft|receipts?|uniforms?|advertis|people|employees|interiors?|menus?|food\b|drinks?\b|beverages?|cups?\b|bottles?|cans?\b|cards?\b|tickets?|maps?\b|documents?|charts?|screenshots?|icons?|history|ships?|trains?|buses|mascot|events?|sponsor', re.I)


def cand2():
    """類別＋關鍵字搜尋 Commons，再用文字辨識排序：招牌上讀得到品牌名、字越大越前面"""
    import numpy as np
    os.makedirs(OUT + '/cand', exist_ok=True)
    os.makedirs(OUT + '/sheets', exist_ok=True)
    shard, nsh = int(os.environ.get('SHARD', '0')), int(os.environ.get('NSHARD', '1'))
    brands = [b for i, b in enumerate(REQ['brands']) if i % nsh == shard]
    budget = REQ.get('budget', 150) * 60
    NOCR, KEEP = REQ.get('nocr', 22), REQ.get('keep', 10)
    excl = set(REQ.get('exclude', []))
    readers = {}

    def reader(langs):
        k = ','.join(langs)
        if k not in readers:
            import easyocr
            readers[k] = easyocr.Reader(langs, gpu=False, verbose=False)
        return readers[k]

    def info(titles):
        out = {}
        for s in range(0, len(titles), 50):
            j = api({'titles': '|'.join(titles[s:s + 50]), 'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': '960',
                     'iiextmetadatafilter': 'Artist|LicenseShortName|Categories|ImageDescription'})
            for p in j.get('query', {}).get('pages', []):
                if p.get('imageinfo'):
                    out[p['title']] = p['imageinfo'][0]
            time.sleep(0.3)
        return out

    def kwmatch(text, kws):
        t = norm(text)
        if len(t) < 2:
            return 0
        best = 0
        for k in kws:
            if len(k) < 2:
                continue
            if len(k) <= 3 and not re.search(r'[\u3400-\u9fff]', k):
                if t == k:
                    return 1.0
                continue
            if k in t or (len(t) >= 3 and t in k):
                return 1.0
            if re.search(r'[㐀-鿿]', k):
                ks = set(k)
                best = max(best, len(ks & set(t)) / len(ks) if len(ks) >= 2 else 0)
            else:
                import difflib
                best = max(best, difflib.SequenceMatcher(None, k, t).ratio() if abs(len(k) - len(t)) <= 3 else 0)
        return best if best >= 0.66 else 0

    rows = []
    for bn, b in enumerate(brands):
        if time.time() - T0 > budget:
            print('budget', b['id']); break
        kws = [norm(k) for k in b['kw'] if len(norm(k)) >= 2]
        CJK = re.compile(r'[\u3400-\u9fff]')
        longk = [k for k in kws if len(k) >= 4 or CJK.search(k)]
        shortk = [str(k).lower() for k in b['kw'] if not CJK.search(str(k)) and len(norm(k)) < 4 and len(norm(k)) >= 2]

        def has_kw(text):
            n_ = norm(text)
            if any(k in n_ for k in longk):
                return True
            lo = str(text).lower()
            return any(re.search(r'(?<![a-z0-9])' + re.escape(k) + r'(?![a-z0-9])', lo) for k in shortk)
        rg = b['rg']
        # 1. 類別：搜尋類別名稱，再往下找子類別（最多 3 層）
        cats, seenc = [], set()
        for q in (b.get('cats') or []) + b['queries'][:3]:
            if q.startswith('Category:'):
                hits = [q]
            else:
                j = api({'list': 'search', 'srnamespace': '14', 'srlimit': '12', 'srsearch': q})
                hits = [x['title'] for x in j.get('query', {}).get('search', [])]
            for t in hits:
                if t in seenc or not has_kw(t) or BADCAT.search(t):
                    continue
                seenc.add(t); cats.append((t, 0))
        files, fsrc = [], {}
        qi = 0
        while qi < len(cats) and qi < 45 and len(files) < 900:
            c, dep = cats[qi]; qi += 1
            cont = {}
            for _ in range(3):
                j = api(dict({'list': 'categorymembers', 'cmtitle': c, 'cmtype': 'file|subcat', 'cmlimit': '500'}, **cont))
                for m in j.get('query', {}).get('categorymembers', []):
                    t = m['title']
                    if m.get('ns') == 14:
                        if dep < 3 and t not in seenc and not BADCAT.search(t):
                            seenc.add(t); cats.append((t, dep + 1))
                    elif t not in fsrc and t not in excl:
                        fsrc[t] = 'cat'; files.append(t)
                cont = j.get('continue') or {}
                if not cont:
                    break
            time.sleep(0.2)
        # 2. 檔名搜尋
        for q in b['queries']:
            j = api({'list': 'search', 'srnamespace': '6', 'srlimit': '50', 'srsearch': q + ' filetype:bitmap'})
            for x in j.get('query', {}).get('search', []):
                t = x['title']
                if t not in fsrc and t not in excl:
                    fsrc[t] = 'search'; files.append(t)
            time.sleep(0.3)
        # 3. 篩選（大小、比例、授權、地區）＋排序
        pool = []
        if len(files) > 700:
            files = [f for f in files if STORE.search(f)] + [f for f in files if not STORE.search(f)]
            files = files[:700]
        ii_all = info(files)
        for t in files:
            ii = ii_all.get(t)
            if not ii or not ii.get('thumburl') or not re.search(r'jpeg|png', ii.get('mime', '')):
                continue
            w, h = ii.get('width', 0), ii.get('height', 0)
            if w < 900 or h < 600 or not (0.62 <= w / max(h, 1) <= 2.2):
                continue
            em = ii.get('extmetadata', {})
            catsm = strip((em.get('Categories') or {}).get('value'))
            desc = strip((em.get('ImageDescription') or {}).get('value'))[:300]
            if BAD.search(t) or re.search(r'logo|receipt|menu|interior|inside|product|packag', catsm, re.I):
                continue
            if fsrc[t] == 'search' and not has_kw(t + ' | ' + catsm + ' | ' + desc):
                continue
            lic = strip((em.get('LicenseShortName') or {}).get('value'))
            if not re.search(r'CC BY|CC-BY|CC0|public domain|PD|attribution', lic, re.I) or re.search(r'\bNC\b|\bND\b|non-free|fair use', lic, re.I):
                continue
            place = t + ' ' + catsm + ' ' + desc
            if rg == 'tw' and not TWRE.search(place) and not re.search(r'[一-鿿]', t):
                continue
            if rg == 'tw' and FOREIGN.search(place) and not re.search(r'taiwan|taipei|台灣|臺灣|台北|臺北', place, re.I):
                continue
            if rg == 'us' and not USRE.search(place):
                continue
            sc = (2 if STORE.search(t + ' ' + catsm) else 0) + (1 if fsrc[t] == 'cat' else 0) + (1 if has_kw(t) else 0)
            pool.append({'title': t, 'thumb': ii['thumburl'], 'w': w, 'h': h,
                         'artist': strip((em.get('Artist') or {}).get('value'))[:100], 'license': lic,
                         'desc': ii.get('descriptionurl', ''), 'pre': sc})
        pool.sort(key=lambda c: -c['pre'])
        # 4. 文字辨識：品牌名讀得到、字越大越好
        langs = ['ch_tra', 'en'] if rg == 'tw' else ['en']
        scored = []
        for c in pool[:NOCR]:
            if time.time() - T0 > budget:
                break
            raw = get(c['thumb'], tries=2)
            if not raw:
                continue
            try:
                im = Image.open(io.BytesIO(raw)).convert('RGB')
            except Exception:
                continue
            W, H = im.size
            o = im.resize((720, round(H * 720 / W))) if W > 720 else im
            o.save('/tmp/c2.jpg', quality=90)
            try:
                res = reader(langs).readtext('/tmp/c2.jpg', text_threshold=0.6, low_text=0.35)
            except Exception as e:
                print('ocr fail', e); res = []
            ow, oh = o.size
            boxes, mh = [], 0.0
            for pts, text, conf in res:
                if conf < 0.2:
                    continue
                xs, ys = [q[0] / ow for q in pts], [q[1] / oh for q in pts]
                bx = [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)]
                m = kwmatch(text, kws)
                boxes.append(bx + [text, round(float(conf), 2), round(m, 2)])
                if m:
                    mh = max(mh, bx[3] - bx[1])
            c['ocr'] = boxes
            c['mh'] = round(mh, 3)
            c['score'] = (10 + 100 * mh if mh else 0) + c['pre']
            sm = im.copy(); sm.thumbnail((240, 180))
            c['_im'] = sm
            scored.append(c)
            time.sleep(0.1)
        scored.sort(key=lambda c: -c['score'])
        keep = scored[:KEEP]
        for i, c in enumerate(keep):
            c['i'] = i
        json.dump([{k: v for k, v in c.items() if k != '_im'} for c in keep], open(f"{OUT}/cand/{b['id']}.json", 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        rows.append((b, keep))
        print(bn, b['id'], 'cats', len(seenc), 'files', len(files), 'pool', len(pool), 'ocr', len(scored), 'matched', sum(1 for c in scored if c['mh']), int(time.time() - T0), flush=True)
    TW_, TH_, LW = 240, 180, 150
    f1, f2 = font(22), font(26)
    index = {}
    n = 5
    for s in range(0, len(rows), n):
        chunk = rows[s:s + n]
        sheet = Image.new('RGB', (LW + KEEP * (TW_ + 6), len(chunk) * (TH_ + 10)), '#FFFFFF')
        d = ImageDraw.Draw(sheet)
        for r, (b, keep) in enumerate(chunk):
            y = r * (TH_ + 10)
            d.text((6, y + 10), b['id'], fill='#000', font=f1)
            d.text((6, y + 44), b.get('label', '')[:7], fill='#444', font=f1)
            d.text((6, y + 80), f"{len(keep)} 張", fill='#888', font=f1)
            for i, c in enumerate(keep):
                im = c['_im']
                x = LW + i * (TW_ + 6)
                d.rectangle([x, y, x + TW_, y + TH_], fill='#222')
                sheet.paste(im, (x + (TW_ - im.width) // 2, y + (TH_ - im.height) // 2))
                lab = f"{i}" + (f" {int(c['mh'] * 100)}%" if c['mh'] else '')
                d.rectangle([x, y, x + 20 + 15 * len(lab), y + 32], fill='#7CFF7C' if c['mh'] else '#FFD400')
                d.text((x + 5, y + 1), lab, fill='#000', font=f2)
        name = f"sheet_{shard}_{s // n:02d}.jpg"
        sheet.save(f"{OUT}/sheets/{name}", quality=80)
        index[name] = [b['id'] for b, _ in chunk]
    json.dump(index, open(f"{OUT}/sheets/index_{shard}.json", 'w'), indent=1)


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
    MAXW = REQ.get('maxw', 1600)

    def fetch(p):
        """回傳 (圖, 作者, 授權, 來源頁)。Commons 拿 1920 寬的縮圖，Openverse 拿原圖，file 讀分支裡的檔案"""
        if p.get('src') == 'file':
            from PIL import ImageOps
            try:
                im = Image.open(p['path'])
                im.load()
            except Exception:
                import subprocess
                subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', p['path'], '/tmp/conv.png'], check=True)
                im = Image.open('/tmp/conv.png')
            im = ImageOps.exif_transpose(im)
            if im.mode in ('RGBA', 'LA', 'P'):
                im = im.convert('RGBA')
                bg = Image.new('RGB', im.size, '#FFFFFF')
                bg.paste(im, mask=im.split()[-1])
                im = bg
            return im.convert('RGB'), p.get('artist', ''), p.get('license', ''), p.get('desc', '')
        if p.get('src') == 'ov':
            raw = get(p['url'])
            return (Image.open(io.BytesIO(raw)).convert('RGB') if raw else None), p.get('artist', ''), p.get('license', ''), p.get('desc', '')
        j = api({'titles': p['title'], 'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': '1920',
                 'iiextmetadatafilter': 'Artist|LicenseShortName|LicenseUrl'})
        pg = (j.get('query', {}).get('pages') or [{}])[0]
        ii = (pg.get('imageinfo') or [{}])[0]
        url = ii.get('thumburl') or ii.get('url')
        raw = get(url) if url else None
        em = ii.get('extmetadata', {})
        return ((Image.open(io.BytesIO(raw)).convert('RGB') if raw else None),
                strip((em.get('Artist') or {}).get('value'))[:100], strip((em.get('LicenseShortName') or {}).get('value')), ii.get('descriptionurl', ''))

    shard, nsh = int(os.environ.get('SHARD', '0')), int(os.environ.get('NSHARD', '1'))
    for pi, p in enumerate(REQ.get('picks', [])):
        if pi % nsh != shard:
            continue
        key = p['key']
        try:
            im, artist, lic, desc = fetch(p)
        except Exception as e:
            print('fetch fail', key, e); im = None
        if im is None:
            print('MISSING', key, p.get('title'))
            continue
        if im.width > MAXW:
            im = im.resize((MAXW, round(im.height * MAXW / im.width)), Image.LANCZOS)
        path = f"{OUT}/full/{key}.jpg"
        im.save(path, quality=90)
        sm = im.resize((960, round(im.height * 960 / im.width)), Image.LANCZOS) if im.width > 960 else im
        sc = im.width / sm.width
        sm.save('/tmp/ocr.jpg', quality=90)
        boxes = []
        try:
            res = reader(['ch_tra', 'en'] if p.get('rg') == 'tw' else ['en']).readtext('/tmp/ocr.jpg', text_threshold=0.6, low_text=0.35)
            for pts, text, conf in res:
                xs, ys = [q[0] * sc for q in pts], [q[1] * sc for q in pts]
                if conf < 0.15:
                    continue
                boxes.append([int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys)), text, round(float(conf), 2)])
        except Exception as e:
            print('ocr fail', key, e)
        meta = {'key': key, 'id': p['id'], 'rg': p.get('rg'), 'title': p.get('title', ''), 'w': im.width, 'h': im.height,
                'artist': artist, 'license': lic, 'desc': desc, 'boxes': boxes, 'src': p.get('src', 'commons')}
        json.dump(meta, open(f"{OUT}/full/{key}.json", 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        done.append(meta)
        print(key, len(boxes))
    for key in REQ.get('hires', []):
        mp = f"{OUT}/full/{key}.json"
        if not os.path.exists(mp):
            print('no meta', key); continue
        m = json.load(open(mp, encoding='utf-8'))
        if m.get('hires'):
            continue
        try:
            im, *_ = fetch({'title': m['title']})
        except Exception as e:
            print('hires fail', key, e); continue
        if im is None:
            print('hires missing', key); continue
        if im.width > MAXW:
            im = im.resize((MAXW, round(im.height * MAXW / im.width)), Image.LANCZOS)
        if abs(im.height / im.width - m['h'] / m['w']) > 0.01:
            print('aspect changed, skip', key); continue
        sc = im.width / m['w']
        m['boxes'] = [[round(b[0] * sc), round(b[1] * sc), round(b[2] * sc), round(b[3] * sc)] + b[4:] for b in m['boxes']]
        m['w'], m['h'], m['hires'] = im.width, im.height, 1
        im.save(f"{OUT}/full/{key}.jpg", quality=90)
        json.dump(m, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('hires', key, im.width)
        time.sleep(0.3)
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
        comp.save(f"{OUT}/comp/comp_{os.environ.get('SHARD', '0')}_{s // 4:02d}.jpg", quality=85)
        json.dump([m['key'] for m in done[s:s + 4]], open(f"{OUT}/comp/comp_{os.environ.get('SHARD', '0')}_{s // 4:02d}.json", 'w'))


def lama():
    """LaMa 抹字（Actions 的 CPU 比較多）。mode "var"：做 H／R 兩種變體給人挑；mode "build"：照 mask-review 做出最後的照片"""
    import subprocess, shutil
    if REQ.get('mode', 'var') == 'var':
        subprocess.run([sys.executable, '-u', 'pipeline/lama/var.py'], check=True)
        return
    shard, nsh = int(os.environ.get('SHARD', '0')), int(os.environ.get('NSHARD', '1'))
    keys = [k for i, k in enumerate(REQ['keys']) if i % nsh == shard]
    if not keys:
        return
    os.makedirs('pipeline/lama/data', exist_ok=True)
    subprocess.run([sys.executable, '-u', 'pipeline/lama/tools/build-photos.py', 'pipeline/out', 'pipeline/lama/tools/mask-review.json', *keys], check=True)
    B = OUT + '/build'
    os.makedirs(B + '/shots', exist_ok=True)
    shutil.copy('pipeline/lama/data/photos.js', f'{B}/photos_{shard}.js')
    for rg in os.listdir('pipeline/lama/img'):
        os.makedirs(f'{B}/img/{rg}', exist_ok=True)
        for f in os.listdir(f'pipeline/lama/img/{rg}'):
            shutil.copy(f'pipeline/lama/img/{rg}/{f}', f'{B}/img/{rg}/{f}')
    for f in os.listdir('pipeline/lama/tests/shots/masked'):
        shutil.copy(f'pipeline/lama/tests/shots/masked/{f}', f'{B}/shots/{f}')


def probe():
    """Live check of online play: raw Firebase REST reads, then two real browsers on the live site
    (host on desktop, guest on a phone) create and join a room and start a game."""
    import subprocess
    P = OUT + '/probe'
    os.makedirs(P, exist_ok=True)
    log = []
    def L(*a):
        line = ' '.join(str(x) for x in a); print(line); log.append(line)
    DB = REQ.get('db', 'https://guess-song-f9971-default-rtdb.firebaseio.com')
    for path in REQ.get('paths', []):
        try:
            r = requests.get(f'{DB}/{path}', timeout=20)
            L('GET', path, r.status_code, r.text[:300].replace('\n', ' '))
        except Exception as e:
            L('GET', path, 'ERR', e)
    try:
        r = requests.get(f'{DB}/bg/rooms/ZZZZ.json', headers={'Accept': 'text/event-stream'}, stream=True, timeout=10)
        L('SSE', r.status_code, r.headers.get('content-type'))
        n = 0
        for chunk in r.iter_lines():
            L('SSE>', chunk[:200]); n += 1
            if n > 3: break
        r.close()
    except Exception as e:
        L('SSE ERR', e)
    site = REQ.get('site')
    if site:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'playwright'], check=True)
        subprocess.run([sys.executable, '-m', 'playwright', 'install', '--with-deps', 'chromium'], check=True, stdout=subprocess.DEVNULL)
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            pages = []
            def mk(name, mobile):
                c = b.new_context(viewport={'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 800}, is_mobile=mobile, has_touch=mobile, locale='zh-TW')
                pg = c.new_page()
                pg.on('console', lambda m, n=name: L(f'[{n} console.{m.type}]', m.text[:300]))
                pg.on('pageerror', lambda e, n=name: L(f'[{n} pageerror]', str(e)[:300]))
                pg.on('requestfailed', lambda rq, n=name: L(f'[{n} reqfail]', rq.url[:160], rq.failure))
                pg.on('response', lambda rs, n=name: L(f'[{n} {rs.status}]', rs.request.method, rs.url[:160]) if 'firebaseio' in rs.url else None)
                pg.goto(site, wait_until='domcontentloaded'); time.sleep(2)
                pages.append(pg); return pg
            def shot(pg, n):
                try: pg.screenshot(path=f'{P}/{n}.png')
                except Exception as e: L('shot err', e)
            def txt(pg, sel):
                try: return pg.inner_text(sel, timeout=2000)[:300].replace('\n', ' | ')
                except Exception as e: return f'<{e.__class__.__name__}>'
            h = mk('host', False); a = mk('guest', True)
            for pg, name in [(h, '房主'), (a, '阿明')]:
                if pg.is_visible('#modal'):
                    try: pg.click('#m-acts .primary', timeout=2000)
                    except Exception: pass
                pg.click('[data-go=mp]'); time.sleep(1); pg.fill('#mp-name', name)
            shot(h, '1-host-mp'); shot(a, '1-guest-mp')
            L('host mp screen:', txt(h, '#s-mp'))
            h.click('#mp-create')
            try:
                h.wait_for_selector('#s-lobby.active', timeout=20000)
                code = h.inner_text('#lb-code2'); L('room code', code)
            except Exception as e:
                L('create failed', e, txt(h, '#s-mp'), txt(h, '#toast')); shot(h, '2-host-fail'); code = None
            if code:
                a.fill('#mp-code', code); a.click('#mp-join')
                try:
                    a.wait_for_selector('#s-lobby.active', timeout=20000); L('guest joined')
                except Exception as e:
                    L('join failed', e, txt(a, '#s-mp'), txt(a, '#toast')); shot(a, '3-guest-fail')
                time.sleep(4)
                L('host players', txt(h, '#lb-players')); L('guest players', txt(a, '#lb-players'))
                shot(h, '3-host-lobby'); shot(a, '3-guest-lobby')
                try:
                    h.click('#lb-start', timeout=5000)
                    a.wait_for_selector('#s-game.active', timeout=30000); L('game started on guest')
                    time.sleep(8); shot(h, '4-host-game'); shot(a, '4-guest-game')
                    L('guest stage', txt(a, '#s-game'))
                except Exception as e:
                    L('start failed', e, txt(h, '#toast'), txt(a, '#toast')); shot(h, '4-host-fail'); shot(a, '4-guest-fail')
            for nm, vw, vh in [('phone', 390, 844), ('sideways', 844, 390), ('computer', 1280, 800)]:
                try:
                    c = b.new_context(viewport={'width': vw, 'height': vh}, is_mobile=nm != 'computer', has_touch=nm != 'computer', locale='zh-TW')
                    pg = c.new_page(); pg.goto(site + '?v=' + str(int(time.time())), wait_until='domcontentloaded'); time.sleep(2)
                    if pg.is_visible('#modal'): pg.click('#m-acts .primary', timeout=2000)
                    pg.locator('#mode-grid .mode-card').first.click(); time.sleep(0.5); pg.locator('#theme-grid .tile').first.click()
                    pg.wait_for_function('window.__bg && __bg.G && __bg.G.live', timeout=20000); time.sleep(0.5)
                    r = pg.evaluate("(() => { const r = document.querySelector('#stage-wrap').getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(Math.round) })()")
                    L(f'[{nm}] stage', r, 'mic', pg.is_visible('#g-mic'), 'zoomtip', pg.locator('.zoom-tip').count())
                    pg.screenshot(path=f'{P}/5-{nm}.png'); c.close()
                except Exception as e:
                    L(f'[{nm}] layout check failed', e)
            b.close()
    open(P + '/log.txt', 'w', encoding='utf-8').write('\n'.join(log))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    {'candidates': candidates, 'select': select, 'cand2': cand2, 'lama': lama, 'probe': probe}[REQ['phase']]()
    print('done')
