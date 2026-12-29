"""lay.py OUT ROWHEIGHT WIDTH images..."""
import sys; from PIL import Image
out,H,W=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); rows=[[]]; w=0
for p in sys.argv[4:]:
    im=Image.open(p).convert('RGB'); im=im.resize((int(im.width*H/im.height),H),Image.LANCZOS)
    if w+im.width>W: rows.append([]); w=0
    rows[-1].append(im); w+=im.width+4
o=Image.new('RGB',(W,len(rows)*(H+4)))
for r,q in enumerate(rows):
    x=0
    for im in q: o.paste(im,(x,r*(H+4))); x+=im.width+4
o.save(out,quality=88)
