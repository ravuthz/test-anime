"""Tailoring tools: cut garments from the body surface, drape bands and sashes, knots, fringes, trims, jewellery."""
from core import *
from face import tubes
TEX = os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', 'tex')
def ridge(x, p=.75): return np.sin(np.pi * (x - np.floor(x))) ** p      # round folds with sharp valleys, 0..1
def subdivide(V, F, attrs, times=1):
    for _ in range(times):
        Q = np.array(F); n = len(V); E = np.stack([Q, np.roll(Q, -1, 1)], 2).reshape(-1, 2); E.sort(1); u, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.reshape(-1, 4); em = lambda a: np.concatenate([a, (a[u[:, 0]] + a[u[:, 1]]) / 2, a[Q].mean(1)])
        c = n + len(u) + np.arange(len(Q)); m = n + inv; V = em(V); attrs = {k: em(a) for k, a in attrs.items()}; F = np.concatenate([np.stack([Q[:, i], m[:, i], c, m[:, (i - 1) % 4]], 1) for i in range(4)])
    return V, F, attrs
def clip(V, F, f, attrs):
    """Keep the part of the mesh where f > 0, with a clean cut line."""
    f = np.where(np.abs(f) < 1e-7, 1e-7, f); V = [V]; At = {k: [a] for k, a in attrs.items()}; n = len(f); cache = {}; new = []; out = []
    for q in F:
        q = list(q); s = [f[i] > 0 for i in q]
        if all(s): out.append(tuple(q)); continue
        if not any(s): continue
        poly = []
        for i, a in enumerate(q):
            b = q[(i + 1) % len(q)]
            if s[i]: poly.append(a)
            if s[i] != s[(i + 1) % len(q)]:
                k = (min(a, b), max(a, b))
                if k not in cache: cache[k] = n + len(new); new.append((k[0], k[1], f[k[0]] / (f[k[0]] - f[k[1]])))
                poly.append(cache[k])
        if len(poly) > 2: out += [tuple(poly)] if len(poly) < 5 else [tuple(poly[:3]), (poly[0], *poly[2:])]
    if new:
        a, b, t = np.array([x[0] for x in new]), np.array([x[1] for x in new]), np.array([x[2] for x in new]); mixf = lambda A: A[a] * (1 - t.reshape(-1, *([1] * (A.ndim - 1)))) + A[b] * t.reshape(-1, *([1] * (A.ndim - 1))); V.append(mixf(V[0]))
        for k in At: At[k].append(mixf(At[k][0]))
    V = np.concatenate(V); At = {k: np.concatenate(a) for k, a in At.items()}; used = np.unique(np.concatenate([np.array(q) for q in out])); idx = np.full(len(V), -1); idx[used] = np.arange(len(used)); return V[used], [tuple(int(i) for i in idx[list(q)]) for q in out], {k: a[used] for k, a in At.items()}
def rims(F):
    """Ordered open edges of a mesh, following the face direction."""
    nxt = {}; seen = set()
    for q in F:
        for i, a in enumerate(q): seen.add((a, q[(i + 1) % len(q)]))
    for a, b in seen:
        if (b, a) not in seen: nxt[a] = b
    out = []
    while nxt:
        s = next(iter(nxt)); l = [s]; c = nxt.pop(s)
        while c != s and c in nxt: l.append(c); c = nxt.pop(c)
        out.append(l)
    return sorted(out, key=len, reverse=True)
def resample(P, n, extra=(), closed=False):
    if closed: P = np.r_[P, P[:1]]; extra = [np.r_[e, e[:1]] for e in extra]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, s[-1], n + 1)[:n] if closed else np.linspace(0, s[-1], n); f = lambda A: np.stack([np.interp(t, s, A[:, k]) for k in range(A.shape[1])], 1); return f(P), t, [f(e) for e in extra], s[-1]
def soften(P, times, closed=False):
    P = P.copy()
    for _ in range(times):
        if closed: P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
        else: P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    return P
