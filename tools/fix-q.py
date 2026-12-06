# 出題圖的手工修補：保留沒有字的 logo 圖形、清掉殘字。每次的指令記在 tools/qfix.json。
# 用法（在專案根目錄）：python3 tools/fix-q.py <key> '<json ops>'   座標都是圖片的百分比
# 每次都從「第一次修之前」的出題圖（備份在 /tmp/qbak/）重新套用整組指令，所以可以反覆調整。
# 重新產生出題圖（build-photos.py）之後，可以用 python3 tools/fix-q.py --all 把 qfix.json 全部再套一次。
#  ["restore", x0,y0,x1,y1]        copy the original back (pure-graphic logo parts)
#  ["restorep", [[x,y],...]]       same, polygon
#  ["restorec", x0,y0,x1,y1, "#hex", tol]  copy back only original pixels near a colour (logo shapes without seams)
#  ["recolor", x0,y0,x1,y1, "#hex", tol]  pixels far from the base colour (letters) become the base colour
#  ["holes", x0,y0,x1,y1, "#hex", thr, maxfrac]  light letters enclosed in a logo become the logo colour
#  ["ink", x0,y0,x1,y1, thr, ksize]   strokes that stand out from the blurred sign background get inpainted
#  ["fillp", [[x,y],...], "#hex"|"auto"] / ["fille", cx,cy,rx,ry, "#hex"|"auto"]  soft-edged polygon / ellipse fill
#  ["light"|"dark", x0,y0,x1,y1, thr, dilate]  white / dark lettering inpainted from its surroundings
#  ["vinterp", x0,y0,x1,y1]        fill by blending the rows just above and below (smooth sign backgrounds)
#  ["clone", sx,sy, x0,y0,x1,y1, "u"|"q"]  copy texture from (sx,sy) of the original or current image onto the rectangle
#  ["samplep", [[x,y],...], dx,dy]   copy the same surface texture from another part of the original
#  ["fill", x0,y0,x1,y1, "#hex"|"auto"]   flat fill (auto = median colour of the rectangle's border)
#  ["erasecp", [[x,y],...], "#hex", tol, dilate]  inpaint strokes near the given color inside a polygon
#  ["inpaint", x0,y0,x1,y1, r]     OpenCV inpaint (small leftovers)
#  ["inpaintp", [[x,y],...], r]
import sys, json, os, shutil, glob, subprocess
import numpy as np, cv2
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
LOG = R + 'tools/qfix.json'
if sys.argv[1] == '--all':
    for kk, oo in json.load(open(LOG)).items():
        subprocess.run([sys.executable, __file__, kk, json.dumps(oo)], check=True)
    sys.exit(0)
