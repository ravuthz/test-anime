import sys, os; sys.dont_write_bytecode=True; HERE=os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE)
from core import *; from cast import CAST; from face import *; from wear import *; import studio_light
ID,GPU=sys.argv[-2:]; C=CAST[ID]; clear(); B=make_body(C); B.H.hide_render=True; SK=Skin(B); D=Dress(B,SK,C); print('LOG J',{k:[round(float(x),3) for x in B.J[k]] for k in ('neck_01','spine_03','pelvis','thigh_l','calf_l','foot_l','upperarm_l','lowerarm_l')}); OUTFITS[ID](D); log('dressed')
used,F=subset(B,B.body&~D.hide); o=mesh('body',B.P[used],F,flat('sk',C['skin'],.5)); m=o.modifiers.new('s','SUBSURF'); m.render_levels=1
for q in bpy.context.scene.collection.objects:
    if q.type=='MESH' and q.get('sub'): m=q.modifiers.new('s','SUBSURF'); m.levels=0; m.render_levels=int(q['sub'])
    if q.type=='MESH' and q.get('thick',0)>0: m=q.modifiers.new('t','SOLIDIFY'); m.thickness=q['thick']; m.offset=-1
shot=studio_light.setup(bpy.context.scene,B,16,330,600,gpu=GPU=='gpu')
for i,(a,z,d,l) in enumerate(((0,.86,5.2,84),(-35,.86,5.2,84),(180,.86,5.2,84),(0,1.2,3,110))): shot(os.path.join(HERE,'..','wip',f'{ID}_w{i}.png'),(0,0,z*C['height']/1.75),a,d,l)
log('done')
