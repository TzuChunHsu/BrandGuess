"""LaMa 變體：每張照片做 H（只抹字形）、R（整塊範圍補）兩種出題圖和原圖的縮圖，給人挑。
輸出 pipeline/out/var/{H,R,O}/<key>.jpg"""
import sys, os, json, types, copy
import numpy as np, cv2
from PIL import Image
L, SRC = 'pipeline/lama', 'pipeline/out'
REQ = json.load(open('pipeline/request.json', encoding='utf-8'))
shard, nsh = int(os.environ.get('SHARD', '0')), int(os.environ.get('NSHARD', '1'))
keys = [k for i, k in enumerate(REQ['keys']) if i % nsh == shard]
src = open(f'{L}/tools/build-photos.py', encoding='utf-8').read().rstrip().rsplit('\n', 1)[0]   # 不跑 main()
bp = types.ModuleType('bp'); bp.__file__ = os.path.abspath(f'{L}/tools/build-photos.py')
sys.argv = ['x', SRC, f'{L}/tools/mask-review.json']
exec(compile(src, 'bp', 'exec'), bp.__dict__)
OUT = f'{SRC}/var'
for d in 'HRO':
    os.makedirs(f'{OUT}/{d}', exist_ok=True)
for n, key in enumerate(keys):
    meta = json.load(open(f'{SRC}/full/{key}.json', encoding='utf-8'))
    im = Image.open(f'{SRC}/full/{key}.jpg').convert('RGB'); W, H = im.size
    bgr = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
    rv = bp.review.get(key, {})
    rvH = copy.deepcopy(rv); o = rvH.setdefault('o', {})
    if o.get('rect') == 1:
        o['rect'] = 'auto'
    o['uni'] = 2
    regs = [(a, b, c, d, col, {**rvH.get('o', {}), **opt}) for (a, b, c, d, col, opt) in bp.regions_of(meta, rvH, W, H)]
    qH, tH = bp.erase(bgr, regs, key)
    rvR = copy.deepcopy(rv); rvR['o'] = {'rect': 1}
    elig = [i for i, b in enumerate(meta.get('boxes', [])) if 0.012 <= (b[3] - b[1]) / H <= 0.6 and (len(b) < 6 or b[5] >= 0.25)]
    rvR['only'] = sorted(set(rvR.get('only', [])) | set(elig)) if 'only' in rv else elig
    regs = [(a, b, c, d, col, {**rvR.get('o', {}), **opt}) for (a, b, c, d, col, opt) in bp.regions_of(meta, rvR, W, H)]
    qR, tR = bp.erase(bgr, regs, key)
    cb = bp.crop_box(tH | tR if not rv.get('focus') else tH, rv, W, H)
    for d, img in (('H', qH), ('R', qR), ('O', bgr)):
        c = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).crop(cb); c.thumbnail((520, 390)); c.save(f'{OUT}/{d}/{key}.jpg', quality=80)
    print(n, key, flush=True)
