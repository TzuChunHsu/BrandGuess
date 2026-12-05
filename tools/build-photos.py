"""把照片流程（pipeline 分支）的結果變成遊戲用的資料。

    python3 tools/build-photos.py <pipeline/out 資料夾> tools/mask-review.json [key ...]

每張照片做兩個檔：
    img/<地區>/<key>.jpg     原圖（揭曉時顯示）
    img/<地區>/<key>-q.jpg   出題用：招牌上的「字」被抹掉，只留招牌底色

抹字的方法（不是蓋色塊）：
  1. 取得要處理的範圍：OCR 文字框 + 人工審核的修正（mask-review.json）
       "key": {"skip": true}                       不用這張
       "key": {"drop": [0, 3]}                     不要處理第 0、3 個 OCR 框
       "key": {"only": [1, 2]}                     只處理這幾個 OCR 框
       "key": {"add": [[x0, y0, x1, y1, "#底色", {選項}], ...]}   另外的範圍（0～1），底色和選項可省略
       "key": {"add": [{"poly": [[x, y], ...]}]}  多邊形（畫在招牌底板裡面）：整塊塗成底板顏色（外圍一圈擬合的漸層），
                                                    可加 "col" 底板參考色、"tol" 色差、"fill": "inpaint" 改用補圖
       多邊形也可加 "sample": [dx, dy]（相對原圖寬高）：從附近已確認無字的區域複製招牌材質。
       "key": {"color": {"1": "#底色"}}            指定某個 OCR 框的底色
       "key": {"opt": {"1": {...}}}                某個 OCR 框的選項
       "key": {"fx": 0.5, "fy": 0.3}               指定焦點
       "key": {"o": {...}}                         這張照片所有範圍共用的選項
       "key": {"crop": [x0, y0, x1, y1]}           指定裁切範圍（會補成 4:3）；或 "zoom": 1.3（裁更緊）、"down": 0.2（往下帶店面）
       "key": {"focus": [x0, y0, x1, y1]}          主招牌的位置：裁切以它為中心（照片裡有好幾塊招牌時）
       "key": {"o": {"rect": 1}}                   每個範圍整塊交給 LaMa 補（立體字、發光字、大字）
     選項：t 色差門檻（預設看底色紋理自動決定）、fg 字的顏色（只抹接近這色的像素）、light/dark 字比底色亮／暗多少（亮度差）、ft fg 的色差範圍（預設 40）、grow 字邊擴張（範圍高度的比例，預設 0.07）、
           edge 1 = 碰到範圍邊緣的色塊也抹（範圍完全在招牌裡面時才用）、touch 碰邊比例門檻（預設 0.1）、
           close 把字連成一塊再補（數字 = 字高的比例）、hull 1 = 連成的塊再填成凸包、fill 直接塗成這個顏色（不補圖）、bgall 1 = 底色看整個範圍、maxa 只抹面積小於範圍這個比例的色塊
  2. 範圍內找「底色」：有指定就用指定的，否則取範圍內緣一圈最多的顏色
  3. 和底色差很多的像素 = 字；碰到範圍邊緣的色塊視為招牌外面的東西（牆、天空），不動
  4. 字的像素往外擴一點蓋住字邊，用周圍的招牌底色補（inpaint），所以招牌的形狀、光影都保留，
     也不會塗到招牌外面
輸出 data/photos.js，tests/shots/masked/ 放出題圖的縮圖方便檢查
"""
import csv, json, os, sys
import numpy as np
import cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lama_inpaint

SRC, REVIEW = sys.argv[1], sys.argv[2]
ONLY = set(sys.argv[3:])
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
review = json.load(open(REVIEW, encoding='utf-8')) if os.path.exists(REVIEW) else {}
MIN_H = 0.012          # 比照片高度 1.2% 還小的字看不清楚，不用處理
WARN = []
METHOD = os.environ.get('INPAINT', 'telea')
LAMA = os.environ.get('LAMA', '1') != '0' and lama_inpaint.available()   # 有 LaMa 模型就用它補（比 OpenCV 補圖自然很多）


def hex2lab(h):
    h = h.lstrip('#')
    bgr = np.uint8([[[int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)]]])
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)[0, 0]


