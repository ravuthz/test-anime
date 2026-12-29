"""Combed hair: guide locks flow over the skull, then thousands of strands follow them."""
from core import *
from face import tubes
from cloth import soften

class Scalp:
    def __init__(s, B, extra=None):
        """extra: list of (V, F) the long hair must stay outside of (clothes)."""
        s.B = B; P = B.P; s.U = 2 * B.eye['l'][0]; s.ez = B.eye['l'][2]; hd = [f for f in B.skinF if P[list(f)][:, 2].min() > B.chin[2] - .02 and not B.G['ears'][list(f)].any()]; s.T = np.array([t for f in hd for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])
        s.skull = BVHTree.FromPolygons([tuple(v) for v in P], [tuple(int(i) for i in t) for t in s.T]); V = [tuple(v) for v in P]; F = [tuple(f) for f in B.skinF]
        for v, f in extra or []: o = len(V); V += [tuple(q) for q in v]; F += [tuple(int(i) + o for i in q) for q in f]
        s.all = BVHTree.FromPolygons(V, F); p = P[s.T]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); s.A = np.linalg.norm(n, axis=1) / 2
        q = P[np.unique(s.T)]; q = q[q[:, 2] > s.ez]; s.c = np.array([0, (q[:, 1].min() + q[:, 1].max()) / 2, s.ez + .15 * s.U]); s.ry = np.ptp(q[:, 1]) / 2; s.rx = q[:, 0].max(); s.rz = B.top - s.c[2]; s.earx = np.abs(P[B.G['ears']][:, 0]).max(); s.eary = P[B.G['ears']][:, 1].mean()
    def loc(s, p):
        """Head coordinates: x -1..1 side, y -1 face .. 1 back, z 0 eyes .. 1 top."""
        d = p - s.c; return np.stack([d[:, 0] / s.rx, d[:, 1] / s.ry, (p[:, 2] - s.ez) / (s.B.top - s.ez)], 1)
    def sample(s, maskf, n, rng):
        w = maskf(s.loc(s.B.P[s.T].mean(1))); a = s.A * np.clip(maskf_max(s, maskf), 0, 1); c = np.cumsum(a); m = int(n * 1.9) + 50; i = np.searchsorted(c, rng.uniform(0, c[-1], m)); r1 = np.sqrt(rng.random(m)); r2 = rng.random(m); bc = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1); p = (s.B.P[s.T[i]] * bc[..., None]).sum(1); keep = rng.random(m) < maskf(s.loc(p)); p = p[keep][:n]; nn = nrm((s.B.N[s.T[i]] * bc[..., None]).sum(1))[keep][:n]; return p, nn
    def comb(s, root, flow, L, npt, height, rng, free=None, grav=0., gap=.004, noise=0.):
        """Grow guides. flow(loc, pos, k, root loc) -> direction; height(t, i): distance above the skull along the lock."""
        n = len(root); P = np.zeros((n, npt, 3)); P[:, 0] = root; pos = root.copy(); L = np.broadcast_to(L, n); st = L / (npt - 1); rl = s.loc(root); prev = None
        for k in range(1, npt):
            t = k / (npt - 1); lo = s.loc(pos); d = nrm(flow(lo, pos, t, rl)); H = height(t, rl)
            if noise: d = nrm(d + noise * np.stack([vnoise(pos * 40 + 7.7 * a + rl * 3, a) for a in range(3)], 1))
            if prev is not None: d = nrm(d * .6 + prev * .4)
            new = pos + d * st[:, None]
            for i in range(n):
                q, nn, _, dist = s.skull.find_nearest(Vector(new[i])); q = np.array(q); nn = np.array(nn); v = new[i] - q; inside = v @ nn < 0; dist = -dist if inside else dist; h = H[i]
                if dist < h: new[i] = q + nn * (h if inside or dist < 1e-6 else dist + (h - dist) * .8) if not inside else q + nn * h
                elif free is None or not free(t, rl)[i]: new[i] = q + v / dist * (h + (dist - h) * .55)
                if new[i][2] < s.B.chin[2] + .03:
                    q, nn, _, dist = s.all.find_nearest(Vector(new[i])); q = np.array(q); nn = np.array(nn); v = new[i] - q
                    if v @ nn < gap: new[i] = q + nn * gap
            prev = nrm(new - pos); pos = pos + prev * st[:, None]; P[:, k] = pos
        return P
def maskf_max(s, f):
    p = s.B.P[s.T]; return np.max([f(s.loc(p[:, i])) for i in range(3)] + [f(s.loc(p.mean(1)))], 0)

