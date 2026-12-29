"""Draws the fabrics (tileable unless noted). Run with normal Python: python textures.py"""
import numpy as np, os, math
from PIL import Image, ImageDraw, ImageFilter
from concurrent.futures import ProcessPoolExecutor
OUT = os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', 'tex')
def hx(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
def save(n, a): Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f'{OUT}/{n}.png')
def tnoise(n, f, rng, oc=3, sx=1, sy=1):
    """Tileable noise 0..1."""
    r = np.zeros((n, n)); w = 0
    for o in range(oc):
        gx, gy = max(1, int(f * sx * 2 ** o)), max(1, int(f * sy * 2 ** o)); g = rng.random((gy, gx)); y, x = np.mgrid[0:n, 0:n] / n; x = x * gx; y = y * gy; i, j = x.astype(int), y.astype(int); u, v = x - i, y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
        a = g[j % gy, i % gx] * (1 - u) + g[j % gy, (i + 1) % gx] * u; b = g[(j + 1) % gy, i % gx] * (1 - u) + g[(j + 1) % gy, (i + 1) % gx] * u; r += (a * (1 - v) + b * v) * .5 ** o; w += .5 ** o
    return r / w
def weave(name, base, dark, light, lines=(), n=1024, threads=128, slub=.5, seed=1, contrast=.5):
    """Plain weave with uneven threads. lines: (colour, period in threads, width in threads, strength)."""
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:n, 0:n]; tx = x * threads / n; ty = y * threads / n; ix, iy = tx.astype(int), ty.astype(int); over = (ix + iy) % 2 == 0
    prof = np.where(over, np.sin(np.pi * (tx - ix)), np.sin(np.pi * (ty - iy))); warp = rng.random(threads); weft = rng.random(threads); s1 = tnoise(n, 6, rng, 3, 8, 1); s2 = tnoise(n, 6, rng, 3, 1, 8); tone = np.where(over, warp[ix] * .6 + s1 * .4, weft[iy] * .6 + s2 * .4)
    b, d, l = hx(base), hx(dark), hx(light); t = np.clip((tone - .5) * 2 * slub, -1, 1)[..., None]; c = np.where(t > 0, b + (l - b) * t, b + (d - b) * -t)
    for col, per, wd, st in lines:
        cc = hx(col); vx = ((ix % per) < wd) & over; vy = ((iy % per) < wd) & ~over; m = ((vx | vy) * st * (.55 + .9 * tnoise(n, 24, rng, 2)))[..., None]; c = c * (1 - np.clip(m, 0, 1)) + cc * np.clip(m, 0, 1)
    c = c * (1 - contrast + contrast * prof[..., None] ** .6); save(name, c); save(name + '_h', np.repeat((prof * (.6 + .4 * tone))[..., None], 3, 2))
def rot(p, a): c, s = math.cos(a), math.sin(a); return [(x * c - y * s, x * s + y * c) for x, y in p]
def petal(r, w, n=14): return [(math.sin(math.pi * t) ** .8 * w * (1 if i == 0 else -1), t * r) for i in (0, 1) for t in (np.linspace(0, 1, n) if i == 0 else np.linspace(1, 0, n))]
def flower(d, x, y, r, col, core, a0=0., k=5, w=.42, edge=None, wrap=None):
    for ox in ((-wrap, 0, wrap) if wrap else (0,)):
        for oy in ((-wrap, 0, wrap) if wrap else (0,)):
            X, Y = x + ox, y + oy
            if wrap and not (-r < X < wrap + r and -r < Y < wrap + r): continue
            for i in range(k): d.polygon([(X + px, Y + py) for px, py in rot(petal(r, r * w), a0 + i * 2 * math.pi / k)], fill=col, outline=edge)
            d.ellipse([X - r * .22, Y - r * .22, X + r * .22, Y + r * .22], fill=core)
def leaf(d, x, y, r, a, col, wrap=None):
    for ox in ((-wrap, 0, wrap) if wrap else (0,)):
        for oy in ((-wrap, 0, wrap) if wrap else (0,)): d.polygon([(x + ox + px, y + oy + py) for px, py in rot(petal(r, r * .22), a)], fill=col)
