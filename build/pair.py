"""pair.py -- gpu|cpu samples scale : the friend and the maiden together in evening light, posed like the reference video (he offers her a plumeria)."""
import sys, os; sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE); import bpy
dev, smp, sc = sys.argv[sys.argv.index('--') + 1:][:3]; bpy.ops.wm.read_factory_settings(use_empty=True); import addon_utils; addon_utils.enable('bl_ext.user_default.mpfb'); addon_utils.enable('cycles')
from core import *; import pose; from pose import FX, FY, FZ; from wear import plumeria; from face import tubes; S = bpy.context.scene; R = math.radians
def bring(ID, x, y, rot):
    with bpy.data.libraries.load(os.path.abspath(os.path.join(HERE, '..', 'characters', ID + '.blend'))) as (a, b): b.collections = [ID]
    c = b.collections[0]; S.collection.children.link(c); rig = next(o for o in c.objects if o.type == 'ARMATURE'); body = bpy.data.objects[ID + '_body']; rig.location = (x, y, 0); rig.rotation_euler.z = R(rot); bpy.context.view_layer.update()
    for ob in (rig, body.data.shape_keys): ob.animation_data.action = None
    P = pose.Poser.__new__(pose.Poser); P.rig = rig; P.pb = rig.pose.bones; return rig, body.data.shape_keys.key_blocks, P
def face(kb, **v):
    for k in kb[1:]: k.value = v.get(k.name, 0)
# he stands on the left of the picture and turns to her
rig, kb, P = bring('friend', -.27, 0, 14); P.reach('r', (-.03, -.33, 1.16), (-.8, .45, -.5)); P.hand('r', (.45, -.35, .82), (.75, .55, -.1)); P.curl('r', 62, 1.3); P.turn('spine_03', FZ, 5); P.turn('neck_01', FZ, 13); P.turn('head', FZ, 16); P.turn('head', FX, 7); pose.look(P, 14, -4); face(kb, smile=.45, squint_L=.25, squint_R=.25, brow_up_L=.15, brow_up_R=.15)
pb = rig.pose.bones; hp = (pb['index_02_r'].head + pb['thumb_03_r'].head) / 2; up = Vector((.10, -.25, .96)).normalized(); c = np.array(hp + up * .075); v, f, t = plumeria(c, (.15, -.72, .68), .043); fl = mesh('flower', v, f, bpy.data.materials.get('Plumeria')); attrf(fl, 't', t); m = fl.modifiers.new('t', 'SOLIDIFY'); m.thickness = .0009
st = np.array([np.array(hp - up * .03) + np.array(up) * k for k in np.linspace(0, .11, 6)]); sv, sf, _ = tubes(st[None], np.full(6, .0022), 6); stem = mesh('stem', sv, sf, flat('Stem', '#6f8a3c', .6))
for o in (fl, stem): o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = 'hand_r'; o.matrix_parent_inverse = (pb['hand_r'].matrix @ Matrix.Translation((0, pb['hand_r'].length, 0))).inverted()
# she stands on the right, hands clasped, and looks up at him
rig2, kb2, P2 = bring('maiden', .27, .03, -12); P2.turn('spine_03', FZ, -4); P2.turn('neck_01', FZ, -12); P2.turn('head', FY, 6); P2.turn('head', FZ, -17); P2.turn('head', FX, -7); pose.look(P2, -16, 5); face(kb2, smile=.35, squint_L=.12, squint_R=.12, brow_inner_L=.2, brow_inner_R=.2)
# evening: low warm sun from behind on the left, peach sky, warm light back from the ground
S.render.engine = 'CYCLES'; cy = S.cycles; cy.samples = int(smp); cy.use_denoising = True; cy.max_bounces = 6; cy.transparent_max_bounces = 24
if dev == 'gpu':
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in p.devices]; cy.device = 'GPU'
else: S.render.threads_mode = 'FIXED'; S.render.threads = 20
w = bpy.data.worlds.new('evening'); S.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); rp = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs['Z'], rp.inputs[0]); nt.links.new(rp.outputs[0], bg.inputs[0])
e = rp.color_ramp.elements; e[0].position = .0; e[0].color = (1., .70, .40, 1); e[1].position = .50; e[1].color = (.36, .52, .85, 1); k = rp.color_ramp.elements.new(.07); k.color = (1., .78, .58, 1); k = rp.color_ramp.elements.new(.20); k.color = (.80, .74, .80, 1); bg.inputs[1].default_value = .8
def lamp(n, kind, loc, at, power, col, size=1.): l = bpy.data.lights.new(n, kind); l.energy = power; l.color = col; o = bpy.data.objects.new(n, l); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); setattr(l, 'angle' if kind == 'SUN' else 'size', size); return o
lamp('sun', 'SUN', (-6, 2.2, 2.3), (0, 0, 1.2), 5.0, (1., .64, .34), R(4)); lamp('bounce', 'AREA', (1.5, -3.2, 1.0), (0, 0, 1.2), 110, (1., .80, .62), 3.5); lamp('face', 'AREA', (-2.6, -2.8, 2.0), (0, 0, 1.4), 80, (1., .84, .66), 2.2)
g = mesh('ground', [(-30, -30, 0), (30, -30, 0), (30, 60, 0), (-30, 60, 0)], [(0, 1, 2, 3)], flat('Planks', '#6b4a33', .8))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); S.collection.objects.link(cam); S.camera = cam; cam.location = (.0, -5.2, .95); cam.rotation_euler = (Vector((0.0, 0, .98)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 74; cam.data.dof.use_dof = False
S.view_settings.view_transform = 'AgX'
try: S.view_settings.look = 'AgX - Medium High Contrast'
except TypeError: pass
k = float(sc); S.render.resolution_x, S.render.resolution_y = int(720 * k), int(1280 * k); S.render.image_settings.file_format = 'PNG'; S.render.filepath = os.path.join(HERE, '..', 'wip', 'pair.png'); bpy.ops.render.render(write_still=True); log('pair done')
if '--faces' in sys.argv:
    for n, (x, z) in (('pair_a', (-.19, 1.62)), ('pair_b', (.20, 1.50))): cam.location = (x * 1.4 + (.9 if x > 0 else -.9) * 0, -5.2, z); cam.rotation_euler = (Vector((x, 0, z)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 330; S.render.resolution_x = S.render.resolution_y = int(640 * k); S.render.filepath = os.path.join(HERE, '..', 'wip', n + '.png'); bpy.ops.render.render(write_still=True)