def children(G, roots, rng, clump=.75, power=1.2, spread=.0, frizz=.0, lenvar=.12, flyaway=.03):
    """Every root follows its nearest guide; the offset closes towards the tip so that the locks end in points."""
    kd = KDTree(len(G)); [kd.insert(Vector(g[0]), i) for i, g in enumerate(G)]; kd.balance(); n = len(roots); npt = G.shape[1]; I = np.zeros((n, 3), int); D = np.zeros((n, 3))
    for i, r in enumerate(roots):
        h = kd.find_n(Vector(r), 3); I[i] = [q[1] for q in h] + [h[0][1]] * (3 - len(h)); D[i] = [q[2] for q in h] + [9.] * (3 - len(h))
    w = 1 / (D + 1e-4) ** 2; pick = np.argmax(w * rng.uniform(.5, 1, w.shape), 1); main = I[np.arange(n), pick]; w /= w.sum(1, keepdims=True); t = np.linspace(0, 1, npt); off = roots - G[main][:, 0]
    soft = (G[I] * w[..., None, None]).sum(1) - G[I][:, :, :1].transpose(0, 2, 1, 3)[:, 0].mean(1)[:, None] * 0; soft = soft - soft[:, :1] + roots[:, None]; hard = G[main] + off[:, None] * (1 - clump * t ** power)[None, :, None]; mix = rng.random(n)[:, None, None] ** 2 * .45; P = hard * (1 - mix) + soft * mix
    a = rng.normal(0, 1, (n, 3)); P += a[:, None] * (spread * np.sin(np.pi * np.clip(t, 0, 1) * .85))[None, :, None]
    if frizz: ph = rng.uniform(0, 6.28, (n, 3)); fr = rng.uniform(2, 5, (n, 3)); P += frizz * np.sin(ph[:, None] + fr[:, None] * t[None, :, None] * 6.28) * (t ** 1.2)[None, :, None]
    f = rng.random(n) < flyaway; P[f] += (rng.normal(0, 1, (n, 3))[f][:, None] * (t ** 1.5)[None, :, None]) * .010
    L = 1 - lenvar * rng.random(n) ** 2 * 2; tt = L[:, None] * t[None] * (npt - 1); i = np.clip(tt.astype(int), 0, npt - 2); fr = (tt - i)[..., None]; r = np.arange(n)[:, None]; return P[r, i] * (1 - fr) + P[r, i + 1] * fr, main

def curves(name, P, rad, tint, mat, bone='head'):
    n, k, _ = P.shape; cu = bpy.data.hair_curves.new(name); cu.add_curves([k] * n); o = link(bpy.data.objects.new(name, cu)); pa = cu.attributes.get('position') or cu.attributes.new('position', 'FLOAT_VECTOR', 'POINT'); pa.data.foreach_set('vector', P.astype(np.float32).ravel())
    ra = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); prof = np.interp(np.linspace(0, 1, k), [0, .1, .6, 1], [.8, 1, .9, .12]); ra.data.foreach_set('value', (rad * prof[None] * np.random.default_rng(2).uniform(.75, 1.2, n)[:, None]).astype(np.float32).ravel())
    for nm, v in tint.items(): a = cu.attributes.new(nm, 'FLOAT', 'CURVE'); a.data.foreach_set('value', np.asarray(v, np.float32))
    cu.materials.append(mat); o['bone'] = bone; return o
def strand_mat(name, col, col2, grey=None, rough=.30):
    s = N(name); h = s.n('BsdfHairPrincipled'); h.parametrization = 'COLOR'; h.inputs['Roughness'].default_value = rough; h.inputs['Radial Roughness'].default_value = .45; c = s.mix(s.math('POWER', s.attr('tint'), 2.), lin(col), lin(col2))
    if grey: c = s.mix(s.attr('grey'), c, lin(grey))
    if 'Random Roughness' in h.inputs: h.inputs['Random Roughness'].default_value = .15
    s.l(c, h.inputs['Color']); s.l(h.outputs[0], s.out.inputs[0]); return s.m

def curl(G, rng, amp, wave):
    """Soft waves along the guide locks: every lock swings around its own line."""
    n, k, _ = G.shape; s = np.cumsum(np.linalg.norm(np.diff(G, axis=1, prepend=G[:, :1]), axis=2), 1); t = nrm(np.gradient(G, axis=1)); a = nrm(np.cross(t, rng.normal(0, 1, (n, 1, 3)))); b = np.cross(t, a); ph = rng.uniform(0, 6.28, (n, 1)); w = s * 6.28 / (wave * rng.uniform(.8, 1.25, (n, 1))) + ph; e = (np.linspace(0, 1, k) ** .8)[None, :, None]; return G + (a * np.cos(w)[..., None] + b * np.sin(w)[..., None]) * amp * e