def rgb(h): return tuple(int(v * 255) for v in hx(h))
def lace(name, seed, n=1024, big=7, small=16):
    """Lace as an opacity map: net, flowers, stems."""
    rng = np.random.default_rng(seed); s = 2; N = n * s; im = Image.new('L', (N, N), 0); d = ImageDraw.Draw(im); g = 42
    for j in range(g):
        for i in range(g):
            x, y = (i + .5 * (j % 2)) * N / g, j * N / g; q = N / g
            for dx, dy in ((q, 0), (q / 2, q), (-q / 2, q)): d.line([(x, y), (x + dx, y + dy)], fill=120, width=4)
    pts = []
    for k, R in ((big, .098), (small, .052)):
        t = 0
        while sum(p[2] == R for p in pts) < k and t < 4000:
            t += 1; x, y = rng.random(2)
            if all(min(abs(x - p[0]), 1 - abs(x - p[0])) ** 2 + min(abs(y - p[1]), 1 - abs(y - p[1])) ** 2 > ((R + p[2]) * .92) ** 2 for p in pts): pts.append((x, y, R))
    for x, y, R in pts:
        for i in range(3):
            a = rng.uniform(0, 6.28); q = [(x * N, y * N)]
            for _ in range(16): a += rng.uniform(-.1, .45); q.append((q[-1][0] + math.cos(a) * N * .011, q[-1][1] + math.sin(a) * N * .011))
            for ox in (-N, 0, N):
                for oy in (-N, 0, N): d.line([(px + ox, py + oy) for px, py in q], fill=215, width=9)
            leaf(d, *q[-1], N * .032, rng.uniform(0, 6.28), 225, N); leaf(d, *q[8], N * .026, rng.uniform(0, 6.28), 225, N)
    for x, y, R in pts:
        a = rng.uniform(0, 6.28); k = 5 if R < .06 else 6; flower(d, x * N, y * N, R * N, 255, 255, a, k, .46, 255, N); flower(d, x * N, y * N, R * N * .86, 120, 255, a, k, .36, 90, N); flower(d, x * N, y * N, R * N * .62, 230, 255, a, k, .22, 200, N); flower(d, x * N, y * N, R * N * .30, 255, 110, a + .5, k, .5, 90, N)
    im = im.filter(ImageFilter.GaussianBlur(1.2)).resize((n, n), Image.LANCZOS); im.save(f'{OUT}/{name}.png')
def scallop(name, n=1024, h=192, k=8):
    """Lace edging: one tile is k scallops; top row is the sewn edge, the scallops hang down."""
    s = 2; W, H = n * s, h * s; im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); q = W / k; d.rectangle([0, 0, W, H * .16], fill=255); d.rectangle([0, H * .16, W, H * .42], fill=150)
    for i in range(-1, k + 1):
        cx = (i + .5) * q; d.ellipse([cx - q * .52, H * .30, cx + q * .52, H * .98], fill=255); d.ellipse([cx - q * .42, H * .38, cx + q * .42, H * .90], fill=70)
        for a in range(7): an = math.pi * a / 6; d.line([(cx, H * .42), (cx + math.cos(an) * q * .42, H * .42 + math.sin(an) * H * .46)], fill=225, width=9)
        flower(d, cx, H * .60, H * .19, 255, 150, .3, 6, .42, 150); d.ellipse([i * q - q * .12, H * .22, i * q + q * .12, H * .40], fill=30)
    for i in range(k * 3): x = (i + .5) * W / (k * 3); d.ellipse([x - 13, H * .05, x + 13, H * .13], fill=90)
    im.filter(ImageFilter.GaussianBlur(1.2)).resize((n, h), Image.LANCZOS).save(f'{OUT}/{name}.png')
