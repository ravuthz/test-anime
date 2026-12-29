"""anim.py -- posing by plain arithmetic (no scene update per step) and a walk whose feet stay where they are put.
The characters face -Y; +X is their left. All positions here are in the rig's own space."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix
import pose
from pose import FX, FY, FZ, relax_arm, look
pose.upd = lambda: None                      # the stand-in bones below need no scene update


class FB:
    """Stand-in for a pose bone: same names (matrix, head, tail), computed from the rest pose."""
    def __init__(s, sk, b):
        s.sk = sk; s.name = b.name; s.rest = b.matrix_local.copy(); s.parent = b.parent.name if b.parent else None; s.length = b.length; s.basis = Matrix()
        s.local = (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy()
    def base(s): return (s.sk.pb[s.parent].matrix @ s.local) if s.parent else s.local
    @property
    def matrix(s):
        c = s.sk.cache
        if s.name not in c: c[s.name] = s.base() @ s.basis
        return c[s.name]
    @matrix.setter
    def matrix(s, M): s.basis = s.base().inverted() @ M; s.sk.cache.clear()
    @property
    def head(s): return s.matrix.translation.copy()
    @property
    def tail(s): return s.matrix @ Vector((0, s.length, 0))

class Fast(pose.Poser):
    """The Poser of ../build/pose.py (turn, aim, reach, hand, curl) on stand-in bones."""
    def __init__(s, rig): s.rig = rig; s.cache = {}; s.pb = {b.name: FB(s, b) for b in rig.data.bones}; s.prev = {}
    def clear(s):
        for b in s.pb.values(): b.basis = Matrix()
        s.cache.clear()
    def carried(s, bone, p):
        """Where a point given in the rest pose is now, if it rides on this bone."""
        b = s.pb[bone]; return b.matrix @ (b.rest.inverted() @ Vector(p))
    def write(s, frame):
        for n, b in s.pb.items():
            pb = s.rig.pose.bones[n]; q = b.basis.to_quaternion(); p = s.prev.get(n)
            if p is not None and q.dot(p) < 0: q.negate()
            s.prev[n] = q.copy(); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=frame)
            if n == 'pelvis': pb.location = b.basis.translation; pb.keyframe_insert('location', frame=frame)

def sm(a, b, x):
    t = min(1., max(0., (x - a) / (b - a))); return t * t * (3 - 2 * t)
def RX(a): return Matrix.Rotation(a, 4, 'X')
def RZ(a): return Matrix.Rotation(a, 4, 'Z')


class Walker:
    """path(t) -> (x, y, heading) of the walker in the world (heading 0 faces -Y, positive turns to the walker's left ... towards +X).
    walks: the spans of time in which steps are taken. step: seconds per step. Feet are planted in the world and the legs reach for them."""
    def __init__(s, rig, path, walks, step=.6, width=None, lift=.07, heel=22., toe=13., drop=.03, yaw=8., roll=3., shift=.018, first='r'):
        s.rig = rig; s.P = P = Fast(rig); s.path = path; s.lift, s.heel, s.toe, s.drop, s.yaw, s.roll, s.shift = lift, math.radians(heel), math.radians(toe), drop, yaw, roll, shift
        R = lambda n: P.pb[n].rest; s.hip = R('pelvis').translation.copy(); s.an = {q: R('foot_' + q).translation.copy() for q in 'lr'}; s.bl = {q: R('ball_' + q).translation.copy() for q in 'lr'}
        s.La = {q: (R('calf_' + q).translation - R('thigh_' + q).translation).length for q in 'lr'}; s.Lb = {q: (R('foot_' + q).translation - R('calf_' + q).translation).length for q in 'lr'}
        s.wx = {q: (s.an[q].x if width is None else math.copysign(width / 2, s.an[q].x)) for q in 'lr'}; s.steps = {'l': [], 'r': []}; q = first
        def plant(q, c, th): v = RZ(th) @ Vector((s.wx[q], s.an[q].y, 0)); return (Vector((c[0] + v.x, c[1] + v.y)), th)
        x, y, th = path(walks[0][0]); s.start = {q: plant(q, (x, y), th) for q in 'lr'}
        for ta, tb in walks:
            n = max(1, round((tb - ta) / step)); T = (tb - ta) / n
            for i in range(1, n + 1):
                t1 = ta + i * T; a = path(t1); b = path(min(t1 + 1.2 * T, tb)); m = path(min(t1 + .6 * T, tb)); s.steps[q].append((t1 - .8 * T, t1, plant(q, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), m[2]), T)); q = 'l' if q == 'r' else 'r'
        s.log = []
    def foot(s, q, t):
        """Ankle position in the world, pitch (heel up > 0), how high the foot is lifted (0..1) and where the toes point."""
        st = s.steps[q]; i = sum(1 for a in st if a[1] <= t); frm = st[i - 1][2] if i else s.start[q]; an, bl = s.an[q], s.bl[q]
        def ankle(pl, al):
            p, th = pl; f = RZ(th) @ Vector((0, -1, 0)); flat = Vector((p.x, p.y, an.z)); piv = Vector((p.x, p.y, 0)) + f * ((an.y - bl.y) if al >= 0 else -.055); return piv + Matrix.Rotation(al, 4, RZ(th) @ Vector((1, 0, 0))) @ (flat - piv)
        if i < len(st):
            t0, t1, to, T = st[i]; k = min(1., ((to[0] - frm[0]).length + abs(to[1] - frm[1]) * .2) / .25)
            if t >= t0:                                        # in the air
                u = (t - t0) / (t1 - t0); e = u - math.sin(2 * math.pi * u) / (2 * math.pi); al = s.heel + (-s.toe - s.heel) * sm(.15, .9, u) + math.radians(10) * math.sin(math.pi * u) * (1 - u)
                p = ankle(frm, s.heel * k).lerp(ankle(to, -s.toe * k), e); p.z += s.lift * (.35 + .65 * k) * math.sin(math.pi * u) ** 1.2; return p, al * k, math.sin(math.pi * u) * (.35 + .65 * k), frm[1] + (to[1] - frm[1]) * e
            if t > t0 - .30 * T: al = s.heel * k * sm(t0 - .30 * T, t0, t); return ankle(frm, al), al, 0., frm[1]      # the heel comes off before the step
        if i:
            t0, t1, to, T = st[i - 1]; old = st[i - 2][2] if i > 1 else s.start[q]; k = min(1., (to[0] - old[0]).length / .25)
            if t < t1 + .14 * T: al = -s.toe * k * (1 - sm(t1, t1 + .14 * T, t)); return ankle(frm, al), al, 0., frm[1]          # the sole comes down after the heel
        return ankle(frm, 0.), 0., 0., frm[1]
    def root(s, t): x, y, th = s.path(t); return Matrix.Translation((x, y, 0)) @ RZ(th)
    def pose(s, t, body=None):
        P = s.P; P.clear(); pb = P.pb; M = s.root(t); Mi = M.inverted(); th = s.path(t)[2]; W = {q: s.foot(q, t) for q in 'lr'}; F = {q: (Mi @ W[q][0], W[q][1], W[q][2], W[q][3] - th) for q in 'lr'}; dy = F['l'][0].y - F['r'][0].y; up = F['l'][2] - F['r'][2]
        a, b = s.path(t - .02), s.path(t + .02); mv = min(1., math.hypot(b[0] - a[0], b[1] - a[1]) / .04 / .4); g = dict(dy=dy, up=up, t=t, moving=mv, walker=s)
        pos = s.hip + Vector((-s.shift * up, 0, -s.drop * (.45 + .55 * mv) + .014 * (abs(up) - .5) * mv)); rot = RZ(math.radians(s.yaw * dy / .5)) @ Matrix.Rotation(math.radians(s.roll * up), 4, 'Y') @ RX(math.radians(-1.5 * mv)); r0 = pb['pelvis'].rest.to_3x3().to_4x4()
        for _ in range(8):                                      # low enough that both legs reach their foot
            pb['pelvis'].matrix = Matrix.Translation(pos) @ rot @ r0; e = max((F[q][0] - pb['thigh_' + q].head).length - .992 * (s.La[q] + s.Lb[q]) for q in 'lr')
            if e <= 0: break
            pos.z -= e * 1.15 + .001
        for q in 'lr':
            A = pb['thigh_' + q].head; la, lb = s.La[q], s.Lb[q]; d = F[q][0] - A; L = min(d.length, (la + lb) * .9995); d.normalize(); x = (la * la - lb * lb + L * L) / (2 * L); r = math.sqrt(max(0, la * la - x * x)); k = RZ(F[q][3]) @ Vector((.10 * (1 if q == 'l' else -1), -1, 0)); k = (k - d * k.dot(d)).normalized()
            P.aim('thigh_' + q, A + d * x + k * r, pb['calf_' + q].head - A); P.aim('calf_' + q, A + d * L, pb['foot_' + q].head - pb['calf_' + q].head)
            pb['foot_' + q].matrix = Matrix.Translation(pb['foot_' + q].head) @ RZ(F[q][3]) @ RX(F[q][1]) @ pb['foot_' + q].rest.to_3x3().to_4x4()
            if F[q][1] > 0: pb['ball_' + q].matrix = Matrix.Translation(pb['ball_' + q].head) @ RZ(F[q][3]) @ pb['ball_' + q].rest.to_3x3().to_4x4()      # the toes stay flat while the heel rises
        P.turn('spine_01', FZ, -s.yaw * dy / .5 * .6); P.turn('spine_03', FZ, -s.yaw * dy / .5 * .9); P.turn('spine_02', FY, -s.roll * up * .7)
        if body: body(P, t, g)
        s.log.append((t, {q: (M @ pb['ball_' + q].head, F[q][1], F[q][2], (F[q][0] - pb['foot_' + q].head).length) for q in 'lr'})); return g
    def key(s, frame, t, body=None):
        g = s.pose(t, body); s.P.write(frame); x, y, th = s.path(t); s.rig.location = (x, y, 0); s.rig.rotation_mode = 'XYZ'; s.rig.rotation_euler = (0, 0, th); s.rig.keyframe_insert('location', frame=frame); s.rig.keyframe_insert('rotation_euler', frame=frame); return g
    def check(s):
        """Largest move of a planted foot between two frames, and the largest gap between a foot and the place it should reach (metres)."""
        slide = gap = 0.
        for (ta, a), (tb, b) in zip(s.log, s.log[1:]):
            for q in 'lr':
                gap = max(gap, a[q][3])
                if a[q][2] == 0 and b[q][2] == 0 and a[q][1] >= 0 and b[q][1] >= 0: slide = max(slide, (a[q][0] - b[q][0]).length)
        return slide, gap
