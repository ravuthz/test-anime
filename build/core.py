"""Village cast: shared helpers. Body from MPFB, everything else is numpy + bpy."""
import bpy, os, sys, math, time
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
import bl_ext.user_default.mpfb as mpfb
TG = os.path.join(os.path.dirname(mpfb.__file__), 'data', 'targets')
T0 = time.time()
def log(*a): print('LOG %.1f' % (time.time() - T0), *a, flush=True)
def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lin(h):
    if not isinstance(h, str): return tuple(h[:3])
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def nrm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
COL = [None]
def link(o): (COL[0] or bpy.context.scene.collection).objects.link(o); return o
def active(o):
    for q in bpy.context.view_layer.objects: q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
def getco(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', a); return a.reshape(-1, 3).astype(float)
def setco(o, P): o.data.vertices.foreach_set('co', np.asarray(P, np.float32).ravel()); o.data.update()
def mesh(name, V, F, mat=None, smooth=True):
    m = bpy.data.meshes.new(name); m.from_pydata(np.asarray(V, float).tolist(), [], [tuple(int(i) for i in f) for f in F]); m.update()
    if smooth: m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    o = link(bpy.data.objects.new(name, m))
    if mat: m.materials.append(mat)
    return o
def attrf(o, name, arr):
    a = o.data.attributes.get(name) or o.data.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(arr, np.float32))
def attrv(o, name, arr):
    a = o.data.attributes.get(name) or o.data.attributes.new(name, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.asarray(arr, np.float32).ravel())
def grid_faces(nu, nv, wrap=False, off=0):
    """Faces of a grid stored as [v][u]. wrap closes u."""
    F = []; m = nu if wrap else nu - 1
    for j in range(nv - 1):
        for i in range(m):
            a = j * nu + i; b = j * nu + (i + 1) % nu; F.append((off + a, off + b, off + b + nu, off + a + nu))
    return F
def vnormals(V, F):
    N = np.zeros_like(V); Q = np.array([f if len(f) == 4 else (*f, f[2]) for f in F])
    n = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]])
    for k in range(4): N += accum(Q[:, k], n, len(V))
    return nrm(N)
def accum(i, v, n):
    """Sum rows of v into n slots (fast np.add.at)."""
    return np.bincount(i, v, n) if v.ndim == 1 else np.stack([np.bincount(i, v[:, k], n) for k in range(v.shape[1])], 1)
def edges_of(F):
    E = np.concatenate([np.stack([np.array([f[i] for f in g]), np.array([f[(i + 1) % n] for f in g])], 1) for n in (3, 4) for g in [[f for f in F if len(f) == n]] if g for i in range(n)])
    E.sort(1); return np.unique(E, axis=0, return_counts=True)
def relax(V, F, times, lam=.5, pin=None, rim='slide'):
    V = V.copy(); E, cnt = edges_of(F); isrim = np.zeros(len(V), bool); isrim[E[cnt == 1].ravel()] = True; Er = E[cnt == 1]
    def step(sel, ee):
        A = accum(ee[:, 0], V[ee[:, 1]], len(V)) + accum(ee[:, 1], V[ee[:, 0]], len(V)); n = np.bincount(ee.ravel(), minlength=len(V))
        q = sel & (n > 0); l = lam if pin is None else (lam * (1 - pin))[q][:, None]; V[q] += l * (A[q] / n[q][:, None] - V[q])
    for _ in range(times):
        step(~isrim, E)
        if rim == 'slide': step(isrim, Er)
    return V
def taubin(V, F, times, pin):
    """Smoothing that keeps the volume."""
    V = V.copy(); E, _ = edges_of(F); n = np.maximum(np.bincount(E.ravel(), minlength=len(V)), 1)[:, None]; k = ((1 - pin) * (np.bincount(E.ravel(), minlength=len(V)) > 0))[:, None]      # loose points (teeth, lashes) stay
    for _ in range(times):
        for lam in (.5, -.53): V += lam * k * ((accum(E[:, 0], V[E[:, 1]], len(V)) + accum(E[:, 1], V[E[:, 0]], len(V))) / n - V)
    return V