def bvh_of(*parts):
    V = []; F = []
    for v, f in parts: o = len(V); V += [tuple(p) for p in np.asarray(v)]; F += [tuple(int(i) + o for i in q) for q in f]
    return BVHTree.FromPolygons(V, F)

# ---- materials ----
_img = {}
def img(name, data=False):
    k = (name, data)
    if k not in _img: im = bpy.data.images.load(os.path.join(TEX, name + '.png')); im = im if (name, not data) not in _img else im; im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; im.pack(); _img[k] = im
    return _img[k]
def fabric(name, tex, tile=.16, uv=False, rough=.85, sheen=.25, height=None, tint=None, mask=None, cav=.55, uvscale=(1, 1), fuzz=(1, .95, .9)):
    """tex on box-projected rest coordinates (tile metres per repeat) or on the UV map. The 'cav' attribute darkens the folds."""
    s = N(name)
    if uv: v = s.n('UVMap', uv_map='UVMap').outputs[0]; m = s.n('Mapping'); m.inputs['Scale'].default_value = (*uvscale, 1); s.l(v, m.inputs['Vector']); v = m.outputs[0]; q = s.n('TexImage', image=img(tex)); s.l(v, q.inputs[0]); hq = s.n('TexImage', image=img(height, True)) if height else None
    else:
        r = s.attr('rest', 'Vector'); m = s.n('Mapping'); m.inputs['Scale'].default_value = (1 / tile,) * 3; m.inputs['Rotation'].default_value = (0, 0, .0); s.l(r, m.inputs['Vector']); v = m.outputs[0]; q = s.n('TexImage', image=img(tex), projection='BOX', projection_blend=.18); s.l(v, q.inputs[0]); hq = s.n('TexImage', image=img(height, True), projection='BOX', projection_blend=.18) if height else None
    c = q.outputs[0]; big = s.noise(s.attr('rest', 'Vector'), 7, 3); c = s.mix(s.ramp(big, .3, .75, 0, .30), c, (.0, .0, .0)) if tint is None else s.mix(s.ramp(big, .3, .75, 0, .25), s.mix(1., c, lin(tint), 'MULTIPLY'), (0, 0, 0))
    c = s.mix(s.mul(s.attr('cav'), cav), c, (0.004, .003, .004)); s.put('Base Color', c)
    if hq: s.l(v, hq.inputs[0]); s.l(s.bump(hq.outputs[0], .0007, .55), s.b.inputs['Normal'])
    s.set(Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.45, Specular_IOR_Level=.25); s.b.inputs['Sheen Tint'].default_value = (*fuzz, 1)
    if mask: mq = s.n('TexImage', image=img(mask, True)); s.l(v, mq.inputs[0]); s.put('Metallic', s.mul(mq.outputs[0], .65)); s.put('Roughness', s.ramp(mq.outputs[0], 0, 1, rough, .38))
    return s.m
def lace_mat(name, col, tex='lace_a', tile=.13, uv=False, uvscale=(1, 1), low=.10, high=1., base=None):
    """Opacity from the lace drawing. base: attribute that makes the lace solid (a lining under it)."""
    s = N(name)
    if uv: m = s.n('Mapping'); m.inputs['Scale'].default_value = (*uvscale, 1); s.l(s.n('UVMap', uv_map='UVMap').outputs[0], m.inputs['Vector']); q = s.n('TexImage', image=img(tex, True)); s.l(m.outputs[0], q.inputs[0])
    else: m = s.n('Mapping'); m.inputs['Scale'].default_value = (1 / tile,) * 3; s.l(s.attr('rest', 'Vector'), m.inputs['Vector']); q = s.n('TexImage', image=img(tex, True), projection='BOX', projection_blend=.12); s.l(m.outputs[0], q.inputs[0])
    h = q.outputs[0]; a = s.ramp(h, .12, .75, low, high); b = lin(col); c = s.mix(s.ramp(h, .2, .95), tuple(x * .72 for x in b), tuple(min(1, x * 1.06) for x in b)); a = s.math('MAXIMUM', a, s.attr(base)) if base else a; c = s.mix(s.mul(s.attr('cav'), .4), c, tuple(x * .3 for x in b)); s.put('Base Color', c); s.put('Alpha', a); s.l(s.bump(h, .0010, .8), s.b.inputs['Normal']); s.set(Roughness=.8, Sheen_Weight=.3, Specular_IOR_Level=.25); return s.m
