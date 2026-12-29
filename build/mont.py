"""python mont.py out.jpg cols cellheight img..."""
import sys, os; from PIL import Image
out,cols,h,*fs=sys.argv[1:]; cols=int(cols); h=int(h); ims=[(Image.open(f).convert('RGB') if os.path.exists(f) else Image.new('RGB',(300,366),(120,0,0))) for f in fs]; ims=[i.resize((round(i.width*h/i.height),h),Image.LANCZOS) for i in ims]
rows=[ims[i:i+cols] for i in range(0,len(ims),cols)]; W=max(sum(i.width for i in r) for r in rows); o=Image.new('RGB',(W,h*len(rows)),(40,40,40))
for y,r in enumerate(rows):
    x=0
    for i in r: o.paste(i,(x,y*h)); x+=i.width
o.save(out,quality=88)
