"""Poses: signature stance and an idle loop, stored as actions on the rig."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
def upd(): bpy.context.view_layer.update()
class Poser:
    def __init__(s, rig): s.rig = rig; s.pb = rig.pose.bones; s.reset()
    def reset(s):
        for b in s.pb: b.matrix_basis = Matrix(); b.rotation_mode = 'QUATERNION'
        upd()
    def turn(s, bone, axis, deg):
        """Rotate a bone about a world axis through its head."""
        b = s.pb[bone]; M = b.matrix.copy(); p = M.translation.copy(); b.matrix = Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis)) @ Matrix.Translation(-p) @ M; upd()
    def aim(s, bone, to, along=None):
        b = s.pb[bone]; a = (b.tail - b.head) if along is None else along; q = a.rotation_difference(Vector(to) - b.head); M = b.matrix.copy(); p = M.translation.copy(); b.matrix = Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Translation(-p) @ M; upd()
    def reach(s, q, wrist, elbow):
        """Two-bone reach: wrist position and the side the elbow points to."""
        u, l, h = s.pb['upperarm_' + q], s.pb['lowerarm_' + q], s.pb['hand_' + q]; A = u.head.copy(); a = (l.head - u.head).length; b = (h.head - l.head).length; T = Vector(wrist); d = T - A; L = min(d.length, (a + b) * .995); d = d.normalized(); x = (a * a - b * b + L * L) / (2 * L); r = math.sqrt(max(0, a * a - x * x)); e = Vector(elbow); e = (e - d * e.dot(d)).normalized(); E = A + d * x + e * r; s.aim('upperarm_' + q, E, l.head - u.head); s.aim('lowerarm_' + q, A + d * L, s.pb['hand_' + q].head - s.pb['lowerarm_' + q].head)
    def palm(s, q):
        """Finger direction and the normal pointing out of the palm."""
        h = s.pb['hand_' + q].head; i, p, m = s.pb['index_01_' + q].head, s.pb['pinky_01_' + q].head, s.pb['middle_01_' + q].head; f = (m - h).normalized(); n = (i - h).cross(p - h).normalized() * (1 if q == 'r' else -1); return f, n
    def hand(s, q, fingers, normal):
        """Point the hand: fingers direction and where the palm faces."""
        f, n = s.palm(q); F = Vector(fingers).normalized(); Nn = Vector(normal); Nn = (Nn - F * Nn.dot(F)).normalized(); R0 = Matrix((f, (n - f * n.dot(f)).normalized(), f.cross(n).normalized())).transposed(); R1 = Matrix((F, Nn, F.cross(Nn))).transposed(); R = (R1 @ R0.transposed()).to_4x4(); b = s.pb['hand_' + q]; M = b.matrix.copy(); p = M.translation.copy(); b.matrix = Matrix.Translation(p) @ R @ Matrix.Translation(-p) @ M; upd()
    def curl(s, q, amount, thumb=.3, spread=0., each=None):
        """Bend the fingers into the palm, degrees per joint."""
        for k, f in enumerate(('index', 'middle', 'ring', 'pinky')):
            for j in '123':
                nm = f'{f}_0{j}_{q}'
                if nm not in s.pb: continue
                fd, n = s.palm(q); b = s.pb[nm]; d = (b.tail - b.head).normalized(); ax = d.cross(n)
                if ax.length > .1: s.turn(nm, ax.normalized(), (each[k] if each else amount) * (1 if j == '1' else 1.15 if j == '2' else .8) * (1 + .08 * k))
        fd, n = s.palm(q); side = fd.cross(n)
        for j in '123':
            nm = f'thumb_0{j}_{q}'
            if nm in s.pb: b = s.pb[nm]; d = (b.tail - b.head).normalized(); ax = d.cross((fd * .35 + n).normalized()); s.turn(nm, ax.normalized(), thumb * (18 if j != '1' else 10))
def relax_arm(P, q, out=9, fwd=4, bend=14, curl=16):
    sg = 1 if q == 'l' else -1; u = P.pb['upperarm_' + q]; L = (P.pb['lowerarm_' + q].head - u.head).length; a, f = math.radians(out), math.radians(fwd); P.aim('upperarm_' + q, u.head + Vector((sg * math.sin(a), -math.sin(f), -math.cos(a))) * L, P.pb['lowerarm_' + q].head - u.head); l = P.pb['lowerarm_' + q]; e = l.head; b = math.radians(bend); P.aim('lowerarm_' + q, e + Vector((sg * math.sin(a * .7), -math.sin(b), -math.cos(b))), P.pb['hand_' + q].head - e); P.hand(q, (sg * .10, -.22, -1), (-sg * .75, .45, 0)); P.curl(q, curl)
FX, FY, FZ = (1, 0, 0), (0, 1, 0), (0, 0, 1)
def sway(P, deg):
    """Tilt the hips while both feet stay where they are."""
    F = {q: (P.pb['foot_' + q].head.copy(), P.pb['foot_' + q].matrix.copy()) for q in 'lr'}; P.turn('pelvis', FY, deg)
    for q in 'lr':
        t, c, f = P.pb['thigh_' + q], P.pb['calf_' + q], P.pb['foot_' + q]; A = t.head.copy(); a = (c.head - t.head).length; b = (f.head - c.head).length; d = F[q][0] - A; L = min(d.length, (a + b) * .9999); d = d.normalized(); x = (a * a - b * b + L * L) / (2 * L); r = math.sqrt(max(0, a * a - x * x)); k = (c.head - A); k = k - d * k.dot(d); k = k.normalized() if k.length > 1e-5 else Vector((0, -1, 0)); P.aim('thigh_' + q, A + d * x + k * r, c.head - t.head); P.aim('calf_' + q, A + d * L, f.head - c.head); f.matrix = Matrix.Translation(f.matrix.translation) @ F[q][1].to_quaternion().to_matrix().to_4x4(); upd()
def stance(P, ID, B):
    """The pose of the reference sheet. Returns face shape values and the look direction (yaw, pitch)."""
    J = B.J
    if ID == 'hero':
        P.turn('spine_03', FZ, 0); relax_arm(P, 'l', 15, 2, 20, 17); relax_arm(P, 'r', 15, 2, 20, 17); P.turn('head', FY, 2); P.turn('neck_01', FX, -2); return dict(smile=.18, brow_down_L=.25, brow_down_R=.25), (0, 0)
    if ID == 'friend':
        sway(P, 1.5); P.turn('spine_02', FY, -2.5); relax_arm(P, 'l', 10, 3, 18, 18); relax_arm(P, 'r', 10, 3, 18, 18); P.turn('neck_01', FY, 1.5); P.turn('head', FY, 2.5); P.turn('head', FX, -3); return dict(smile=.35, brow_up_L=.10, brow_up_R=.10, squint_L=.10, squint_R=.10), (0, 0)
    if ID == 'elder':
        P.turn('spine_01', FX, 5); P.turn('spine_02', FX, 8); P.turn('spine_03', FX, 9); P.turn('neck_01', FX, 12); P.turn('head', FX, -24); P.turn('head', FZ, 6); P.turn('head', FY, 4)
        c = P.pb['spine_03'].head; y = c.y - .262; z = c.z + .115; P.reach('r', (-.052, y + .016, z - .012), (-.9, .10, -.75)); P.reach('l', (.060, y - .012, z - .004), (.9, .10, -.75)); P.hand('r', (.70, -.35, .62), (.55, -.30, .55)); P.hand('l', (-.72, -.10, .68), (-.45, .85, -.10)); P.curl('r', 52, .9); P.curl('l', 44, .8); return dict(smile=.45, squint_L=.35, squint_R=.35, brow_down_L=.9, brow_down_R=.9, sneer=.10), (26, -2)
    if ID == 'maiden':
        P.turn('spine_03', FX, 2); P.turn('neck_01', FY, -1); P.turn('head', FY, -2.5); P.turn('head', FX, 3); c = P.pb['pelvis'].head; y = -.212; z = c.z - .055; P.reach('r', (-.075, y, z + .055), (-.9, .25, -.1)); P.reach('l', (.075, y - .004, z + .060), (.9, .20, -.1)); P.hand('r', (.62, -.22, -.76), (.35, .92, .1)); P.hand('l', (-.62, -.30, -.74), (-.30, .94, .1)); P.curl('r', 26, .5); P.curl('l', 30, .5); return dict(smile=.18, brow_inner_L=.12, brow_inner_R=.12), (0, 0)
    if ID == 'madam':
        P.turn('spine_02', FY, 2); P.turn('neck_01', FY, -2); P.turn('head', FY, -5); P.turn('head', FX, 3); P.turn('head', FZ, -8); c = P.pb['spine_01'].head; y = -.225; z = 1.135; P.reach('r', (-.066, y + .012, z + .012), (-.42, .35, -.85)); P.reach('l', (.080, y - .010, z + .014), (.42, .35, -.85)); P.hand('r', (.93, -.22, -.24), (.05, .75, -.65)); P.hand('l', (-.93, -.18, -.22), (-.05, .75, -.65)); P.curl('r', 20, .4); P.curl('l', 22, .4); return dict(smile=.35, squint_L=.25, squint_R=.25, brow_outer_L=.45, brow_outer_R=.3, brow_down_L=.35, brow_down_R=.35), (24, -2)
def look(P, yaw, pitch):
    for q in 'lr': P.turn('eye_' + q, FZ, yaw); P.turn('eye_' + q, FX, pitch)
def key(rig, f):
    for b in rig.pose.bones: b.keyframe_insert('rotation_quaternion', frame=f); (b.keyframe_insert('location', frame=f) if b.name == 'pelvis' else None)
def new_action(ob, name): ob.animation_data_create(); a = bpy.data.actions.new(name); a.use_fake_user = True; ob.animation_data.action = a; return a
def actions(rig, body, ID, B):
    P = Poser(rig); kb = body.data.shape_keys.key_blocks; face, gaze = stance(P, ID, B); look(P, *gaze); new_action(rig, ID + '_stance'); key(rig, 1); new_action(body.data.shape_keys, ID + '_stance_face')
    for k in kb[1:]: k.value = face.get(k.name, 0); k.keyframe_insert('value', frame=1)
    base = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}; st, sf = rig.animation_data.action, body.data.shape_keys.animation_data.action; new_action(rig, ID + '_idle'); n = 120; ph = sum(map(ord, ID)) % 7
    for f in range(0, n + 1, 10):
        for b in rig.pose.bones: b.matrix_basis = base[b.name]
        upd(); t = 2 * math.pi * f / n; br = math.sin(2 * t); P.turn('spine_02', FX, -.7 * br); P.turn('spine_03', FX, -.9 * br); P.turn('neck_01', FX, .9 * br); sway(P, .5 * math.sin(t)); P.turn('spine_01', FY, -.7 * math.sin(t)); P.turn('head', FZ, 3.2 * math.sin(t + ph)); P.turn('head', FX, 1.4 * math.sin(2 * t + ph)); key(rig, f + 1)
    new_action(body.data.shape_keys, ID + '_idle_face')
    for f in range(0, n + 1, 10):
        for k in kb[1:]: k.value = face.get(k.name, 0) * (1 + .12 * math.sin(2 * math.pi * f / n)); k.keyframe_insert('value', frame=f + 1)
    for f0 in (34, 88):
        for df, v in ((-3, 0), (0, 1), (1, 1), (5, 0)):
            for q in 'LR': kb['blink_' + q].value = v; kb['blink_' + q].keyframe_insert('value', frame=f0 + df)
    rig.animation_data.action = st; body.data.shape_keys.animation_data.action = sf
    for ob, a in ((rig, st), (body.data.shape_keys, sf)):
        if hasattr(ob.animation_data, 'action_slot') and a.slots: ob.animation_data.action_slot = a.slots[0]
    for ob, nm in ((rig, '_idle'), (body.data.shape_keys, '_idle_face')):      # a muted track, so that the idle travels along when the character is appended
        ac = bpy.data.actions[ID + nm]; tr = ob.animation_data.nla_tracks.new(); tr.name = 'idle'; sp = tr.strips.new('idle', 1, ac); tr.mute = True
        if getattr(sp, 'action_slot', 1) is None: sp.action_slot = ac.slots[0]
        sp.extrapolation = 'HOLD'; sp.repeat = 1
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, n; bpy.context.scene.frame_set(1)