def ikat(name, ground, ground2, gold, gold2, accent, W=3072, H=3072, seed=3, kx=20, border=.27, style='vine'):
    """Whole skirt cloth, u around (tiles), v from hem (bottom) to waist: field of gold motifs and a wide woven border."""
    rng = np.random.default_rng(seed); im = Image.new('RGB', (W, H), rgb(ground)); d = ImageDraw.Draw(im); y0 = int(H * (1 - border)); q = W / kx
    for j in range(int(y0 / (q * .78)) + 2):
        for i in range(-1, kx + 1):
            x = (i + .5 * (j % 2)) * q + q / 2; y = j * q * .78; c = rgb(gold if (i + j) % 3 else gold2)
            if style == 'vine':
                for sgn in (1, -1):
                    p = [(x + sgn * q * .42 * math.sin(t * 3.1) * (.4 + .6 * t), y - q * .38 + t * q * .76) for t in np.linspace(0, 1, 14)]; d.line(p, fill=c, width=9)
                    for t in (3, 7, 11): leaf(d, *p[t], q * .17, sgn * (1.0 + t * .12), c)
                flower(d, x, y, q * .17, rgb(gold2), rgb(accent), .3 * i, 5, .5)
            elif style == 'lattice':      # a thin gold diamond net with a small flower in every cell
                for r_, cc in ((.50, gold), (.462, ground), (.16, gold2), (.095, ground2)): d.polygon([(x, y - q * r_ * .82), (x + q * r_, y), (x, y + q * r_ * .82), (x - q * r_, y)], fill=rgb(cc))
                for a in range(4): leaf(d, x, y, q * .30, a * math.pi / 2 + .78, rgb(gold)); leaf(d, x, y, q * .16, a * math.pi / 2, rgb(gold2))
                d.ellipse([x - q * .035, y - q * .035, x + q * .035, y + q * .035], fill=rgb(gold2))
            else:
                for r_, cc in ((.46, gold), (.36, ground2), (.28, gold2), (.18, ground), (.11, gold)): d.polygon([(x, y - q * r_ * .82), (x + q * r_, y), (x, y + q * r_ * .82), (x - q * r_, y)], fill=rgb(cc))
                for a in range(4): leaf(d, x, y, q * .24, a * math.pi / 2 + .78, rgb(gold2))
    d.rectangle([0, y0, W, H], fill=rgb(ground2)); y = y0; hb = H - y0
    for frac, kind in ((.05, 'line'), (.13, 'zig'), (.05, 'line'), (.34, 'dia'), (.05, 'line'), (.15, 'zig'), (.05, 'line'), (.10, 'dots'), (.08, 'plain')):
        h = frac * hb; k = kx * 2; w = W / k
        if kind == 'line': d.rectangle([0, y + h * .2, W, y + h * .75], fill=rgb(gold))
        if kind == 'zig':
            for i in range(k): d.polygon([(i * w, y + h), (i * w + w / 2, y + h * .1), (i * w + w, y + h)], fill=rgb(gold2)); d.polygon([(i * w + w * .25, y + h), (i * w + w / 2, y + h * .55), (i * w + w * .75, y + h)], fill=rgb(accent))
        if kind == 'dia':
            for i in range(kx):
                w2 = W / kx; x = (i + .5) * w2; m = y + h / 2
                for r_, cc in ((.50, gold), (.41, accent), (.32, gold2), (.20, ground), (.12, gold)): d.polygon([(x, m - h * r_), (x + w2 * r_, m), (x, m + h * r_), (x - w2 * r_, m)], fill=rgb(cc))
                for a in range(4): leaf(d, x, m, h * .20, a * math.pi / 2, rgb(gold))
                for sy in (.14, .86): flower(d, i * w2, y + h * sy, h * .13, rgb(gold2), rgb(ground), 0, 4, .5)
        if kind == 'dots':
            for i in range(k): d.ellipse([i * w + w * .3, y + h * .25, i * w + w * .7, y + h * .25 + w * .4], fill=rgb(gold))
        y += h
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6))).astype(float) / 255; yy, xx = np.mgrid[0:H, 0:W]; jag = np.repeat(rng.integers(-5, 6, (H, W // 6)), 6, 1)[:, :W] if W % 6 == 0 else 0; a = a[np.clip(yy + jag, 0, H - 1), xx]; th = .84 + .16 * np.sin(yy * math.pi / 2.) * np.sin(xx * math.pi / 2.); a = a * th[..., None] * (.88 + .24 * np.repeat(rng.random((H, 1)), W, 1)[..., None]); save(name, a)
    g = np.linalg.norm(a - hx(ground), axis=2) * (a[..., 0] > a[..., 2] * 1.35); save(name + '_m', np.repeat(np.clip(g * 1.8 - .2, 0, 1)[..., None], 3, 2)[::2, ::2])
def floral(name, ground, cols, leafc, borderc, n=1024, H=2048, seed=5):
    """Sash: big flowers on dark cloth, woven side borders. u across, v along."""
    rng = np.random.default_rng(seed); im = Image.new('RGB', (n, H), rgb(ground)); d = ImageDraw.Draw(im); pts = []
    for k, R in ((13, 165), (20, 95), (44, 40)):
        t = 0
        while sum(p[2] == R for p in pts) < k and t < 5000:
            t += 1; x, y = rng.uniform(110, n - 110), rng.uniform(0, H)
            if all((x - p[0]) ** 2 + min(abs(y - p[1]), H - abs(y - p[1])) ** 2 > ((R + p[2]) * .82) ** 2 for p in pts): pts.append((x, y, R))
    for x, y, R in pts:
        for _ in range(4): leaf(d, x, y, R * 1.5, rng.uniform(0, 6.28), rgb(leafc[rng.integers(len(leafc))]))
    for i, (x, y, R) in enumerate(pts): c = cols[rng.integers(len(cols))]; a = rng.uniform(0, 6.28); dk = tuple(int(v * 150) for v in hx(c)); flower(d, x, y, R, rgb(c), rgb('#e9c25a'), a, 6, .46, dk); flower(d, x, y, R * .6, tuple(int(min(1, v * 1.25 + .06) * 255) for v in hx(c)), rgb('#f0cf6a'), a + .5, 6, .42, dk)
    for x0 in (0, n - 84):
        d.rectangle([x0, 0, x0 + 84, H], fill=rgb(borderc)); 
        for j in range(0, H, 64): d.polygon([(x0 + 42, j + 4), (x0 + 74, j + 32), (x0 + 42, j + 60), (x0 + 10, j + 32)], fill=rgb('#d3a24a')); d.polygon([(x0 + 42, j + 18), (x0 + 58, j + 32), (x0 + 42, j + 46), (x0 + 26, j + 32)], fill=rgb('#8c2238'))
        for x in (x0 + 2, x0 + 80): d.line([(x, 0), (x, H)], fill=rgb('#e2c27a'), width=5)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.))).astype(float) / 255; yy, xx = np.mgrid[0:H, 0:n]; save(name, a * (.86 + .14 * np.sin(yy * math.pi / 2) * np.sin(xx * math.pi / 2))[..., None])