k, ops = sys.argv[1], json.loads(sys.argv[2])
hits = [f for f in glob.glob(R + f'img/*/{k}.jpg')]
if not hits: sys.exit(f'no image for {k}')
p = {'u': os.path.relpath(hits[0], R), 'q': os.path.relpath(hits[0], R)[:-4] + '-q.jpg'}
qpath = R + p['q']; os.makedirs('/tmp/qbak', exist_ok=True); bak = '/tmp/qbak/' + os.path.basename(p['q'])
if not os.path.exists(bak): shutil.copy(qpath, bak)
u = np.array(Image.open(R + p['u']).convert('RGB')).astype(np.uint8)
q = np.array(Image.open(bak).convert('RGB')).astype(np.uint8)
H, W = q.shape[:2]
if u.shape != q.shape: u = np.array(Image.fromarray(u).resize((W, H)))
def box(o): return int(o[0] / 100 * W), int(o[1] / 100 * H), int(round(o[2] / 100 * W)), int(round(o[3] / 100 * H))
def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)
def polymask(pts):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.array([[x / 100 * W, y / 100 * H] for x, y in pts], np.int32)], 255); return m
for op in ops:
    t = op[0]
    if t == 'restore':
        x0, y0, x1, y1 = box(op[1:5]); q[y0:y1, x0:x1] = u[y0:y1, x0:x1]
    elif t == 'restorec':                                   # copy back only original pixels close to a colour (logo shapes, no seams)
        x0, y0, x1, y1 = box(op[1:5]); base = hexc(op[5]); tol = op[6] if len(op) > 6 else 70
        reg = u[y0:y1, x0:x1].astype(int); d = np.sqrt(((reg - base) ** 2).sum(-1))
        m = (d < tol).astype(np.uint8) * 255; m = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8)), (3, 3), 0)[..., None] / 255.0
        q[y0:y1, x0:x1] = (q[y0:y1, x0:x1] * (1 - m) + reg * m).astype(np.uint8)
    elif t == 'restorep':
        m = polymask(op[1]) > 0; q[m] = u[m]
    elif t == 'recolor':
        x0, y0, x1, y1 = box(op[1:5]); base = hexc(op[5]); tol = op[6] if len(op) > 6 else 60
        reg = q[y0:y1, x0:x1].astype(int); d = np.sqrt(((reg - base) ** 2).sum(-1))
        m = (d > tol).astype(np.uint8) * 255; m = cv2.dilate(m, np.ones((3, 3), np.uint8))
        a = cv2.GaussianBlur(m, (3, 3), 0)[..., None] / 255.0
        q[y0:y1, x0:x1] = (reg * (1 - a) + base * a).astype(np.uint8)
    elif t == 'holes':                                      # letters inside a logo: light blobs not touching the box edge and not too wide
        x0, y0, x1, y1 = box(op[1:5]); base = hexc(op[5]); thr = op[6] if len(op) > 6 else 170; maxf = op[7] if len(op) > 7 else 0.6
        reg = q[y0:y1, x0:x1]; light = (reg.min(-1) > thr).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(light, 8)
        m = np.zeros(light.shape, np.uint8); h, w = light.shape
        for i in range(1, n):
            x, y, bw, bh, area = st[i]
            if x == 0 or y == 0 or x + bw >= w or y + bh >= h or bw > maxf * w or bh > maxf * h: continue
            m[lab == i] = 255
        it = op[8] if len(op) > 8 else 2
        m = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=it), (3, 3), 0)[..., None] / 255.0
        q[y0:y1, x0:x1] = (reg * (1 - m) + base * m).astype(np.uint8)
    elif t == 'ink':                                        # text on a smooth sign: find strokes against a median-blurred background and inpaint them
        x0, y0, x1, y1 = box(op[1:5]); thr = op[5] if len(op) > 5 else 60; ks = op[6] if len(op) > 6 else 31
        reg = q[y0:y1, x0:x1]; bg = cv2.medianBlur(reg, ks | 1)
        d = np.abs(reg.astype(int) - bg.astype(int)).sum(-1)
        m = np.zeros((H, W), np.uint8); m[y0:y1, x0:x1] = (d > thr).astype(np.uint8) * 255
        m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=2)
        q = cv2.inpaint(q, m, 5, cv2.INPAINT_TELEA)
    elif t in ('fillp', 'fille'):                         # polygon / ellipse fill with a soft edge
        if t == 'fillp': m = polymask(op[1]); col = op[2]
        else:
            m = np.zeros((H, W), np.uint8); cv2.ellipse(m, (int(op[1] / 100 * W), int(op[2] / 100 * H)), (int(op[3] / 100 * W), int(op[4] / 100 * H)), 0, 0, 360, 255, -1); col = op[5]
        if col == 'auto':
            ring = (cv2.dilate(m, np.ones((5, 5), np.uint8)) > 0) & ~(m > 0); c = np.median(q[ring], 0)
        else: c = hexc(col)
        a = cv2.GaussianBlur(m, (5, 5), 0)[..., None] / 255.0
        q = (q * (1 - a) + c * a).astype(np.uint8)
    elif t in ('light', 'dark'):                            # white (or dark) lettering anywhere in the box gets inpainted from its surroundings
        x0, y0, x1, y1 = box(op[1:5]); thr = op[5]; it = op[6] if len(op) > 6 else 2
        reg = q[y0:y1, x0:x1]
        sel = (reg.min(-1) > thr) if t == 'light' else (reg.max(-1) < thr)
        m = np.zeros((H, W), np.uint8); m[y0:y1, x0:x1] = sel.astype(np.uint8) * 255
        m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=it)
        q = cv2.inpaint(q, m, 6, cv2.INPAINT_TELEA)
    elif t == 'vinterp':                                    # fill a rectangle by blending, column by column, the rows just above and below it
        x0, y0, x1, y1 = box(op[1:5]); kk = 3
        top = np.median(q[max(0, y0 - kk):y0, x0:x1].astype(float), 0); bot = np.median(q[y1:y1 + kk, x0:x1].astype(float), 0)
        top = cv2.blur(top[None], (9, 1))[0]; bot = cv2.blur(bot[None], (9, 1))[0]
        tt = np.linspace(0, 1, y1 - y0)[:, None, None]
        q[y0:y1, x0:x1] = (top[None] * (1 - tt) + bot[None] * tt).astype(np.uint8)
        noise = np.random.default_rng(0).normal(0, 1.5, q[y0:y1, x0:x1].shape)
        q[y0:y1, x0:x1] = np.clip(q[y0:y1, x0:x1] + noise, 0, 255).astype(np.uint8)
    elif t == 'clone':                                      # copy a patch of texture (e.g. stone wall) from (sx,sy) onto the rectangle, soft edges
        sx, sy = int(op[1] / 100 * W), int(op[2] / 100 * H); x0, y0, x1, y1 = box(op[3:7]); src = op[7] if len(op) > 7 else 'q'
        base = u if src == 'u' else q
        patch = base[sy:sy + (y1 - y0), sx:sx + (x1 - x0)].astype(float)
        m = np.zeros((y1 - y0, x1 - x0), np.float32); e = max(3, min(m.shape) // 10); m[e:-e, e:-e] = 1; m = cv2.GaussianBlur(m, (0, 0), e / 2)[..., None]
        q[y0:y1, x0:x1] = (q[y0:y1, x0:x1] * (1 - m) + patch * m).astype(np.uint8)
    elif t == 'samplep':
        mask = polymask(op[1])
        dx, dy = round(op[2] / 100 * W), round(op[3] / 100 * H)
        ys, xs = np.nonzero(mask)
        if not len(ys) or min(xs) + dx < 0 or max(xs) + dx >= W or min(ys) + dy < 0 or max(ys) + dy >= H:
            sys.exit(f'{k}: sample area outside original')
        texture = np.roll(u, (-dy, -dx), axis=(0, 1))
        a = cv2.GaussianBlur(mask, (5, 5), 0)[..., None] / 255.0
        q = (q * (1 - a) + texture * a).astype(np.uint8)
    elif t in ('erasec', 'erasecp'):                         # inpaint strokes near a colour while keeping adjacent symbols
        if t == 'erasecp':
            region = polymask(op[1])
            x0, y0, w, h = cv2.boundingRect(region)
            x1, y1 = x0 + w, y0 + h
            color, tol, grow = op[2:5]
        else:
            region = None
            x0, y0, x1, y1 = box(op[1:5])
            color, tol, grow = op[5], op[6] if len(op) > 6 else 70, 2
        d = np.sqrt(((q[y0:y1, x0:x1].astype(int) - hexc(color)) ** 2).sum(-1))
        m = np.zeros((H, W), np.uint8)
        m[y0:y1, x0:x1] = (d < tol).astype(np.uint8) * 255
        if region is not None:
            m = cv2.bitwise_and(m, region)
        m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=grow)
        q = cv2.inpaint(q, m, 5, cv2.INPAINT_TELEA)
    elif t == 'fill':
        x0, y0, x1, y1 = box(op[1:5])
        if op[5] == 'auto':
            ring = np.concatenate([q[y0, x0:x1], q[y1 - 1, x0:x1], q[y0:y1, x0], q[y0:y1, x1 - 1]]); c = np.median(ring, 0)
        else: c = hexc(op[5])
        q[y0:y1, x0:x1] = c
    elif t in ('inpaint', 'inpaintp'):
        if t == 'inpaint':
            x0, y0, x1, y1 = box(op[1:5]); m = np.zeros((H, W), np.uint8); m[y0:y1, x0:x1] = 255; r = op[5] if len(op) > 5 else 5
        else: m = polymask(op[1]); r = op[2] if len(op) > 2 else 5
        q = cv2.inpaint(q, m, r, cv2.INPAINT_TELEA)
Image.fromarray(q).save(qpath, quality=90)
d = json.load(open(LOG)) if os.path.exists(LOG) else {}
d[k] = ops; json.dump(d, open(LOG, 'w'), ensure_ascii=False, indent=1)
print('ok', k, W, H)
