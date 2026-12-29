"""Face shaping, skin, eyes, lashes, brows."""
from core import *

def smooth_interp(z, zs, vs, soft):
    """Linear interpolation blurred over +-soft, so that joins between the knots stay round."""
    return sum(np.interp(z + d * soft, zs, vs) * w for d, w in zip((-1, -.5, 0, .5, 1), (.1, .25, .3, .25, .1)))

def shape_face(C):
    """Moves the face so that its landmarks match numbers measured on the reference sheet (unit: distance between the eyes)."""
    f = C['face']; t = f['fit']
    def sculpt(B, P):
        G, body = B.G, B.body
        for a, w in f.get('bake', {}).items(): P = P + B.D[a] * w
        for a in ('eyebig', 'eyetall'): B.D.pop(a)
        if f.get('ear', 1) != 1:      # larger ears, grown out of their own root
            w = smooth_field(G['ears'].astype(float), B.F, 2)
            for sg in (1, -1): i = G['ears'] & (P[:, 0] * sg > 0); q = P[i]; r = q[np.abs(q[:, 0]) < np.quantile(np.abs(q[:, 0]), .25)].mean(0); s_ = (P[:, 0] * sg > 0); P = P + (P - r) * ((f['ear'] - 1) * w * s_)[:, None]
        c = {s: (P[G[f'helper-{s}-eye']].min(0) + P[G[f'helper-{s}-eye']].max(0)) / 2 for s in 'lr'}; ER = np.ptp(P[G['helper-l-eye']][:, 0]) / 2; ez = c['l'][2]; U = 2 * c['l'][0]
        lips = P[G['lips']]; lz0, lz1 = lips[:, 2].min(), lips[:, 2].max(); lz = (lz0 + lz1) / 2; mw = lips[:, 0].max(); m = body & (np.abs(P[:, 0]) < .006) & (P[:, 2] < lz0 - .012) & (P[:, 2] > lz0 - .08); q = P[m]; ch = q[np.argmin(q[:, 1] + .35 * (q[:, 2] - q[:, 2].min()))]; chz = ch[2] - .010
        m = body & (np.abs(P[:, 0]) < .005) & (P[:, 2] > lz1) & (P[:, 2] < ez); nose = P[m][np.argmin(P[m][:, 1])]; nk = P[G['joint-neck']].mean(0); top = P[body][:, 2].max(); nb = nose[2] - .010
        m = body & (np.abs(P[:, 2] - nose[2]) < .009) & (P[:, 1] < nose[1] + .026); nw = np.abs(P[m][:, 0]).max()
        side = lambda z: np.abs(P[body & (np.abs(P[:, 2] - z) < .007) & ~G['ears'] & (P[:, 1] < c['l'][1] + .10)][:, 0]).max(); fw, jw = side(ez - .004), side(lz)
        log('landmarks /eye distance: nose %.2f mouth %.2f chin %.2f top %.2f | widths mouth %.2f nose %.2f face %.2f jaw %.2f | ER %.2f' % ((ez - nb) / U, (ez - lz) / U, (ez - chz) / U, (top - ez) / U, 2 * mw / U, 2 * nw / U, 2 * fw / U, 2 * jw / U, ER / U))
        e = f.get('eye', 1.2); back = f.get('eyeback', .45); lipv = f.get('lipv', .8); nd = f.get('nosed', 1.); us = f.get('spread', 1.05); U2 = U * us; t_ = {k: v * U2 for k, v in t.items()}
        zs = np.array([nk[2] - .06, chz, lz, nb, ez, top, top + .1]); zt = np.array([nk[2] - .06, ez - t_['chin'], ez - t_['mouth'], ez - t_['nose'], ez, ez + t_['top'], ez + t_['top'] + .1]); zt = np.r_[2 * zt[0] - ez + .3 * 0, zt] if False else zt
        lo = nk[2] - .06; mapz = lambda z: np.where(z < lo, z, smooth_interp(z, zs, zt, .010)); rj, rf = t_['jaw'] / (2 * jw), t_['face'] / (2 * fw)
        nw_ = f.get('neckw', 0); kx = lambda z: smooth_interp(z, [min(nk[2] - .05, chz - .13), chz - .07, chz, lz, ez, ez + .05, top], [1, 1 + (rj - 1) * nw_, 1 + (rj - 1) * f.get('chinw', 1.), rj, rf, rf, 1 + (rf - 1) * .6], .014)      # neckw: the neck narrows with the jaw, so no step is left under the ear
        yf = lambda Q, y0, y1: 1 - ss(y0, y1, Q[:, 1])
        def soft(Q):
            Q = Q.copy(); z0 = Q[:, 2].copy(); ax = np.abs(Q[:, 0]); head = ss(nk[2] - .05, nk[2] + .01, z0) * (1 - ss(.13, .17, ax)); front = yf(Q, c['l'][1] - .005, c['l'][1] + .055); ny = yf(Q, nose[1] + .018, nose[1] + .055)
            wx = np.maximum(ss(.25 * U, 1.05 * U, ax), ss(lz + .3 * U, chz, z0) * .85); Q[:, 0] *= 1 + (kx(z0) - 1) * wx * head; Q[:, 0] += np.sign(Q[:, 0]) * (us - 1) * U / 2 * ss(0, .5 * U, ax) * (1 - .8 * ss(.75 * U, 1.3 * U, ax)) * np.exp(-((z0 - ez) / (.55 * U)) ** 2) * head
            w = np.exp(-(ax / (mw * 1.9)) ** 2 - ((z0 - lz) / (.42 * U)) ** 2) * front; Q[:, 0] *= 1 + (t_['mouthw'] / (2 * mw) - 1) * w * 1.25; w = np.exp(-(ax / (mw * 1.8)) ** 2 - ((z0 - lz) / (.20 * U)) ** 2) * front; Q[:, 2] += (z0 - lz) * (lipv - 1) * w; Q[:, 1] += (1 - lipv) * .005 * w
            w = np.exp(-(ax / (.42 * U)) ** 2 - ((z0 - nose[2]) / (.30 * U)) ** 2) * ny; Q[:, 0] *= 1 + (f.get('nosex', 1.) - 1) * w; w = np.exp(-(ax / (.34 * U)) ** 2 - ((z0 - nose[2] - .12 * U) / (.45 * U)) ** 2) * ny; Q[:, 1] -= (nd - 1) * .028 * w; Q[:, 1] -= f.get('bridge', 0) * U * np.exp(-(ax / (.17 * U)) ** 2 - ((z0 - ez + .25 * U) / (.33 * U)) ** 2) * front
            Q[:, 2] += (mapz(z0) - z0) * (1 - ss(.13, .17, ax))
            for b in f.get('bumps', ()):    # (landmark, dx, dz, radius x, radius z, forward, up, sideways) in eye distances, measured on the target face
                at = dict(eye=(U2 / 2, ez), nose=(0, ez - t_['nose']), mouth=(0, ez - t_['mouth']), chin=(0, ez - t_['chin']))[b[0]]; a_ = np.abs(Q[:, 0]); w = np.exp(-((a_ - at[0] - b[1] * U) / (b[3] * U)) ** 2 - ((Q[:, 2] - at[1] - b[2] * U) / (b[4] * U)) ** 2) * front * head
                Q[:, 1] -= b[5] * U * w; Q[:, 2] += b[6] * U * w; Q[:, 0] += np.sign(Q[:, 0]) * (b[7] if len(b) > 7 else 0) * U * w
            return Q
        # side profile: how far nose, lips, chin and brow stand in front of the eye
        c2 = {s: soft(c[s][None])[0] for s in 'lr'}; R0 = soft(P); ye = c2['l'][1] - ER * e; mid = body & (np.abs(R0[:, 0]) < .008); fy = lambda z0, z1: R0[mid & (R0[:, 2] > z0) & (R0[:, 2] < z1)][:, 1].min(); zn, zm, zc = ez - t_['nose'] + .05 * U, ez - t_['mouth'], ez - t_['chin'] + .10 * U; pr = f.get('prof', {})
        want = lambda k, cur: 0. if k not in pr else (ye - pr[k] * U2) - cur
        dn, dm, dc = want('nose', fy(zn - .1 * U, zn + .2 * U)), want('mouth', R0[G['lips']][:, 1].min()), want('chin', fy(zc - .12 * U, zc + .14 * U)); db = -pr.get('deep', 0) * U2; yr = c2['l'][1] + 1.25 * U; yf0 = R0[mid & (np.abs(R0[:, 2] - zm) < .2 * U)][:, 1].min(); log('profile shift /eye distance: nose %.2f mouth %.2f chin %.2f' % (-dn / U, -dm / U, -dc / U)); soft0 = soft; lipd = f.get('lipd', 0) * U2
        def soft(Q):
            S_ = soft0(Q); k = np.clip((yr - S_[:, 1]) / (yr - yf0), 0, 1.15); k = k * k * 1.3 / (k + .3); z = S_[:, 2]; d = smooth_interp(z, [zc - .75 * U, zc - .10 * U, zc + .06 * U, zm, zn + .12 * U, ez, ez + .55 * U, ez + 1.5 * U], [0, dc * .9, dc, dm, (dm + db) / 2, db, db, 0], .12 * U); S_[:, 1] += d * k * (1 - ss(.13, .17, np.abs(S_[:, 0]))) * (z > nk[2] - .05)
            S_[:, 1] += (dn - (dm + db) / 2) * np.exp(-(np.abs(S_[:, 0]) / (.30 * U)) ** 2.5 - (np.abs(z - zn - .10 * U) / (.34 * U)) ** 2.5) * k; S_[:, 1] += lipd * np.exp(-(S_[:, 0] / (t_['mouthw'] * .55)) ** 2 - ((z - zm) / (.14 * U)) ** 2) * k; return S_
        def warp(Q):
            R = soft(Q)
            for s in 'lr':
                d = Q - c[s]; r = np.sqrt(d[:, 0] ** 2 + d[:, 2] ** 2 + (d[:, 1] * .75) ** 2) / ER; w = ((1 - ss(1.05, 3.4, r)) * yf(Q, c[s][1] + ER * 1.2, c[s][1] + ER * 3))[:, None]; tgt = c2[s] + d * e + np.array([0, back * (e - 1) * ER, 0]); R = R * (1 - w) + tgt * w
            return R
        W0 = warp(P)
        rx = t_['mouthw'] / (2 * mw)
        for a in B.D: B.D[a] = B.D[a] * (rx, 1, 1) if a in ('jaw_open', 'smile', 'grin', 'frown') else warp(P + B.D[a]) - W0      # jaw and smile travel as they are; the rest follows the new shape
        # round mouth corners: neighbours share the movement, so nothing folds over when the mouth opens
        fs = [q for q in B.F if body[list(q)].all()]; lw_ = W0[G['lips']]; cw = np.exp(-(((np.abs(W0[:, 0]) - lw_[:, 0].max()) / (.17 * U)) ** 2 + ((W0[:, 2] - lw_[:, 2].mean()) / (.20 * U)) ** 2)) * body * (W0[:, 1] < c2['l'][1] + .03); cw = np.clip(cw * 1.4, 0, 1)[:, None]
        for a in ('jaw_open', 'smile', 'grin', 'frown'): B.D[a] = B.D[a] * (1 - cw) + smooth_field(B.D[a], fs, 7) * cw
        for a in ('blink_L', 'blink_R'): B.D[a] = B.D[a] * f.get('blink', 1.)
        tr = BVHTree.FromPolygons([tuple(v) for v in W0], [tuple(int(i) for i in q) for q in fs]); mc = lw_[:, 2].mean(); inn = np.zeros(len(W0))      # lining of the mouth: narrower than the lips, so it never shows through the cheeks
        for i in np.nonzero(body & (np.abs(W0[:, 0]) < lw_[:, 0].max() * 1.5) & (np.abs(W0[:, 2] - mc) < .40 * U) & (W0[:, 1] < c2['l'][1] + .10))[0]: h = tr.ray_cast(Vector((W0[i, 0], -1, W0[i, 2])), Vector((0, 1, 0))); inn[i] = float(h[0] is not None and W0[i, 1] - h[0].y > .005)
        W0[:, 0] *= 1 - .30 * inn; [B.D[a].__setitem__((slice(None), 0), B.D[a][:, 0] * (1 - .30 * inn)) for a in ('jaw_open', 'smile', 'grin', 'frown')]; log('mouth lining', int(inn.sum()))
        sm = f.get('soft', 0)
        if sm:
            sk = [q for q in B.F if body[list(q)].all()]; r = np.min([np.linalg.norm((W0 - (c2[s] + [0, back * (e - 1) * ER, 0])) * (1, .75, 1), axis=1) for s in 'lr'], 0) / (ER * e); lc = W0[G['lips']]; lm = np.exp(-((W0[:, 0] / (lc[:, 0].max() * 1.12)) ** 4 + ((W0[:, 2] - lc[:, 2].mean()) / (np.ptp(lc[:, 2]) * .85)) ** 4)); nm = np.exp(-((W0[:, 0] / (.33 * U)) ** 4 + ((W0[:, 2] - ez + t_['nose'] - .10 * U) / (.34 * U)) ** 4)); m = ss(1.30, 1.75, r) * (1 - ss(.02, .4, lm)) * (1 - ss(.02, .4, nm)) * (1 - ss(c['l'][1] + .05, c['l'][1] + .08, W0[:, 1])) * (W0[:, 2] > nk[2]) * ~G['ears']; W0 = taubin(W0, sk, sm, 1 - m)
            for a in ('smile', 'grin', 'sneer', 'frown', 'squint_L', 'squint_R'): D_ = B.D[a]; B.D[a] = np.where((m > .02)[:, None], smooth_field(D_, sk, max(4, sm // 2)) * m[:, None] + D_ * (1 - m[:, None]), D_)
        return W0
    return sculpt

def crease_map(B, C):
    """Bump image of wrinkles projected on the face from the front. Returns (image, x0, z0, size)."""
    size = .30 * B.HS / 1.1; x0 = -size / 2; z0 = B.chin[2] - .05; n = 1500; hm = np.zeros((n, n), np.float32); px = size / n; rng = np.random.default_rng(3); a = C.get('wrinkle', 0); E = B.eye['l']; ER = B.ER
    def crease(pts, depth, sig, wob=.0006):
        P = np.array(pts, float); t = np.linspace(0, len(P) - 1, 70); cx = np.interp(t, range(len(P)), P[:, 0]); cz = np.interp(t, range(len(P)), P[:, 1])
        for _ in range(14): cx[1:-1] = (cx[:-2] + 2 * cx[1:-1] + cx[2:]) / 4; cz[1:-1] = (cz[:-2] + 2 * cz[1:-1] + cz[2:]) / 4
        ph = rng.uniform(0, 9, 2); s = np.linspace(0, 1, 70); cz = cz + wob * np.sin(s * 14 + ph[0]) + wob * .6 * np.sin(s * 31 + ph[1]); m = sig * 5
        i0, i1 = [int(np.clip((v - x0) / px, 0, n)) for v in (cx.min() - m, cx.max() + m)]; j0, j1 = [int(np.clip((v - z0) / px, 0, n)) for v in (cz.min() - m, cz.max() + m)]
        if i1 <= i0 or j1 <= j0: return
        A, Bz = np.meshgrid(x0 + (np.arange(i0, i1) + .5) * px, z0 + (np.arange(j0, j1) + .5) * px); D = (A[..., None] - cx) ** 2 + (Bz[..., None] - cz) ** 2; k = D.argmin(2); d = np.sqrt(D.min(2)); fade = np.sin(np.pi * np.clip(.05 + .9 * s[k], 0, 1)) ** .6
        hm[j0:j1, i0:i1] += -depth * fade * (np.exp(-d ** 2 / (2 * sig ** 2)) - .4 * np.exp(-(d - 2.4 * sig) ** 2 / (2 * (sig * 1.2) ** 2)))
    ez, ex = E[2], E[0]; mz, mx = B.mouth[2], B.mw; nz = B.nose[2]
    if a > .02:
        if a > .4:
            for i in range(5):
                z = ez + ER * (2.75 + .52 * i); hw = ER * (3.1 - .25 * i); arch = ER * .35
                crease([(-hw, z - arch), (-hw * .5, z + .001), (0, z - arch * .5), (hw * .5, z + .001), (hw, z - arch)], .0011 * a * (1 - .1 * i), .0014, .0010)
        for g in (1, -1):
            crease([(g * ER * .32, ez + ER * .5), (g * ER * .36, ez + ER * 1.3), (g * ER * .55, ez + ER * 1.9)], .0010 * a, .0012)
            for k in range(4):
                an = math.radians(36 - 24 * k); r0 = ex + ER * 1.15; crease([(g * r0, ez + ER * (.25 - .12 * k)), (g * (r0 + ER * .6 * math.cos(an)), ez + ER * .7 * math.sin(an)), (g * (r0 + ER * 1.15 * math.cos(an)), ez + ER * 1.35 * math.sin(an))], .00055 * a, .0010, .0003)
            for k in range(3): crease([(g * (ex - ER * .95), ez - ER * (.55 + .22 * k)), (g * ex, ez - ER * (.95 + .27 * k)), (g * (ex + ER * 1.05), ez - ER * (.5 + .25 * k))], .0009 * a, .0010, .0003)
            crease([(g * ER * 1.0, nz + .004), (g * ER * 1.5, nz - .012), (g * (mx + .009), mz + .006), (g * (mx + .012), mz - .014)], .0019 * a, .0018)
            for k in range(2): crease([(g * (mx + .017 + .008 * k), nz - .006), (g * (mx + .024 + .009 * k), mz), (g * (mx + .021 + .008 * k), mz - .024)], .0010 * a, .0016)
    return image('creases', hm / .006 + .5), x0, z0, size

def torso_map(B, C):
    """Bump image of chest, belly and ribs seen from the front. Returns (image, x0, z0, size)."""
    H = C['height']; size = .60; n = 1000; x0 = -size / 2; z0 = .56 * H; X, Z = np.meshgrid(x0 + (np.arange(n) + .5) * size / n, z0 + (np.arange(n) + .5) * size / n); A = np.abs(X); k = H / 1.84; h = 0 * X; m = C['torso']; g = lambda x, z, rx, rz, p=2: np.exp(-(np.abs((A - x * k) / (rx * k)) ** p) - np.abs((Z - z * H) / (rz * k)) ** p)
    h += .013 * m.get('chest', 0) * g(.082, .738, .078, .058, 4) + .004 * m.get('chest', 0) * g(.05, .705, .07, .012)
    for i, z in enumerate((.675, .644, .612, .580)): h += .0065 * m.get('abs', 0) * g(.032, z, .026, .023, 3.2)
    h -= .004 * m.get('abs', 0) * np.exp(-(X / .006) ** 2) * ss(.55 * H, .60 * H, Z) * (1 - ss(.78 * H, .80 * H, Z)); h += .006 * max(m.get('abs', 0), m.get('ribs', 0) * .8) * np.exp(-((Z - .822 * H + A * .10) / (.007 * k)) ** 2) * ss(.015, .04, A) * (1 - ss(.13, .17, A))
    if m.get('ribs'):
        for i in range(7): h += .0032 * m['ribs'] * np.exp(-((Z - (.775 - .021 * i) * H + .20 * A ** 1.0 - .9 * A ** 2) / .0075) ** 2) * ss(.02, .05, A) * (1 - ss(.10, .16, A))
        h -= .003 * m['ribs'] * np.exp(-(X / .008) ** 2) * ss(.66 * H, .69 * H, Z) * (1 - ss(.79 * H, .81 * H, Z))
    return image('torso', np.clip(h / .03 + .4, 0, 1)), x0, z0, size

def skin_masks(B, blush=(.35, .0, 1.25, .95)):
    blush = blush or (.35, .0, 1.25, .95)      # where the cheeks are red: sideways and up from the middle of the cheek, radius x and z, in eye radii
    P, H = B.P, B.HS; g = {}; ax = np.abs(P[:, 0]); front = P[:, 1] < B.eye['l'][1] + .055 * H
    def blob(x, z, rx, rz): return np.exp(-((ax - x) / rx) ** 2 - ((P[:, 2] - z) / rz) ** 2) * front
    E, ER = B.eye['l'], B.ER; zc = (E[2] + B.mouth[2]) / 2
    g['blush'] = np.clip(blob(E[0] + ER * blush[0], zc + .002 + ER * blush[1], ER * blush[2], ER * blush[3]), 0, 1); g['nosem'] = blob(0, B.nose[2], ER * .75, ER * .6) ; g['ear'] = smooth_field(B.G['ears'].astype(float), B.skinF, 2)
    lip = ss(.30, .85, smooth_field(B.G['lips'].astype(float), B.skinF, 1)); g['lip'] = lip; g['lid'] = np.clip(blob(E[0], E[2] + ER * .25, ER * 1.25, ER * .75), 0, 1)
    g['facing'] = ss(.18, .55, -B.N[:, 1]); g['browm'] = blob(E[0] + ER * .15, E[2] + ER * 1.35, ER * 1.1, ER * .35); g['knuckle'] = sum(B.W[:, B.bi[b]] for b in B.bones if b.startswith(('index', 'middle', 'ring', 'pinky', 'thumb')))
    pts = []      # the edge of the lids, shaded a little so that large eyes do not get a pale rim
    for s in 'lr':
        for n_ in '12':
            q = np.nonzero(B.G.get(f'helper-{s}-eyelashes-{n_}', np.zeros(len(P), bool)))[0]
            if len(q): d = np.linalg.norm(P[q] - B.eye[s], axis=1); pts.append(P[q[d < np.percentile(d, 45)]])
    g['rim'] = np.zeros(len(P))
    if pts:
        pts = np.concatenate(pts); kd = KDTree(len(pts)); [kd.insert(Vector(p), i) for i, p in enumerate(pts)]; kd.balance(); idx = np.nonzero(front & (np.abs(P[:, 2] - E[2]) < ER * 2.5) & (ax < E[0] + ER * 2.5))[0]; r = np.full(len(P), 1.); r[idx] = [kd.find(Vector(P[i]))[2] for i in idx]; g['rim'] = ss(ER * .40, ER * .06, r)
    return {k: np.clip(v, 0, 1) for k, v in g.items()}

def skin_material(B, C):
    s = N('Skin'); r = s.attr('rest', 'Vector'); b = lin(C['skin']); K = C.get('skinx', {}); mulc = lambda *k: tuple(x * y for x, y in zip(b, k))
    c = s.mix(s.ramp(s.noise(r, 14, 4), .32, .70), mulc(1.05, 1.04, 1.02), mulc(.90, .82, .78)); c = s.mix(s.mul(s.ramp(s.noise(r, 90, 3), .5, .75), .25), c, mulc(.86, .70, .62))
    red = K.get('red', .55); rc = lin(K.get('redc', '#c4553a')); c = s.mix(s.mul(s.attr('blush'), .42 * red), c, rc); c = s.mix(s.mul(s.attr('nosem'), K.get('nosered', .40) * red), c, rc); c = s.mix(s.mul(s.attr('ear'), .30 * red), c, rc); c = s.mix(s.mul(s.attr('knuckle'), .10), c, rc)
    if K.get('rim'): c = s.mix(s.mul(s.attr('rim'), K['rim']), c, mulc(.50, .30, .26))
    if K.get('shadow'): c = s.mix(s.mul(s.attr('lid'), K['shadow'][1]), c, lin(K['shadow'][0]))
    if K.get('freckle'):
        v = s.n('TexVoronoi'); v.inputs['Scale'].default_value = 260; s.l(r, v.inputs['Vector']); c = s.mix(s.mul(s.mul(s.ramp(v.outputs[0], .30, .12), s.ramp(s.noise(r, 45, 2), .5, .62)), s.mul(s.add(s.attr('blush'), s.attr('nosem')), K['freckle'])), c, mulc(.55, .36, .30))
    if K.get('spots'):
        for sc, lo in ((38, .20), (75, .22)):
            v = s.n('TexVoronoi'); v.inputs['Scale'].default_value = sc; s.l(r, v.inputs['Vector']); c = s.mix(s.mul(s.mul(s.ramp(v.outputs[0], lo, lo * .55), s.ramp(s.noise(r, sc * .35, 2), .52, .58)), K['spots']), c, mulc(.50, .36, .32))
    if K.get('stubble'): c = s.mix(s.mul(s.attr('stubble'), K['stubble']), c, mulc(.55, .50, .50))
    c = s.mix(s.mul(s.attr('scalp'), .92), c, lin(C['hair']['root'])); c = s.mix(s.mul(s.attr('lip'), K.get('lipw', .6)), c, lin(K.get('lipc', '#9c4a3a')))
    img, x0, z0, size = crease_map(B, C); x, y, z = s.xyz(r); uv = s.comb(s.math('DIVIDE', s.math('SUBTRACT', x, x0), size), s.math('DIVIDE', s.math('SUBTRACT', z, z0), size)); h = s.tex(img, uv, ext='EXTEND')
    fr = s.mul(s.attr('facing'), s.ramp(y, float(B.eye['l'][1]) + .075 * B.HS, float(B.eye['l'][1]) + .035 * B.HS)); h = s.add(s.mul(s.math('SUBTRACT', h, .5), fr), .5)
    c = s.mix(s.ramp(h, .48, .22, 0., .62), c, mulc(.45, .28, .22)); s.put('Base Color', c)
    v = s.n('TexVoronoi'); v.inputs['Scale'].default_value = 620; s.l(r, v.inputs['Vector']); n1 = s.bump(v.outputs[0], .00022, .5); n2 = s.bump(s.noise(r, 170, 4), .0006, .35, n1); n3 = s.bump(h, .006, 1., n2)
    if C.get('torso'):
        im2, tx, tz, ts = torso_map(B, C); th = s.tex(im2, s.comb(s.math('DIVIDE', s.math('SUBTRACT', x, tx), ts), s.math('DIVIDE', s.math('SUBTRACT', z, tz), ts)), ext='EXTEND'); fm_ = s.mul(s.attr('facing'), s.ramp(z, float(B.J['neck_01'][2]) + .01, float(B.J['neck_01'][2]) - .03)); n3 = s.bump(s.add(s.mul(s.math('SUBTRACT', th, .4), fm_), .4), .03, 1., n3)
    if K.get('muscle'): n3 = s.bump(s.noise(r, 9, 2, stretch=(1, 1, .5)), .010, K['muscle'], n3)
    s.l(n3, s.b.inputs['Normal']); ro = K.get('rough', .46) + .13; s.put('Roughness', s.mix(s.attr('lip'), (ro,) * 3, (K.get('liprough', .36),) * 3) if False else s.ramp(s.math('SUBTRACT', s.noise(r, 40, 3), s.mul(s.attr('lip'), .35)), .2, .7, ro - .10, ro + .07))
    s.set(Subsurface_Weight=K.get('sss', .18), Subsurface_Radius=(1., .32, .16), Subsurface_Scale=.006 * C['height'] / 1.7, Specular_IOR_Level=.30)
    return s.m

def make_eyes(B, C):
    """Two eyeballs (iris sunk behind a clear shell), each bound to its own bone."""
    e = C.get('iris', {}); col = lin(e.get('col', '#4a2a16')); ri = e.get('size', .56); out = []
    m = N('Eye'); rad = m.attr('rad'); q = m.attr('q', 'Vector'); u, v, w = m.xyz(q); ang = m.math('ARCTAN2', v, u); fib = m.noise(m.comb(m.mul(ang, 3.2), m.mul(rad, 1.2)), 5, 3); t = m.math('DIVIDE', rad, ri)
    ic = m.mix(m.ramp(t, .30, .95), tuple(min(1, x * 2.3) for x in col), col); ic = m.mix(m.ramp(fib, .4, .7), ic, tuple(x * .45 for x in col)); ic = m.mix(m.ramp(v, -.35, .35), tuple(min(1, x * 2.) for x in col), ic, ) if False else ic
    ic = m.mix(m.ramp(t, .80, 1.0, smooth=True), ic, tuple(x * .16 for x in col)); ic = m.mix(m.ramp(t, .46, .41, smooth=True), ic, (.004, .003, .003))
    sc = m.mix(m.ramp(rad, 1.0, 1.55), (.80, .77, .73), (.62, .40, .34)); m.set(Base_Color=m.mix(m.ramp(t, .97, 1.06, smooth=True), ic, sc), Roughness=.35, Subsurface_Weight=.08, Subsurface_Scale=.003, Specular_IOR_Level=.3)
    k = N('Cornea'); tr = k.n('BsdfTransparent'); gl = k.n('BsdfGlossy'); gl.inputs['Roughness'].default_value = .04; fr = k.n('LayerWeight'); fr.inputs[0].default_value = .22; mx = k.n('MixShader'); k.l(k.ramp(fr.outputs[0], 0., 1., .028, .45), mx.inputs[0]); k.l(tr.outputs[0], mx.inputs[1]); k.l(gl.outputs[0], mx.inputs[2]); k.l(mx.outputs[0], k.out.inputs[0]); k.m.blend_method = 'BLEND' if hasattr(k.m, 'blend_method') else k.m.blend_method
    nu, nv = 48, 40; th = np.linspace(0, math.pi, nv) ** 1.25 / math.pi ** .25
    for s in 'lr':
        c = B.eye[s]; R = B.ER * .985
        for part in ('ball', 'shell'):
            V = []; ra = []; Q = []
            for t_ in th:
                for i in range(nu):
                    a = 2 * math.pi * i / nu; x, z, y = math.sin(t_) * math.cos(a), math.sin(t_) * math.sin(a), -math.cos(t_); r = math.asin(min(1, math.sin(t_))) if t_ < math.pi / 2 else math.pi - math.asin(min(1, math.sin(t_)))
                    if part == 'ball': k_ = 1 - .16 * float(1 - ss(ri * .55, ri * 1.02, r)); f = np.array([x, y * k_, z]) * .985
                    else: f = np.array([x, y, z]) * (1 + .055 * float(1 - ss(ri * .2, ri * 1.25, r)))
                    V.append(c + f * R); ra.append(r); Q.append((x, z, y))
            o = mesh(f'eye_{s}' if part == 'ball' else f'cornea_{s}', V, grid_faces(nu, nv, True), m.m if part == 'ball' else k.m); attrf(o, 'rad', ra); attrv(o, 'q', Q); o['bone'] = 'eye_' + s
            if part == 'shell': o.visible_shadow = False
            out.append(o)
    return out

def tubes(paths, rad, sides=3):
    """Tapered tubes along many paths (n, k, 3); rad (k,) or (n, k). -> V, F, path index of every vertex"""
    n, k, _ = paths.shape; rad = np.broadcast_to(rad, (n, k)); t = nrm(np.gradient(paths, axis=1)); ref = np.where(np.abs(t[..., 2:3]) > .9, np.array([1., 0, 0]), np.array([0, 0, 1.])); a = nrm(np.cross(t, ref)); b = np.cross(t, a); V = np.zeros((n, k, sides, 3))
    for i in range(sides): an = 2 * math.pi * i / sides; V[:, :, i] = paths + (a * math.cos(an) + b * math.sin(an)) * rad[..., None]
    base = np.arange(n)[:, None, None] * k * sides; j = np.arange(k - 1)[None, :, None] * sides; i = np.arange(sides)[None, None]; i2 = (i + 1) % sides
    F = np.stack([base + j + i, base + j + i2, base + j + sides + i2, base + j + sides + i], -1).reshape(-1, 4); return V.reshape(-1, 3), F, np.repeat(np.arange(n), k * sides)

class Skin:
    """Closest point on the body: position, normal, weights and face-shape deltas."""
    def __init__(s, B):
        s.B = B; s.T = np.array([t for f in B.skinF for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))]); s.bvh = BVHTree.FromPolygons([tuple(v) for v in B.P], [tuple(int(i) for i in t) for t in s.T])
    def near(s, V):
        P = np.zeros((len(V), 3)); Nn = np.zeros((len(V), 3)); idx = np.zeros(len(V), int)
        for i, v in enumerate(V): p, n, k, d = s.bvh.find_nearest(Vector(v)); P[i] = p; Nn[i] = n; idx[i] = k
        t = s.B.P[s.T[idx]]; v0, v1, v2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], P - t[:, 0]; d00, d01, d11, d20, d21 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1), (v2 * v0).sum(1), (v2 * v1).sum(1); de = np.maximum(d00 * d11 - d01 ** 2, 1e-18); b = (d11 * d20 - d01 * d21) / de; c = (d00 * d21 - d01 * d20) / de; bc = np.clip(np.stack([1 - b - c, b, c], 1), 0, 1); return P, Nn, idx, bc / bc.sum(1, keepdims=True)
    def take(s, arr, idx, bc): return (arr[s.T[idx]] * bc.reshape(len(bc), 3, *([1] * (arr.ndim - 1)))).sum(1)
    def project(s, x, z, y0=-.5):
        """Points on the front of the body at (x, z)."""
        P, Nn = [], []
        for a, b in zip(x, z):
            h = s.bvh.ray_cast(Vector((a, y0, b)), Vector((0, 1, 0)))
            P.append(h[0] if h[0] else (a, s.B.nose[1] + .03, b)); Nn.append(h[1] if h[0] else (0, -1, 0))
        return np.array(P), np.array(Nn)