# ---------------- styles ----------------
def line(x, pts): return np.interp(np.abs(x), [p[0] for p in pts], [p[1] for p in pts])
def scalp_mask(front, side, nape):
    """front: hairline height over |x|; side: how low the hair starts at the ears; nape: how low at the back."""
    def f(q):
        x, y, z = q.T; fl = line(x, front); y0 = -.55; lim = np.where(y < y0, fl, np.interp(y, [y0, -.12, .12, .45, .8], [front[-1][1], side[0], side[1], nape + .12, nape])); lim = np.where((y < -.1) & (np.abs(x) < .8), np.maximum(lim, fl), lim); return ss(-.03, .05, z - lim)
    return f
def lock_noise(rl, seed, k=1.): return np.stack([vnoise(rl * 2.3 * k + 11 * a, seed + a) for a in range(3)], 1)

def hero(SC, C, rng):
    U = SC.U; mask = scalp_mask([(0, .53), (.25, .58), (.62, .50), (.85, .26)], (-.10, .0), -.46); g, gn = SC.sample(mask, 250, rng); rl = SC.loc(g); part = .12
    rnd = rng.random(len(g)); front = (1 - ss(-.75, -.05, rl[:, 1])) * ss(.45, .7, rl[:, 2]); sgn = np.tanh((rl[:, 0] + rng.normal(0, .10, len(g)) - part) / .16); nz = lock_noise(rl, 3); near = ss(.62, .86, np.abs(rl[:, 0])) * (rl[:, 1] < .30) * (rl[:, 2] < .62)
    def flow(q, p, t, r):
        x, y, z = q.T; o = np.abs(q[:, 0]); sx = sgn * np.where(front > .3, 1, .6) * (1 - .8 * near); up = front * (1 - ss(.0, .26, t)) * .7; fall = ss(.25, .8, t) * front
        d = np.stack([sx * (.35 + .75 * front) * (1 - .75 * ss(.75, 1.05, o)), .85 - 1.05 * front * (1 - ss(.15, .55, t)) + .25 * (1 - front), up - .30 - 1.0 * ss(.3, 1.0, o) * (1 - up) - .9 * ss(.15, .75, y) - .55 * fall], 1)
        flick = ss(.72, 1., t) * (rl[:, 2] < .55); d[:, 2] += flick * .75; d[:, 0] += flick * np.sign(q[:, 0]) * .6; d[:, 1] += flick * .35 + near * 1.5; d[:, 2] += near * .75; return d + nz * .30
    H = lambda t, r: U * (.02 + (.18 + .30 * ss(.35, .9, r[:, 2]) + .20 * front) * np.sin(np.pi * min(1, .15 + t * .75)) ** .8 * (.6 + .8 * rnd) * (.5 + .5 * ss(.0, .22, np.abs(rl[:, 0] - part)))); L = U * (1.12 + .62 * ss(.3, .9, rl[:, 2]) + .50 * ss(.2, .8, rl[:, 1]) + .62 * front) * rng.uniform(.8, 1.15, len(g)) * (1 - .25 * near)
    G = SC.comb(g, flow, L, 14, H, rng, free=lambda t, r: np.full(len(r), t > .62)); r, _ = SC.sample(mask, 30000, rng); P, m = children(G, r, rng, .88, 1.1, .0007, .0005, flyaway=.010); return [(P, dict(tint=rng.random(len(P))), .00009)], mask

