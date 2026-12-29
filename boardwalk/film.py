"""film.py -- [frames f f ...] : builds film.blend from boardwalk.blend: the friend and the maiden walk down the boards, stop, he gives her
the flower, they walk on. 240 frames at 24 a second. With "frames" it also renders those frames small into out/rough/."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from kit import *
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if not globals().get('LIVE'): bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'boardwalk.blend'))
addon_utils.enable('bl_ext.user_default.mpfb'); addon_utils.enable('cycles')
import importlib, pose, anim; importlib.reload(anim); from anim import *; from wear import plumeria
S = bpy.context.scene; COL[0] = None; FPS, N = 24, 240; rad = math.radians

# ---------------------------------------------------------------- the plan, in seconds
V = .78                                             # walking speed, metres a second
STOP, GO = 3.5, 6.2                                 # they stand between these two moments
GIVE = 5.15                                         # the flower changes hands
def K(t, *pts):
    """Value at time t on a smooth line through (time, value) points."""
    v = pts[0][1]
    for (a, x), (b, y) in zip(pts, pts[1:]): v = x + (y - x) * sm(a, b, t) if t > a else v
    return v
ts = np.arange(-4, 14, 1 / 240); ds = np.cumsum([V * ((1 - sm(2.5, STOP, t)) + sm(GO, GO + .9, t)) for t in ts]) / 240; dist = lambda t: float(np.interp(t, ts, ds)); Y0 = 5.0 + dist(0)
def path(side):                                     # side -1: the friend on the picture's left, +1: the maiden
    return lambda t: (side * (.35 - .085 * (sm(2.6, STOP, t) - sm(GO, GO + .9, t))), Y0 - dist(t) + (.02 if side > 0 else 0), -side * rad(30) * (sm(2.7, STOP + .1, t) - sm(GO - .1, GO + .8, t)))
WALKS = [(-3.4, STOP + .15), (GO - .1, 13.)]

def bring(ID):
    if ID not in bpy.data.collections:
        with bpy.data.libraries.load(os.path.join(HERE, '..', 'characters', ID + '.blend')) as (a, b): b.collections = [ID]
        S.collection.children.link(b.collections[0])
    rig = bpy.data.objects[ID + '_rig']; keys = bpy.data.objects[ID + '_body'].data.shape_keys
    for ob in (rig, keys):
        old = bpy.data.actions.get(ID + '_film' + ('' if ob is rig else '_face'))
        if old: bpy.data.actions.remove(old)
        pose.new_action(ob, ID + '_film' + ('' if ob is rig else '_face'))
    return rig, keys.key_blocks
def relax(P, q, out=9, fwd=4, bend=14):
    sg = 1 if q == 'l' else -1; u = P.pb['upperarm_' + q]; L = (P.pb['lowerarm_' + q].head - u.head).length; a, f = rad(out), rad(fwd); P.aim('upperarm_' + q, u.head + Vector((sg * math.sin(a), -math.sin(f), -math.cos(a))) * L, P.pb['lowerarm_' + q].head - u.head)
    e = P.pb['lowerarm_' + q].head; b = rad(bend); P.aim('lowerarm_' + q, e + Vector((sg * math.sin(a * .7), -math.sin(b), -math.cos(b))), P.pb['hand_' + q].head - e); P.hand(q, (sg * .10, -.22, -1), (-sg * .75, .45, 0))
def arm(P, q, w, tgt=None, elbow=None, fingers=None, normal=None, grip=40., thumb=.8, swing=(9, 4, 14), loose=16.):
    """An arm between hanging loose (w = 0) and holding its hand at a point (w = 1)."""
    relax(P, q, *swing)
    if w > 0: h = P.pb['hand_' + q]; W0 = h.head; q0 = h.matrix.to_quaternion(); P.reach(q, W0.lerp(Vector(tgt), w), elbow); P.hand(q, fingers, normal); q1 = h.matrix.to_quaternion(); h.matrix = Matrix.Translation(h.head) @ q0.slerp(q1, w).to_matrix().to_4x4()
    P.curl(q, 0, .45 + (thumb - .45) * w, each=[l + (grip - l) * w for l in (loose - 2, loose + 7, loose + 13, loose + 19)])
def face_to(P, yaw, pitch, eyes=(0, 0)): P.turn('neck_01', FZ, yaw * .40); P.turn('head', FZ, yaw * .60); P.turn('neck_01', FX, pitch * .35); P.turn('head', FX, pitch * .65); look(P, *eyes)
def mix(a, b, w): return Vector(a).lerp(Vector(b), w)

# where the flower changes hands: a point in the world between the two, reached by his right hand and her right hand
def meet(W, t=None): M = W.root(4.8).inverted(); xs, ys, _ = path(-1)(4.8); return M @ Vector((-.03, ys - .27, 1.17))

def friend_body(P, t, g):
    dy = g['dy']; stand = sm(2.9, STOP, t) - sm(GO - .2, GO + .6, t); P.turn('spine_02', FZ, 12 * stand); P.turn('spine_03', FZ, 12 * stand); P.turn('spine_02', FX, 4 * sm(3.9, 4.6, t) * (1 - sm(5.3, 6.0, t)))
    hold = P.carried('spine_03', (-.03, -.33, 1.16)); offer = meet(g['walker']); w = 1 - sm(GIVE + .15, GIVE + .85, t); k = sm(3.75, 4.55, t)
    arm(P, 'r', w, mix(hold, offer, k), mix((-.8, .45, -.5), (-.5, .2, -.85), k), mix((.45, -.35, .82), (.80, -.45, .40), k), mix((.75, .55, -.1), (.35, .55, -.75), k), 62 - 30 * sm(GIVE, GIVE + .3, t), 1.3, (9, 4 - 36 * dy, 14 + 16 * max(0., -dy * 2)))
    arm(P, 'l', 0., swing=(9, 4 + 36 * dy, 14 + 16 * max(0., dy * 2)))
    yaw = K(t, (0, 3), (1.3, 6), (2.3, 30), (STOP, 22), (GIVE - .9, 16), (GO, 26), (GO + 1.4, 34), (8.6, 18), (9.6, 32)); pitch = K(t, (0, 10), (1.3, 12), (2.3, 2), (STOP, 5), (4.4, 9), (GO, 4), (10, 3)); face_to(P, yaw, pitch, (K(t, (0, 0), (2.3, 12), (4.2, 4), (GO, 12)), K(t, (0, 8), (2.3, 0), (4.3, 8), (GO, 0))))
def maiden_body(P, t, g):
    dy = g['dy']; stand = sm(2.9, STOP, t) - sm(GO - .2, GO + .6, t); P.turn('spine_03', FX, 2); P.turn('spine_02', FZ, -10 * stand); P.turn('spine_03', FZ, -10 * stand); c = P.pb['pelvis'].rest.translation
    cr, cl = P.carried('spine_01', (-.075, -.212, c.z)), P.carried('spine_01', (.075, -.216, c.z + .005)); take = meet(g['walker']) + Vector((.0, .0, -.035)); chest = P.carried('spine_03', (-.045, -.235, c.z + .335)); chl = P.carried('spine_03', (.05, -.225, c.z + .285)); a, b = sm(4.35, GIVE, t), sm(GIVE + .2, GIVE + 1.0, t)
    arm(P, 'r', 1., mix(mix(cr, take, a), chest, b), mix((-.9, .25, -.1), (-.7, .3, -.65), max(a - b, 0) + b), mix(mix((.62, -.22, -.76), (.30, -.62, .72), a), (.50, -.30, .81), b), mix(mix((.35, .92, .1), (.80, .45, -.40), a), (.72, .60, -.20), b), 26 + 34 * sm(GIVE - .15, GIVE + .1, t), .5 + .8 * a)
    arm(P, 'l', 1., mix(cl, chl, b), mix((.9, .20, -.1), (.8, .3, -.5), b), mix((-.62, -.30, -.74), (-.72, -.25, .64), b), mix((-.30, .94, .1), (-.55, .80, -.2), b), 30, .5)
    yaw = -K(t, (0, 0), (1.9, 4), (2.8, 28), (STOP, 20), (4.3, 14), (GIVE + .3, 6), (GO, 4), (GO + 1.6, 6), (8.4, 30), (10, 26)); pitch = K(t, (0, 9), (1.9, 8), (2.8, -7), (4.3, 4), (GIVE + .4, 14), (GO + 1.4, 12), (8.4, -5), (10, -4)); face_to(P, yaw, pitch, (-K(t, (0, 0), (2.8, 14), (4.3, 4), (GIVE + .4, 0), (8.4, 14)), K(t, (0, 4), (2.8, -3), (4.3, 6), (GIVE + .4, 12), (8.4, -3))))

def flower(W, body, t, name):
    """A plumeria on a short stem in the right hand, made for the pose at time t."""
    W.pose(t, body); P = W.P; hp = (P.pb['index_02_r'].head + P.pb['thumb_03_r'].head) / 2; up = (P.pb['index_01_r'].head - P.pb['pinky_01_r'].head).normalized(); up = (up + Vector((0, -.15, .5))).normalized(); c = np.array(hp + up * .075); n = Vector((.1, -.75, .65))
    v, f, tt = plumeria(c, tuple(n), .043); fl = mesh(name, v, f, bpy.data.materials.get('Plumeria') or flat('Plumeria', '#f6f1e6', .5)); attrf(fl, 't', tt); m = fl.modifiers.new('t', 'SOLIDIFY'); m.thickness = .0009; st = np.array([np.array(hp - up * .03) + np.array(up) * k for k in np.linspace(0, .11, 6)]); sv, sf = tubes(st[None], .0022, 6)
    stem = mesh(name + '_stem', sv, sf, bpy.data.materials.get('Stem') or flat('Stem', '#6f8a3c', .6)); h = P.pb['hand_r']
    for o in (fl, stem): o.parent = W.rig; o.parent_type = 'BONE'; o.parent_bone = 'hand_r'; o.matrix_parent_inverse = (h.matrix @ Matrix.Translation((0, h.length, 0))).inverted()
    return fl, stem
def show(objs, f0, on):
    for o in objs:
        for f, v in ((f0 - 1, on), (f0, not on)): o.hide_render = o.hide_viewport = v; o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)

for o in [o for o in bpy.data.objects if o.name.startswith('flower_')]: bpy.data.objects.remove(o)
rigF, kbF = bring('friend'); rigM, kbM = bring('maiden')
WF = Walker(rigF, path(-1), WALKS, step=.62, lift=.075, first='r'); WM = Walker(rigM, path(1), WALKS, step=.44, width=.10, lift=.04, heel=14, toe=8, drop=.022, yaw=6, roll=4.5, shift=.022, first='l')
gf = int(round(GIVE * FPS)) + 1; fa = flower(WF, friend_body, 1.0, 'flower_his'); fb = flower(WM, maiden_body, 8.0, 'flower_hers'); show(fa, gf, False); show(fb, gf, True)
for W in (WF, WM): W.log = []; W.P.prev = {}
JN = ('head', 'hand_l', 'hand_r', 'foot_l', 'foot_r', 'pelvis'); TR = {W: [] for W in (WF, WM)}
for f in range(1, N + 1):
    t = (f - 1) / FPS
    for W, body in ((WF, friend_body), (WM, maiden_body)): W.key(f, t, body); M = W.root(t); TR[W].append([list(M @ W.P.pb[n].head) for n in JN])
log('keyed', N, 'frames')
for W, n in ((WF, 'friend'), (WM, 'maiden')):      # a jump shows as a sudden change of speed between two frames
    A = np.array(TR[W]); acc = np.linalg.norm(A[2:] - 2 * A[1:-1] + A[:-2], axis=2); sp = np.linalg.norm(A[1:] - A[:-1], axis=2)
    log(n, 'fastest move in one frame / largest change of speed, cm:', '  '.join('%s %.1f / %.1f (frame %d)' % (j, sp[:, k].max() * 100, acc[:, k].max() * 100, acc[:, k].argmax() + 2) for k, j in enumerate(JN)))
for W, n in ((WF, 'friend'), (WM, 'maiden')): sl, gap = W.check(); log(n, 'largest slide of a planted foot %.4f m, largest gap between foot and its place %.4f m, steps' % (sl, gap), len(W.steps['l']) + len(W.steps['r']))
tg = GIVE - .2; hf = WF.root(tg) @ (WF.pose(tg, friend_body) and WF.P.pb['hand_r'].head); hm = WM.root(tg) @ (WM.pose(tg, maiden_body) and WM.P.pb['hand_r'].head); log('hands at the handover are %.3f m apart' % (hf - hm).length, tuple(round(v, 2) for v in hf), tuple(round(v, 2) for v in hm))

# the arithmetic of anim.py against Blender's own pose, on a few frames
for f in (1, 60, 110, 200):
    S.frame_set(f); t = (f - 1) / FPS; worst = 0.
    for W, body in ((WF, friend_body), (WM, maiden_body)):
        W.pose(t, body); worst = max(worst, max((W.rig.pose.bones[n].matrix.translation - b.head).length + (W.rig.pose.bones[n].tail - b.tail).length for n, b in W.P.pb.items()))
    log('frame', f, 'arithmetic and Blender differ by at most %.5f m' % worst)

# faces: a held smile, a few blinks
def faces(kb, base, blinks, extra=()):
    for k in kb[1:]: k.value = base.get(k.name, 0); k.keyframe_insert('value', frame=1)
    for t, vals in extra:
        for n, v in vals.items(): kb[n].value = v; kb[n].keyframe_insert('value', frame=int(t * FPS) + 1)
    for t in blinks:
        for df, v in ((-2, 0), (0, 1), (1, 1), (4, 0)):
            for q in 'LR': kb['blink_' + q].value = v; kb['blink_' + q].keyframe_insert('value', frame=int(t * FPS) + 1 + df)
faces(kbF, dict(smile=.35, squint_L=.15, squint_R=.15, brow_up_L=.1, brow_up_R=.1), (1.1, 3.0, 4.9, 7.3, 9.1), ((2.2, dict(smile=.35)), (2.9, dict(smile=.55)), (5.0, dict(smile=.5)), (5.8, dict(smile=.65)), (10, dict(smile=.55))))
faces(kbM, dict(smile=.12, brow_inner_L=.12, brow_inner_R=.12), (.7, 2.5, 4.4, 6.0, 8.0, 9.5), ((2.4, dict(smile=.12)), (3.2, dict(smile=.4)), (5.2, dict(smile=.4)), (5.9, dict(smile=.6, squint_L=.2, squint_R=.2)), (10, dict(smile=.55, squint_L=.15, squint_R=.15))))

# camera: stands while they come, moves in for the flower, then walks back in front of them; the soft front light stays with them
cam = S.camera; fill = bpy.data.objects['fill']; cam.data.lens = 40; cam.data.dof.aperture_fstop = 4.
lit = bpy.data.collections.get('cast') or bpy.data.collections.new('cast')
for c in ('friend', 'maiden'):
    if c not in lit.children: lit.children.link(bpy.data.collections[c])
for o in fa + fb:
    if o.name not in lit.objects: lit.objects.link(o)
try: fill.light_linking.receiver_collection = lit
except Exception as e: log('light linking', e)
for f in range(1, N + 1):
    t = (f - 1) / FPS; ym = Y0 - dist(t); d = K(t, (0, 6.3), (STOP, 4.05), (GIVE - .2, 2.75), (GO + .3, 2.75), (10, 3.15)); z = K(t, (0, 1.32), (STOP, 1.34), (GIVE - .2, 1.40), (10, 1.36)); aim = Vector((0, ym, K(t, (0, .98), (STOP, 1.02), (GIVE - .2, 1.20), (GO + .5, 1.16), (10, 1.10))))
    cam.location = (K(t, (0, .10), (GIVE, -.04), (10, .06)), ym - d, z); cam.rotation_euler = (aim - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.dof.focus_distance = (aim - cam.location).length; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.dof.keyframe_insert('focus_distance', frame=f)
    fill.location = (1.2, ym - 9.5, 2.4); fill.keyframe_insert('location', frame=f)
S.frame_start, S.frame_end = 1, N; S.render.fps = FPS; S.frame_set(1)
out = os.path.join(HERE, 'film.blend'); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); log('saved', out)

if ARGS[:1] == ['frames']:
    fr = [int(a) for a in ARGS[1:] if a.isdigit()]; S.render.resolution_percentage = 25; S.cycles.samples = 12; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in p.devices]; S.cycles.device = 'GPU'; S.render.use_persistent_data = True
    for f in fr: S.frame_set(f); S.render.filepath = os.path.join(HERE, 'out', 'rough', f'f_{f:03d}.png'); bpy.ops.render.render(write_still=True); log('frame', f)