def hair_tubes(B, SK, name, x, z, d, L, rad, mat, k=6, lift=.35, bend=(0, 0, -.2), taper=.15, keys=True):
    """Short face hair (brows, beard) as thin tubes that follow the face shapes. d (n,3): growth direction."""
    P, Nn = SK.project(x, z); n = len(P); t = nrm(d - (d * Nn).sum(1)[:, None] * Nn); path = np.zeros((n, k, 3)); path[:, 0] = P - Nn * .0004; cur = nrm(t + Nn * lift); st = (np.asarray(L) / (k - 1))[:, None] if np.ndim(L) else L / (k - 1)
    for j in range(1, k): path[:, j] = path[:, j - 1] + cur * st; cur = nrm(cur + t * .25 + np.asarray(bend) * .3 - Nn * lift * .35)
    V, F, who = tubes(path, rad * np.linspace(1, taper, k)); o = mesh(name, V, F, mat); _, _, idx, bc = SK.near(P); attrf(o, 'tint', np.random.default_rng(1).random(n)[who])
    o['_'] = 0; B.extra_keys = getattr(B, 'extra_keys', {}); B.extra_keys[o.name] = {a: SK.take(D, idx, bc)[who] for a, D in B.D.items()} if keys else {}; B.extra_w = getattr(B, 'extra_w', {}); B.extra_w[o.name] = SK.take(B.W, idx, bc)[who]; return o

