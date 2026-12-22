from lib import *
def dragon_mats():
    mat('scale', hexc('#3a3f5c'), .42); mat('belly', hexc('#8f8496'), .55); mat('glow', (.9, .02, .05), .5, emit=hexc('#ff3355'), strength=4); mat('horn', hexc('#cbb79a'), .42)
    mat('fin', hexc('#7a2a4a'), .55, double=True); mat('trim', hexc('#e0a53c'), .3, 1.0)
def scale_plate(c, n, d, w, l, lift, m='scale', col=1., ridge=.9):
    """one overlapping keeled scale: c on surface, n normal, d pointing to the free (rear) end"""
    n = unit(n); d = unit(d - n * (d @ n)); s = np.cross(n, d); c = A(*c)
    V = [c - d * l * .45 - n * .02 * l, c - d * l * .05 + s * w * .5 + n * lift * .12, c + d * l * .62 + n * lift, c - d * l * .05 - s * w * .5 + n * lift * .12, c + d * l * .10 + n * lift * (.55 + ridge * .5)]
    F = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    if np.cross(V[1] - V[0], V[4] - V[0]) @ n < 0: F = [f[::-1] for f in F]
    p = Part(V, F, m, sharp=25); k = np.array([.62, .85, 1.0, .85, 1.0]) * col; p.col = np.repeat(k[:, None], 3, 1); return p
def lock(P, w, th, m, n=7, up=(0, 0, 1), belly=.3, c0=.45, c1=1., prof=DIAMOND, sharp=70):
    """flowing blade along P, lens section, width w (along `up`), thickness th"""
    P = catmull(P, n + 1); t = np.linspace(0, 1, n + 1); s_ = np.where(t < belly, lerp(.55, 1, np.sin(t / belly * math.pi / 2)), np.cos((t - belly) / (1 - belly) * math.pi / 2) ** .8); s_[-1] = 0
    p = sweep(P, np.c_[s_ * w, s_ * th], 4, m, up=up, prof=prof, tip=True, sharp=sharp, cap=(False, False)); g = np.r_[np.repeat(t[:-1], 4), 1]; p.col = p.col * lerp(c0, c1, g)[:, None]; return p
def web(roots, tips, bends, scal=.24, na=6, nc=3, m='fin', sag=0., c0=.30, c1=1.0):
    """webbed fan between ribs: rib curve = quadratic root->tip with bend; returns membrane parts + rib curves"""
    R = []
    for r, t, b in zip(roots, tips, bends):
        u = np.linspace(0, 1, na + 1)[:, None]; r, t, b = A(*r), A(*t), A(*b); R.append(r + (t - r) * u + b * (u * (1 - u) * 4))
    parts = []
    for i in range(len(R) - 1):
        V = []; C = []
        for a in range(na + 1):
            for c in range(nc + 1):
                s = c / nc; k = 1 - scal * math.sin(math.pi * s) * (1 if True else 0); x = a / na * k * na; j = min(int(x), na - 1); f = x - j
                p0 = lerp(R[i][j], R[i][j + 1], f); p1 = lerp(R[i + 1][j], R[i + 1][j + 1], f); q = lerp(p0, p1, s); V.append(q); C.append([lerp(c0, c1, (a / na) ** 1.2)] * 3)
        F = [(a * (nc + 1) + c, a * (nc + 1) + c + 1, (a + 1) * (nc + 1) + c + 1, (a + 1) * (nc + 1) + c) for a in range(na) for c in range(nc)]
        parts.append(Part(V, F, m, col=C, sharp=180))
    q = join(parts); q.N = None; q.sharp = 180; return q, R
def icos(c, r, R=None, sub=2, m='glow', sharp=180):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); V = np.array([A(*v.co) for v in bm.verts]) * A(*r); F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    if R is not None: V = V @ np.array(R).T
    p = Part(V + A(*c), F, m, sharp=sharp); return p
def glowp(p): p.ao = False; p.occ = False; return p
def ringband(c, ax, r, hw, th, n=12, m='trim', flat=1., ref=(0, 0, 1)):
    """bevelled band of radius r around axis ax"""
    ax = unit(ax); x = A(*ref); x = x - ax * (x @ ax); x = unit(x if np.linalg.norm(x) > 1e-3 else np.cross(ax, A(1, 0, 0))); y = np.cross(ax, x); pr = [(-hw, -.15 * r), (-hw * .8, th * .8), (0, th), (hw * .8, th * .8), (hw, -.15 * r)]; k = len(pr); V = []
    for j in range(n):
        a = 2 * math.pi * j / n
        for h, d in pr: V.append(A(*c) + ax * h + (x * math.cos(a) + y * math.sin(a) * flat) * (r + d))
    F = [(j * k + i, j * k + i + 1, ((j + 1) % n) * k + i + 1, ((j + 1) % n) * k + i) for j in range(n) for i in range(k - 1)]; p = Part(V, F, m, sharp=30)
    o = p.V[F[0][0]] - A(*c); f = F[2]; nn = np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[2]] - p.V[f[0]])
    if nn @ (p.V[f[0]] - A(*c)) < 0: p.F = [q[::-1] for q in p.F]
    return p
