"""raw.py TAG : the four close-ups at their own size next to the video crops, one sheet per character -> wip/raw_f_TAG.jpg, wip/raw_m_TAG.jpg"""
import sys, os
from PIL import Image
B = os.path.dirname(os.path.dirname(os.path.realpath(__file__))); tag = sys.argv[1]; o_ = os.path.join(B, 'boardwalk', 'out'); w_ = os.path.join(B, 'wip')
SETS = dict(f=[(w_ + '/ref_f_5.6.png', (40, 90, 400, 510), 420), (o_ + '/face_friend_a.png', (110, 180, 500, 635), 420), (w_ + '/ref_f_8.0.png', (80, 120, 430, 520), 420), (o_ + '/face_friend_b.png', (140, 200, 530, 655), 420)],
            m=[(w_ + '/ref_m_6.6.png', (60, 150, 400, 550), 420), (o_ + '/face_maiden_a.png', (120, 230, 480, 650), 420), (w_ + '/ref_m_8.0.png', (0, 30, 330, 410), 420), (o_ + '/face_maiden_b.png', (120, 220, 480, 640), 420)])
for k, s in SETS.items():
    ims = []
    for p, box, h in s: im = Image.open(p).convert('RGB').crop(box); ims.append(im.resize((round(im.width * h / im.height), h), Image.LANCZOS))
    o = Image.new('RGB', (sum(i.width for i in ims) + 18, 420), 'white'); x = 0
    for im in ims: o.paste(im, (x, 0)); x += im.width + 6
    o.save(os.path.join(w_, f'raw_{k}_{tag}.jpg'), quality=92)
