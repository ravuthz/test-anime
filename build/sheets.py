"""Puts the full-quality views together like the reference sheets."""
from PIL import Image; import sys
for c in sys.argv[1:] or ('hero','maiden','friend','elder','madam'):
    a=[Image.open(f'../wip/{c}_final{i}.png').convert('RGB') for i in range(4)]; o=Image.new('RGB',(600*2+720+8,1320),(120,120,120)); o.paste(a[0],(0,0)); o.paste(a[1],(604,0)); o.paste(a[2],(1208,0)); o.paste(a[3],(1208,662)); o.save(f'../sheets/{c}.png')