def band_bg(roi_bgr, roi_lab, hint=None, whole=False, v2=False):
    """範圍內緣一圈最多的顏色（把顏色分組，取最多的那組平均）。
    有給 hint（人工指定的底色）時，取內緣裡「夠多、又最接近 hint」的那組顏色，
    這樣指定的顏色不用很準，實際用的是照片裡招牌真正的底色"""
    h, w = roi_lab.shape[:2]
    b = max(2, int(min(h, w) * 0.12))
    strips = [roi_bgr[:b], roi_bgr[-b:], roi_bgr[:, :b], roi_bgr[:, -b:]]
    labs = [roi_lab[:b], roi_lab[-b:], roi_lab[:, :b], roi_lab[:, -b:]]
    if whole:
        strips, labs = [roi_bgr], [roi_lab]
    pts = np.concatenate([s.reshape(-1, 3) for s in strips]).astype(int)
    lp = np.concatenate([s.reshape(-1, 3) for s in labs])
    q = pts // 32
    keys = q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2]
    bc = np.bincount(keys)
    if v2 and hint is None and not whole:
        # 內緣最多的顏色可能是招牌外面的東西（屋頂、天空）：改取「內緣和整個範圍裡都多」的顏色
        allp = roi_lab.reshape(-1, 3)
        if len(allp) > 40000:
            allp = allp[np.random.default_rng(0).choice(len(allp), 40000, replace=False)]
        best, bs = None, -1
        for kk in np.argsort(bc)[::-1][:8]:
            if bc[kk] == 0:
                break
            c = lp[keys == kk].mean(axis=0)
            sr = float((np.linalg.norm(lp - c, axis=1) < 25).mean())
            sa = float((np.linalg.norm(allp - c, axis=1) < 25).mean())
            if min(sr, sa) > bs:
                bs, best = min(sr, sa), c
        near = np.linalg.norm(lp - best, axis=1) < 30
        return np.median(lp[near], axis=0)
    if hint is not None:
        near = np.linalg.norm(lp - hint, axis=1) < 55
        if near.sum() > 0.12 * len(lp):
            return np.median(lp[near], axis=0)
        return hint
    m = lp[keys == bc.argmax()].mean(axis=0)
    near = np.linalg.norm(lp - m, axis=1) < 30
    return np.median(lp[near], axis=0)