def scarf(name, n=1024, H=2048):
    """Maiden's hip scarf: rose silk with gold bands of diamonds."""
    im = Image.new('RGB', (n, H), rgb('#a83a5c')); d = ImageDraw.Draw(im); y = 0; i = 0; hs = [150, 40, 210, 40, 110, 60]
    while y < H:
        h = hs[i % 6]; k = [8, 32, 5, 32, 12, 24][i % 6]; w = n / k; ground = ['#8d2a4e', '#d8a25c', '#b84a68', '#d8a25c', '#7a2444', '#c25b74'][i % 6]; d.rectangle([0, y, n, y + h], fill=rgb(ground))
        for j in range(k):
            x = (j + .5) * w; m = y + h / 2
            for r_, cc in ((.48, '#e3b56c'), (.36, '#8d2a4e'), (.24, '#efcf93'), (.12, '#7a2444')): d.polygon([(x, m - h * r_), (x + w * r_, m), (x, m + h * r_), (x - w * r_, m)], fill=rgb(cc))
        y += h; i += 1
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2))).astype(float) / 255; yy, xx = np.mgrid[0:H, 0:n]; save(name, a * (.86 + .14 * np.sin(yy * math.pi / 2) * np.sin(xx * math.pi / 2))[..., None])
def pinkprint(name, n=1024, seed=8):
    rng = np.random.default_rng(seed); im = Image.new('RGB', (n, n), rgb('#dd8fa0')); d = ImageDraw.Draw(im); pts = []
    for k, R in ((12, 58), (26, 30)):
        t = 0
        while sum(p[2] == R for p in pts) < k and t < 4000:
            t += 1; x, y = rng.uniform(0, n, 2)
            if all(min(abs(x - p[0]), n - abs(x - p[0])) ** 2 + min(abs(y - p[1]), n - abs(y - p[1])) ** 2 > ((R + p[2]) * 1.15) ** 2 for p in pts): pts.append((x, y, R))
    for x, y, R in pts:
        for _ in range(3): leaf(d, x, y, R * 1.5, rng.uniform(0, 6.28), rgb('#e199a8'), n)
        flower(d, x, y, R, rgb('#e8acb6'), rgb('#e09aa7'), rng.uniform(0, 6.28), 5, .46, rgb('#de95a3'), n)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.4))).astype(float) / 255; yy, xx = np.mgrid[0:n, 0:n]; save(name, a * (.90 + .10 * np.sin(yy * math.pi / 2) * np.sin(xx * math.pi / 2))[..., None])
