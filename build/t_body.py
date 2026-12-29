import sys, os; sys.dont_write_bytecode=True; sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from core import *; from cast import CAST
ID=sys.argv[-1]; clear(); B=make_body(CAST[ID]); log('body',B.top,'eye',B.eye['l'],B.ER,'mouth',B.mouth,B.mw,'nose',B.nose,'chin',B.chin,'HS',B.HS)
used,F=subset(B,B.body|B.G['helper-l-eye']|B.G['helper-r-eye']); o=mesh('b',B.P[used],F); B.H.hide_render=True; m=o.modifiers.new('s','SUBSURF'); m.render_levels=1; m.levels=1
S=bpy.context.scene; S.render.engine='BLENDER_WORKBENCH'; sh=S.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.color_type='SINGLE'; sh.single_color=(.8,.62,.5)
S.render.resolution_x=360; S.render.resolution_y=560; S.render.image_settings.file_format='PNG'; S.display.render_aa='8'
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); bpy.context.scene.collection.objects.link(cam); S.camera=cam
def shot(n,at,ang,dist,lens):
    a=math.radians(ang); at=Vector(at); cam.location=at+Vector((math.sin(a),-math.cos(a),0))*dist; cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens; S.render.filepath=n; bpy.ops.render.render(write_still=True)
W=os.path.join(os.path.dirname(os.path.realpath(__file__)),'..','wip'); fz=(B.chin[2]+B.top)/2
for i,(at,a,d,l) in enumerate([((0,0,B.top/2),0,5,80),((0,0,fz),0,1.6,110),((0,0,fz),-35,1.6,110),((0,0,fz),90,1.6,110)]): shot(f'{W}/{ID}_b{i}.png',at,a,d,l)
