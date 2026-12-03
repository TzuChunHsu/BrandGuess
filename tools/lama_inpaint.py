"""LaMa 補圖（https://github.com/advimman/lama，Apache-2.0）：把遮罩範圍用周圍的招牌底色、紋理、光影補起來。

模型檔（TorchScript 版 big-lama.pt，約 200MB）不放進 repo：
    curl -L -o ~/.cache/brandguess/big-lama.pt \
      https://github.com/enesmsahin/simple-lama-inpainting/releases/download/v0.1.0/big-lama.pt
需要 torch（CPU 就可以）。結果會快取在 ~/.cache/brandguess/lama/，遮罩沒變就不重算。
"""
import hashlib, os
import numpy as np
import cv2

MODEL = os.environ.get('LAMA_MODEL', os.path.expanduser('~/.cache/brandguess/big-lama.pt'))
CACHE = os.path.expanduser('~/.cache/brandguess/lama')
_m = None


def available():
    try:
        import torch  # noqa: F401
    except Exception:
        return False
    return os.path.exists(MODEL)


def _model():
    global _m
    if _m is None:
        import torch
        torch.set_num_threads(max(1, os.cpu_count() or 1))
        _m = torch.jit.load(MODEL, map_location='cpu')
        _m.eval()
    return _m


def _run(crop, mc, maxside):
    import torch
    ch, cw = crop.shape[:2]
    s = min(1.0, maxside / max(ch, cw))
    nw, nh = max(8, int(round(cw * s / 8)) * 8), max(8, int(round(ch * s / 8)) * 8)
    ci = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_AREA)
    mi = (cv2.resize(mc * 255, (nw, nh), interpolation=cv2.INTER_LINEAR) > 0).astype(np.float32)
    img = torch.from_numpy(cv2.cvtColor(ci, cv2.COLOR_BGR2RGB)).permute(2, 0, 1)[None].float() / 255
    with torch.no_grad():
        o = _model()(img, torch.from_numpy(mi)[None, None])
    o = (o[0].permute(1, 2, 0).clamp(0, 1).numpy() * 255).astype(np.uint8)
    return cv2.resize(cv2.cvtColor(o, cv2.COLOR_RGB2BGR), (cw, ch), interpolation=cv2.INTER_CUBIC)


def inpaint(bgr, mask, maxside=640, margin=0.5):
    """bgr：原圖；mask：1 = 要補的像素。只處理遮罩附近一塊（縮到最長邊 maxside 跑模型），其他地方保持原圖解析度"""
    mask = (mask > 0).astype(np.uint8)
    if not mask.any():
        return bgr.copy()
    h = hashlib.sha1(bgr.tobytes()[::97] + np.packbits(mask).tobytes() + f'{maxside},{margin}'.encode()).hexdigest()
    cp = os.path.join(CACHE, h + '.png')
    if os.path.exists(cp):
        return cv2.imread(cp)
    H, W = mask.shape
    res = bgr.copy()
    # 相距很遠的幾塊分開補（各自裁一塊），近的合在一起
    k = max(9, int(max(H, W) * 0.08)) | 1
    n, lbl, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(mask, np.ones((k, k), np.uint8)), connectivity=8)
    for i in range(1, n):
        x, y, w, hh = st[i][:4]
        mm = mask * (lbl == i)
        m = int(max(w, hh) * margin) + 32
        x0, y0, x1, y1 = max(0, x - m), max(0, y - m), min(W, x + w + m), min(H, y + hh + m)
        crop, mc = res[y0:y1, x0:x1], mm[y0:y1, x0:x1]
        o = _run(crop, mc, maxside)
        a = np.maximum(cv2.GaussianBlur(mc.astype(np.float32), (0, 0), 1.2), mc.astype(np.float32))[..., None]
        res[y0:y1, x0:x1] = np.clip(crop * (1 - a) + o * a, 0, 255).astype(np.uint8)
    os.makedirs(CACHE, exist_ok=True)
    cv2.imwrite(cp, res)
    return res