def krama(name, a, b, n=1024, k=8, seed=4):
    """Checked krama, 2 cells per repeat."""
    rng = np.random.default_rng(seed); th = 256; y, x = np.mgrid[0:n, 0:n]; ix, iy = x * th // n, y * th // n; over = (ix + iy) % 2 == 0; cell = th // (2 * k); sx = (ix // cell) % 2 == 0; sy = (iy // cell) % 2 == 0; A, B = hx(a), hx(b); use = np.where(over, sx, sy)[..., None]; c = np.where(use, A, B); tone = np.where(over, rng.random(th)[ix], rng.random(th)[iy])
    c = c * (.86 + .22 * tone[..., None]); prof = np.where(over, np.sin(np.pi * (x * th / n - ix)), np.sin(np.pi * (y * th / n - iy))); save(name, c * (.72 + .28 * prof[..., None]))
JOBS = [(weave, ('linen', '#e4c9a6', '#c4a580', '#f3e4ca'), dict(slub=.9, seed=1, lines=[('#d8b888', 24, 1, .20)])), (weave, ('vest', '#5a4537', '#35281f', '#84695a'), dict(slub=1.1, threads=96, seed=2, contrast=.62, lines=[('#74503f', 11, 1, .45), ('#42382a', 17, 1, .5)])),
    (weave, ('navy', '#26305a', '#161d3c', '#3d4a7c'), dict(slub=.8, seed=3, lines=[('#5d6897', 32, 1, .5), ('#6b5a52', 48, 1, .4)])), (weave, ('brown', '#6a432e', '#482c20', '#885a3e'), dict(slub=.9, seed=4, lines=[('#96603c', 21, 1, .20), ('#8d5a3a', 34, 1, .16)])),
    (weave, ('olive', '#343a2a', '#1f241b', '#4d543c'), dict(slub=.8, seed=5, lines=[('#7a6a37', 32, 1, .8), ('#596048', 16, 1, .4)])), (lace, ('lace_a', 21), {}), (lace, ('lace_b', 34), dict(big=11, small=26)), (scallop, ('scallop',), {}),
    (ikat, ('ikat', '#5e2446', '#461a38', '#a47c48', '#c39c60', '#8a4a6c'), dict(kx=18, border=.21, style='lattice')), (ikat, ('brocade', '#4a2715', '#542d18', '#8a5529', '#a9713a', '#6b3820'), dict(style='vine', kx=26, border=.22, seed=6)),
    (floral, ('floral', '#4a4a35', ['#a8274e', '#c94a6a', '#d9a59a', '#d8b06a', '#8a1f3d'], ['#5d6b45', '#7b7a4a', '#3d5240'], '#3c2a24'), {}), (scarf, ('scarf',), {}), (pinkprint, ('pinkprint',), {}), (krama, ('krama_red', '#97232f', '#e2cfc0'), {}), (krama, ('krama_tan', '#84503c', '#cdb59c'), {})]
def go(j): j[0](*j[1], **j[2]); return j[1][0]
if __name__ == '__main__':
    with ProcessPoolExecutor(12) as ex: print(*ex.map(go, JOBS))
