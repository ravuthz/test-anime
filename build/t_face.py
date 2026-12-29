import sys, os; sys.dont_write_bytecode=True; HERE=os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE)
from core import *; from cast import CAST; from face import *; from hair import *; import studio_light
ID=sys.argv[-2]; GPU=sys.argv[-1]=='gpu'; C=CAST[ID]; exec(os.environ.get('OV','')); TAG=os.environ.get('TAG',''); clear(); B=make_body(C); B.H.hide_render=True; log('body',B.eye['l'],B.ER,'HS',B.HS)
used,F=subset(B,B.body); o=mesh('body',B.P[used],F,None); attrv(o,'rest',B.P[used])
for k,v in skin_masks(B).items(): attrf(o,k,v[used])
HA,SC,hm=make_hair(B,C,ID); log('hair'); attrf(o,'scalp',(hm(SC.loc(B.P))*(B.P[:,2]>B.chin[2]))[used]); attrf(o,'stubble',np.zeros(len(used))); o.data.materials.append(skin_material(B,C)); m=o.modifiers.new('s','SUBSURF'); m.render_levels=2; m.levels=1
SK=Skin(B); make_eyes(B,C); make_brows(B,SK,C); make_lashes(B,SK,C); log('built')
shot=studio_light.setup(bpy.context.scene,B,24,480,560,gpu=GPU); fz=(B.chin[2]+B.top)/2-.01
for i,a in enumerate((0,{'maiden':38,'friend':-55}.get(ID,-38),90)): shot(os.path.join(HERE,'..','wip',f'{ID}{TAG}_f{i}.png'),(0,-.0,fz-.01),a,1.7,118)
E=B.eye['l']; shot(os.path.join(HERE,'..','wip',f'{ID}{TAG}_f3.png'),(E[0],0,E[2]),8,1.7,520)
log('done')
