"""tones.py : the same patches in the video frame and in the render (out/shot_vs_video.jpg), median colour"""
from PIL import Image
import numpy as np, os
im = np.asarray(Image.open(os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', 'boardwalk', 'out', 'shot_vs_video.jpg')).convert('RGB')).astype(float)
def med(x0, y0, x1, y1): return tuple(np.median(im[y0:y1, x0:x1].reshape(-1, 3), 0).astype(int).tolist())
P = dict(his_shirt=((230, 430, 290, 520), (860, 440, 920, 520)), her_blouse=((480, 520, 540, 580), (1200, 540, 1260, 600)), his_face=((300, 300, 335, 345), (945, 330, 975, 365)), her_face=((485, 330, 520, 380), (1213, 375, 1240, 410)), his_arm=((165, 540, 190, 620), (1020, 560, 1040, 640)), sky=((60, 60, 160, 120), (780, 60, 880, 120)), boards=((300, 1100, 500, 1160), (1000, 1100, 1200, 1160)))
for k, (a, b) in P.items(): print(f'{k:11s} video {med(*a)}   mine {med(*b)}')