def hair_mat(name, c1, c2, rough=.38, tint='tint'):
    s = N(name); s.set(Base_Color=s.mix(s.math('POWER', s.attr(tint), 1.6), lin(c1), lin(c2)), Roughness=rough, Specular_IOR_Level=.6); return s.m

def make_brows(B, SK, C):
    b = C['brow']; rng = np.random.default_rng(5); E, ER = B.eye['l'], B.ER; n = b.get('n', 900); u = rng.random(n) ** .9; th = b['th'] * ER * np.interp(u, [0, .12, .5, .8, 1], [.72, 1., 1., .66, .12]); v = rng.uniform(-1, 1, n)
    X = lambda u: E[0] + ER * (b.get('x0', -.95) + u * b.get('len', 2.35)); Zc = lambda u: E[2] + ER * (b['z'] + b.get('tilt', 0) * (u - .5) + b.get('arch', .25) * np.sin(np.clip(u, 0, 1) * math.pi * .95) ** 1.2 - b.get('drop', .2) * np.clip(u - .7, 0, 1) * 3)
    o = []
    for s in (1, -1):
        x = X(u); z = Zc(u) + v * th; d = np.stack([np.full(n, 1.), np.zeros(n), (1 - u) * .9 - .35 * u - v * .55 * (u > .25)], 1) + rng.normal(0, .12, (n, 3)); d[:, 0] *= s
        q = hair_tubes(B, SK, 'brow_' + ('L' if s > 0 else 'R'), s * x, z, d, ER * b.get('hl', .55) * rng.uniform(.7, 1.15, n) * np.interp(u, [0, 1], [1, .7]), b.get('rad', .00016) * B.HS, hair_mat('Brow', *b['col'], .5), lift=.22); o.append(q)
    return o