def erase(bgr, regions, key):
    H, W = bgr.shape[:2]
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    total = np.zeros((H, W), np.uint8)
    fills = []
    pm = np.zeros((H, W), np.uint8)
    planes = []
    samples = []
    for (x0, y0, x1, y1, col, opt) in regions:
        if opt.get('poly'):               # 多邊形：整塊用周圍（招牌底板／牆面）補起來。多邊形要畫在招牌裡面
            pts = np.array([[round(x * W), round(y * H)] for x, y in opt['poly']], np.int32)
            if 'sample' in opt:
                samples.append((pts, opt['sample']))
            elif opt.get('fill') == 'inpaint':
                cv2.fillPoly(pm, [pts], 1)
            else:
                planes.append((pts, opt))
            continue
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 - x0 < 4 or y1 - y0 < 4:
            continue
        if opt.get('rect') and opt['rect'] != 'auto':   # 整塊範圍都補（字很大、立體字、發光字，用 LaMa 補）
            total[y0:y1, x0:x1] = 1
            continue
        roi_l, roi_b = lab[y0:y1, x0:x1], bgr[y0:y1, x0:x1]
        if opt.get('bgall'):              # 底色取整個範圍最多的顏色（範圍邊緣剛好碰到別的東西時用）
            bg = band_bg(np.pad(roi_b, ((0, 0), (0, 0), (0, 0))), roi_l, None, whole=True)
        else:
            bg = band_bg(roi_b, roi_l, hex2lab(col) if col else None, v2=bool(opt.get('v2')))
        def cands(bg):
            d = np.linalg.norm(roi_l - bg, axis=2)
            h, w = d.shape
            bw = max(2, int(min(h, w) * 0.08))
            ring = np.zeros((h, w), bool)
            ring[:bw] = ring[-bw:] = True
            ring[:, :bw] = ring[:, -bw:] = True
            # 門檻跟著底色的紋理調整（磚牆、燈箱漸層）：內緣一圈大部分是底色，取它的 90% 色差再加一點
            rd = d[ring]
            rd = rd[rd < 60] if (rd < 60).sum() > 20 else rd     # 只看內緣裡屬於底色的像素（字可能也碰到內緣）
            med = float(np.median(rd))
            sig = 1.4826 * float(np.median(np.abs(rd - med)))
            t = opt.get('t') or max(28.0, med + 3 * sig + 6)
            if opt.get('light') or opt.get('dark'):   # 字比底色亮（白字）或暗（黑字）多少：照片裡的「白」常常是灰藍色，用亮度差比較穩
                L = roi_l[..., 0]
                cand = np.zeros(L.shape, bool)
                if opt.get('light'):
                    cand |= L > bg[0] + opt['light']
                if opt.get('dark'):
                    cand |= L < bg[0] - opt['dark']
                cand = cand.astype(np.uint8)
            elif opt.get('fg'):                  # 指定字的顏色：只抹接近這個顏色的像素（logo 裡的字）
                cand = (np.linalg.norm(roi_l - hex2lab(opt['fg']), axis=2) < opt.get('ft', 40)).astype(np.uint8)
            else:
                cand = (d > t).astype(np.uint8)
            return d, cand, h, w
        d, cand, h, w = cands(bg)
        if LAMA and METHOD != 'cv' and opt.get('rect') == 'auto':
            # 範圍的外框一圈幾乎都是同一個顏色（字在素面的牆、橫招上）：整塊交給 LaMa 補最乾淨。
            # 外框有別的東西（字在吊牌、橢圓、圓形 logo 裡面）：只挖掉字，招牌的形狀才會留著
            bw_ = max(2, int(min(h, w) * 0.08))
            rg_ = np.zeros((h, w), bool)
            rg_[:bw_] = rg_[-bw_:] = True
            rg_[:, :bw_] = rg_[:, -bw_:] = True
            if float((d[rg_] < opt.get('ut', 26)).mean()) >= opt.get('uni', 0.8):
                total[y0:y1, x0:x1] = 1
                continue
        if col and not opt.get('bgall'):   # 指定的底色在範圍裡找不到（整塊都被當成字）：改用範圍內緣最多的顏色
            n0, _, st0, _ = cv2.connectedComponentsWithStats(cand, connectivity=8)
            if n0 > 1 and st0[1:, 4].max() > 0.55 * cand.size:
                bg = band_bg(roi_b, roi_l, None, v2=bool(opt.get('v2')))
                d, cand, h, w = cands(bg)
        n, lbl, st, _ = cv2.connectedComponentsWithStats(cand, connectivity=8)
        keep = np.zeros_like(cand)
        bigskip = False
        edge = np.zeros((h, w), bool)
        edge[0] = edge[-1] = True
        edge[:, 0] = edge[:, -1] = True
        per = 2 * (h + w)
        cnt = np.bincount(lbl[edge], minlength=n)
        for i in range(1, n):
            x, y, ww, hh, area = st[i]
            # 從範圍外面伸進來的一大片（牆、天空、別的招牌）不動；字只是稍微碰到邊緣的照抹
            if opt.get('edge') == 0 and cnt[i]:
                continue
            if opt.get('edge') != 1 and not (opt.get('fg') or opt.get('light') or opt.get('dark')) and cnt[i] > per * opt.get('touch', 0.25 if opt.get('v2') else 0.1):
                continue
            if opt.get('maxa') and area > opt['maxa'] * w * h:      # 只抹小塊（字），大塊（logo 的底、圓圈）保留
                continue
            if area > 0.55 * w * h and not opt.get('big'):
                bigskip = True
                if opt.get('rect') != 'auto':
                    WARN.append(f'{key}: 範圍 {x0},{y0} 裡有一大塊（{area / (w * h):.0%}）沒抹，可能底色不對')
                continue
            keep[lbl == i] = 1
        # 擴張量看字的大小（不是範圍的大小）：蓋住字邊的反鋸齒、發光
        hs = [st[i][3] for i in range(1, n) if keep[lbl == i].any()] if keep.any() else []
        th = float(np.median(hs)) if hs else h * 0.5
        g = max(2, min(40, int(round(th * opt.get('grow', 0.1)))))
        if opt.get('rect') == 'auto' and (bigskip or keep.mean() < 0.02):
            total[y0:y1, x0:x1] = 1           # 找不到字（或整塊都像字）：整塊交給 LaMa
            continue
        keep = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * g + 1, 2 * g + 1)))
        if LAMA and METHOD != 'cv' and not opt.get('tight') and keep.any():
            # 給 LaMa 的遮罩：每個字連成一塊、填滿（凸包）再放大一點。只抹到字的亮面時，字的外框、立體側面、
            # 發光會留下來，LaMa 會照著把字「補回來」（鬼影）
            c = max(3, int(round(th * opt.get('lclose', 0.6))))
            keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * c + 1, 2 * c + 1)))
            cs, _ = cv2.findContours(keep, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for cc in cs:
                cv2.fillPoly(keep, [cv2.convexHull(cc)], 1)
            g2 = max(2, int(round(th * opt.get('lgrow2', 0.12))))
            keep = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * g2 + 1, 2 * g2 + 1)))
        if opt.get('close') and opt.get('rect') != 'auto':   # 把一個字一個字連成一整塊再補：字的陰影、發光不會留下「鬼影」
            c = max(3, int(round(th * opt['close'])))
            keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * c + 1, 2 * c + 1)))
            if opt.get('hull'):
                cs, _ = cv2.findContours(keep, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                for cc in cs:
                    cv2.fillPoly(keep, [cv2.convexHull(cc)], 1)
        if opt.get('fill'):                # 直接塗成指定的招牌底色（招牌本身是一個個字形，沒有底板時用）；'bg' = 用算出來的底色
            fc = opt['fill']
            if fc == 'bg':
                c = cv2.cvtColor(np.clip(bg, 0, 255).astype(np.uint8)[None, None], cv2.COLOR_LAB2BGR)[0, 0]
                fc = '#%02x%02x%02x' % (int(c[2]), int(c[1]), int(c[0]))
            fills.append((x0, y0, x1, y1, keep.copy(), fc))
            continue
        total[y0:y1, x0:x1] |= keep
    if pm.any():
        total |= pm
    # 先補人工選的同材質區域；沒有選取取樣的舊照片使用原流程。
    for pts, (dx, dy) in samples:
        offset = np.array([round(dx * W), round(dy * H)], dtype=np.int32)
        donor = pts + offset
        if donor.min() < 0 or donor[:, 0].max() >= W or donor[:, 1].max() >= H:
            raise ValueError(f'{key}: sample outside source photo')
        m = np.zeros((H, W), np.uint8)
        cv2.fillPoly(m, [pts], 1)
        ys, xs = np.nonzero(m)
        patch = bgr.copy()
        patch[ys, xs] = bgr[ys + offset[1], xs + offset[0]]
        a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)[..., None]
        bgr = np.clip(bgr * (1 - a) + patch * a, 0, 255).astype(np.uint8)
    if LAMA and METHOD != 'cv':           # 範圍都決定好了：一次用 LaMa 補（多邊形、指定顏色的範圍也一起）
        for pts, opt in planes:
            cv2.fillPoly(total, [pts], 1)
        for (x0, y0, x1, y1, keep, col) in fills:
            total[y0:y1, x0:x1] |= keep
        lg = max((r[5].get('lgrow', 0) for r in regions), default=0)
        if lg:                            # 字的發光、立體側面沒蓋到：整個遮罩再放大一點
            k = max(1, int(round(min(H, W) * lg)))
            total = cv2.dilate(total, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1)))
        return lama_inpaint.inpaint(bgr, total), total
    out = bgr.copy()
    if total.any():
        if METHOD == 'fsr':
            out = np.zeros_like(bgr)
            cv2.xphoto.inpaint(bgr, (1 - total) * 255, out, cv2.xphoto.INPAINT_FSR_FAST)
        else:
            out = cv2.inpaint(bgr, total * 255, max(3, int(min(H, W) * 0.008)), cv2.INPAINT_TELEA)
    if pm.any():                          # 大片補起來的地方加一點雜訊，看起來比較像照片
        nz = np.random.default_rng(2).normal(0, 2.2, out.shape).astype(np.float32)
        a = cv2.GaussianBlur(pm.astype(np.float32), (0, 0), 1.5)[..., None]
        out = np.clip(out.astype(np.float32) + nz * a, 0, 255).astype(np.uint8)
    for pts, opt in planes:               # 底板顏色：用多邊形外圍一圈「像底板的像素」擬合一個漸層平面，再整塊塗上
        m = np.zeros((H, W), np.uint8)
        cv2.fillPoly(m, [pts], 1)
        k = max(3, int(min(H, W) * 0.006))
        ring = (cv2.dilate(m, np.ones((2 * k + 1, 2 * k + 1), np.uint8)) > 0) & (m == 0)
        ys, xs = np.nonzero(ring)
        lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
        rl = lab[ys, xs]
        if opt.get('col'):
            ref = hex2lab(opt['col'])
        else:
            q = (rl // 12).astype(int)
            kk = q[:, 0] * 10000 + q[:, 1] * 100 + q[:, 2]
            v, c = np.unique(kk, return_counts=True)
            ref = rl[kk == v[c.argmax()]].mean(axis=0)
        ok = np.linalg.norm(rl - ref, axis=1) < opt.get('tol', 28)
        if ok.sum() < 20:
            ok = np.ones(len(rl), bool)
        X = np.stack([np.ones(ok.sum()), xs[ok] / W, ys[ok] / H], 1)
        src = out.astype(np.float32)[ys[ok], xs[ok]]
        keep_ = np.ones(len(src), bool)
        for _ in range(3):                # 穩健擬合：去掉離群的像素（字的邊、光暈）再擬合
            coef, *_ = np.linalg.lstsq(X[keep_], src[keep_], rcond=None)
            res = np.linalg.norm(src - X @ coef, axis=1)
            mad = float(np.median(res[keep_])) + 1e-3
            keep_ = res < max(12.0, 2.5 * mad)
            if keep_.sum() < 20:
                keep_ = np.ones(len(src), bool)
                break
        if opt.get('flat'):
            coef = np.vstack([np.median(src[keep_], axis=0), np.zeros(3), np.zeros(3)])
        my, mx = np.nonzero(m)
        val = np.stack([np.ones(len(mx)), mx / W, my / H], 1) @ coef
        lo, hi = np.percentile(src[keep_], 2, axis=0), np.percentile(src[keep_], 98, axis=0)
        val = np.clip(val, lo, hi)        # 不要外插出比周圍更亮／更暗的顏色
        val += np.random.default_rng(3).normal(0, opt.get('noise', 2.0), val.shape)
        a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)
        fillimg = out.astype(np.float32).copy()
        fillimg[my, mx] = val
        aa = a[..., None]
        out = np.clip(out.astype(np.float32) * (1 - aa) + fillimg * aa, 0, 255).astype(np.uint8)
        total |= m
    for (x0, y0, x1, y1, keep, col) in fills:
        h = col.lstrip('#')
        c = np.array([int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)], np.float32)
        a = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 1.2)[..., None]
        roi = out[y0:y1, x0:x1].astype(np.float32)
        noise = np.random.default_rng(1).normal(0, 2.0, roi.shape).astype(np.float32)
        out[y0:y1, x0:x1] = np.clip(roi * (1 - a) + (c + noise) * a, 0, 255).astype(np.uint8)
        total[y0:y1, x0:x1] |= keep
    return out, total