def smooth_field(f, F, times, lam=.5):
    E, _ = edges_of(F); f = np.array(f, float); one = f.ndim == 1
    if not one and f.shape[1] > 6:      # bone weights: only the bones that are used
        c = np.nonzero(np.abs(f).max(0) > 1e-6)[0]
        if len(c) < f.shape[1]: f[:, c] = smooth_field(f[:, c], F, times, lam) if len(c) > 1 else f[:, c]; return f
    f = f[:, None] if one else f; n = np.bincount(E.ravel(), minlength=len(f)).astype(float); on = (n > 0)[:, None]; n = np.maximum(n, 1)[:, None]
    for _ in range(times):
        A = accum(E[:, 0], f[E[:, 1]], len(f)) + accum(E[:, 1], f[E[:, 0]], len(f)); f += lam * on * (A / n - f)
    return f[:, 0] if one else f
# ---- value noise (vectorised) ----
_R = np.random.default_rng(7).random((64, 64, 64))
def vnoise(p, seed=0):
    """Smooth noise -1..1 at points p (n,3)."""
    p = np.asarray(p, float) + seed * 17.31 + 1000; i = np.floor(p).astype(int); f = p - i; f = f * f * f * (f * (f * 6 - 15) + 10); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2]); r = r + w * _R[(i[:, 0] + a) & 63, (i[:, 1] + b) & 63, (i[:, 2] + c) & 63]
    return r * 2 - 1
def fbm(p, oct=3, seed=0): return sum(vnoise(np.asarray(p) * 2 ** k, seed + k) * .5 ** k for k in range(oct))

# ---- shader nodes ----
class N:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree
        s.b = next(n for n in s.t.nodes if n.type == 'BSDF_PRINCIPLED'); s.out = next(n for n in s.t.nodes if n.type == 'OUTPUT_MATERIAL')
    def n(s, k, **kw):
        x = s.t.nodes.new('ShaderNode' + k)
        for a, v in kw.items(): setattr(x, a, v)
        return x
    def l(s, a, b): s.t.links.new(a, b)
    def put(s, name, v):
        if hasattr(v, 'links'): s.l(v, s.b.inputs[name])
        else: s.b.inputs[name].default_value = (*v[:3], 1) if isinstance(v, (tuple, list)) and name.endswith('Color') else v
        return s
    def set(s, **kw):
        for a, v in kw.items(): s.put(a.replace('_', ' '), v)
        return s
    def math(s, op, a, b=None, c=None, clamp=False):
        x = s.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if hasattr(v, 'links'): s.l(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def mul(s, a, b): return s.math('MULTIPLY', a, b)
    def add(s, a, b): return s.math('ADD', a, b)
    def mix(s, f, a, b, blend='MIX'):
        x = s.n('Mix', data_type='RGBA', blend_type=blend)
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, 'links'): s.l(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*v[:3], 1)
        return x.outputs[2]
    def attr(s, n, out='Fac'): return s.n('Attribute', attribute_name=n).outputs[out]
    def noise(s, vec, scale, detail=4, rough=.55, stretch=None):
        x = s.n('TexNoise'); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough
        if stretch:
            m = s.n('Mapping'); m.inputs['Scale'].default_value = stretch; s.l(vec, m.inputs['Vector']); vec = m.outputs[0]
        if vec is not None: s.l(vec, x.inputs['Vector'])
        return x.outputs[0]
    def ramp(s, f, lo, hi, a=0., b=1., smooth=False):
        x = s.n('MapRange'); x.interpolation_type = 'SMOOTHSTEP' if smooth else 'LINEAR'
        if hasattr(f, 'links'): s.l(f, x.inputs[0])
        for i, v in enumerate((lo, hi, a, b)): x.inputs[i + 1].default_value = v
        return x.outputs[0]
    def xyz(s, v):
        x = s.n('SeparateXYZ'); s.l(v, x.inputs[0]); return x.outputs[0], x.outputs[1], x.outputs[2]
    def comb(s, x, y, z=0.):
        c = s.n('CombineXYZ')
        for i, v in enumerate((x, y, z)):
            if hasattr(v, 'links'): s.l(v, c.inputs[i])
            else: c.inputs[i].default_value = v
        return c.outputs[0]
    def bump(s, h, dist, strength=1., normal=None):
        b = s.n('Bump'); b.inputs['Distance'].default_value = dist; b.inputs['Strength'].default_value = strength; s.l(h, b.inputs['Height'])
        if normal is not None: s.l(normal, b.inputs['Normal'])
        return b.outputs[0]
    def tex(s, img, vec, interp='Cubic', ext='REPEAT', data=False):
        x = s.n('TexImage', image=img, interpolation=interp, extension=ext); s.l(vec, x.inputs[0]); return x.outputs[0]
