"""Reference on top, render below, for every character."""
from PIL import Image; import os
B=dict(hero=[(0,0,466,1086),(470,0,920,1086),(924,0,1448,533),(924,538,1448,1086)],maiden=[(0,0,326,1024),(326,0,652,1024),(652,0,1152,560),(1152,0,1536,560)],friend=[(0,0,358,1086),(361,0,686,1086),(689,0,1086,560),(1089,0,1448,560)],elder=[(0,0,452,1086),(454,0,867,1086),(869,0,1448,530),(869,533,1448,1086)],madam=[(0,0,452,1086),(452,0,881,1086),(883,0,1448,541),(883,544,1448,1086)])
h=560
for c,bs in B.items():
    ref=Image.open(f'../refs/{c}.png').convert('RGB'); W=[330,330,400,400]; o=Image.new('RGB',(sum(W),2*h),(30,30,30)); x=0
    for i,b in enumerate(bs):
        for r,im in enumerate((ref.crop(b),Image.open(f'../wip/{c}_s{i}.png').convert('RGB') if os.path.exists(f'../wip/{c}_s{i}.png') else Image.new('RGB',(100,100),(90,0,0)))):
            im.thumbnail((W[i],h),Image.LANCZOS); im=im.resize((int(im.width*min(W[i]/im.width,h/im.height)),int(im.height*min(W[i]/im.width,h/im.height))),Image.LANCZOS); o.paste(im,(x,r*h))
        x+=W[i]
    o.save(f'../wip/cmp_{c}.jpg',quality=88)