AR = 4 / 3          # 出題圖統一 4:3
OUTW = 1100         # 輸出最寬 1100px


def crop_box(total, rv, W, H):
    """裁切範圍：讓招牌在畫面裡夠大。review 可以指定 "crop": [x0, y0, x1, y1]（0～1）"""
    if rv.get('crop'):
        x0, y0, x1, y1 = rv['crop']
        cx, cy, cw = (x0 + x1) / 2 * W, (y0 + y1) / 2 * H, (x1 - x0) * W
        ch = max((y1 - y0) * H, cw / AR)
        cw = ch * AR
    elif rv.get('focus'):                                # 主招牌的位置（0～1）：照片裡有好幾塊招牌時，以這塊為中心
        fx0, fy0, fx1, fy1 = rv['focus']
        w, h = (fx1 - fx0) * W, (fy1 - fy0) * H
        z = rv.get('zoom', 1.0)
        cw = max(w / 0.6, h * AR / 0.45, 0.4 * W, 560) / z
        ch = cw / AR
        cx, cy = (fx0 + fx1) / 2 * W, (fy0 + fy1) / 2 * H + ch * rv.get('down', 0.12)
    elif total.any():
        k = max(5, int(W * 0.03))
        blob = cv2.dilate(total, np.ones((k, k), np.uint8))
        n, lbl, st, _ = cv2.connectedComponentsWithStats(blob, connectivity=8)
        cnt = np.bincount(lbl[total > 0], minlength=n)
        cnt[0] = 0
        i = int(cnt.argmax())
        x, y, w, h = st[i][:4]
        z = rv.get('zoom', 1.0)                          # >1 裁更緊、<1 留更多店面
        cw = max(w / 0.6, h * AR / 0.45, 0.4 * W, 560) / z
        ch = cw / AR
        cx, cy = x + w / 2, y + h / 2 + ch * rv.get('down', 0.12)   # 稍微往下，帶到店面
    else:
        cw, ch, cx, cy = W, H, W / 2, H / 2
    if cw > W:
        cw = W; ch = cw / AR
    if ch > H:
        ch = H; cw = min(W, ch * AR)
    x0 = int(round(min(max(cx - cw / 2, 0), W - cw)))
    y0 = int(round(min(max(cy - ch / 2, 0), H - ch)))
    return x0, y0, x0 + int(round(cw)), y0 + int(round(ch))


