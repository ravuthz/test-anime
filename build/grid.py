"""grid.py OUT img[:x0,y0,x1,y1] ... : crops, enlarges to 640 px high and draws a 10 x 10 grid (labels 0..9) so landmarks can be read off as fractions"""
import sys
from PIL import Image, ImageDraw
out = sys.argv[1]; ims = []
for a in sys.argv[2:]:
    p, _, box = a.rpartition(':') if a.count(':') > 1 or (':' in a and a[1] != ':') else (a, '', '')
    if not p: p, box = a, ''
    im = Image.open(p).convert('RGB')
    if box: im = im.crop(tuple(int(v) for v in box.split(',')))
    H = 640; im = im.resize((round(im.width * H / im.height), H), Image.LANCZOS); d = ImageDraw.Draw(im)
    for i in range(1, 10):
        x = im.width * i // 10; y = H * i // 10; d.line([(x, 0), (x, H)], fill=(255, 255, 0) if i % 5 else (255, 60, 60), width=1); d.line([(0, y), (im.width, y)], fill=(255, 255, 0) if i % 5 else (255, 60, 60), width=1); d.text((x + 2, 2), str(i), fill=(255, 255, 255)); d.text((2, y + 2), str(i), fill=(255, 255, 255))
    ims.append(im)
W = sum(i.width for i in ims) + 8 * (len(ims) - 1); o = Image.new('RGB', (W, 640), 'white'); x = 0
for i in ims: o.paste(i, (x, 0)); x += i.width + 8
o.save(out, quality=92); print(o.size)
