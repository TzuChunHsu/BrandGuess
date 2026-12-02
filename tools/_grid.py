import sys, json
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 13)
def grid(path, keys, out, w=620):
    ims = []
    for k in keys:
        im = Image.open(f'{path}/{k}.jpg').convert('RGB'); im = im.resize((w, round(im.height * w / im.width)))
        d = ImageDraw.Draw(im)
        for g in range(1, 20):
            x, y = im.width * g // 20, im.height * g // 20
            col = (0, 255, 255) if g % 2 == 0 else (255, 0, 255)
            d.line([(x, 0), (x, im.height)], fill=col, width=1); d.line([(0, y), (im.width, y)], fill=col, width=1)
            if g % 2 == 0:
                d.text((x + 2, 2), str(g * 5), fill=(255, 255, 0), font=F, stroke_width=2, stroke_fill=(0, 0, 0))
                d.text((2, y + 1), str(g * 5), fill=(255, 255, 0), font=F, stroke_width=2, stroke_fill=(0, 0, 0))
        d.text((6, im.height - 20), k, fill=(255, 255, 255), font=F, stroke_width=3, stroke_fill=(0, 0, 0))
        ims.append(im)
    cols = 2
    rows = (len(ims) + 1) // 2
    H = max(i.height for i in ims)
    W = Image.new('RGB', (cols * (w + 8), rows * (H + 8)), 'white')
    for n, im in enumerate(ims): W.paste(im, ((n % cols) * (w + 8), (n // cols) * (H + 8)))
    W.save(out, quality=82)
if __name__ == '__main__':
    grid(sys.argv[1], sys.argv[3:], sys.argv[2])