def flat(name, c, rough=.6, metal=0., **k): return N(name).set(Base_Color=lin(c), Roughness=rough, Metallic=metal, **k).m
def image(name, arr, data=False):
    """arr (h,w) or (h,w,3), row 0 = bottom. Colours are linear when data is False (stored as float)."""
    a = np.asarray(arr, np.float32); a = np.repeat(a[..., None], 3, 2) if a.ndim == 2 else a
    im = bpy.data.images.new(name, a.shape[1], a.shape[0], float_buffer=True, is_data=True); px = np.ones((*a.shape[:2], 4), np.float32); px[..., :3] = a
    im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); return im

# ---- body ----
UN = 'expression/units/asian/'
KEYS = {'blink_L': 'eye-left-closure', 'blink_R': 'eye-right-closure', 'wide_L': 'eye-left-opened-up', 'wide_R': 'eye-right-opened-up', 'squint_L': 'eye-left-slit', 'squint_R': 'eye-right-slit',
        'jaw_open': 'mouth-open', 'smile': 'mouth-corner-puller', 'frown': 'mouth-depression', 'pucker': 'mouth-pursing', 'lips_part': 'mouth-part-later', 'grin': 'mouth-retraction', 'press': 'mouth-compression',
        'sneer': 'mouth-upward-retraction', 'brow_inner_L': 'eyebrows-left-inner-up', 'brow_inner_R': 'eyebrows-right-inner-up', 'brow_outer_L': 'eyebrows-left-extern-up', 'brow_outer_R': 'eyebrows-right-extern-up',
        'brow_up_L': 'eyebrows-left-up', 'brow_up_R': 'eyebrows-right-up', 'brow_down_L': 'eyebrows-left-down', 'brow_down_R': 'eyebrows-right-down'}