def regions_of(meta, rv, W, H):
    out = []
    color, opts = rv.get('color') or {}, rv.get('opt') or {}
    for i, b in enumerate(meta.get('boxes', [])):
        if 'only' in rv and i not in rv['only']:
            continue
        if i in rv.get('drop', []):
            continue
        x0, y0, x1, y1 = b[:4]
        if 'only' not in rv and ((y1 - y0) / H < MIN_H or (y1 - y0) / H > (0.6 if (rv.get('o') or {}).get('rect') else 0.3) or (len(b) > 5 and b[5] < 0.25)):
            continue
        pad = max(3, int((y1 - y0) * (0.3 if (rv.get('o') or {}).get('rect') else 0.22)))
        out.append((x0 - pad, y0 - pad, x1 + pad, y1 + pad, color.get(str(i)), opts.get(str(i), {})))
    for a in rv.get('add', []):
        if isinstance(a, dict):           # {"poly": [[x, y], ...]}
            out.append((0, 0, 0, 0, None, a))
            continue
        col = a[4] if len(a) > 4 and isinstance(a[4], str) else None
        opt = a[-1] if isinstance(a[-1], dict) else {}
        out.append((int(a[0] * W), int(a[1] * H), int(a[2] * W), int(a[3] * H), col, opt))
    return out