def friend(SC, C, rng):
    """Thick tousled hair: tall on top, locks that point every way, a fringe of pointed locks to the brows, the ears free, a shaggy nape."""
    U = SC.U; mask = scalp_mask([(0, .49), (.4, .52), (.65, .45), (.85, .16)], (-.16, -.04), -.44); g, gn = SC.sample(mask, 420, rng); rl = SC.loc(g); n = len(g); rnd = rng.random(n); nz = lock_noise(rl, 9, 1.8); fringe = (1 - ss(-.75, -.15, rl[:, 1])) * ss(.45, .65, rl[:, 2]); near = ss(.62, .86, np.abs(rl[:, 0])) * (rl[:, 1] < .28) * (rl[:, 2] < .60); top = ss(.5, .85, rl[:, 2]); swirl = rng.normal(0, 1, n); wild = (rng.random(n) < .28) * (1 - near) * (1 - .8 * fringe)
    sideb = ss(.6, .85, np.abs(rl[:, 0])) * (rl[:, 1] < .35) * (rl[:, 2] < .75); nape = ss(.3, .7, rl[:, 1]) * (1 - ss(.2, .5, rl[:, 2])); fl_ = rng.uniform(F_LEN[0], F_LEN[1], n)
    def flow(q, p, t, r):
        x, y, z = q.T; o = np.abs(x); d = np.stack([np.tanh((x + .15) / .35) * (.45 + .30 * top) + F_SWEEP * fringe * ss(.2, .8, t), .35 - 1.30 * fringe * (1 - .62 * ss(.25, .65, t)) - .35 * top + .35 * (1 - top), 1.15 * top * (1 - ss(.05, .55, t)) - .55 - .8 * ss(.45, 1, o) - .7 * ss(.3, .8, y) - 1.5 * fringe * ss(.2, .7, t)], 1)
        a = swirl * .9 * t * (1 - .7 * fringe); d[:, 0], d[:, 1] = d[:, 0] * np.cos(a) - d[:, 1] * np.sin(a), d[:, 0] * np.sin(a) + d[:, 1] * np.cos(a); fl = ss(.55, 1, t) * wild; d[:, 2] += fl * .55 - .60 * ss(.40, 1, t) * (1 - near) * (1 - wild); d[:, 0] += fl * np.sign(x) * .25; d[:, 1] += fl * .15 * np.sign(y + .2) + near * 1.5 + 1.2 * sideb + .9 * nape * ss(.5, 1, t); d[:, 2] += near * .7 - .7 * ss(.55, .95, o) * t * (1 - near) + .5 * nape * ss(.6, 1, t); return d + nz * .40
    H = lambda t, r: U * (.02 + (.19 + .47 * top + F_LIFT * fringe) * (1 - .45 * ss(.6, .95, np.abs(rl[:, 0])) * (1 - top)) * np.sin(np.pi * min(1, .12 + t * .72)) ** .75 * (.45 + 1.0 * rnd)); L = U * (1.0 + .60 * top + .30 * fringe) * rng.uniform(.8, 1.2, n) * (1 - .30 * near) * (1 - .30 * (1 - top) * ss(-.1, .4, rl[:, 1])) * (1 - fringe * fl_) * (1 - .45 * sideb) * (1 + .5 * nape)
    G = SC.comb(g, flow, L, 14, H, rng, free=lambda t, r: np.full(len(r), t > .45)); G = curl(G, rng, U * .085, U * 1.3); r, _ = SC.sample(mask, 52000, rng); P, m = children(G, r, rng, .86, 1.1, .0012, .0008, flyaway=.02); return [(P, dict(tint=rng.random(len(P))), .00010)], mask
F_LEN = (-.15, .35); F_SWEEP = .45; F_LIFT = .12      # fringe: how much shorter each lock is, how far it sweeps to his left, how far it stands off the forehead

def elder(SC, C, rng):
    U = SC.U
    def mask(q):
        x, y, z = q.T; hi = np.interp(y, [-.5, -.2, .3, .7, 1], [.08, .42, .47, .40, .34]); lo = np.interp(y, [-.42, -.2, .12, .4, .8], [.12, -.02, .06, -.30, -.42]); return ss(-.03, .05, z - lo) * ss(-.02, .07, hi - z) * ss(-.50, -.32, y)
    g, gn = SC.sample(mask, 260, rng); rl = SC.loc(g); rnd = rng.random(len(g)); nz = lock_noise(rl, 5, 1.6); sd = 1 - ss(.35, .8, rl[:, 1])
    def flow(q, p, t, r): x, y, z = q.T; return np.stack([np.sign(x) * (.55 * sd + .15), .75 * sd + .35, .35 * sd * (1 - t) * (rl[:, 2] > .2) - .45 - .5 * t], 1) + nz * .75 + np.stack([np.sin(7 * t + 6 * rnd), np.cos(6 * t + 5 * rnd), np.sin(8 * t + 9 * rnd)], 1) * .42
    H = lambda t, r: U * (.02 + .46 * t ** .8 * (.4 + rnd)); G = SC.comb(g, flow, U * rng.uniform(.75, 1.45, len(g)), 14, H, rng, free=lambda t, r: np.full(len(r), t > .25)); r, _ = SC.sample(mask, 8000, rng); P, m = children(G, r, rng, .84, .9, .0014, .0034, flyaway=.12); out = [(P, dict(tint=rng.random(len(P))), .000085)]
    wisp = lambda q: ss(.55, .75, q[:, 2]) * .5; r, _ = SC.sample(wisp, 22, rng); G2 = SC.comb(r, lambda q, p, t, l: np.stack([q[:, 0], q[:, 1] * .3 + .3, np.full(len(q), .6 - t * 1.2)], 1) + lock_noise(l, 8, 3) * .9, U * .28, 8, lambda t, l: U * np.full(len(l), .16 * t), rng, free=lambda t, l: np.full(len(l), True)); out.append((G2, dict(tint=rng.random(len(G2))), .00005)); return out, mask