def make_lashes(B, SK, C):
    """Lashes grow from the edge of the lids and follow the blink."""
    k = C.get('lash', {}); out = []; rng = np.random.default_rng(9); mat = flat('Lash', '#0c0806', .5)
    for s, sg in (('l', 1), ('r', -1)):
        c, ER = B.eye[s], B.ER; pts = []
        for g in ('1', '2'):
            q = np.nonzero(B.G.get(f'helper-{s}-eyelashes-{g}', np.zeros(len(B.P), bool)))[0]
            if len(q):      # the point nearest to the eye in every 9 degree sector is the lid edge
                d = np.linalg.norm(B.P[q] - c, axis=1); a_ = np.arctan2(B.P[q][:, 2] - c[2], (B.P[q][:, 0] - c[0]) * sg); b_ = np.floor(a_ / .16).astype(int); q = np.array([q[b_ == k_][np.argmin(d[b_ == k_])] for k_ in np.unique(b_)]); d = np.linalg.norm(B.P[q] - c, axis=1); up_ = B.P[q][:, 2] > c[2]; lim = np.where(up_, np.percentile(d[up_], 35) * 1.12, np.percentile(d[~up_], 35) * 1.05) if up_.any() and (~up_).any() else d * 2; q = q[d < lim]
            if len(q): pts += [(math.atan2(B.P[e][2] - c[2], (B.P[e][0] - c[0]) * sg), e) for e in q]
        pts = sorted(pts); keep = []
        for p in pts:
            if not keep or p[0] - keep[-1][0] > .05: keep.append(p)
        mid = np.median([p[0] for p in keep]) * 0; up = [p for p in keep if p[0] > .02]; lo = [p for p in keep if p[0] < -.02]; log('lid points', s, len(up), len(lo))
        for nm, row, n, L in (('up', up, k.get('n', 46), k.get('len', .5) * ER), ('lo', lo, k.get('nlo', 24), k.get('lenlo', .2) * ER)):
            if len(row) < 3 or nm == 'lo' and not k.get('linelo'): continue
            R = B.P[[p[1] for p in row]]; an_ = np.array([p[0] for p in row]); wt = np.ones(len(row)); M_ = np.vander(an_ - an_.mean(), min(5, len(row)))
            for _ in range(6): co_ = np.linalg.lstsq(M_ * wt[:, None], R * wt[:, None], rcond=None)[0]; er = np.linalg.norm(M_ @ co_ - R, axis=1); wt = 1 / (1 + (er / (.03 * ER)) ** 2)      # smooth lid line, stray points ignored
            R = M_ @ co_; t = np.sort(rng.uniform(0, len(row) - 1, n)); i = np.clip(t.astype(int), 0, len(row) - 2); f = (t - i)[:, None]; root = R[i] * (1 - f) + R[i + 1] * f; ids = np.array([p[1] for p in row]); dirv = root - c; side = (root[:, 0] - c[0]) / ER * sg; g = 1 if nm == 'up' else -1
            path = np.zeros((n, 6, 3)); path[:, 0] = root + nrm(dirv) * ER * .025; cur = nrm(np.stack([sg * (side * .75 + .12), np.full(n, -1.), np.full(n, .05 * g)], 1)); LL = L * rng.uniform(.75, 1.1, n) * (.62 + .5 * ss(-.7, .8, side))
            for j in range(1, 6): path[:, j] = path[:, j - 1] + cur * (LL / 5)[:, None]; cur = nrm(cur + np.array([0, 0, .30 * g]))
            lw = k.get('line', .0011) * B.HS * (1 if nm == 'up' else k.get('linelo', .35)); tt = np.linspace(0, len(row) - 1, 60); a_ = np.clip(tt.astype(int), 0, len(row) - 2); g_ = (tt - a_)[:, None]; ln = R[a_] * (1 - g_) + R[a_ + 1] * g_
            for _ in range(10): ln[1:-1] = (ln[:-2] + 2 * ln[1:-1] + ln[2:]) / 4
            ln = ln + nrm(ln - c) * lw * .45; out_ = np.linspace(1, 0, 60) if (R[0][0] - R[-1][0]) * sg > 0 else np.linspace(0, 1, 60); wl = lw * (.25 + .75 * np.sin(np.pi * np.clip(np.linspace(.03, .97, 60), 0, 1)) ** .5) * (.7 + .5 * out_)
            V, F, _ = tubes(ln[None], wl[None], 6); o = mesh(f'lid_{nm}_{s}', V, F, flat('LidLine', k.get('linec', '#1a0f0b'), .6)); r6 = np.repeat(np.arange(60), 6); B.extra_keys = getattr(B, 'extra_keys', {}); B.extra_keys[o.name] = {a: (D[ids[a_]] * (1 - g_) + D[ids[a_ + 1]] * g_)[r6] for a, D in B.D.items()}; hw = np.zeros((len(V), len(B.bones))); hw[:, B.bi['head']] = 1; B.extra_w = getattr(B, 'extra_w', {}); B.extra_w[o.name] = hw; out.append(o)
            V, F, who = tubes(path, k.get('rad', .00022) * B.HS * np.linspace(1, .12, 6)); o = mesh(f'lash_{nm}_{s}', V, F, mat); B.extra_keys = getattr(B, 'extra_keys', {}); B.extra_keys[o.name] = {a: (D[ids[i]] * (1 - f) + D[ids[i + 1]] * f)[who] for a, D in B.D.items()}; B.extra_w = getattr(B, 'extra_w', {}); hw = np.zeros((len(V), len(B.bones))); hw[:, B.bi['head']] = 1; B.extra_w[o.name] = hw; out.append(o)
    return out

