"""faces.py -- gpu|cpu samples : head close-ups of the friend and the maiden in the boardwalk light, posed like four moments of the reference
video (5.6 s and 8.0 s for him, 6.6 s and 8.0 s for her). Writes out/face_<id>_<a|b>.png and wip/faces_round.jpg (video crop next to each)."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from kit import *
dev, smp = (sys.argv[sys.argv.index('--') + 1:] + ['gpu', '96'])[:2]
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'boardwalk.blend')); addon_utils.enable('bl_ext.user_default.mpfb'); addon_utils.enable('cycles')
import pose; from pose import FX, FY, FZ; S = bpy.context.scene; R = math.radians; COL[0] = None
def bring(ID, x):
    with bpy.data.libraries.load(os.path.abspath(os.path.join(HERE, '..', 'characters', ID + '.blend'))) as (a, b): b.collections = [ID]
    c = b.collections[0]; S.collection.children.link(c); rig = next(o for o in c.objects if o.type == 'ARMATURE'); body = bpy.data.objects[ID + '_body']; rig.location = (x, 0, 0)
    for ob in (rig, body.data.shape_keys): ob.animation_data.action = None
    P = pose.Poser.__new__(pose.Poser); P.rig = rig; P.pb = rig.pose.bones; return rig, body.data.shape_keys.key_blocks, P
def face(kb, **v):
    for k in kb[1:]: k.value = v.get(k.name, 0)
lit = bpy.data.collections.new('cast'); cam = S.camera; LENS = dict(friend=215, maiden=250); cam.data.dof.aperture_fstop = 8; S.cycles.samples = int(smp); S.render.resolution_percentage = 100; S.render.resolution_x, S.render.resolution_y = 600, 692; S.render.image_settings.file_format = 'PNG'
if dev == 'gpu': p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in p.devices]; S.cycles.device = 'GPU'
else: S.cycles.device = 'CPU'; S.render.threads_mode = 'FIXED'; S.render.threads = 20
# (body turn, head turn, head down, head roll, eyes (yaw, pitch), face shapes, camera shift x/z)
SHOTS = {'friend': [('a', 38, 14, 12, 4, (8, 6), dict(smile=.55, grin=.3, squint_L=.08, squint_R=.08, blink_L=.15, blink_R=.15), (.02, .03)), ('b', 20, 16, 8, 6, (12, 6), dict(smile=.5, grin=.15, squint_L=.06, squint_R=.06, blink_L=.05, blink_R=.05), (.0, .03))],
         'maiden': [('a', -8, -6, 15, -3, (4, 18), dict(smile=.3, blink_L=.2, blink_R=.2, squint_L=.3, squint_R=.3), (.0, .0)), ('b', -26, -22, -8, 4, (-22, -6), dict(smile=.4, brow_up_L=.2, brow_up_R=.2), (-.01, .0))]}
for k, ID in enumerate(('friend', 'maiden')):
    rig, kb, P = bring(ID, (-3. + 6. * k)); lit.children.link(bpy.data.collections[ID])
    try: bpy.data.objects['fill'].light_linking.receiver_collection = lit
    except Exception as e: log('light linking', e)
    for n, rot, yaw, down, roll, eyes, shapes, sh in SHOTS[ID]:
        if os.environ.get('ONLY') and os.environ['ONLY'] != ID + n: continue
        if os.environ.get('FACE') is not None: shapes = eval('dict(' + os.environ['FACE'] + ')')
        rig.location = (0, 0, 0); rig.rotation_euler.z = R(rot); cam.data.lens = LENS[ID]
        for b in rig.pose.bones: b.matrix_basis = Matrix()
        bpy.context.view_layer.update(); P.turn('neck_01', FZ, yaw * .4); P.turn('head', FZ, yaw * .6); P.turn('neck_01', FX, down * .4); P.turn('head', FX, down * .6); P.turn('head', FY, roll); pose.look(P, *eyes); face(kb, **shapes); bpy.context.view_layer.update()
        h = rig.matrix_world @ rig.pose.bones['head'].head; at = Vector((h.x + sh[0], h.y, h.z + .075 + sh[1])); cam.location = (at.x, -3.4, at.z - .05); cam.rotation_euler = (at - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.dof.focus_distance = (at - cam.location).length
        S.render.filepath = os.path.join(HERE, 'out', f'face_{ID}_{n}.png'); bpy.ops.render.render(write_still=True); log('face', ID, n)
    rig.location = (40, -40, 0)      # out of the picture for the other one