def madam(SC, C, rng):
    U = SC.U; mask = scalp_mask([(0, .56), (.3, .60), (.6, .52), (.85, .30)], (.02, .02), -.38); g, gn = SC.sample(mask, 520, rng); rl = SC.loc(g); rnd = rng.random(len(g)); bun = np.array([0, SC.c[1] + SC.ry * 1.22, SC.ez - .62 * U]); SC.bun = bun; front = (1 - ss(-.7, .1, rl[:, 1])) * ss(.35, .6, rl[:, 2]); end = bun + np.stack([rl[:, 0] * .22 * U, np.full(len(g), -.20 * U), (rl[:, 2] - .3) * .28 * U], 1)
    def flow(q, p, t, r): x, y, z = q.T; to = nrm(end - p); a = ss(.15, .85, t)[()] ; d = np.stack([np.tanh((rl[:, 0] - .05) / .22) * 1.55 * front * (1 - ss(.35, .75, t)), np.full(len(p), .45), .30 * front * (1 - ss(0, .14, t)) - .75 * front * ss(.12, .45, t) - .1], 1); return d * (1 - a) + to * (a + .35) + lock_noise(rl, 2) * .10
    L = np.linalg.norm(end - g, axis=1) * 1.30; H = lambda t, r: U * (.02 + (.17 + .12 * front + .08 * ss(.5, .9, rl[:, 2])) * np.sin(np.pi * min(1, .1 + t * .85)) ** .8 * (.8 + .4 * rnd)); G = SC.comb(g, flow, L, 16, H, rng); w = ss(.72, 1, np.linspace(0, 1, 16))[None, :, None]; G = G * (1 - w) + end[:, None] * w
    r, _ = SC.sample(mask, 30000, rng); P, m = children(G, r, rng, .45, 1.6, .0006, .0004, lenvar=.02, flyaway=.012); q = SC.loc(r); streak = np.clip((1 - ss(-.72, -.10, q[:, 1])) * ss(.28, .5, q[:, 2]) * (.55 + .45 * np.sin(q[:, 0] * 17 + 1)) * 1.25 + .06, 0, 1); grey = (rng.random(len(r)) < streak * .85).astype(float) * rng.uniform(.6, 1, len(r)); out = [(P, dict(tint=rng.random(len(P)), grey=grey), .00009)]
    # bun: three ropes of hair wound into a coil
    ng = 0; paths = []
    for j in range(5):
        a = np.linspace(0, 2 * math.pi * 1.35, 40) + j * 1.27; R = U * (.60 - .09 * j); th = U * .235; tilt = .5 * j; ce = bun + np.array([0, U * (-.04 + .085 * j), 0]); pa = np.stack([np.cos(a) * R, np.sin(a * 2 + tilt) * U * .05, np.sin(a) * R * .86], 1) + ce; n = 3400; rr = np.sqrt(rng.random(n)) * th; ph = rng.uniform(0, 6.28, n); tw = ph[:, None] + a[None] * 1.6; tn = nrm(np.gradient(pa, axis=0)); n1 = np.tile([0., 1., 0.], (40, 1)); n2 = nrm(np.cross(tn, n1)); env = np.sin(np.pi * np.linspace(.04, .96, 40)) ** .35; paths.append(pa[None] + (np.cos(tw)[..., None] * n1[None] + np.sin(tw)[..., None] * n2[None]) * (rr[:, None] * env[None])[..., None])
    Q = np.concatenate(paths); out.append((Q, dict(tint=rng.random(len(Q)), grey=(rng.random(len(Q)) < .10) * .6), .00010))
    # one loose lock at the left temple
    n = 60; k = 16; t = np.linspace(0, 1, k); a = SC.project_front(.98, .22) if False else None; r0 = SC.sample(lambda q: (np.abs(q[:, 0] - .86) < .09) * (np.abs(q[:, 2] - .30) < .10) * (q[:, 1] < -.15) * 1., n, rng)[0]
    if len(r0): b = r0.mean(0); pa = np.stack([b[0] + U * (.05 + .16 * np.sin(t * 2.6)), b[1] - U * (.10 * np.sin(t * 3.)), b[2] - U * 1.55 * t], 1); pa[-4:, 0] -= U * np.array([.01, .05, .11, .19]); Q = pa[None] + (r0 - b)[:, None] * (1 - .92 * t ** .6)[None, :, None]; out.append((Q, dict(tint=rng.random(len(Q)), grey=rng.random(len(Q)) * .8), .00008))
    return out, mask

