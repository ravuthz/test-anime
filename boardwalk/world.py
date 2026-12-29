"""world.py -- [render] : builds the boardwalk set (walk between a lotus pond and a rice field, temple and sugar palms behind, evening sun)
and saves boardwalk.blend. The walkers come down the boards towards -Y; the camera stands at about y = -7 and looks along +Y.
Heights: top of the boards z = 0, water -0.40, field -0.30."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from kit import *
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); S = bpy.context.scene
COL[0] = bpy.data.collections.new('boardwalk_set'); S.collection.children.link(COL[0])
W = 2.2                                         # width of the walk


# ------------------------------------------------------------------ sky
def sky():
    w = bpy.data.worlds.new('evening'); S.world = w; w.use_nodes = True; t = w.node_tree; bg = next(n for n in t.nodes if n.type == 'BACKGROUND'); L = t.links.new
    def new(k, **kw):
        x = t.nodes.new('ShaderNode' + k); [setattr(x, a, v) for a, v in kw.items()]; return x
    def math(op, a, b=None):
        x = new('Math', operation=op)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if hasattr(v, 'links'): L(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def mrange(v, a, b, c, d):
        x = new('MapRange', interpolation_type='SMOOTHSTEP'); L(v, x.inputs[0]); [x.inputs[i + 1].__setattr__('default_value', q) for i, q in enumerate((a, b, c, d))]; return x.outputs[0]
    def mix(f, a, b, blend='MIX'):
        x = new('Mix', data_type='RGBA', blend_type=blend)
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, 'links'): L(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*v, 1)
        return x.outputs[2]
    tc = new('TexCoord'); nv = new('VectorMath', operation='NORMALIZE'); L(tc.outputs['Generated'], nv.inputs[0]); sx = new('SeparateXYZ'); L(nv.outputs[0], sx.inputs[0]); z = sx.outputs['Z']
    rp = new('ValToRGB'); L(z, rp.inputs[0]); e = rp.color_ramp.elements; e[0].position = 0; e[0].color = (1., .56, .24, 1); e[1].position = 1; e[1].color = (.10, .22, .60, 1)
    for p, c in ((.04, (1., .70, .32)), (.10, (1., .78, .50)), (.18, (.78, .72, .72)), (.30, (.28, .47, .94)), (.52, (.11, .27, .80))): k = e.new(p); k.color = (*c, 1)
    dt = new('VectorMath', operation='DOT_PRODUCT'); L(nv.outputs[0], dt.inputs[0]); dt.inputs[1].default_value = tuple(SUN); glow = math('POWER', math('MAXIMUM', dt.outputs['Value'], 0.), 3.)
    col = mix(math('MULTIPLY', glow, 1.3), rp.outputs[0], (1., .62, .22), 'ADD')
    # long thin evening clouds low in the sky
    mp = new('Mapping'); mp.inputs['Scale'].default_value = (1.4, 1.4, 10.); L(nv.outputs[0], mp.inputs['Vector']); nz = new('TexNoise'); nz.inputs['Scale'].default_value = 2.3; nz.inputs['Detail'].default_value = 7.; nz.inputs['Roughness'].default_value = .62; L(mp.outputs[0], nz.inputs['Vector'])
    band = math('MULTIPLY', mrange(z, .012, .08, 0., 1.), mrange(z, .20, .48, 1., 0.)); col = mix(math('MULTIPLY', math('MULTIPLY', mrange(nz.outputs[0], .50, .70, 0., 1.), band), .8), col, (1., .80, .60))
    L(col, bg.inputs[0]); bg.inputs[1].default_value = .80

def cloud_mat():
    s = N('Cloud'); nrm_ = s.n('NewGeometry').outputs['Normal']; d = s.n('VectorMath', operation='DOT_PRODUCT'); s.l(nrm_, d.inputs[0]); d.inputs[1].default_value = tuple(nrm(np.array([-.80, -.28, .52])))
    soft = s.noise(pos(s), .012, 4, .6); lit = s.ramp(s.add(d.outputs['Value'], s.mul(s.math('SUBTRACT', soft, .5), .7)), -.30, .62, 0., 1., True); c = s.mix(lit, (.50, .36, .40), (1.30, 1.0, .66))
    lw = s.n('LayerWeight'); lw.inputs['Blend'].default_value = .32; c = s.mix(s.mul(lw.outputs['Facing'], .50), c, (1., .78, .50)); em = s.n('Emission'); s.l(c, em.inputs[0]); em.inputs[1].default_value = 1.0; s.l(em.outputs[0], s.out.inputs[0]); return s.m
def cumulus(name, c, size, tall, seed, mat, n=70):
    r = np.random.default_rng(seed); x = r.uniform(-1, 1, n); h = (1 - x * x) ** .55 * (.50 + .50 * np.cos(x * 2.4 + r.uniform(-.6, .6))) ** .7; z = r.uniform(0, 1, n) ** 1.25 * h * tall
    rad = (.36 - .15 * z / (tall + 1e-6)) * r.uniform(.6, 1.15, n) * (70 / n) ** .28; C = np.c_[x * 1.25, r.uniform(-.3, .3, n), z] * size; T, F = ico(3); B = Bag().many(T, F, C, scale=rad * size); V = np.concatenate(B.V); V[:, 2] = np.where(V[:, 2] < 0, V[:, 2] * .22, V[:, 2])
    o = mesh(name, V, np.concatenate(B.F[3]), mat); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = size * .018; m.use_smooth_shade = True; m = o.modifiers.new('s', 'SMOOTH'); m.factor = .8; m.iterations = 22
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); old = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old)
    V = getco(o); F = [tuple(p.vertices) for p in me.polygons]; nn = vnormals(V, F); V = V + nn * (fbm(V / size * 3.2, 3, seed) * size * .035)[:, None]; setco(o, V); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.clear(); me.materials.append(mat)
    o.location = c; o.visible_shadow = False; o.visible_diffuse = False; log(name, len(V), 'points'); return o


# ------------------------------------------------------------------ boardwalk
def wood(name, a, b, dark, along='x', grey=.35):
    s = N(name); x, y, z = s.xyz(pos(s)); sd = s.attr('seed'); v = s.comb(s.add(x, s.mul(sd, 9.)), s.add(y, s.mul(sd, 3.7)), s.add(z, s.mul(sd, 5.3))); st = (1, 9, 9) if along == 'x' else (9, 9, 1.2)
    g1 = s.noise(v, 3.2, 5, .62, stretch=st); g2 = s.noise(v, 6, 4, .65, stretch=tuple(q * 1.6 if q > 2 else q for q in st)); c = s.mix(s.ramp(g1, .30, .70), lin(a), lin(b)); c = s.mix(s.mul(s.ramp(g2, .46, .72), .75), c, lin(dark))
    c = s.mix(s.mul(s.attr('tint'), grey), c, lin('#8d7866')); c = s.mix(s.mul(s.math('FRACT', s.mul(sd, 7.13)), .55), c, lin(dark)); s.put('Base Color', c); s.set(Roughness=.74); s.l(s.bump(s.add(g1, s.mul(g2, .8)), .008, .9), s.b.inputs['Normal']); return s.m
def boardwalk(y0=-12., y1=70.):
    r = np.random.default_rng(5); B = Bag(); y = y0; th, c = .045, .006
    while y < y1:
        d = r.uniform(.12, .24); L = W + r.uniform(-.14, .36); cx = r.uniform(-.10, .10); roll, pitch, dz, yaw = r.normal(0, .018), r.normal(0, .007), r.normal(0, .004), r.normal(0, .012); prof = [(0, -th), (0, -c), (c, 0), (d - c, 0), (d, -c), (d, -th)]
        V = np.array([(cx + x, y + py + yaw * x, pz + dz + roll * (py - d / 2) + pitch * x) for x in (-L / 2, L / 2) for py, pz in prof]); B.add(V, [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], tint=r.random(), seed=r.random() * 40)
        B.add(V, [(5, 4, 3, 2, 1, 0), (6, 7, 8, 9, 10, 11)], tint=r.random(), seed=r.random() * 40); y += d + r.uniform(.007, .024)
    B.make('planks', wood('Plank', '#6a4022', '#b27338', '#2e190d'), smooth=False); mesh('under', *box((0, (y0 + y1) / 2, -.075), (W - .25, y1 - y0, .05)), flat('Under', '#150d08', .9), False)
    P = Bag(); T, F = lathe([(0, -1.5), (1, -1.5), (1.06, 0), (.92, .012), (0, .016)], 10)                       # posts and the beams under the boards
    for sgn in (-1, 1):
        for yy in np.arange(y0 + 1.3 + (.9 if sgn > 0 else 0), y1, 3.1):
            tall = r.random() < .26; top = r.uniform(.20, .58) if tall else -.05; rad = r.uniform(.065, .095); x = sgn * (W / 2 + (.10 if tall else -.12) + r.uniform(0, .05)); R = rx(np.array([r.normal(0, .03)])) @ ry(np.array([r.normal(0, .03)]))
            P.many(T, F, [(x, yy + r.uniform(-.3, .3), top)], R, np.array([[rad, rad, 1.]]), tint=r.random(), seed=r.random() * 40)
        V, F2 = box((sgn * .78, (y0 + y1) / 2, -.115), (.09, y1 - y0, .14)); P.add(V, F2, tint=.5, seed=sgn + 3.)
    P.make('posts', wood('Post', '#5e3e26', '#8f6a45', '#352015', 'z', .5), smooth=False)


# ------------------------------------------------------------------ pond
def pond():
    r = np.random.default_rng(21)
    s = N('Water'); p = pos(s); n1 = s.noise(p, 1.6, 3, .5, stretch=(1, 2.4, 1)); n2 = s.noise(p, 7, 2, .5); s.set(Base_Color=(.006, .012, .010), Roughness=.03); s.l(s.bump(s.add(n1, s.mul(n2, .35)), .004, .22), s.b.inputs['Normal'])
    o = mesh('water', [(-400, -60, -.40), (1.0, -60, -.40), (1.0, 76, -.40), (-400, 76, -.40)], [(0, 1, 2, 3)], s.m); haze(s.m, 80, 500, .40)
    # where plants grow: thick near the walk, in drifts further out
    n = 15000; P = np.c_[-1.30 - 58.7 * r.random(n) ** 1.5, r.uniform(-11.5, 75, n)]; d = np.hypot(P[:, 0], P[:, 1] + 5); cl = fbm(np.c_[P * .20, np.zeros(n)], 3, 4)
    keep = r.random(n) < np.clip(.34 + 1.0 * cl, .05, 1) * np.interp(d, [0, 12, 40, 90], [1., .9, .55, .35]); P, d = P[keep], d[keep]; n = len(P); rad = r.uniform(.17, .40, n) * np.interp(d, [0, 20, 80], [1, 1.25, 2.3]); kind = r.random(n)
    up = (kind < np.interp(d, [0, 40, 90], [.16, .10, .04])); P = np.r_[P, [(-1.75, -6.6), (-1.55, -4.2), (-2.3, -5.3), (-1.9, -2.0), (-1.6, .9), (-2.6, 2.6)]]; rad = np.r_[rad, [.44, .36, .40, .33, .30, .36]]; up = np.r_[up, [True] * 6]; d = np.r_[d, np.zeros(6)]; n = len(P)
    # floating pads: a round leaf with a notch
    seg = 22; a = np.linspace(.14, 2 * np.pi - .14, seg + 1); rr = np.array([.3, .62, .86, 1.]); A, Rr = np.meshgrid(a, rr); T = np.r_[[(0, 0, 0)], np.stack([np.cos(A) * Rr, np.sin(A) * Rr, .035 * np.sin(3 * A + 1) * Rr ** 2 + .03 * Rr ** 4], -1).reshape(-1, 3)]
    F3 = np.array([(0, 1 + i, 2 + i) for i in range(seg)]); F4 = np.array(grid_faces(seg + 1, 4)) + 1; ta = np.r_[0, A.ravel()][None]; tr = np.r_[0, Rr.ravel()][None]
    i = ~up; pads = Bag(); kw = dict(pos=np.c_[P[i], np.full(i.sum(), -.393) + r.uniform(0, .004, i.sum())], R=rz(r.uniform(0, 6.28, i.sum())), scale=rad[i], a=ta, r=tr, tint=r.random(i.sum()), high=0.); pads.many(T, [F3, F4], **kw)
    # leaves that stand on stalks above the water, bowls with a wavy rim
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False); rr = np.array([.25, .55, .82, 1.]); A, Rr = np.meshgrid(a, rr); T2 = np.r_[[(0, 0, 0)], np.stack([np.cos(A) * Rr, np.sin(A) * Rr, .16 * Rr ** 2 + .05 * np.sin(4 * A) * Rr ** 3], -1).reshape(-1, 3)]
    G3 = np.array([(0, 1 + k, 1 + (k + 1) % 24) for k in range(24)]); G4 = np.array(grid_faces(24, 4, True)) + 1; m = int(up.sum()); hh = r.uniform(.22, .75, m) * np.interp(d[up], [0, 30], [1, 1.3]); hh[-6:] = [.50, .62, .44, .55, .40, .58]; tilt = r.uniform(.08, .55, m); az = r.uniform(0, 6.28, m)
    top = np.c_[P[up] + np.c_[np.cos(az), np.sin(az)] * (hh * .22)[:, None], -.40 + hh]; kw = dict(pos=top, R=rz(az) @ ry(tilt), scale=rad[up] * 1.15, a=np.r_[0, A.ravel()][None], r=np.r_[0, Rr.ravel()][None], tint=r.random(m), high=1.); pads.many(T2, [G3, G4], **kw)
    s = N('Pad'); t_ = s.attr('tint'); rad_ = s.attr('r'); c = s.mix(t_, lin('#3b6a24'), lin('#78a238')); veins = s.mul(s.math('POWER', s.math('ABSOLUTE', s.math('COSINE', s.mul(s.attr('a'), 9.))), 26.), s.ramp(rad_, .08, .5)); c = s.mix(s.mul(veins, .45), c, lin('#b6cf6a'))
    c = s.mix(s.mul(s.ramp(rad_, .86, 1.), s.ramp(t_, .55, 1.)), c, lin('#8a7a32')); c = s.mix(s.ramp(rad_, .10, 0.), c, lin('#c9d98a')); leafy(s, c, .28, s.mix(.5, c, lin('#c8e060')), .32); pads.make('lotus_leaves', s.m)
    # stalks
    st = Bag(); t = np.linspace(0, 1, 5)[None, :, None]
    def stalks(base, tip, rad_):
        mid = (base + tip) / 2 + np.c_[r.normal(0, .03, (len(base), 2)), np.zeros(len(base))]; pa = base[:, None] * (1 - t) ** 2 + 2 * mid[:, None] * t * (1 - t) + tip[:, None] * t ** 2; V, F = tubes(pa, rad_, 5); st.add(V, F)
    stalks(np.c_[P[up], np.full(m, -.42)], top, .011)
    # flowers and buds
    near = np.nonzero(~up & (d < 60))[0]; pick = r.choice(near, 240, replace=False, p=(lambda q: q / q.sum())(1 / (4 + d[near]))); fl, bd = pick[:160], pick[160:]; fl = np.r_[fl, [n - 3, n - 5]] if False else fl
    FP = np.r_[P[fl] + r.normal(0, .15, (len(fl), 2)), [(-1.62, -5.2), (-2.05, -1.0), (-1.50, 3.4), (-2.9, -3.6), (-3.4, 1.2), (-1.8, 6.5)]]; fh = np.r_[r.uniform(.18, .62, len(fl)), [.46, .60, .50, .38, .66, .44]]; nf = len(FP); ftop = np.c_[FP, -.40 + fh]; stalks(np.c_[FP + r.normal(0, .04, (nf, 2)), np.full(nf, -.42)], ftop, .008)
    flowers = Bag(); fs = r.uniform(.15, .21, nf); u = np.linspace(-1, 1, 5); v = np.linspace(0, 1, 7); Uu, Vv = np.meshgrid(u, v); wd = .36 * np.sin(np.pi * np.clip(Vv * .92 + .04, 0, 1)) ** .8
    for ring, (cnt, th, ln) in enumerate(((7, .30, .82), (8, .78, 1.), (9, 1.25, 1.05))):
        phi = th * (.30 + .70 * Vv); ds = ln / 6; rho = np.cumsum(np.sin(phi) * ds, 0) - np.sin(phi[0]) * ds; hgt = np.cumsum(np.cos(phi) * ds, 0) - np.cos(phi[0]) * ds; cup = .30 * Uu ** 2 * wd
        Tp = np.stack([rho - cup * np.cos(phi) + .05, Uu * wd, hgt + cup * np.sin(phi)], -1).reshape(-1, 3); Fp = np.array(grid_faces(5, 7))
        for k in range(cnt): flowers.many(Tp, Fp, ftop, rz(np.full(nf, k * 6.283 / cnt + ring * .4) + r.uniform(-.1, .1, nf)), fs, v=Vv.ravel()[None], tint=r.random(nf), pod=0.)
    Tb, Fb = lathe([(0, 0), (.20, .03), (.26, .16), (.25, .24), (0, .25)], 10); flowers.many(Tb, Fb, ftop, None, fs, v=0., tint=0., pod=1.)
    BP = P[bd] + r.normal(0, .15, (len(bd), 2)); bh = r.uniform(.15, .60, len(bd)); btop = np.c_[BP, -.40 + bh]; stalks(np.c_[BP, np.full(len(bd), -.42)], btop, .007); Tb, Fb = lathe([(0, 0), (.22, .10), (.36, .38), (.30, .68), (.12, .92), (0, 1.)], 10); zz = Tb[:, 2][None]
    flowers.many(Tb, Fb, btop, rz(r.uniform(0, 6.28, len(bd))) @ ry(r.uniform(0, .25, len(bd))), r.uniform(.11, .17, len(bd)), v=.35 + .65 * zz, tint=r.random(len(bd)), pod=0.)
    s = N('Lotus'); c = s.mix(s.math('POWER', s.attr('v'), 1.4), lin('#fbe6ea'), s.mix(s.attr('tint'), lin('#ef7fa8'), lin('#e2558c'))); c = s.mix(s.attr('pod'), c, lin('#d6b53a')); leafy(s, c, .35, None, .45); flowers.make('lotus_flowers', s.m); st.make('lotus_stalks', flat('Stalk', '#55752f', .55))


# ------------------------------------------------------------------ rice
def blades(B, P, k, L, wid, seg, r, z0=-.30):
    n = len(P) * k; az = r.uniform(0, 6.283, n); tilt = r.uniform(.05, .42, n); bend = r.uniform(.25, 1.0, n); Lb = L * r.uniform(.72, 1.1, n); t = np.linspace(0, 1, seg + 1); ang = tilt[:, None] + bend[:, None] * t[None] ** 1.6 * 1.15; ds = (Lb / seg)[:, None]
    rho = np.c_[np.zeros(n), np.cumsum(np.sin(ang[:, :-1]) * ds, 1)]; h = np.c_[np.zeros(n), np.cumsum(np.cos(ang[:, :-1]) * ds, 1)]; base = np.repeat(P, k, 0) + r.normal(0, .028, (n, 2)); dx, dy = np.cos(az)[:, None], np.sin(az)[:, None]
    C = np.stack([base[:, :1] + dx * rho, base[:, 1:] + dy * rho, z0 + h], -1); w = (wid * (1 - .92 * t ** 1.8))[None, :, None] * np.stack([-dy, dx, np.zeros_like(dx)], -1); V = np.stack([C - w, C + w], 2).reshape(-1, 3)
    F = np.array([(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(seg)]); F = (F[None] + (np.arange(n) * (seg + 1) * 2)[:, None, None]).reshape(-1, 4); B.add(V, F, h=np.tile(np.repeat(t, 2), n), tint=np.repeat(np.repeat(r.random(len(P)), k), (seg + 1) * 2))
def rice():
    r = np.random.default_rng(8); B = Bag()
    def zone(x0, x1, y0, y1, dx, dy, k, L, wid, seg, skip=None):
        X, Y = np.meshgrid(np.arange(x0, x1, dx), np.arange(y0, y1, dy)); P = np.c_[X.ravel(), Y.ravel()] + r.normal(0, dx * .20, (X.size, 2)); P = P[P[:, 0] > 1.22]; P = P if skip is None else P[~skip(P)]; blades(B, P, k, L, wid, seg, r)
    near = lambda P: (P[:, 0] < 7) & (P[:, 1] < 16); mid = lambda P: (P[:, 0] < 26) & (P[:, 1] < 48)
    zone(1.26, 7, -11.5, 16, .17, .14, 12, .74, .012, 4); zone(1.26, 26, -11.5, 48, .40, .34, 8, .78, .024, 3, near); zone(1.3, 90, -11.5, 69, 1.0, .9, 7, .82, .07, 2, mid)
    s = N('Rice'); h = s.attr('h'); c = s.mix(s.ramp(h, .0, .9), lin('#173a0c'), s.mix(s.attr('tint'), lin('#4f8419'), lin('#8fb628'))); leafy(s, c, .42, s.mix(.4, c, lin('#d6e04a')), .42); B.make('rice', s.m)
    s = N('Mud'); s.set(Base_Color=lin('#2c3318'), Roughness=.18); mesh('paddy', [(1.0, -60, -.30), (400, -60, -.30), (400, 69.5, -.30), (1.0, 69.5, -.30)], [(0, 1, 2, 3)], s.m); haze(s.m, 80, 500, .45)


# ------------------------------------------------------------------ land behind: dike, far fields, trees, palms, house, temple
def land():
    s = N('Field'); p = pos(s); a = s.noise(p, .05, 3, .6); b = s.noise(p, 1.3, 2, .6, stretch=(1, .25, 1)); c = s.mix(s.ramp(a, .35, .65), lin('#5d8a22'), lin('#93b338')); c = s.mix(s.mul(s.ramp(b, .4, .7), .35), c, lin('#3f6a1c')); s.put('Base Color', c); s.set(Roughness=.8)
    mesh('far_field', [(-3000, 69, -.28), (3000, 69, -.28), (3000, 6000, -.28), (-3000, 6000, -.28)], [(0, 1, 2, 3)], s.m); mesh('near_ground', [(-3000, -3000, -.45), (3000, -3000, -.45), (3000, 69.2, -.45), (-3000, 69.2, -.45)], [(0, 1, 2, 3)], s.m); haze(s.m, 90, 600, .62)
    g = N('Dike'); p = pos(g); a = g.noise(p, .8, 4, .6); g.put('Base Color', g.mix(g.ramp(a, .4, .65), lin('#6b5a35'), lin('#5c7a2a'))); g.set(Roughness=.9); D = Bag(); V, F = box((0, 72.5, -.14), (700, 7, .34)); D.add(V, F); V, F = box((0, 190, -.25), (1.8, 230, .10)); D.add(V, F); D.make('dike', g.m, False); haze(g.m, 90, 600, .5)

def green(name, lo, hi, d0, d1, amount):
    s = N(name); up = s.xyz(s.n('NewGeometry').outputs['Normal'])[2]; c = s.mix(s.attr('tint'), lin(lo), lin(hi)); c = s.mix(s.mul(s.ramp(up, -.2, 1.), .55), c, s.mix(.5, c, lin('#a9b84a'))); s.put('Base Color', c); s.set(Roughness=.7); return haze(s.m, d0, d1, amount)
def trees():
    r = np.random.default_rng(31); B = Bag(); T, F = ico(2)
    def tree(x, y, h, w):
        n = r.integers(9, 16); c = np.c_[r.normal(0, .38, n) * w, r.normal(0, .38, n) * w, h * (.45 + .45 * r.random(n) ** .8)]; c[:3, 2] = h * .5; rad = w * r.uniform(.34, .58, n) * (1.15 - .5 * c[:, 2] / h); V = T[None] * rad[:, None, None] * (1, 1, .82) + c[:, None]
        V = V + (T[None] * (fbm(V.reshape(-1, 3) * 2.2 / w, 2, int(x)) * w * .09).reshape(n, -1, 1)); B.add(V.reshape(-1, 3) + (x, y, -.3), (F[None] + (np.arange(n) * len(T))[:, None, None]).reshape(-1, 3), tint=np.repeat(r.random(n), len(T)))
        B.add(*tubes(np.array([[(x, y, -.3), (x, y, h * .5)]]), w * .07, 6), tint=0.)
    for x in np.arange(-520, 520, 9.):                                  # the dark line of trees under the sky
        if -75 < x < 50: continue                   # ... open in front of the temple
        tree(x + r.normal(0, 3), 330 + 60 * np.sin(x * .011) + r.normal(0, 14), r.uniform(7, 12), r.uniform(7, 12))
    for x in np.arange(-500, 500, 14.): tree(x + r.normal(0, 5), 480 + r.normal(0, 25), r.uniform(12, 20), r.uniform(10, 15))
    for x, y, h, w in ((28, 108, 6, 5.5), (34, 116, 7, 6.5), (44, 104, 6.5, 6), (58, 130, 8, 7), (-95, 170, 7, 7), (80, 180, 8, 8), (-140, 220, 8, 8), (110, 230, 9, 8), (-80, 300, 7, 9), (55, 300, 7, 9), (-66, 318, 6, 8), (44, 320, 6, 8)): tree(x, y, h, w)
    B.make('trees', green('Tree', '#1c3814', '#3f6520', 90, 600, .58))

def palms():
    r = np.random.default_rng(12); fr, tk = Bag(), Bag(); seg, rings = 30, 5; a = np.linspace(-1.75, 1.75, seg + 1); rr = np.linspace(.12, 1, rings); A, Rr = np.meshgrid(a, rr); zig = np.where(np.arange(seg + 1) % 2 == 0, 1., .70)[None]; Ro = Rr * (1 + (zig - 1) * ss(.62, 1, Rr))
    pleat = np.where(np.arange(seg + 1) % 2 == 0, 1., -1.)[None] * .040 * Rr; Tf = np.stack([1.55 + np.cos(A) * Ro, np.sin(A) * Ro, pleat + .16 * Rr ** 2 * np.cos(A) - .40 * Rr ** 2 * (A / 1.75) ** 2 - .14 * Rr ** 3], -1).reshape(-1, 3); Ff = np.array(grid_faces(seg + 1, rings))
    Ts = np.array([(0, -.04, 0), (0, .04, 0), (1.7, .03, 0), (1.7, -.03, 0)]); Fs = np.array([(0, 1, 2, 3)])
    def palm(x, y, H, lean=0.):
        t = np.linspace(0, 1, 9); path = np.stack([x + lean * H * t ** 2 + .12 * np.sin(t * 4 + x), y + .08 * np.sin(t * 3 + y), -.3 + H * t], 1); V, F = tubes(path[None], .30 - .10 * t, 10); tk.add(V, F, tint=r.random()); top = path[-1]
        n = 34; el = np.r_[r.uniform(-.25, 1.40, 22), r.uniform(-1.25, -.25, 12)]; az = r.uniform(0, 6.283, n); R = rz(az) @ ry(-el) @ rx(r.normal(0, .35, n)); sc = r.uniform(1.15, 1.5, n) * np.where(el < -.25, .9, 1); age = np.where(el < -.25, r.uniform(.6, 1., n), r.uniform(0, .25, n))
        kw = dict(pos=np.tile(top, (n, 1)), R=R, scale=sc, age=age); fr.many(Tf, Ff, r=Rr.ravel()[None], **kw); fr.many(Ts, Fs, r=0., **kw)
    for x, y, H, l in ((7.4, 58, 12.5, .02), (9.8, 66, 14.5, -.02), (12.6, 80, 11.5, .04), (26, 112, 12, 0), (-36, 170, 13, .03), (-48, 186, 11, -.03), (-58, 240, 16, 0), (-66, 250, 14, .02), (-90, 230, 15, 0), (44, 250, 15, 0), (60, 270, 17, .02), (-140, 280, 16, 0), (-25, 280, 13, 0), (110, 260, 15, -.02)): palm(x, y, H, l)
    s = N('Frond'); c = s.mix(s.attr('age'), s.mix(s.ramp(s.attr('r'), .5, 1.), lin('#44701f'), lin('#93ac34')), lin('#a08a40')); haze(leafy(s, c, .50, s.mix(.5, c, lin('#c6d050')), .45), 90, 600, .55); fr.make('palm_fronds', s.m, False)
    s = N('Trunk'); p = pos(s); w = s.n('TexWave'); w.inputs['Scale'].default_value = 9.; w.inputs['Distortion'].default_value = 1.5; w.bands_direction = 'Z'; s.l(p, w.inputs[0]); c = s.mix(w.outputs[0], lin('#6a5545'), lin('#94806a')); s.put('Base Color', c); s.set(Roughness=.9)
    s.l(s.bump(w.outputs[0], .02, .8), s.b.inputs['Normal']); tk.make('palm_trunks', haze(s.m, 90, 600, .55))

def house():
    w, rf = Bag(), Bag(); c = np.array([24., 118., -.3])
    for x in (-3, 0, 3):
        for y in (-2, 2): w.add(*box(c + (x, y, 1.2), (.22, .22, 2.4)), tint=.2)
    w.add(*box(c + (0, 0, 2.5), (7, 5, .2)), tint=.4); w.add(*box(c + (0, 0, 3.9), (6.4, 4.4, 2.6)), tint=.7); w.add(*box(c + (-3.9, -1.2, 1.25), (.9, .9, 2.5)), tint=.3)
    hw, hd = 4.2, 3.1; V = np.array([(-hw, -hd, 5.2), (hw, -hd, 5.2), (hw, hd, 5.2), (-hw, hd, 5.2), (-hw * .8, 0, 7.3), (hw * .8, 0, 7.3)]) + c; rf.add(V, [(0, 1, 5, 4), (2, 3, 4, 5)], tint=.5); rf.add(V, [(1, 2, 5), (3, 0, 4)], tint=.5)
    s = N('HouseWood'); p = pos(s); g = s.noise(p, 2.5, 3, .6, stretch=(8, 8, 1)); s.put('Base Color', s.mix(s.ramp(g, .35, .65), lin('#5a3d28'), lin('#80583a'))); s.set(Roughness=.85); w.make('house', haze(s.m, 60, 420, .7), False)
    s = N('HouseRoof'); p = pos(s); g = s.noise(p, 3, 3, .6, stretch=(1, 1, 9)); s.put('Base Color', s.mix(s.ramp(g, .35, .65), lin('#7b3f2c'), lin('#a05a3c'))); s.set(Roughness=.8); rf.make('house_roof', haze(s.m, 60, 420, .7), False)
    # banana plants beside it
    B = Bag(); r = np.random.default_rng(4); u = np.linspace(-1, 1, 5); v = np.linspace(0, 1, 9); Uu, Vv = np.meshgrid(u, v); wd = .34 * np.sin(np.pi * np.clip(Vv * .95 + .03, 0, 1)) ** .6
    for bx, by in ((18.5, 114), (29.5, 116.5), (20, 122), (30.5, 122), (15.5, 118)):
        for k in range(7):
            th = r.uniform(.2, 1.1); phi = th * (.25 + 1.1 * Vv ** 1.5); ds = 1 / 8; rho = np.cumsum(np.sin(phi) * ds, 0); hg = np.cumsum(np.cos(phi) * ds, 0); T = np.stack([rho, Uu * wd, hg - .2 * Uu ** 2 * wd], -1).reshape(-1, 3)
            B.many(T, np.array(grid_faces(5, 9)), [(bx, by, 1.2 + r.uniform(0, .6))], rz(np.array([r.uniform(0, 6.283)])), r.uniform(1.9, 2.7), tint=r.random())
        B.add(*tubes(np.array([[(bx, by, -.3), (bx, by, 1.8)]]), .13, 8), tint=.3)
    B.make('banana', green('Banana', '#3b6a22', '#7fa63a', 60, 420, .7))

def temple(at=(-9., 300., -.3), k=1.10):
    B = Bag()
    def prang(x, y, z, h, rad, tiers=7):
        pr = []; zz = 0.
        for i in range(tiers): t = i / tiers; rk = (1 - t) ** .60 * (1 - .10 * t); th = (1.15 - .3 * t) / tiers; pr += [(rk * 1.07, zz), (rk * 1.07, zz + th * .2), (rk * .93, zz + th * .32), (rk * .90, zz + th)]; zz += th
        pr += [(.12, zz), (.08, zz + .05), (0., zz + .15)]; pr = np.array(pr); pr[:, 1] *= h / pr[-1, 1]; pr[:, 0] *= rad; V, F = lathe(pr, 20, lambda a: 1 + .07 * np.cos(4 * a)); B.add(V + (x, y, z), F); B.add(*box((x, y, z - .6), (rad * 2.3, rad * 2.3, 1.6)))
    def hall(x0, x1, y, z, depth, wall, roof):
        cx, L = (x0 + x1) / 2, x1 - x0; B.add(*box((cx, y, z + wall / 2), (L, depth, wall))); V = np.array([(x0 - .4, y - depth * .62, z + wall), (x1 + .4, y - depth * .62, z + wall), (x1 + .4, y + depth * .62, z + wall), (x0 - .4, y + depth * .62, z + wall), (x0, y, z + wall + roof), (x1, y, z + wall + roof)])
        B.add(V, [(0, 1, 5, 4), (2, 3, 4, 5)]); B.add(V, [(1, 2, 5), (3, 0, 4)])
    def porch(x, y, z, w, h):
        for i in range(3): hall(x - w * (1 - .25 * i) / 2, x + w * (1 - .25 * i) / 2, y - i * .8, z, 6, h * (1 + .35 * i), h * .55)
    hall(-48, 48, 0, 0, 5, 3.2, 1.8); porch(0, -1, 0, 16, 3.8); [porch(x, -1, 0, 9, 3.3) for x in (-48, 48, -24, 24)]; [prang(x, 0, 5.0, 6.5 if x == 0 else 5.2, 2.2) for x in (-4.6, 0, 4.6)]
    B.add(*box((0, 34, 1.75), (64, 44, 3.5))); hall(-30, 30, 13, 3.5, 4.5, 3.0, 1.6); porch(0, 12, 3.5, 12, 3.4); [prang(x, 13, 7.0, 8.5, 3.0) for x in (-30, 30)]
    for i, (w_, d_, h_) in enumerate(((40, 34, 3.2), (37, 31, 3.2), (34, 28, 3.0))): B.add(*box((0, 44, 3.5 + sum((3.2, 3.2, 3.0)[:i]) + h_ / 2), (w_, d_, h_)))
    z3 = 3.5 + 9.4; hall(-17, 17, 30.5, z3, 4, 2.6, 1.5); porch(0, 30, z3, 9, 3.0); [prang(x, y, z3 + 1.0, 10.5, 3.6) for x in (-16.5, 16.5) for y in (31, 57)]; B.add(*box((0, 44, z3 + 1.5), (14, 14, 3.))); prang(0, 44, z3 + 3.0, 18.5, 6.0, 9)
    s = N('Sandstone'); p = pos(s); a = s.noise(p, .35, 4, .6); b = s.noise(p, 1.6, 3, .6, stretch=(1, 1, .15)); c = s.mix(s.ramp(a, .35, .7), lin('#57483d'), lin('#7a6957')); c = s.mix(s.mul(s.ramp(b, .5, .8), .45), c, lin('#3a302a')); s.put('Base Color', c); s.set(Roughness=.9)
    o = B.make('temple', haze(s.m, 90, 600, .50), False); o.location = at; o.scale = (k, k, k * 1.22)


# ------------------------------------------------------------------ petals in the air, light, camera
def petals(n=80, frames=240):
    r = np.random.default_rng(3); u = np.linspace(0, 1, 6); t = np.linspace(-1, 1, 5); Uu, Tt = np.meshgrid(u, t); wd = .36 * np.sin(np.pi * np.clip(Uu * .94 + .03, 0, 1)) ** .7; V = np.stack([Uu - .5, Tt * wd, .10 * (1 - Tt ** 2) * wd / .36 + .22 * (Uu - .4) ** 2], -1)  .reshape(-1, 3) * .07
    s = N('Petal'); c = s.mix(s.n('ObjectInfo').outputs['Random'], lin('#f2b21c'), lin('#f6d53a')); leafy(s, c, .45, None, .5); me = mesh('petal', V, grid_faces(6, 5), s.m); me_ = me.data; bpy.data.objects.remove(me)
    for i in range(n):
        o = link(bpy.data.objects.new(f'petal_{i:02d}', me_)); land = i < 16; p0 = np.array([r.uniform(-1.0, 1.0), r.uniform(-8, 14), .012]) if land else np.array([r.uniform(-3.4, 3.4), r.uniform(1.2, 26), r.uniform(.5, 5.6)])      # they start in front of the walkers, so none drifts past the lens; o.scale = (r.uniform(.8, 1.5),) * 3
        vel = np.array([r.uniform(.04, .34), r.uniform(-.26, -.02), -r.uniform(.12, .36)]); sw = r.uniform(.05, .22); ph = r.uniform(0, 6.283, 2); om = r.uniform(.8, 2.0); e0 = r.uniform(0, 6.283, 3); spin = r.uniform(-2.6, 2.6, 3)
        if land: o.location = p0; o.rotation_euler = (r.normal(0, .08), r.normal(0, .08), e0[2]); continue
        for f in range(1, frames + 2, 8):
            ts = (f - 1) / 24; p = p0 + vel * ts + sw * np.array([np.sin(ts * om + ph[0]), np.cos(ts * om * .8 + ph[1]), .3 * np.sin(ts * om * 1.7)]); e = e0 + spin * ts
            if p[2] < .012 and abs(p[0]) < W / 2: tl = (p0[2] - .012) / -vel[2]; p = p0 + vel * tl; p[2] = .012; e = np.array([0., 0., e0[2] + spin[2] * tl])       # it has landed on the boards
            o.location = p; o.rotation_euler = e; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    log('petals', n)

def stage():
    def lamp(n, kind, loc, at, power, col, size):
        l = bpy.data.lights.new(n, kind); l.energy = power; l.color = col; o = link(bpy.data.objects.new(n, l)); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); setattr(l, 'angle' if kind == 'SUN' else 'size', size); return o
    lamp('sun', 'SUN', tuple(SUN * 50), (0, 0, 0), 7.5, (1., .62, .32), math.radians(7)); lamp('fill', 'AREA', (1.2, -9.5, 2.4), (0, 0, 1.2), 900, (1., .82, .64), 6.)
    cam = link(bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))); S.camera = cam; cam.location = (.12, -6.6, 1.22); cam.rotation_euler = (Vector((0, 1.0, 1.02)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 46; cam.data.clip_start = .1; cam.data.clip_end = 8000
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 6.6; cam.data.dof.aperture_fstop = 5.6
    cl = bpy.data.lights.new('catch', 'POINT'); cl.energy = 40; cl.shadow_soft_size = .05; co = link(bpy.data.objects.new('catch', cl)); co.parent = cam; co.location = (.25, .35, 0); co.visible_diffuse = False      # travels with the camera: only a glint in the eyes
    S.render.engine = 'CYCLES'; cy = S.cycles; cy.samples = 96; cy.use_denoising = True; cy.max_bounces = 6; cy.transparent_max_bounces = 24; cy.use_adaptive_sampling = True; S.render.resolution_x, S.render.resolution_y = 1080, 1920; S.render.fps = 24; S.frame_start, S.frame_end = 1, 240
    try: S.view_settings.view_transform = 'Khronos PBR Neutral'; S.view_settings.look = 'None'; S.view_settings.exposure = -.30      # keeps the gold of the evening; AgX turns it pink-grey
    except TypeError: S.view_settings.view_transform = 'Standard'; S.view_settings.exposure = -.5


sky(); cm = cloud_mat(); cumulus('cloud_big', (30, 1500, 150), 170, 2.3, 4, cm, 190); cumulus('cloud_left', (-560, 1700, 110), 150, 1.1, 7, cm, 50); cumulus('cloud_right', (620, 1900, 130), 190, 1.3, 9, cm, 60); cumulus('cloud_low', (-170, 2300, 60), 120, .8, 12, cm, 40)
boardwalk(); log('walk'); pond(); log('pond'); rice(); log('rice'); land(); trees(); palms(); house(); temple(); petals(); stage()
out = os.path.join(HERE, 'boardwalk.blend'); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); log('saved', out, '%.0f MB' % (os.path.getsize(out) / 1e6))
if 'render' in ARGS:
    S.render.resolution_percentage = int(ARGS[1]) if len(ARGS) > 1 else 50; S.cycles.samples = int(ARGS[2]) if len(ARGS) > 2 else 40; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in p.devices]; S.cycles.device = 'GPU'
    for f in ([int(q) for q in ARGS[3:]] or [60]): S.frame_set(f); S.render.filepath = os.path.join(HERE, 'out', 'set.png' if len(ARGS) < 4 else f'set_{f:03d}.png'); bpy.ops.render.render(write_still=True); log('rendered', f)
