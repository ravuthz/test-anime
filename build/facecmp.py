"""facecmp.py [TAG] : video face crops next to the rendered close-ups -> wip/faces_round[_TAG].jpg (and one sheet per character)"""
import sys, os
from PIL import Image
B = os.path.dirname(os.path.dirname(os.path.realpath(__file__))); tag = sys.argv[1] if len(sys.argv) > 1 else ''
PAIRS = {'friend': [('5.6', 'a'), ('8.0', 'b')], 'maiden': [('6.6', 'a'), ('8.0', 'b')]}
H = 520; rows = []
for ID, ps in PAIRS.items():
    ims = []
    for t, n in ps:
        for p in (os.path.join(B, 'wip', f'ref_{ID[0]}_{t}.png'), os.path.join(B, 'boardwalk', 'out', f'face_{ID}_{n}.png')):
            im = Image.open(p).convert('RGB'); ims.append(im.resize((round(im.width * H / im.height), H), Image.LANCZOS))
    row = Image.new('RGB', (sum(i.width for i in ims) + 6 * (len(ims) - 1), H), 'white'); x = 0
    for i in ims: row.paste(i, (x, 0)); x += i.width + 6
    row.save(os.path.join(B, 'wip', f'faces_{ID}{tag}.jpg'), quality=90); rows.append(row)
W = max(r.width for r in rows); out = Image.new('RGB', (W, sum(r.height for r in rows) + 6), 'white'); y = 0
for r in rows: out.paste(r, (0, y)); y += r.height + 6
out.save(os.path.join(B, 'wip', f'faces_round{tag}.jpg'), quality=90); print(out.size)