class Body: pass
def make_body(C):
    """MPFB body with the character's targets, height, head size, sculpt and an A-pose rest with lowered arms."""
    B = Body(); mac = TargetService.get_default_macro_info_dict(); mac.update(C['macro']); mac['race'] = C.get('race', dict(asian=.9, caucasian=.05, african=.05)); mac['height'] = .5
    H = HumanService.create_human(mask_helpers=False, macro_detail_dict=mac)
    for p, w in C.get('targets', {}).items():
        for q in ([p.replace('*', 'l'), p.replace('*', 'r')] if '*' in p else [p]): TargetService.load_target(H, os.path.join(TG, q + '.target.gz'), weight=w, name=os.path.basename(q))
    TargetService.bake_targets(H); P0 = getco(H)
    OV = C.get('over', {})
    for i, p in enumerate(OV):
        for q in ([p.replace('*', 'l'), p.replace('*', 'r')] if '*' in p else [p]): TargetService.load_target(H, os.path.join(TG, q + '.target.gz'), weight=0, name=f'over{i}{q[-9:]}_{q.count("/r-")}')
    XT = {'eyebig': ('eyes/l-eye-scale-incr', 'eyes/r-eye-scale-incr'), 'eyetall': ('eyes/l-eye-height2-incr', 'eyes/r-eye-height2-incr')}
    for a, t in KEYS.items(): TargetService.load_target(H, os.path.join(TG, UN + t + '.target.gz'), weight=0, name=a)
    for a, ts in XT.items():
        for i, t in enumerate(ts): TargetService.load_target(H, os.path.join(TG, t + '.target.gz'), weight=0, name=a + str(i))
    D = {}
    for a in list(KEYS) + [x + i for x in XT for i in '01']:
        q = np.empty(P0.size, np.float32); H.data.shape_keys.key_blocks[a].data.foreach_get('co', q); D[a] = q.reshape(-1, 3) - P0
    for a in XT: D[a] = D.pop(a + '0') + D.pop(a + '1')
    for i, p in enumerate(OV):
        for kb in H.data.shape_keys.key_blocks:
            if kb.name.startswith(f'over{i}') and not kb.name[len(f'over{i}')].isdigit(): q = np.empty(P0.size, np.float32); kb.data.foreach_get('co', q); P0 = P0 + (q.reshape(-1, 3) - getco(H)) * OV[p]
    H.shape_key_clear()
    names = {g.index: g.name for g in H.vertex_groups}; G = {n: np.zeros(len(P0), bool) for n in names.values()}
    for v in H.data.vertices:
        for g in v.groups: G[names[g.group]][v.index] = True
    P = P0.copy(); body = G['body']; skf = [tuple(p.vertices) for p in H.data.polygons if all(body[v] for v in p.vertices)]
    for a in ('smile', 'grin', 'sneer', 'frown'): D[a] = smooth_field(D[a], skf, 5)
    k = C['height'] / np.ptp(P[body][:, 2]); P *= k; P[:, 2] -= P[body][:, 2].min()
    nk = P[G['joint-neck']].mean(0) if 'joint-neck' in G else np.array([0, 0, C['height'] * .85])
    f = ss(nk[2] - .005, nk[2] + .07, P[:, 2])
    if C.get('headcut'):      # the larger head starts at the jaw line (low at the chin, higher at the nape), so the throat keeps its own size
        lp = P[G['lips']]; cz, cy = lp[:, 2].min() - .040, lp[:, 1].min() + .010; zb = cz - .012 + np.clip(P[:, 1] - cy, 0, .2) * .30; f = ss(zb - .050, zb + .004, P[:, 2]); log('head cut: chin %.3f neck joint %.3f' % (cz, nk[2]))
    f = f * (np.abs(P[:, 0]) < .2) * (C['head'] - 1) + 1; piv = np.array([0, nk[1], nk[2] + .02]); P = piv + (P - piv) * f[:, None]
    for a in D: D[a] = D[a] * k * f[:, None]
    B.G = G; B.body = body; B.D = D; B.F = [tuple(p.vertices) for p in H.data.polygons]
    if C.get('sculpt'): P = C['sculpt'](B, P)
    setco(H, P); rig = HumanService.add_builtin_rig(H, 'game_engine'); bpy.context.view_layer.update()
    # lower the arms, then make that the rest pose
    for s, sg in (('l', 1), ('r', -1)):
        pb = rig.pose.bones['upperarm_' + s]; M = pb.matrix.copy(); pv = M.translation.copy(); d = pb.vector.normalized(); cur = math.atan2(abs(d.x), -d.z); a = cur - math.radians(C.get('arm', 26))
        pb.matrix = Matrix.Translation(pv) @ Matrix.Rotation(sg * a, 4, 'Y') @ Matrix.Translation(-pv) @ M; bpy.context.view_layer.update()
    for s, sg in (('l', 1), ('r', -1)):
        if 'leg' in C:
            pb = rig.pose.bones['thigh_' + s]; ft = rig.pose.bones['foot_' + s]; pv = pb.head.copy(); d = ft.head - pv; a = math.atan2(abs(d.x) + 0, -d.z) if d.x * sg > 0 else 0; want = math.asin(min(1, max(-1, (C['leg'] - abs(pv.x)) / d.length))); M = pb.matrix.copy()
            pb.matrix = Matrix.Translation(pv) @ Matrix.Rotation(sg * (a - want), 4, 'Y') @ Matrix.Translation(-pv) @ M; bpy.context.view_layer.update()
            fM = ft.matrix.copy(); fp = fM.translation.copy(); ft.matrix = Matrix.Translation(fp) @ Matrix.Rotation(-sg * (a - want), 4, 'Y') @ Matrix.Translation(-fp) @ fM; bpy.context.view_layer.update()
        if C.get('heel'):
            for bn, an in (('foot_', C['heel']), ('ball_', -C['heel'])): pb = rig.pose.bones[bn + s]; M = pb.matrix.copy(); pv = M.translation.copy(); pb.matrix = Matrix.Translation(pv) @ Matrix.Rotation(math.radians(an), 4, 'X') @ Matrix.Translation(-pv) @ M; bpy.context.view_layer.update()
    Wn = [b.name for b in rig.data.bones]; bi = {b: i for i, b in enumerate(Wn)}; W = np.zeros((len(P), len(Wn)))
    names = {g.index: g.name for g in H.vertex_groups}
    for v in H.data.vertices:
        for g in v.groups:
            if names[g.group] in bi: W[v.index, bi[names[g.group]]] = g.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    Ms = np.array([np.array(rig.pose.bones[b].matrix @ rig.data.bones[b].matrix_local.inverted()) for b in Wn]); Ph = np.c_[P, np.ones(len(P))]
    P = np.einsum('vb,bij,vj->vi', W, Ms, Ph)[:, :3]
    for m in list(H.modifiers): H.modifiers.remove(m)
    setco(H, P); active(rig); bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.armature_apply(selected=False)
    if C.get('heel'):
        dz = C.get('lift', 0) - P[body][:, 2].min(); P[:, 2] += dz; bpy.ops.object.mode_set(mode='EDIT')
        for eb in rig.data.edit_bones: eb.use_connect = False
        for eb in rig.data.edit_bones: eb.head.z += dz; eb.tail.z += dz
        setco(H, P)
    bpy.ops.object.mode_set(mode='OBJECT')
    H.parent = None; B.P = P; B.W = W; B.bones = Wn; B.bi = bi; B.rig = rig; B.H = H; B.C = C
    B.J = {b.name: np.array(b.head_local) for b in rig.data.bones}; B.JT = {b.name: np.array(b.tail_local) for b in rig.data.bones}
    B.eye = {}
    for s in 'lr':
        q = P[G[f'helper-{s}-eye']]; B.eye[s] = (q.min(0) + q.max(0)) / 2
    B.ER = float(np.ptp(P[G['helper-l-eye']][:, 0]) / 2); B.S = C['height'] / 1.7
    lips = P[G['lips']]; B.mouth = np.array([0, lips[:, 1].min(), (lips[:, 2].min() + lips[:, 2].max()) / 2]); B.mw = lips[:, 0].max(); B.lip0, B.lip1 = lips[:, 2].min(), lips[:, 2].max()
    m = body & (np.abs(P[:, 0]) < .005) & (P[:, 2] > B.lip1) & (P[:, 2] < B.eye['l'][2]); B.nose = P[m][np.argmin(P[m][:, 1])]
    m = body & (np.abs(P[:, 0]) < .006) & (P[:, 2] < B.lip0 - .015) & (P[:, 2] > B.lip0 - .08); q = P[m]; B.chin = q[np.argmin(q[:, 1] + .35 * (q[:, 2] - q[:, 2].min()))]
    B.top = P[body][:, 2].max(); B.HS = (B.top - B.eye['l'][2]) / .108; B.skinF = [f for f in B.F if body[list(f)].all()]; B.N = vnormals(P, B.skinF)
    return B
def subset(B, mask, okf=None):
    F = [f for f in B.F if mask[list(f)].all() and (okf is None or okf(f))]; used = np.unique(np.concatenate([np.array(f) for f in F])); idx = np.full(len(B.P), -1); idx[used] = np.arange(len(used))
    return used, [tuple(int(i) for i in idx[list(f)]) for f in F]