def maiden(SC, C, rng):
    U = SC.U; B = SC.B; out = []; mask = scalp_mask([(0, .51), (.35, .53), (.62, .46), (.86, .26)], (-.02, .0), -.38); g, gn = SC.sample(mask, 620, rng); rl = SC.loc(g); rnd = rng.random(len(g)); n = len(g); front = (1 - ss(-.7, .1, rl[:, 1])) * ss(.35, .6, rl[:, 2]); sh = B.J['upperarm_l']; lockR = (np.abs(rl[:, 0]) > .35) & (rl[:, 1] < .55) & (rng.random(n) < np.where(rl[:, 0] < 0, .62, .22)); sd_ = np.where(rl[:, 0] < 0, -1., 1.); ang = np.arctan2(rl[:, 0], rl[:, 1] + .35); tuck = (rl[:, 0] > .45) * (rl[:, 1] < .15) * (rl[:, 2] < .7)      # her left side goes behind the ear
    zend = B.J['pelvis'][2] + .02 + .20 * rnd ** 1.3 + .05 * np.abs(rl[:, 0]); zend = np.where(lockR, B.J['spine_02'][2] - .02 + .14 * rnd, zend); xb = np.clip(rl[:, 0], -1, 1) * .118 + rng.normal(0, .012, n); yb = B.P[B.body & (np.abs(B.P[:, 2] - B.J['spine_03'][2]) < .03) & (np.abs(B.P[:, 0]) < .1)][:, 1].max() + .025; fx = sd_ * (.095 + .05 * rng.random(n)); fy = B.P[B.body & (np.abs(B.P[:, 2] - B.J['spine_03'][2]) < .04) & (np.abs(B.P[:, 0] + .09) < .02)][:, 1].min() - .012; ph = rng.uniform(0, 1.2, n) + ang * 2
    def flow(q, p, t, r):
        x, y, z = q.T; low = ss(.42, -.10, z)[()]; d = np.stack([np.tanh((rl[:, 0] - .02) / .30) * (.60 * front + .12) * (1 - .8 * ss(.7, 1.0, np.abs(x))), np.where(lockR, .30, .85) + 0 * x, .30 * front * (1 - ss(0, .10, t)) - .25 - 1.1 * ss(.35, 1., np.abs(x)) - 1.2 * ss(.3, .85, y)], 1); d[:, 1] += 1.3 * tuck * (1 - ss(.25, .5, t)); d[:, 2] += .7 * tuck * (1 - ss(.2, .45, t))
        tx = np.where(lockR, fx, xb); ty = np.where(lockR, fy, yb); dz = np.maximum(p[:, 2] - (B.J['neck_01'][2] + .01), 0); go = np.stack([(tx - p[:, 0]) * 5, (ty - p[:, 1]) * np.where(lockR, 7., 16.), np.full(n, -1.)], 1); wave = np.sin((SC.ez - p[:, 2]) * 30 + ph * 1.0) * .10 * ss(0, .16, SC.ez - p[:, 2]); go[:, 0] += wave; go[:, 1] += np.cos((SC.ez - p[:, 2]) * 27 + ph) * .05 * ss(.05, .2, SC.ez - p[:, 2]); return d * (1 - low)[:, None] + go * low[:, None] + lock_noise(rl, 4) * .10 * (1 - low)[:, None]
    L = (g[:, 2] - zend) * 1.10 + U * .5 * ss(.3, 1, rl[:, 2]); H = lambda t, r: U * (.03 + (.07 + .06 * front + .05 * ss(.45, .95, rl[:, 2])) * ss(-.05, .26, t) * (.75 + .5 * rnd) * (.42 + .58 * ss(.0, .30, np.abs(rl[:, 0] - .02)))); G = SC.comb(g, flow, L, 34, H, rng, free=lambda t, r: np.full(n, t > .3), gap=.012); G = np.stack([soften(q, 3) for q in G]); zc_ = B.chin[2]; tipz = G[:, :, 2].min(1, keepdims=True); G[:, :, 2] = np.where(G[:, :, 2] < zc_, zc_ - (zc_ - G[:, :, 2]) * (zc_ - zend)[:, None] / np.maximum(zc_ - tipz, .04), G[:, :, 2])      # every lock reaches its length
    s_ = np.cumsum(np.linalg.norm(np.diff(G, axis=1, prepend=G[:, :1]), axis=2), 1); amp = .040 * ss(SC.ez - .10, SC.ez - .42, G[:, :, 2]); wv = s_ * 2 * math.pi / .20 + ph[:, None] * 1.6; G[:, :, 0] += amp * np.sin(wv); G[:, :, 1] += amp * .55 * np.cos(wv)
    r, _ = SC.sample(mask, 26000, rng); P, m = children(G, r, rng, .62, 1.3, .0012, .0012, lenvar=.26, flyaway=.006)
    # keep every strand outside the clothes: height maps of the back and of the chest
    xs = np.linspace(-.26, .26, 80); zs = np.linspace(.75, SC.ez, 90); back = np.full((90, 80), -.5); frt = np.full((90, 80), .5)
    for i, z in enumerate(zs):
        for j, x in enumerate(xs):
            q = SC.all.ray_cast(Vector((x, 1., z)), Vector((0, -1, 0))); back[i, j] = q[0].y if q[0] else -.5; q = SC.all.ray_cast(Vector((x, -1., z)), Vector((0, 1, 0))); frt[i, j] = q[0].y if q[0] else .5
    fx_ = np.clip((P[..., 0] + .26) / .52 * 79, 0, 78.99); fz_ = np.clip((P[..., 2] - .75) / (SC.ez - .75) * 89, 0, 88.99); i, j = fz_.astype(int), fx_.astype(int); bk = np.max([back[i, j], back[i + 1, j], back[i, j + 1], back[i + 1, j + 1]], 0); fr = np.min([frt[i, j], frt[i + 1, j], frt[i, j + 1], frt[i + 1, j + 1]], 0); lay = (.003 + .017 * rnd[m] + rng.uniform(0, .007, len(P)))[:, None]; low = ss(B.chin[2] + .01, B.chin[2] - .06, P[..., 2]); isR = lockR[m][:, None]
    k2 = ss(sh[2] + .04, sh[2] - .05, P[..., 2]); y0 = P[..., 1]; hug = lambda e, s_, hit: np.where(hit, (np.maximum(y0 * s_, e * s_) * s_) * (1 - k2) + e * k2, y0); yb_ = hug(bk + lay, 1, bk > -.4); yf_ = hug(fr - lay * .8, -1, fr < .4); P[..., 1] = P[..., 1] * (1 - low) + np.where(isR, yf_, yb_) * low; P[..., 1] = soften(P[..., 1].T, 6).T; SC.guides = G, m; out.append((P, dict(tint=rng.random(len(P))), .00010))
    # half-up twist: two ropes from the temples meeting at the back
    back = SC.skull.find_nearest(Vector((0, SC.c[1] + SC.ry * 1.3, SC.ez + .55 * U)))[0]
    for s in (1, -1):
        k = 26; t = np.linspace(0, 1, k); a = np.array([s * SC.rx * .98, SC.c[1] - SC.ry * .25, SC.ez + .62 * U]); pts = []
        for u in t: an = (1 - u) * math.radians(84) * s; p = SC.c + np.array([math.sin(an) * SC.rx * 1.3, math.cos(an) * SC.ry * 1.3, U * (.52 - .10 * u)]); q, nn, _, _ = SC.skull.find_nearest(Vector(p)); pts.append(np.array(q) + np.array(nn) * U * .345)
        pa = np.array(pts); N1 = np.array([np.array(SC.skull.find_nearest(Vector(p))[1]) for p in pa]); tn = nrm(np.gradient(pa, axis=0)); N2 = np.cross(tn, N1)
        for j in range(2): m_ = 900; off = t * 6.28 * 3.2 + j * math.pi; core = pa + (np.cos(off)[:, None] * N1 + np.sin(off)[:, None] * N2) * U * .062; rr = np.sqrt(rng.random(m_)) * U * .068; w = rng.uniform(0, 6.28, m_); e = np.interp(t, [0, .12, .95, 1], [.35, 1, 1, .7]); Q = core[None] + (np.cos(w)[:, None, None] * N1[None] + np.sin(w)[:, None, None] * N2[None]) * (rr[:, None] * e[None])[..., None]; out.append((Q, dict(tint=rng.random(m_)), .00010))
    # fringe and face-framing locks
    part = -.22      # curtain fringe: parted on her right, swept across the forehead to the temples
    fm = lambda q: (np.abs(q[:, 0]) < .78) * ss(.44, .52, q[:, 2]) * (1 - ss(.80, .90, q[:, 2])) * (q[:, 1] < -.15); r0, _ = SC.sample(fm, 200, rng); l0 = SC.loc(r0); k = 14; rr = rng.random(len(r0)); sw = np.tanh((l0[:, 0] - part) / .14); far = np.abs(l0[:, 0] - part)
    Gf = SC.comb(r0, lambda q, p, t, r: np.stack([sw * (.38 + .50 * ss(.2, .8, t) * ss(.15, .6, far)), -.55 * (1 - ss(0, .45, t)) + .10 * ss(.6, 1, t) + 0 * rr, .35 * (1 - ss(0, .16, t)) - .55 - .85 * ss(.12, .7, t) + 0 * rr], 1) + lock_noise(l0, 6, 2) * .12, U * (.78 + .85 * ss(.25, .8, far) + .18 * rr) * (1 + .50 * ss(.62, .90, l0[:, 2])), k, lambda t, r: U * (.022 + .06 * np.sin(np.pi * min(1, .1 + .72 * t)) * (.7 + .5 * rr)), rng, free=lambda t, r: np.full(len(r), t > 2.)); r1, _ = SC.sample(fm, 2300, rng); P, _ = children(Gf, r1, rng, .82, 1.0, .0007, .0005, flyaway=.006); out.append((P, dict(tint=rng.random(len(P))), .00006))
    for s in (-1,):      # only on her right; the left side is tucked behind the ear
        sm = lambda q: (np.abs(q[:, 0] - s * .80) < .13) * (np.abs(q[:, 2] - .40) < .15) * (q[:, 1] < -.05) * 1.; r1, _ = SC.sample(sm, 420, rng)
        if len(r1) < 5: continue
        b = r1.mean(0); k = 22; t = np.linspace(0, 1, k); gs = []
        for j in range(9): le = U * rng.uniform(1.3, 2.7); o = rng.uniform(-1, 1); gs.append(np.stack([b[0] + s * U * (.10 + .14 * np.sin(t * 3.4 + o * .5) + .05 * o), b[1] - U * (.22 * np.sin(np.clip(t * 2.2, 0, 1.57)) + .06 * o) + U * .05 * np.sin(t * 9 + o), b[2] - le * t ** 1.1 + U * .06 * np.sin(t * 3.1)], 1) - np.array([s * U * .10, 0, 0]) * (1 - ss(0, .12, t))[:, None])
        gs = np.array(gs); w = rng.integers(0, 9, len(r1)); Q = gs[w] + (r1 - b)[:, None] * (1 - .74 * t ** .7)[None, :, None] + rng.normal(0, 1, (len(r1), 1, 3)) * (.0024 * np.sin(t * 3))[None, :, None]; out.append((Q, dict(tint=rng.random(len(Q))), .00008))
    return out, mask