def cmp_sheet(im, qi, total, regs, path, key, cb=None):
    """檢查用：出題圖縮圖 + 招牌附近的原圖／出題圖放大對照（綠框 = 處理範圍）"""
    from PIL import ImageDraw, ImageFont
    W, H = im.size
    boxes = []
    for r in regs:
        if r[5].get('poly'):
            px_ = [x * W for x, y in r[5]['poly']]; py_ = [y * H for x, y in r[5]['poly']]
            boxes.append((min(px_), min(py_), max(px_), max(py_), r[5]['poly']))
        else:
            boxes.append((r[0], r[1], r[2], r[3], None))
    if boxes:
        xs = [b[0] for b in boxes] + [b[2] for b in boxes]
        ys = [b[1] for b in boxes] + [b[3] for b in boxes]
        x0, x1, y0, y1 = max(0, min(xs)), min(W, max(xs)), max(0, min(ys)), min(H, max(ys))
    else:
        x0, y0, x1, y1 = 0, 0, W, H
    pw, ph = int((x1 - x0) * 0.15) + 10, int((y1 - y0) * 0.25) + 10
    box = (max(0, x0 - pw), max(0, y0 - ph), min(W, x1 + pw), min(H, y1 + ph))
    a, b = im.crop(box), qi.crop(box)
    d = ImageDraw.Draw(a)
    for bx in boxes:
        if bx[4]:
            d.polygon([(x * W - box[0], y * H - box[1]) for x, y in bx[4]], outline=(0, 160, 255), width=2)
        else:
            d.rectangle([bx[0] - box[0], bx[1] - box[1], bx[2] - box[0], bx[3] - box[1]], outline=(0, 255, 0), width=2)
    sc = min(560 / a.width, 330 / a.height)
    a = a.resize((max(1, int(a.width * sc)), max(1, int(a.height * sc))))
    b = b.resize(a.size)
    t = qi.crop(cb) if cb else qi.copy(); t.thumbnail((440, 330))
    S = Image.new('RGB', (t.width + 2 * a.width + 30, max(t.height, a.height) + 22), 'white')
    S.paste(t, (0, 22)); S.paste(a, (t.width + 10, 22)); S.paste(b, (t.width + a.width + 20, 22))
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 16)
    ImageDraw.Draw(S).text((4, 2), key, fill='black', font=f)
    S.save(path, quality=85)


