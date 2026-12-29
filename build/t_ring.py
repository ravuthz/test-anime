import sys, os; sys.dont_write_bytecode=True; HERE=os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE)
from core import *; from cast import CAST; from face import *; import studio_light
ID,GPU,MODE=sys.argv[-3:]; C=CAST[ID]; clear(); B=make_body(C); B.H.hide_render=True
used,F=subset(B,B.body); o=mesh('body',B.P[used],F,flat('clay',(.5,.42,.38),.6)); m=o.modifiers.new('s','SUBSURF'); m.render_levels=1; m.levels=1
SK=Skin(B); make_eyes(B,C); make_lashes(B,SK,C)
if MODE=='wire': w=mesh('wire',B.P[used]+B.N[used]*.0003,F,flat('w',(.02,.02,.1),.9)); q=w.modifiers.new('w','WIREFRAME'); q.thickness=.0004
shot=studio_light.setup(bpy.context.scene,B,16,560,420,gpu=GPU=='gpu'); shot(os.path.join(HERE,'..','wip',f'{ID}_ring_{MODE}.png'),(0,-.05,B.eye['l'][2]-.02),-15,1.2,230)