GOLD = lambda: flat('Gold', '#c98f3c', .28, 1.)

# ---- registration ----
def finish(B, o, W, rest=None, thick=0, sub=0, cav=None, uv=None):
    V = getco(o); attrv(o, 'rest', V if rest is None else rest); attrf(o, 'cav', np.zeros(len(V)) if cav is None else np.clip(cav, 0, 1))
    if uv is not None:
        l = o.data.uv_layers.new(name='UVMap'); li = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', li); l.data.foreach_set('uv', np.asarray(uv, np.float32)[li].ravel())
    B.extra_w = getattr(B, 'extra_w', {}); B.extra_w[o.name] = W; o['thick'] = float(thick); o['sub'] = int(sub); return o
def weights_near(B, SK, V, drop=(), smooth=None):
    kq = np.round(np.asarray(V) / .012).astype(int); _, first, inv = np.unique(kq, axis=0, return_index=True, return_inverse=True); _, _, i, b = SK.near(np.asarray(V)[first]); W = SK.take(B.W, i, b)[inv.ravel()]     # one lookup per 12 mm cell, smoothed below
    for n in B.bones:
        if n.startswith(tuple(drop)) if drop else False: W[:, B.bi[n]] = 0
    W = W / np.maximum(W.sum(1, keepdims=True), 1e-9)
    if smooth: W = smooth_field(W, *smooth); W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    return W
ARM = ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb'); HEAD = ('head',)
def arm_param(B, P):
    out = np.zeros(len(P))
    for s, sg in (('l', 1), ('r', -1)):
        a, b, c = B.J['upperarm_' + s], B.J['lowerarm_' + s], B.J['hand_' + s]; ab, bc = b - a, c - b; r1 = ((P - a) @ ab) / (ab @ ab); r2 = ((P - b) @ bc) / (bc @ bc); d1 = np.linalg.norm(P - a - np.clip(r1, 0, 1)[:, None] * ab, axis=1); d2 = np.linalg.norm(P - b - np.clip(r2, 0, 1)[:, None] * bc, axis=1); out = np.where(P[:, 0] * sg > 0, np.where(d1 <= d2, r1, 1 + r2), out)
    return out
class Hull:
    """Outline of the dressed body at every height, as if a belt were pulled around it."""
    def __init__(s, B, clouds, z0, z1, dz=.012):
        P = np.concatenate(clouds); s.z = np.arange(z0, z1 + dz, dz); s.a = np.linspace(-math.pi, math.pi, 121); D = np.stack([np.sin(s.a), -np.cos(s.a)], 1); s.cy = np.zeros(len(s.z)); s.r = np.zeros((len(s.z), 121))
        for i, z in enumerate(s.z): q = P[np.abs(P[:, 2] - z) < dz]; s.cy[i] = (q[:, 1].min() + q[:, 1].max()) / 2
        s.cy = np.convolve(np.pad(s.cy, 4, 'edge'), np.ones(9) / 9, 'valid')
        for i, z in enumerate(s.z): q = P[np.abs(P[:, 2] - z) < dz][:, :2] - (0, s.cy[i]); h = (D @ q.T).max(1); co = np.cos(s.a[:, None] - s.a[None]); s.r[i] = np.where(co > .05, h[None] / np.maximum(co, .05), 9).min(1)
        for _ in range(2): s.r[1:-1] = (s.r[:-2] + 2 * s.r[1:-1] + s.r[2:]) / 4
    def at(s, a, z):
        a = (np.asarray(a) + math.pi) % (2 * math.pi) - math.pi; z = np.clip(z, s.z[0], s.z[-1] - 1e-6); i = np.clip(((z - s.z[0]) / (s.z[1] - s.z[0])).astype(int), 0, len(s.z) - 2); f = (z - s.z[i]) / (s.z[1] - s.z[0]); q = (a + math.pi) / (2 * math.pi) * 120; j = np.clip(q.astype(int), 0, 119); g = q - j
        r = (s.r[i, j] * (1 - g) + s.r[i, j + 1] * g) * (1 - f) + (s.r[i + 1, j] * (1 - g) + s.r[i + 1, j + 1] * g) * f; return r, s.cy[i] * (1 - f) + s.cy[i + 1] * f
    def pos(s, a, z, off): r, cy = s.at(a, z); r = r + off; return np.stack([np.sin(a) * r, cy - np.cos(a) * r, z], -1)