def main():
    full = os.path.join(SRC, 'full')
    metadata_files = sorted(f for f in os.listdir(full) if f.endswith('.json'))
    if ONLY:
        missing = sorted(key for key in ONLY if not os.path.isfile(os.path.join(full, key + '.json')))
        if missing:
            raise SystemExit('找不到指定照片的資料：' + ', '.join(missing))
    out, shots = [], os.path.join(ROOT, 'tests', 'shots', 'masked')
    os.makedirs(shots, exist_ok=True)
    held, curated = set(), set()
    audit = os.path.join(ROOT, 'tools', 'photo-quality-audit-2026-12.csv')
    if os.path.exists(audit):
        with open(audit, encoding='utf-8', newline='') as f:
            for row in csv.DictReader(f):
                if row['status'] in ('withheld', 'replaced'):
                    held.add(row['original'])
                if row['status'] in ('fixed', 'replaced', 'restored'):
                    curated.add(row['active_original'])
    pj = os.path.join(ROOT, 'data', 'photos.js')
    # 全量重建也保留已審核的手工裁切與修圖，避免被舊 OCR 結果覆蓋。
    if (ONLY or curated) and os.path.exists(pj):
        with open(pj, encoding='utf-8') as f:
            for line in f:
                line = line.strip().rstrip(',')
                if not line.startswith('{'):
                    continue
                p = json.loads(line)
                path = p['u']
                key = os.path.splitext(os.path.basename(path))[0]
                if path not in held and (path in curated or (ONLY and key not in ONLY)):
                    out.append(p)
    for f in metadata_files:
        meta = json.load(open(os.path.join(full, f), encoding='utf-8'))
        key, rv = meta['key'], review.get(meta['key'], {})
        if rv.get('skip'):
            continue
        rg = meta.get('rg') or 'tw'
        rel, relq = f'img/{rg}/{key}.jpg', f'img/{rg}/{key}-q.jpg'
        if rel in held or rel in curated or (ONLY and key not in ONLY):
            continue
        im = Image.open(os.path.join(SRC, 'full', key + '.jpg')).convert('RGB')
        W, H = im.size
        bgr = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
        regs = [(a, b, c, d, col, {**rv.get('o', {}), **opt}) for (a, b, c, d, col, opt) in regions_of(meta, rv, W, H)]
        global METHOD
        METHOD = rv.get('inpaint') or os.environ.get('INPAINT', 'telea')
        qb, total = erase(bgr, regs, key)
        cb = crop_box(total, rv, W, H)
        qi_full = Image.fromarray(cv2.cvtColor(qb, cv2.COLOR_BGR2RGB))
        oc, qc = im.crop(cb), qi_full.crop(cb)
        if oc.width > OUTW:
            sz = (OUTW, round(oc.height * OUTW / oc.width))
            oc, qc = oc.resize(sz, Image.LANCZOS), qc.resize(sz, Image.LANCZOS)
        os.makedirs(os.path.join(ROOT, 'img', rg), exist_ok=True)
        oc.save(os.path.join(ROOT, rel), quality=82, optimize=True, progressive=True)
        qc.save(os.path.join(ROOT, relq), quality=82, optimize=True, progressive=True)
        out.append({'b': meta['id'], 'rg': rg, 'u': rel, 'q': relq, 'w': oc.width, 'h': oc.height, 'm': [], 'fx': 0.5, 'fy': 0.5,
                    'a': meta.get('artist') or '', 'l': meta.get('license') or '', 'd': meta.get('desc') or ''})
        pv = qc.copy()
        pv.thumbnail((800, 800))
        pv.save(os.path.join(shots, key + '.jpg'), quality=85)
        cmp_sheet(im, qi_full, total, regs, os.path.join(shots, key + '-cmp.jpg'), key, cb)
    out.sort(key=lambda p: (p['rg'], p['b'], p['u']))
    lines = ',\n'.join('  ' + json.dumps(p, ensure_ascii=False) for p in out)
    head = ('// 招牌照片（由 tools/build-photos.py 產生）：b 品牌、rg 地區、u 原圖、q 出題圖（招牌上的字抹成招牌底色）、w/h 尺寸\n'
            '// m 額外的遮色塊（編輯器用）、fx/fy 焦點、a 作者、l 授權、d 來源頁。照片來自 Wikimedia Commons 或經授權使用，出題圖是改作，揭曉時顯示原圖與出處\n')
    open(pj, 'w', encoding='utf-8').write(head + 'export const PHOTOS = [\n' + lines + '\n];\n')
    print(len(out), 'photos')
    for w in WARN:
        print('注意', w)


main()