def make_beard(B, SK, C):
    """Moustache and goatee, following the mouth shapes."""
    k = C.get('beard'); out = []
    if not k: return out
    rng = np.random.default_rng(12); mat = hair_mat('Beard', *k['col'], .5); U = 2 * B.eye['l'][0]; n = 900; u = rng.random(n) ** .8; s = np.where(rng.random(n) < .5, 1., -1.); x = s * (.01 * U + u * B.mw * 1.02); z = B.lip1 + .055 * U - .050 * U * u ** 2 + rng.uniform(-.035, .055, n) * U * (1 - .45 * u); d = np.stack([s * (.55 + 1.0 * u), np.full(n, -.15), -.75 + .55 * u], 1) + rng.normal(0, .16, (n, 3)); out.append(hair_tubes(B, SK, 'moustache', x, z, d, U * rng.uniform(.20, .30, n) * (1 + .5 * u), .00019 * B.HS, mat, k=7, lift=.45))
    n = 420; r = np.sqrt(rng.random(n)); a = rng.uniform(0, 6.28, n); x = np.cos(a) * r * .24 * U; z = B.chin[2] + .10 * U + np.sin(a) * r * .15 * U; d = np.stack([x * 6, np.full(n, -.25), np.full(n, -1.)], 1) + rng.normal(0, .25, (n, 3)); out.append(hair_tubes(B, SK, 'goatee', x, z, d, U * rng.uniform(.12, .26, n), .00015 * B.HS, mat, k=6, lift=.5)); return out
