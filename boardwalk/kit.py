"""Boardwalk set: small helpers on top of ../build/core.py (meshes made of many copies, tubes, leaf and haze materials)."""
import sys, os; sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'build'))
import bpy, bmesh, addon_utils
addon_utils.enable('bl_ext.user_default.mpfb'); addon_utils.enable('cycles')
from core import *

SUN = nrm(np.array([-.58, .70, .30]))          # direction to the sun: low, behind the walkers on the left
HAZE = (.95, .60, .36)                          # colour of the warm evening air


class Bag:
    """Collects many small shapes into one mesh. Every point can carry numbers (tint, height ...) for the material."""
    def __init__(s): s.V = []; s.F = {}; s.A = {}; s.n = 0
    def add(s, V, F, **a):
        V = np.asarray(V, float).reshape(-1, 3); s.V.append(V)
        for f in (F if isinstance(F, list) and isinstance(F[0], np.ndarray) and F[0].ndim == 2 else [F]): f = np.asarray(f, int); s.F.setdefault(f.shape[1], []).append(f + s.n)      # F may be a list of face sets (three- and four-sided)
        for k, v in a.items(): s.A.setdefault(k, []).append(np.broadcast_to(np.asarray(v, float), len(V)).copy())
        s.n += len(V); return s
    def many(s, T, F, pos, R=None, scale=1., **a):
        """The same shape many times. Values: a number, one per copy (n), or one per point (1, k) / (n, k)."""
        T = np.asarray(T, float); pos = np.asarray(pos, float); n, k = len(pos), len(T); sc = np.asarray(scale, float)
        V = T[None] * (sc[:, None, :] if sc.ndim == 2 else sc[:, None, None] if sc.ndim == 1 else sc)
        if R is not None: V = np.einsum('nkj,nij->nki', V, R)
        V = V + pos[:, None]; Fa = [(np.asarray(f, int)[None] + (np.arange(n) * k)[:, None, None]).reshape(-1, np.shape(f)[1]) for f in (F if isinstance(F, list) and isinstance(F[0], np.ndarray) and F[0].ndim == 2 else [F])]; b = {}
        for key, v in a.items():
            v = np.asarray(v, float); b[key] = np.full(n * k, float(v)) if v.ndim == 0 else np.repeat(v, k) if v.ndim == 1 else np.broadcast_to(v, (n, k)).ravel()
        return s.add(V.reshape(-1, 3), Fa, **b)
    def make(s, name, mat, smooth=True):
        V = np.concatenate(s.V); m = bpy.data.meshes.new(name); m.vertices.add(len(V)); m.vertices.foreach_set('co', V.astype(np.float32).ravel())
        fs = [np.concatenate(v) for _, v in sorted(s.F.items())]; loops = np.concatenate([f.ravel() for f in fs]); size = np.concatenate([np.full(len(f), f.shape[1]) for f in fs]); start = np.r_[0, np.cumsum(size)[:-1]]
        m.loops.add(len(loops)); m.loops.foreach_set('vertex_index', loops.astype(np.int32)); m.polygons.add(len(size)); m.polygons.foreach_set('loop_start', start.astype(np.int32))
        try: m.polygons.foreach_set('loop_total', size.astype(np.int32))
        except Exception: pass
        m.update(calc_edges=True)
        if smooth: m.polygons.foreach_set('use_smooth', np.ones(len(m.polygons), bool))
        o = link(bpy.data.objects.new(name, m)); m.materials.append(mat)
        for k, v in s.A.items(): attrf(o, k, np.concatenate(v))
        log(name, len(V), 'points', len(size), 'faces'); return o


def ico(sub):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.); bm.verts.index_update(); V = np.array([v.co[:] for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free(); return V, F
def box(c, size):
    c = np.asarray(c, float); h = np.asarray(size, float) / 2; V = np.array([[x, y, z] for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]) * h + c
    return V, np.array([(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
def rz(a): a = np.asarray(a, float); c, s, z, o = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a); return np.stack([np.stack([c, -s, z], -1), np.stack([s, c, z], -1), np.stack([z, z, o], -1)], -2)
def ry(a): a = np.asarray(a, float); c, s, z, o = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a); return np.stack([np.stack([c, z, s], -1), np.stack([z, o, z], -1), np.stack([-s, z, c], -1)], -2)
def rx(a): a = np.asarray(a, float); c, s, z, o = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a); return np.stack([np.stack([o, z, z], -1), np.stack([z, c, -s], -1), np.stack([z, s, c], -1)], -2)
def tubes(P, rad, seg=6):
    """P (n, m, 3) centre lines, rad a number, (m,) or (n, m). Returns points and four-sided faces."""
    P = np.asarray(P, float); n, m, _ = P.shape; t = nrm(np.gradient(P, axis=1)); a = nrm(np.cross(t, np.array([.31, .95, .07]))); b = np.cross(t, a); an = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    r = np.broadcast_to(np.asarray(rad, float), (n, m))[..., None, None]; V = P[:, :, None] + (a[:, :, None] * np.cos(an)[None, None, :, None] + b[:, :, None] * np.sin(an)[None, None, :, None]) * r
    F = np.array(grid_faces(seg, m, True)); return V.reshape(-1, 3), (F[None] + (np.arange(n) * m * seg)[:, None, None]).reshape(-1, 4)
def lathe(prof, seg, wave=None):
    """prof (k, 2): radius and height. Returns a closed turned shape."""
    prof = np.asarray(prof, float); a = np.linspace(0, 2 * np.pi, seg, endpoint=False); w = np.ones(seg) if wave is None else wave(a)
    V = np.stack([np.outer(prof[:, 0], np.cos(a) * w), np.outer(prof[:, 0], np.sin(a) * w), np.repeat(prof[:, 1:], seg, 1)], -1).reshape(-1, 3); return V, np.array(grid_faces(seg, len(prof), True))


# ---- materials ----
def haze(m, d0, d1, amount=1., col=HAZE, strength=1.):
    """Far things fade into the warm air: the surface is mixed with a glow by its distance from the camera."""
    t = m.node_tree; out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket; cam = t.nodes.new('ShaderNodeCameraData'); mr = t.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
    for i, v in enumerate((d0, d1, 0., amount)): mr.inputs[i + 1].default_value = v
    em = t.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = strength; mx = t.nodes.new('ShaderNodeMixShader')
    t.links.new(cam.outputs['View Z Depth'], mr.inputs[0]); t.links.new(mr.outputs[0], mx.inputs[0]); t.links.new(src, mx.inputs[1]); t.links.new(em.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs[0]); return m
def leafy(s, col, through=.4, glow=None, rough=.5):
    """Thin green things let the low sun shine through."""
    s.put('Base Color', col); s.set(Roughness=rough); tr = s.n('BsdfTranslucent'); s.l(glow if glow is not None else col, tr.inputs['Color']); mx = s.n('MixShader'); mx.inputs[0].default_value = through
    s.l(s.b.outputs[0], mx.inputs[1]); s.l(tr.outputs[0], mx.inputs[2]); s.l(mx.outputs[0], s.out.inputs[0]); return s.m
def pos(s): return s.n('NewGeometry').outputs['Position']
