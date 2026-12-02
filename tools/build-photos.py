"""把照片流程（pipeline 分支）的結果變成遊戲用的資料。

    python3 tools/build-photos.py <pipeline/out 資料夾> tools/mask-review.json

- 讀每張照片的 OCR 文字框（full/<key>.json），加上人工審核的修正（mask-review.json）：
    "key": {"skip": true}                     不用這張
    "key": {"drop": [0, 3]}                   不要塗第 0、3 個 OCR 框（例如誤判）
    "key": {"add": [[x0, y0, x1, y1], ...]}   另外要塗的範圍（0～1）
    "key": {"only": [1, 2]}                   只塗這幾個 OCR 框
    "key": {"fx": 0.5, "fy": 0.3}             指定焦點
- 每個要塗的框往外擴一點，用框外一圈的顏色中位數當作塗色（= 招牌底色）
- 輸出 img/<地區>/<key>.jpg、data/photos.js，另外在 tests/shots/masked/ 畫出塗好的樣子方便檢查
"""
import json, os, sys, shutil
import numpy as np
from PIL import Image, ImageDraw

SRC, REVIEW = sys.argv[1], sys.argv[2]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
review = json.load(open(REVIEW, encoding='utf-8')) if os.path.exists(REVIEW) else {}
MIN_H = 0.012          # 比照片高度 1.2% 還小的字看不清楚，不用塗


def ring_color(px, box):
    """框外一圈的「主要顏色」：把顏色分組，取最多的那一組平均，避免招牌和背景混成髒色"""
    h, w = px.shape[:2]
    x0, y0, x1, y1 = box
    r = max(3, int((y1 - y0) * 0.25))
    strips = [px[max(0, y0 - r):y0, max(0, x0 - r):min(w, x1 + r)], px[y1:min(h, y1 + r), max(0, x0 - r):min(w, x1 + r)],
              px[y0:y1, max(0, x0 - r):x0], px[y0:y1, x1:min(w, x1 + r)]]
    pts = np.concatenate([s.reshape(-1, 3) for s in strips if s.size]) if any(s.size for s in strips) else px[y0:y1, x0:x1].reshape(-1, 3)
    q = (pts // 32).astype(int)
    keys = q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2]
    top = np.bincount(keys).argmax()
    c = pts[keys == top].mean(axis=0).astype(int)
    return '#%02x%02x%02x' % tuple(c)


def main():
    out, shots = [], os.path.join(ROOT, 'tests', 'shots', 'masked')
    os.makedirs(shots, exist_ok=True)
    for f in sorted(os.listdir(os.path.join(SRC, 'full'))):
        if not f.endswith('.json'):
            continue
        meta = json.load(open(os.path.join(SRC, 'full', f), encoding='utf-8'))
        key, rv = meta['key'], review.get(meta['key'], {})
        if rv.get('skip'):
            continue
        im = Image.open(os.path.join(SRC, 'full', key + '.jpg')).convert('RGB')
        W, H = im.size
        px = np.asarray(im)
        boxes = []
        for i, b in enumerate(meta.get('boxes', [])):
            if 'only' in rv and i not in rv['only']:
                continue
            if i in rv.get('drop', []):
                continue
            x0, y0, x1, y1 = b[:4]
            if 'only' not in rv and ((y1 - y0) / H < MIN_H or (y1 - y0) / H > 0.3 or (len(b) > 5 and b[5] < 0.25)):
                continue
            boxes.append((x0, y0, x1, y1, (rv.get('color') or {}).get(str(i))))
        for a in rv.get('add', []):
            boxes.append((int(a[0] * W), int(a[1] * H), int(a[2] * W), int(a[3] * H), a[4] if len(a) > 4 else None))
        masks = []
        for x0, y0, x1, y1, col in boxes:
            pad = max(2, int((y1 - y0) * 0.12))
            bx = (max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad))
            c = col or ring_color(px, bx)
            masks.append([round(bx[0] / W, 4), round(bx[1] / H, 4), round(bx[2] / W, 4), round(bx[3] / H, 4), c])
        if masks and 'fx' not in rv:
            big = max(masks, key=lambda m: (m[2] - m[0]) * (m[3] - m[1]))
            fx, fy = round((big[0] + big[2]) / 2, 3), round((big[1] + big[3]) / 2, 3)
        else:
            fx, fy = rv.get('fx', 0.5), rv.get('fy', 0.4)
        rg = meta.get('rg') or 'tw'
        rel = f'img/{rg}/{key}.jpg'
        os.makedirs(os.path.join(ROOT, 'img', rg), exist_ok=True)
        im.save(os.path.join(ROOT, rel), quality=82, optimize=True, progressive=True)
        out.append({'b': meta['id'], 'rg': rg, 'u': rel, 'w': W, 'h': H, 'm': masks, 'fx': fx, 'fy': fy,
                    'a': meta.get('artist') or '', 'l': meta.get('license') or '', 'd': meta.get('desc') or ''})
        pv = im.copy()
        d = ImageDraw.Draw(pv)
        for x0, y0, x1, y1, c in masks:
            d.rectangle([x0 * W, y0 * H, x1 * W, y1 * H], fill=c)
        pv.thumbnail((480, 360))
        pv.save(os.path.join(shots, key + '.jpg'), quality=80)
    out.sort(key=lambda p: (p['rg'], p['b'], p['u']))
    lines = ',\n'.join('  ' + json.dumps(p, ensure_ascii=False) for p in out)
    head = ('// 招牌照片（由 tools/build-photos.py 產生）：b 品牌、rg 地區、u 圖片、w/h 尺寸、m 塗字範圍 [x0,y0,x1,y1,顏色]（0～1）\n'
            '// fx/fy 焦點、a 作者、l 授權、d 來源頁。照片來自 Wikimedia Commons，遊戲中遮蓋了招牌文字（改作），揭曉時顯示原圖與出處\n')
    open(os.path.join(ROOT, 'data', 'photos.js'), 'w', encoding='utf-8').write(head + 'export const PHOTOS = [\n' + lines + '\n];\n')
    print(len(out), 'photos')


main()