STYLES = dict(hero=hero, friend=friend, elder=elder, madam=madam, maiden=maiden)
def make_hair(B, C, ID, extra=None):
    SC = Scalp(B, extra); rng = np.random.default_rng(C.get('seed', 11)); sets, mask = STYLES[ID](SC, C, rng); h = C['hair']; mat = strand_mat('Hair', h['col'], h['col2'], h.get('grey'), h.get('rough', .30)); out = []
    if C.get('flower') and ID == 'maiden':      # no strand runs through the flower behind her ear
        fs = C['flower']; fc = SC.c + np.array([fs * SC.rx * 1.23, -SC.ry * .30, SC.U * .40]); fn = nrm(np.array([[fs * .78, -.62, .08]]))[0]; cut = []
        for j, (P, t, r) in enumerate(sets):
            keep = ~(((P - fc) @ fn > -.006) & (np.linalg.norm(P - fc, axis=2) < .05)).any(1); cut.append((P[keep], {k: np.asarray(v)[keep] for k, v in t.items()}, r))
            if j == 0 and hasattr(SC, 'guides'): SC.guides = SC.guides[0], np.asarray(SC.guides[1])[keep]
        sets = cut
    for i, (P, t, r) in enumerate(sets): out.append(curves(f'hair_{i}', P, r * B.HS * h.get('thick', 1.), t, mat))
    return out, SC, mask
