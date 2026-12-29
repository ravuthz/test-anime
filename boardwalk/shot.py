"""shot.py -- gpu|cpu samples scale : the friend and the maiden on the boardwalk, posed like the reference video at 2.2 s. Writes out/shot.png."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from kit import *
dev, smp, sc = (sys.argv[sys.argv.index('--') + 1:] + ['gpu', '48', '.5'])[:3]
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'boardwalk.blend')); addon_utils.enable('bl_ext.user_default.mpfb'); addon_utils.enable('cycles')
import pose; from pose import FX, FY, FZ; from wear import plumeria; S = bpy.context.scene; R = math.radians; COL[0] = None
def bring(ID, x, y, rot):
    with bpy.data.libraries.load(os.path.abspath(os.path.join(HERE, '..', 'characters', ID + '.blend'))) as (a, b): b.collections = [ID]
    c = b.collections[0]; S.collection.children.link(c); rig = next(o for o in c.objects if o.type == 'ARMATURE'); body = bpy.data.objects[ID + '_body']; rig.location = (x, y, 0); rig.rotation_euler.z = R(rot); bpy.context.view_layer.update()
    for ob in (rig, body.data.shape_keys): ob.animation_data.action = None
    P = pose.Poser.__new__(pose.Poser); P.rig = rig; P.pb = rig.pose.bones; return rig, body.data.shape_keys.key_blocks, P
def face(kb, **v):
    for k in kb[1:]: k.value = v.get(k.name, 0)
# he stands on the left of the picture and turns to her, the flower in his right hand
rig2, kb2, P2 = bring('maiden', .34, .03, -8); rig, kb, P = bring('friend', -.36, 0, 14); P.reach('r', (-.03, -.33, 1.16), (-.8, .45, -.5)); P.hand('r', (.45, -.35, .82), (.75, .55, -.1)); P.curl('r', 62, 1.3); P.turn('spine_03', FZ, 5); P.turn('neck_01', FZ, 13); P.turn('head', FZ, 16); P.turn('head', FX, 7); pose.look(P, 14, -4); face(kb, smile=.45, squint_L=.12, squint_R=.12, brow_up_L=.15, brow_up_R=.15)
pb = rig.pose.bones; M = rig.matrix_world; hp = (pb['index_02_r'].head + pb['thumb_03_r'].head) / 2; up = Vector((.10, -.25, .96)).normalized(); c = np.array(hp + up * .075); v, f, t = plumeria(c, (.15, -.72, .68), .043); fl = mesh('flower', v, f, bpy.data.materials.get('Plumeria')); attrf(fl, 't', t); m = fl.modifiers.new('t', 'SOLIDIFY'); m.thickness = .0009
st = np.array([np.array(hp - up * .03) + np.array(up) * k for k in np.linspace(0, .11, 6)]); sv, sf = tubes(st[None], .0022, 6); stem = mesh('stem', sv, sf, flat('Stem', '#6f8a3c', .6))
for o in (fl, stem): o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = 'hand_r'; o.matrix_parent_inverse = (pb['hand_r'].matrix @ Matrix.Translation((0, pb['hand_r'].length, 0))).inverted()
# she stands on the right, hands clasped, and looks up at him
P2.turn('spine_03', FZ, -4); P2.turn('neck_01', FZ, -8); P2.turn('head', FY, 2); P2.turn('head', FZ, -11); P2.turn('head', FX, -5); pose.look(P2, -20, 4); face(kb2, smile=.35, squint_L=.12, squint_R=.12, brow_inner_L=.2, brow_inner_R=.2)
lit = bpy.data.collections.new('cast'); [lit.children.link(bpy.data.collections[i]) for i in ('friend', 'maiden')]; lit.objects.link(fl); lit.objects.link(stem)      # the soft front light reaches only the two walkers
try: bpy.data.objects['fill'].light_linking.receiver_collection = lit
except Exception as e: log('light linking', e)
cam = S.camera; cam.location = (.08, -3.05, 1.30); cam.rotation_euler = (Vector((0, 0, .99)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 40; cam.data.dof.focus_distance = 3.1; cam.data.dof.aperture_fstop = 4.
S.cycles.samples = int(smp); S.render.resolution_percentage = int(float(sc) * 100)
if dev == 'gpu': p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in p.devices]; S.cycles.device = 'GPU'
else: S.cycles.device = 'CPU'; S.render.threads_mode = 'FIXED'; S.render.threads = 20
VT = os.environ.get('VT', '').split(',')      # test only: view transform, look, exposure, output name
if len(VT) == 4:
    S.view_settings.view_transform = VT[0]; S.view_settings.exposure = float(VT[2])
    try: S.view_settings.look = VT[1]
    except TypeError as e: log('look', e)
S.frame_set(54); S.render.image_settings.file_format = 'PNG'; S.render.filepath = os.path.join(HERE, 'out', (VT[3] if len(VT) == 4 else 'shot') + '.png'); bpy.ops.render.render(write_still=True); log('shot done')
if 'faces' in sys.argv:      # close-ups of the two heads, framed like the crops of the video frame
    for n, r_ in (('face_friend', rig), ('face_maiden', rig2)): h = r_.matrix_world @ r_.pose.bones['head'].head; at = Vector((h.x, h.y, h.z + .085)); cam.data.lens = 200; cam.location = (at.x * 1.0 + .08, -3.05, at.z); cam.rotation_euler = (at - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.dof.focus_distance = (at - cam.location).length; S.render.resolution_percentage = 100; S.render.resolution_x, S.render.resolution_y = 600, 700; S.render.filepath = os.path.join(HERE, 'out', n + '.png'); bpy.ops.render.render(write_still=True)
