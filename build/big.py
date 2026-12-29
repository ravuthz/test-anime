"""big.py TAG : large pairs (video | render) for both poses of each character -> wip/big_f_TAG.jpg, wip/big_m_TAG.jpg"""
import sys, os
from PIL import Image
B = os.path.dirname(os.path.dirname(os.path.realpath(__file__))); tag = sys.argv[1]; o_ = os.path.join(B, 'boardwalk', 'out'); w_ = os.path.join(B, 'wip')
def fit(p, box, h=560): im = Image.open(p).convert('RGB').crop(box); return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
SETS = dict(f=[(w_ + '/ref_f_5.6.png', (20, 60, 420, 520)), (o_ + '/face_friend_a.png', (90, 160, 520, 655)), (w_ + '/ref_f_8.0.png', (60, 100, 440, 520)), (o_ + '/face_friend_b.png', (130, 190, 560, 665))],
            m=[(w_ + '/ref_m_6.6.png', (30, 130, 420, 554)), (o_ + '/face_maiden_a.png', (110, 215, 500, 640)), (w_ + '/ref_m_8.0.png', (0, 20, 330, 400)), (o_ + '/face_maiden_b.png', (110, 210, 480, 636))])
for k, s in SETS.items():
    ims = [fit(*a) for a in s]; o = Image.new('RGB', (sum(i.width for i in ims) + 18, 560), 'white'); x = 0
    for im in ims: o.paste(im, (x, 0)); x += im.width + 6
    o.save(os.path.join(w_, f'big_{k}_{tag}.jpg'), quality=90)