# ---- pieces ----
def ring_cloth(B, SK, name, H, z0, z1, off, folds, mat, nu=260, nv=16, uvs=(6, .6), thick=.002, drop=ARM, roll=.006, tilt=None):
    """A band around the body (waistband, sash, belt). folds(a, v) -> bulge 0..1 times metres."""
    a = np.linspace(-math.pi, math.pi, nu, endpoint=False); v = np.linspace(0, 1, nv); A, Vv = np.meshgrid(a, v); z = z0 + (z1 - z0) * Vv + (tilt(A) if tilt else 0); d, c = folds(A, Vv); P = H.pos(A.ravel(), z.ravel(), (off + d + roll * (np.sin(np.pi * Vv) ** .5 - 1)).ravel()); F = grid_faces(nu, nv, True); o = mesh(name, P, F, mat); uv = np.stack([(A.ravel() + math.pi) / (2 * math.pi) * uvs[0], Vv.ravel() * uvs[1]], 1); return finish(B, o, weights_near(B, SK, P, drop, (F, 20)), thick=thick, cav=c.ravel(), uv=uv), P, F
def ribbon(name, L, mat, uvs=(1, 1), cav=None):
    """L: (n along, m across, 3) grid of points."""
    n, m, _ = L.shape; F = grid_faces(m, n); o = mesh(name, L.reshape(-1, 3), F, mat); s = np.cumsum(np.r_[0, np.linalg.norm(np.diff(L[:, m // 2], axis=0), axis=1)]); uv = np.stack(np.meshgrid(np.linspace(0, 1, m) * uvs[0], s * uvs[1]), -1).reshape(-1, 2); return o, F, uv
def grid_normals(L): du = np.gradient(L, axis=1); dv = np.gradient(L, axis=0); return nrm(np.cross(du, dv))
def hang(bvh, x0, x1, w0, w1, z0, z1, off, n=60, m=26, sgn=-1, folds=3.5, amp=.008, seed=0, slack=.12, w_top=None, y0=None, spread=1.):
    """Cloth hanging from z0 to z1 in front (sgn -1) or behind (sgn 1) of what is underneath."""
    t = np.linspace(0, 1, n); u = np.linspace(-.5, .5, m); L = np.zeros((n, m, 3)); C = np.zeros((n, m)); z = z0 + (z1 - z0) * t; w = w0 + (w1 - w0) * t ** spread
    if w_top: w = np.where(t < .15, w_top + (w - w_top) * ss(0, .15, t), w)
    for j in range(m):
        yp = None
        for i in range(n):
            x = x0 + (x1 - x0) * t[i] + u[j] * w[i]; h = bvh.ray_cast(Vector((x, sgn * 1.2, z[i])), Vector((0, -sgn, 0))); y = h[0].y + sgn * off if h[0] else (yp if yp is not None else 0); y = y if yp is None else (min(y, yp + slack * abs(z[1] - z[0])) if sgn < 0 else max(y, yp - slack * abs(z[1] - z[0]))); L[i, j] = (x, y, z[i]); yp = y
    if y0 is not None: k = ss(.10, 0, t)[:, None]; L[:, :, 1] = L[:, :, 1] * (1 - k) + y0 * k
    L[:, :, 1] = soften(L[:, :, 1], 5); L[:, :, 1] = soften(L[:, :, 1].T, 3).T; T_, U_ = np.meshgrid(t, u, indexing='ij'); ph = U_ * folds + .25 * vnoise(np.stack([U_.ravel() * 2, T_.ravel() * 2.2, 0 * U_.ravel()], 1), seed).reshape(U_.shape) + .1 * np.sin(T_ * 5 + seed); r = ridge(ph + .5); L[:, :, 1] += sgn * amp * r * (.5 + .5 * ss(0, .2, T_)); return L, (1 - r) * .8
def fringe(B, SK, name, edge, down, L, mat, n=26, rad=.0016, W=None, sides=4, seed=1, spread=.004):
    """Tassels along the last row of a cloth."""
    rng = np.random.default_rng(seed); E, _, _, _ = resample(edge, n); k = 9; t = np.linspace(0, 1, k); P = np.zeros((n * 3, k, 3)); d = nrm(np.asarray(down, float)); r = np.zeros((n * 3, k))
    for i in range(n):
        for j in range(3): a = j * 2.09 + rng.uniform(0, 6.28); l = L * rng.uniform(.85, 1.08); o = np.array([math.cos(a), math.sin(a), 0]) * rad * .8; tw = a + t * 5; P[i * 3 + j] = E[i] + d * (l * t)[:, None] + np.stack([np.cos(tw), np.sin(tw), 0 * t], 1) * rad * .7 + np.stack([rng.normal(0, spread) * t ** 1.5, rng.normal(0, spread * .6) * t ** 1.5, 0 * t], 1); r[i * 3 + j] = rad * np.interp(t, [0, .10, .16, .22, .85, 1], [.9, 1.25, .85, 1., .85, .25])
    V, F, who = tubes(P, r, sides); o = mesh(name, V, F, mat); attrf(o, 'tint', np.repeat(rng.random(n), 3)[who]); return finish(B, o, weights_near(B, SK, V, ARM) if W is None else np.tile(W, (len(V), 1)))
def over_shoulder(cloud, x0, w, zf, zb, off, n=150, m=30, folds=4, amp=.008, seed=0, slant=0., wb=None, xb=None):
    """Sash over one shoulder: every thread is pulled over the outline of the body in its own slice."""
    u = np.linspace(-.5, .5, m); L = np.zeros((n, m, 3)); w = np.broadcast_to(w, n) if np.ndim(w) else np.full(n, w)
    for j in range(m):
        x = x0 + u[j] * w.mean(); q = cloud[np.abs(cloud[:, 0] - x) < .013][:, 1:]; q = q[np.argsort(q[:, 0])]; h = []
        for p in q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) >= 0: h.pop()
            h.append(p)
        h = np.array(h); dn = np.linspace(0, 1, 12)[1:, None]; fr = h[0] + (np.array([h[0][0] + .012, zf]) - h[0]) * dn; bk = h[-1] + (np.array([h[-1][0] - .012, zb]) - h[-1]) * dn; c = np.r_[fr[::-1], h, bk]; top = len(fr) + np.argmax(h[:, 1]); f, _, _, _ = resample(c[:top + 1], n // 2); b, _, _, _ = resample(c[top:], n - n // 2 + 1); yz = soften(np.r_[f, b[1:]], 6); g = np.gradient(yz, axis=0); nn = nrm(np.stack([-g[:, 1], g[:, 0]], 1)); nn *= np.sign(((yz - yz.mean(0)) * nn).sum(1).mean()) or 1; yz = yz + nn * off; L[:, j, 1:] = yz
    t = np.linspace(-1, 1, n); xc = x0 + slant * np.abs(t) ** 1.5 * (t < 0) + (0 if xb is None else (xb - x0) * ss(.0, .8, t)); L[:, :, 0] = xc[:, None] + u[None] * w[:, None]; L = soften(L, 2); T_, U_ = np.meshgrid(t, u, indexing='ij'); ph = U_ * folds + .3 * vnoise(np.stack([U_.ravel() * 1.5, T_.ravel() * 2, 0 * U_.ravel()], 1), seed).reshape(U_.shape); r = ridge(ph + .5); L = L + grid_normals(L) * (amp * r)[..., None] * (1 if ((L - L.mean((0, 1))) * grid_normals(L)).sum() > 0 else -1); return L, (1 - r) * .8
def knot(B, SK, name, c, R, mat, bone, seed=0, turn=.5, uvs=(1.6, 1.2)):
    """A tied knot: a core of swirling folds and one loop over it."""
    out = []; nu, nv = 72, 40; a = np.linspace(-math.pi, math.pi, nu, endpoint=False); v = np.linspace(.02, math.pi - .02, nv); A, Vv = np.meshgrid(a, v); r = ridge(A * 7 / (2 * math.pi) + turn * np.cos(Vv) * 1.6 + .15 * np.sin(Vv * 5)); sc = 1 + .18 * r + .06 * np.sin(A * 2 + seed); P = np.stack([np.cos(Vv) * R[0] * sc, -np.sin(Vv) * np.cos(A) * R[1] * sc, np.sin(Vv) * np.sin(A) * R[2] * sc], -1).reshape(-1, 3) + c; W = np.zeros((len(P), len(B.bones))); W[:, B.bi[bone]] = 1; o = mesh(name, P, grid_faces(nu, nv, True), mat); out.append(finish(B, o, W, cav=((1 - r) * .9).ravel(), uv=np.stack([A.ravel() / 6.28 * uvs[0], Vv.ravel() / 3.14 * uvs[1]], 1)))
    n, m = 40, 22; t = np.linspace(-.62 * math.pi, .62 * math.pi, n); u = np.linspace(-1, 1, m); T_, U_ = np.meshgrid(t, u, indexing='ij'); r = ridge(U_ * 1.6 + .1 * np.sin(T_ * 3)); rr = 1.22 + .13 * r - .20 * U_ ** 4; tw = .35; x = U_ * R[0] * .52; y = -np.cos(T_) * R[1] * rr; z = np.sin(T_) * R[2] * rr; P = np.stack([x * math.cos(tw) + z * math.sin(tw), y, z * math.cos(tw) - x * math.sin(tw)], -1); o, F, uv = ribbon(name + '_loop', P + c, mat, (uvs[0] * .4, 9)); W = np.zeros((n * m, len(B.bones))); W[:, B.bi[bone]] = 1; out.append(finish(B, o, W, thick=.003, cav=((1 - r) * .9).ravel(), uv=uv)); return out
def edge_strip(B, name, V, F, W, mat, width, off=.0015, n=None, per=.10, inward=0., which=None, bulge=.0, closed=True, smooth=6):
    """Trim along the open edges of a garment. Goes outward from the edge by width; inward: part that lies on the cloth."""
    N_ = vnormals(V, [f if len(f) == 4 else (*f, f[2]) for f in F]); out = []
    for k, l in enumerate(rims(F)):
        if len(l) < 12 or (which is not None and not which(V[l])): continue
        P = V[l]; ln = np.linalg.norm(np.diff(np.r_[P, P[:1]], axis=0), axis=1).sum(); m = n or max(24, int(ln / .004)); P, s, (Nn, Ww), ln = resample(P, m, [N_[l], W[l]], True); P = soften(P, smooth, True); Nn = nrm(soften(Nn, 10, True)); t = nrm(np.roll(P, -1, 0) - np.roll(P, 1, 0)); o_ = nrm(np.cross(t, Nn)); rows = 7; G = np.zeros((rows, m + 1, 3)); v = np.linspace(0, 1, rows)
        for j in range(rows): q = P + o_ * (width * v[j] - inward) + Nn * (off + bulge * math.sin(math.pi * v[j])); G[j] = np.r_[q, q[:1]]
        reps = max(1, round(ln / per)); F2 = grid_faces(m + 1, rows); ob = mesh(f'{name}_{k}', G.reshape(-1, 3), F2, mat); uv = np.stack(np.meshgrid(np.linspace(0, reps, m + 1), 1 - v), -1).reshape(-1, 2); Wr = np.tile(np.r_[Ww, Ww[:1]], (rows, 1)); out.append(finish(B, ob, Wr, uv=uv))
    return out
def bead(c, r, nu=14, nv=9):
    a = np.linspace(0, 2 * math.pi, nu, endpoint=False); v = np.linspace(.01, math.pi - .01, nv); A, V_ = np.meshgrid(a, v); r = np.broadcast_to(r, 3); return np.stack([np.sin(V_) * np.cos(A) * r[0], np.sin(V_) * np.sin(A) * r[1], np.cos(V_) * r[2]], -1).reshape(-1, 3) + c, grid_faces(nu, nv, True)
def join(parts):
    V = []; F = []; o = 0
    for v, f in parts: V.append(v); F += [tuple(int(i) + o for i in q) for q in f]; o += len(v)
    return np.concatenate(V), F
def frame(n):
    n = nrm(np.asarray(n, float)); a = nrm(np.cross(n, [0, 0, 1.] if abs(n[2]) < .9 else [1., 0, 0])); return np.stack([a, np.cross(n, a), n], 1)
def rosette(c, n, R, petals=10, rings=2):
    """Round goldwork: dome, petals and beads, facing n."""
    M = frame(n); parts = [(lambda v, f: (v @ M.T + c, f))(*bead(np.zeros(3), (R * .34, R * .34, R * .30)))]
    for k in range(rings):
        rr = R * (.56 + .30 * k); m = petals + 6 * k
        for i in range(m): a = 2 * math.pi * i / m + k * .2; v, f = bead(np.array([math.cos(a) * rr, math.sin(a) * rr, 0]), R * (.17 - .045 * k), 8, 6); parts.append((v @ M.T + c, f))
    a = np.linspace(0, 2 * math.pi, 33)[:, None]; d = np.concatenate([np.stack([np.cos(a[:32, 0]) * R * q, np.sin(a[:32, 0]) * R * q, np.full(32, h)], 1) for q, h in ((.02, .10 * R), (.9, .06 * R), (1., 0), (.9, -.10 * R), (.02, -.10 * R))]); parts.append((d @ M.T + c, grid_faces(32, 5, True))); return join(parts)
def torus(c, n, R, r, nu=48, nv=10, sq=1.):
    M = frame(n); a = np.linspace(0, 2 * math.pi, nu, endpoint=False); b = np.linspace(0, 2 * math.pi, nv, endpoint=False); B_, A = np.meshgrid(b, a, indexing='ij'); v = np.stack([np.cos(A) * (R + r * np.cos(B_)), np.sin(A) * (R + r * np.cos(B_)), r * sq * np.sin(B_)], -1).reshape(-1, 3); F = [(j * nu + i, j * nu + (i + 1) % nu, ((j + 1) % nv) * nu + (i + 1) % nu, ((j + 1) % nv) * nu + i) for j in range(nv) for i in range(nu)]; return v @ M.T + c, F
def rigid(B, name, VF, mat, bone):
    o = mesh(name, *VF, mat); W = np.zeros((len(VF[0]), len(B.bones))); W[:, B.bi[bone]] = 1; return finish(B, o, W)
