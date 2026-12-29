"""cmp.py : the video frame at 2.2 s next to out/shot.png -> out/shot_vs_video.jpg"""
import os; from PIL import Image; H = os.path.dirname(os.path.realpath(__file__))
a = Image.open(os.path.join(H, '..', 'wip', 'ref', 'k_2.2.png')).convert('RGB'); b = Image.open(os.path.join(H, 'out', 'shot.png')).convert('RGB').resize(a.size, Image.LANCZOS); o = Image.new('RGB', (a.width * 2 + 8, a.height), (30, 30, 30)); o.paste(a, (0, 0)); o.paste(b, (a.width + 8, 0)); o.save(os.path.join(H, 'out', 'shot_vs_video.jpg'), quality=90)
