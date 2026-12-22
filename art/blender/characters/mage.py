import sys; sys.path.insert(0, 'D:/Claude Code/MagicGG/art/blender/characters')
from lib import *; from textile import ikat; from mathutils import Euler
reset(); tex = HERE + 'ikat.png'
if not os.path.exists(tex): ikat(tex)
def rot(x=0, y=0, z=0): return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix()
SH = (.165, .01, 1.415); EB = (.345, .05, 1.215); WR = (.445, -.075, 1.035); HE = (.480, -.135, .965)
bones = [('root', None, (0, 0, 0), (0, 0, .2)), ('hips', 'root', (0, 0, .98), (0, 0, 1.08)), ('spine', 'hips', (0, 0, 1.08), (0, 0, 1.26)), ('chest', 'spine', (0, 0, 1.26), (0, 0, 1.47)), ('head', 'chest', (0, .01, 1.50), (0, .01, 1.74)), ('hood', 'head', (0, .06, 1.76), (0, .17, 1.90)),
 ('armL', 'chest', SH, EB, True), ('foreL', 'armL', EB, WR, True), ('handL', 'foreL', WR, HE, True), ('sleeveL', 'foreL', (.41, -.03, 1.08), (.45, .0, .90), True), ('sash', 'hips', (-.06, -.14, 1.0), (-.08, -.20, .62))]
SK = {'F': (0, -1), 'B': (0, 1), 'L': (1, 0), 'R': (-1, 0)}
for k, (x, y) in SK.items():
    bones += [('skirt%s_1' % k, 'hips', (x * .12, y * .10, .98), (x * .24, y * .21, .56)), ('skirt%s_2' % k, 'skirt%s_1' % k, (x * .24, y * .21, .56), (x * .40, y * .37, .08))]
rig = Rig(bones); P = []
mat('robe', (1, 1, 1), .8, tex=tex); mat('lining', hexc('#3b2f4f'), .75, double=True); mat('skin', hexc('#c9946f'), .6); mat('trim', hexc('#e0a83c'), .32, 1.0); mat('glow', (1, .6, .2), .5, emit=(1, .62, .22), strength=4)
# ------------------------------------------------ robe body
PR = np.array([(1.520, .062, .060, .010), (1.485, .098, .080, .008), (1.445, .165, .098, .006), (1.405, .200, .112, .004), (1.330, .192, .126, -.004), (1.220, .168, .124, -.006), (1.120, .138, .110, -.002), (1.050, .128, .104, 0), (.980, .142, .118, .002), (.860, .182, .158, .008), (.680, .238, .212, .020), (.480, .298, .270, .040), (.280, .356, .328, .068), (.120, .405, .376, .098), (.045, .432, .402, .115)])
def prof(z): zz = PR[::-1, 0]; return [np.interp(z, zz, PR[::-1, i]) for i in (1, 2, 3)]
def body(a, z, k=0.):
    """a=0 front, a>0 toward +X (left). returns point on the robe"""
    rx, ry, cy = prof(z); f = float(smooth(1.02, .20, z)); up = float(smooth(1.02, 1.30, z))
    w = 1 + f * (.085 * math.cos(9 * a + .6) + .045 * math.cos(5 * a - 1.1 + 1.6 * f)) + .012 * up * math.cos(7 * a)
    zz = z + f * .030 * math.cos(9 * a + .6) * (z < .3) + (-.02 * max(0, -math.cos(a)) * f)
    sg = lambda v, e: math.copysign(abs(v) ** e, v); e = lerp(1, .86, up)
    return A(sg(math.sin(a), e) * (rx * w + k), cy - sg(math.cos(a), e) * (ry * w + k), max(.03, zz))
def openA(z): return math.radians(3 + 21 * float(smooth(1.0, .05, z)) ** 1.0) if z < 1.05 else (math.radians(3) if z < 1.22 else math.radians(3 + 34 * float(smooth(1.22, 1.50, z))))
def bodyW(V):
    z = V[:, 2]; x = V[:, 0]; y = V[:, 1] - .02; r = np.maximum(1e-6, np.hypot(x, y)); n = len(V)
    s1 = smooth(1.0, .80, z); s2 = smooth(.66, .44, z); W = {'chest': smooth(1.20, 1.32, z), 'hips': np.zeros(n), 'spine': np.zeros(n)}
    W['spine'] = (1 - W['chest']) * smooth(1.02, 1.12, z); W['hips'] = (1 - W['chest'] - W['spine']) * (1 - s1); k = (1 - W['chest'] - W['spine']) * s1
    d = {q: np.maximum(0, (x * a + y * b) / r) ** 2 for q, (a, b) in SK.items()}; t = sum(d.values())
    for q in SK: w = d[q] / t * k; W['skirt%s_1' % q] = w * (1 - s2); W['skirt%s_2' % q] = w * s2
    return W
def fw(p, c=None):
    """wind faces outward from the vertical axis"""
    s_ = 0
    for f in p.F[::max(1, len(p.F) // 40)]: q = p.V[list(f)]; n = np.cross(q[1] - q[0], q[2] - q[0]); o = q.mean(0) - (c(q.mean(0)) if c else A(0, .02, q[0][2])); s_ += np.sign(n @ o)
    if s_ < 0: p.F = [f[::-1] for f in p.F]
    return p
zs = [1.520, 1.485, 1.445, 1.405, 1.330, 1.220, 1.120, 1.050, .980, .860, .740, .610, .480, .360, .240, .130, .045]; NA = 34
arc = np.r_[0, np.cumsum([math.hypot(zs[i] - zs[i + 1], prof(zs[i])[0] - prof(zs[i + 1])[0]) for i in range(len(zs) - 1)])]
V = []; UV = []; 
for i, z in enumerate(zs):
    o = openA(z)
    for k in range(NA + 1): a = lerp(o, 2 * math.pi - o, k / NA); V.append(body(a, z)); UV.append((k / NA * 5, 3.6 - arc[i] * 2.35))
F = [(i * (NA + 1) + k, i * (NA + 1) + k + 1, (i + 1) * (NA + 1) + k + 1, (i + 1) * (NA + 1) + k) for i in range(len(zs) - 1) for k in range(NA)]
rb = fw(Part(V, F, 'robe', UV=np.array(UV))); rb.W = bodyW(rb.V); P.append(rb)
# inner dress (lining), closed, slightly smaller; shows in the front gap, also dark inside of the robe
zi = [1.50, 1.42, 1.30, 1.15, 1.03, .92, .70, .45, .20, .06]; NI = 16; V = [body(2 * math.pi * k / NI, z, -.012 - .030 * float(smooth(1., .1, z))) for z in zi for k in range(NI)]
F = [(i * NI + k, i * NI + (k + 1) % NI, (i + 1) * NI + (k + 1) % NI, (i + 1) * NI + k) for i in range(len(zi) - 1) for k in range(NI)]; ln = fw(Part(V, F, 'lining')); ln.W = bodyW(ln.V); ln.col *= .8; P.append(ln)
def strip(pts, nrm, w, m='trim', th=.004, W=None, off=.003, col=None):
    if w < .02: return thin(pts, nrm, w, m, th, W, off)
    """flat raised braid along pts (nx3) with normals; w width"""
    pts = np.array(pts); nrm = np.array(nrm); n = len(pts); V = []; T = np.gradient(pts, axis=0)
    for i in range(n): t = unit(T[i]); N = unit(nrm[i]); S = unit(np.cross(N, t)); V += [pts[i] - S * w / 2 + N * off * .2, pts[i] - S * w * .32 + N * (off + th), pts[i] + S * w * .32 + N * (off + th), pts[i] + S * w / 2 + N * off * .2]
    F = [(i * 4 + k, i * 4 + k + 1, i * 4 + k + 5, i * 4 + k + 4) for i in range(n - 1) for k in range(3)]; p = Part(V, F, m, sharp=30)
    q = p.V[list(F[1])]; 
    if np.cross(q[1] - q[0], q[2] - q[0]) @ nrm[0] < 0: p.F = [f[::-1] for f in F]
    if W: p.W = W(p.V)
    if col is not None: p.col *= col
    P.append(p); return p
def thin(pts, nrm, w, m, th, W, off):
    pts = np.array(pts); n = len(pts); V = []; T = np.gradient(pts, axis=0)
    for i in range(n): t = unit(T[i]); N = unit(nrm[i]); S = unit(np.cross(N, t)); V += [pts[i] - S * w / 2 + N * off * .3, pts[i] + N * (off + th), pts[i] + S * w / 2 + N * off * .3]
    F = [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(n - 1) for k in range(2)]; p = Part(V, F, m, sharp=30); q = p.V[list(F[0])]
    if np.cross(q[1] - q[0], q[2] - q[0]) @ nrm[0] < 0: p.F = [f[::-1] for f in F]
    if W: p.W = W(p.V)
    P.append(p); return p
def nout(p): return unit(A(p[0], p[1] - .02, .12))
for sg in (1, -1):    # front edges from collar to hem
    z_ = [1.49, 1.44, 1.38, 1.30, 1.22, 1.14, 1.05, .95, .84, .72, .60, .48, .36, .24, .13, .05]; pp = [body(sg * (openA(z) + .012 / max(.05, prof(z)[0])), z, .002) for z in z_]; strip(pp, [nout(q) for q in pp], .034, W=bodyW)
hm = [body(lerp(openA(.075), 2 * math.pi - openA(.075), k / 34), .075, .002) for k in range(35)]; strip(hm, [nout(q) for q in hm], .040, W=bodyW); hm = [body(lerp(openA(.155), 2 * math.pi - openA(.155), k / 34), .155, .001) for k in range(35)]; strip(hm, [nout(q) for q in hm], .012, W=bodyW, th=.002)
# ------------------------------------------------ sash with knot and hanging ends
Vr = ln.bvh()
V = []; ps = [(-.042, .004), (-.036, .020), (0, .026), (.036, .020), (.042, .004)]; NSh = 20
for k in range(NSh):
    a = 2 * math.pi * k / NSh
    for h, d in ps: q = body(a, 1.050 + h, d + .006); q[2] = 1.050 + h + .012 * math.cos(a + .5); V.append(q)
F = [(k * 5 + i, k * 5 + i + 1, ((k + 1) % NSh) * 5 + i + 1, ((k + 1) % NSh) * 5 + i) for k in range(NSh) for i in range(4)]; sa = fw(Part(V, F, 'lining', sharp=60)); sa.bind('hips'); sa.col *= A(1, 1, 1); P.append(sa)
for h in (-.040, .040): q = [body(2 * math.pi * k / NSh, 1.05 + h, .016) + A(0, 0, .012 * math.cos(2 * math.pi * k / NSh + .5)) for k in range(NSh + 1)]; strip(q, [nout(x) for x in q], .012, W=lambda V: {'hips': np.ones(len(V))}, th=.004)
kn = A(*body(-.35, 1.05, .035)); 
s = SDF(kn - .09, kn + .09, .006); s.ell(kn, (.034, .026, .032), .01, 'hips'); s.cone(kn + A(-.03, 0, .02), kn + A(.03, -.01, -.02), .016, .016, .012, 'hips'); kp = s.mesh(110, 'lining', rig=rig, sym=False).bind('hips'); P.append(kp)
for dx, L, w in ((-.028, .46, .052), (.024, .36, .046)):
    n = 7; V = []; 
    for i in range(n + 1): t = i / n; c = body(-.35 + dx * 1.2 / .14 * (1 - .35 * t), 1.035 - L * t, .010 + .006 * math.sin(t * 6)) + A(0, -.012 * (1 - t), 0); ww = w * (.55 + .55 * t); V += [c + A(-ww / 2, .006, 0), c + A(0, -.008, 0), c + A(ww / 2, .006, 0)]
    F = [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(n) for k in range(2)]; e = Part(V, F, 'lining', sharp=80); q = e.V[list(F[0])]
    if np.cross(q[1] - q[0], q[2] - q[0])[1] > 0: e.F = [f[::-1] for f in F]
    wf = lambda V: {'hips': 1 - smooth(1.02, .80, V[:, 2]), 'sash': smooth(1.02, .80, V[:, 2])}; e.W = wf(e.V); P.append(e)
    for t0 in (.86, .96): c = [lerp(e.V[int(t0 * n) * 3 + k], e.V[min(n, int(t0 * n) + 1) * 3 + k], t0 * n - int(t0 * n)) for k in range(3)]; strip(c, [A(0, -1, .1)] * 3, .016, W=wf, th=.003)
# ------------------------------------------------ collar: tall, flaring behind the head
def col_(a, t, k=0.): r = .108 + .070 * t ** 1.3; h = (.075 + .115 * (max(0, -math.cos(a)) ** 1.0) + .03 * abs(math.sin(a))); return A(math.sin(a) * (r + k) * 1.02, .018 - math.cos(a) * (r + k) * (.92 + .10 * t), 1.462 + h * t + .012 * math.cos(a))
NC = 18; a0 = math.radians(34)
for inner in (0, 1):
    V = [col_(lerp(a0, 2 * math.pi - a0, k / NC), t, -.006 * inner) for t in (0, .35, .7, 1) for k in range(NC + 1)]; UV = [(k / NC * 3, t * .5) for t in (0, .35, .7, 1) for k in range(NC + 1)]
    F = [(i * (NC + 1) + k, i * (NC + 1) + k + 1, (i + 1) * (NC + 1) + k + 1, (i + 1) * (NC + 1) + k) for i in range(3) for k in range(NC)]; c = fw(Part(V, F, 'lining' if inner else 'robe', UV=np.array(UV)))
    if inner: c.F = [f[::-1] for f in c.F]
    P.append(c.bind('chest'))
q = [col_(lerp(a0, 2 * math.pi - a0, k / NC), 1.0, .001) for k in range(NC + 1)]; cr_ = np.array(q); V = []; 
rim = sweep(cr_, .0075, 5, 'trim', sharp=60).bind('chest'); P.append(rim)
for sg in (0, 1): q = [col_(a0 if sg == 0 else 2 * math.pi - a0, t, .002) for t in (0, .33, .66, 1)]; P.append(sweep(np.array(q), .0070, 5, 'trim', sharp=60).bind('chest'))
# ------------------------------------------------ head: shadowed face, hood with a swept point
s = SDF((-.2, -.22, 1.42), (.2, .36, 2.02), .0075)
s.ell((0, .015, 1.645), (.122, .138, .150), .05, 'head'); s.limb([(0, .035, 1.735), (0, .085, 1.835), (0, .175, 1.895), (0, .285, 1.885)], [.095, .060, .032, .008], .05, ['head', 'hood', 'hood'])
s.limb([(0, .02, 1.56), (0, .02, 1.49)], [.105, .118], .04, 'head'); s.cone((0, -.125, 1.735), (0, -.05, 1.79), .035, .05, .05, 'head')                 # peak above the brow
s.ell((0, -.140, 1.640), (.082, .115, .108), .018, None, 'sub'); s.ell((0, -.03, 1.63), (.088, .10, .115), .02, None, 'sub')
s.disp(lambda P: .004 * np.cos(np.arctan2(P[:, 0], -(P[:, 1] - .02)) * 7 + P[:, 2] * 14) * smooth(1.80, 1.55, P[:, 2]))
hd = s.mesh(760, 'robe', rig=rig, kw=.03, detail=lambda V: .5 * (V[:, 1] < -.02)); hb = hd.bvh()
def cyl_uv(p, ru, rv, c=(0, .015)):
    a = np.arctan2(p.V[:, 0] - c[0], -(p.V[:, 1] - c[1])) / (2 * math.pi) + .5; uv = np.c_[a * ru, p.V[:, 2] * rv]; F = []; V = list(p.V); N = list(p.N); UV = list(uv); C = list(p.col); src = list(range(len(V)))
    for f in p.F:
        u = [a[i] for i in f]
        if max(u) - min(u) > .5:
            g = []
            for i in f:
                if a[i] < .5: V.append(p.V[i]); N.append(p.N[i]); UV.append(uv[i] + A(ru, 0)); C.append(p.col[i]); src.append(i); g.append(len(V) - 1)
                else: g.append(i)
            F.append(tuple(g))
        else: F.append(f)
    q = Part(np.array(V), F, p.mat, np.array(N), np.array(UV), {b: w[src] for b, w in p.W.items()}, col=np.array(C)); return q
P.append(cyl_uv(hd, 4, 3.2))
f = SDF((-.13, -.14, 1.5), (.13, .12, 1.78), .012); f.ell((0, .006, 1.63), (.080, .078, .108), .01, 'head'); fc = f.mesh(150, 'skin').bind('head'); fc.col *= A(.10, .08, .13); fc.ao = False; P.append(fc)
for sg in (1, -1):
    e = sweep([(sg * .015, -.0745, 1.640), (sg * .030, -.0780, 1.646), (sg * .048, -.0735, 1.655), (sg * .063, -.0610, 1.666)], np.c_[np.array([.002, .0105, .0095, .001]), np.array([.002, .0065, .006, .001])], 6, 'glow').bind('head'); e.ao = False; e.occ = False; P.append(e)
# gold hood edge: trace the opening rim
rim = []
for k in range(21):
    a = 2 * math.pi * k / 20; d = A(math.sin(a), 0, math.cos(a)); lo, hi = .02, .16
    for _ in range(14):
        m_ = (lo + hi) / 2; h = hb.ray_cast(Vector(A(0, -.4, 1.640) + d * m_), Vector((0, 1, 0)), 1); 
        if h[0] is not None and h[0][1] < -.028: hi = m_
        else: lo = m_
    h = hb.ray_cast(Vector(A(0, -.4, 1.640) + d * (hi + .004)), Vector((0, 1, 0)), 1); rim.append(np.array(h[0]) + A(0, -.001, 0) if h[0] is not None else rim[-1])
rim = np.array(rim); rim[-1] = rim[0]
for _ in range(2): rim[1:-1] = (rim[:-2] + 2 * rim[1:-1] + rim[2:]) / 4
r_ = sweep(rim, .0068, 5, 'trim', up=(0, -1, 0), cap=(False, False), sharp=60).bind('head'); P.append(r_)
def bandz(z, hw, th, n=20, b='head', y=.02): p = fitted_ring(hb, (0, y, z), (0, 0, 1), [(-hw, -.002), (-hw * .8, th), (hw * .8, th), (hw, -.002)], n, 'trim', ref=(0, 1, 0), rmax=.3, sharp=35).bind(b); P.append(p)
def ringp(p0, p1, r, hw, th, n, b):
    ax = unit(A(*p1) - A(*p0)); p = fitted_ring(hb, lerp(A(*p0), A(*p1), .5), ax, [(-hw, -.002), (0, th), (hw, -.002)], n, 'trim', ref=(1, 0, 0), rmax=r, sharp=60).bind(b); P.append(p)
ringp((0, .07, 1.81), (0, .10, 1.845), .15, .012, .007, 12, 'hood'); ringp((0, .15, 1.880), (0, .18, 1.893), .1, .008, .005, 10, 'hood')
P.append(spike((0, .278, 1.888), (0, 1, -.55), .085, .017, 'trim', sides=6, n=3, bend=(0, -.2, -.5)).bind('hood'))
def gem(c, ax, r, h_, mt, b, n=8, up=(0, 0, 1), sq=1.):
    ax = unit(ax); u = unit(A(*up) - ax * (A(*up) @ ax)); v = np.cross(ax, u); V = []
    for hh, rr in ((0, 1.), (.55, .92), (1., .5)): V += [A(*c) + ax * h_ * hh + (u * math.cos(2 * math.pi * i / n) * sq + v * math.sin(2 * math.pi * i / n)) * r * rr for i in range(n)]
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(2) for i in range(n)] + [tuple(2 * n + i for i in range(n))]; p = fixwind(Part(V, F, mt, sharp=20).bind(b)); P.append(p); 
    if mt == 'glow': p.ao = False; p.occ = False
h = hb.ray_cast(Vector((0, -.5, 1.772)), Vector((0, 1, 0)), 1); gc = np.array(h[0]); gn = unit(np.array(h[1]) + A(0, -.5, 0)); gem(gc - gn * .003, gn, .017, .008, 'trim', 'head', 8, sq=1.3); gem(gc + gn * .004, gn, .0115, .008, 'glow', 'head', 6, sq=1.4)
bc = body(0, 1.375, -.010); bc[0] = 0; gem(bc + A(0, .004, 0), (0, -1, .25), .026, .010, 'trim', 'chest', 8, sq=1.25); gem(bc + A(0, -.006, .002), (0, -1, .25), .017, .010, 'glow', 'chest', 6, sq=1.35)
# ------------------------------------------------ sleeves + hands
ax = catmull([A(.120, .012, 1.425), A(*SH), lerp(A(*SH), A(*EB), .55), A(*EB), lerp(A(*EB), A(*WR), .55), lerp(A(*EB), A(*WR), .97)], 13); T, X, Y = frames(ax, (0, 0, -1)); NS = 15; dn = A(0, 0, -1)
def sl(i, k, inner=0.):
    t = i / 12; a = 2 * math.pi * k / NS; r = np.interp(t, [0, .15, .5, .75, 1], [.066, .078, .070, .082, .112]) - inner; c, s_ = math.cos(a), math.sin(a); dr = .110 * float(smooth(.52, 1.0, t)) ** 1.5
    r *= 1 + .06 * math.cos(3 * a + 5 * t) * t; return ax[i] + X[i] * c * r * (1 + .15 * t) + Y[i] * s_ * r * .92 + dn * dr * (.35 + .65 * max(0, c) + .15 * c) + T[i] * (-.045 * float(smooth(.8, 1, t)) * c)
def slw(V):
    s1 = np.array([ax[np.argmin(np.linalg.norm(ax - v, axis=1))] for v in V]); d = np.array([np.argmin(np.linalg.norm(ax - v, axis=1)) for v in V]) / 12.; L = [np.linalg.norm(np.diff(ax, axis=0), axis=1).sum()]
    e = np.linalg.norm(A(*EB) - A(*SH)) / (np.linalg.norm(A(*EB) - A(*SH)) + np.linalg.norm(A(*WR) - A(*EB))) * .86 + .13; return d, e
def slW(V, d):
    e = .56; f = smooth(e - .13, e + .13, d); hang = np.zeros(len(V)); ref = np.interp(V[:, 0], ax[:, 0], ax[:, 2]); hang = smooth(.05, .20, ref - V[:, 2]) * smooth(.6, .95, d) * .75
    c = smooth(.12, .0, d) * .5; return {'chest': c, 'armL': (1 - f) * (1 - c), 'foreL': f * (1 - hang), 'sleeveL': f * hang}
def cx(q): return ax[np.argmin(np.linalg.norm(ax - q, axis=1))]
for inner in (0, 1):
    I = [8, 10, 11, 12] if inner else [0, 1, 2, 4, 5, 6, 7, 8, 10, 11, 12]; V = [sl(i, k, .005 * inner) for i in I for k in range(NS + 1)]; UV = [(k / NS * 2, i / 12 * 1.35) for i in I for k in range(NS + 1)]; n = len(list(I)); F = [(i * (NS + 1) + k, i * (NS + 1) + k + 1, (i + 1) * (NS + 1) + k + 1, (i + 1) * (NS + 1) + k) for i in range(n - 1) for k in range(NS)]
    p = fw(Part(V, F, 'lining' if inner else 'robe', UV=np.array(UV)), cx); d = np.repeat([i / 12 for i in I], NS + 1); p.W = slW(p.V, d)
    if inner: p.F = [f[::-1] for f in p.F]; p.col *= .7
    P.append(p); P.append(p.mirrored())
q = [sl(12, k) for k in range(NS)]; q = np.array(q + [q[0]]); c = q[:-1].mean(0); N = [unit(v - c - T[12] * ((v - c) @ T[12])) for v in q]
p = strip(q - T[12] * .012, N, .030, th=.005); p.W = slW(p.V, np.ones(len(p.V))); P.append(p.mirrored())
q2 = np.array([lerp(sl(10, k), sl(11, k), .5) for k in range(NS)] + [lerp(sl(10, 0), sl(11, 0), .5)]); p = strip(q2, N, .011, th=.003); p.W = slW(p.V, np.full(len(p.V), .9)); P.append(p.mirrored())
# hand (left), local: fingers along d
hdv = unit(A(*HE) - A(*WR)); s = SDF((.38, -.30, .80), (.60, .0, 1.10), .0042); bk = unit(np.cross(hdv, A(0, 1, 0)) * 1.0); bk = unit(A(.80, -.1, .45) - hdv * (A(.80, -.1, .45) @ hdv)); sd = np.cross(hdv, bk)      # bk = back of hand, sd = across
W0 = A(*WR); pt = lambda f, a, b: W0 + hdv * f + sd * a + bk * b
s.limb([pt(-.07, 0, 0), pt(-.03, 0, 0), pt(0, 0, 0)], [.024, .021, .020], .01, 'handL'); s.cone(pt(.01, 0, 0), pt(.070, 0, 0), .022, .034, .012, 'handL', flat=(bk, .55))
for k, (a, L) in enumerate(((-.030, .066), (-.010, .076), (.011, .072), (.030, .056))): s.limb([pt(.070, a, .002), pt(.070 + L * .5, a * 1.20, .000), pt(.070 + L, a * 1.32, -.022)], [.0115, .0098, .0070], .006, 'handL')
s.limb([pt(.022, -.022, -.006), pt(.060, -.052, -.014), pt(.092, -.062, -.026)], [.0145, .0115, .0080], .008, 'handL'); hn = s.mesh(330, 'skin', rig=rig, sym=False); P += [hn, hn.mirrored()]
hbv = hn.bvh(); br = fitted_ring(hbv, pt(-.012, 0, 0), hdv, [(-.010, 0), (-.007, .006), (.007, .006), (.010, 0)], 12, 'trim', ref=tuple(bk), rmax=.05, sharp=35).bind('handL'); P += [br, br.mirrored()]
g = lambda V: lerp(A(.52, .48, .62), A(1., 1., 1.), smooth(.0, 1.15, V[:, 2])[:, None])
assemble('mage', P, rig, ao_dist=.22, ao_dark=(.20, .17, .28), grad=g)

# ---------------------------------------------------------------- animation
S2 = 2 * math.pi
def skirt(front, side, back, f2, s2, b2, tw=0., d=None):
    """degrees outwards for each panel and its tip"""
    o = d if d is not None else {}; o['skirtF_1'] = (-front, 0, tw); o['skirtF_2'] = (-f2, 0, 0); o['skirtB_1'] = (back, 0, tw); o['skirtB_2'] = (b2, 0, 0); o['skirtL_1'] = (0, -side, tw); o['skirtL_2'] = (0, -s2, 0); o['skirtR_1'] = (0, side, tw); o['skirtR_2'] = (0, s2, 0); return o
def idle(t):
    w = S2 * t / 2; s_ = lambda x, k=1: math.sin(k * w - x); d = {'hips.loc': (.008 * s_(1), .006 * s_(.5), .035 + .022 * s_(0)), 'hips': (2 + 1. * s_(.4), 0, 0), 'spine': (1.5 * s_(.6), 0, 1.5 * s_(1)), 'chest': (-2 + 2 * s_(.9), 0, 1.5 * s_(1.3)), 'head': (3 - 2.5 * s_(1.2), 0, -2.5 * s_(1.5)), 'hood': (5 * s_(2.0), 0, 0),
     'armL': (-16 + 3 * s_(.8), 6 + 2 * s_(.4), 0), 'armR': (-20 + 3 * s_(1.1), -6 - 2 * s_(.6), 0), 'foreL': (-30 + 5 * s_(1.3), 0, 14), 'foreR': (-38 + 5 * s_(1.7), 0, -16), 'handL': (-12 + 6 * s_(1.9), 0, 0), 'handR': (-16 + 6 * s_(2.2), 0, 0), 'sleeveL': (26 + 6 * s_(2.0), 0, 0), 'sleeveR': (32 + 6 * s_(2.3), 0, 0), 'sash': (2 + 4 * s_(1.4), 0, 2 * s_(1))}
    return skirt(3 + 2 * s_(1.2), 2 + 2 * s_(1.6), 5 + 3 * s_(1.4), 3 * s_(2.0), 3 * s_(2.4), 4 + 5 * s_(2.2), 2 * s_(1.8), d)
rig.bake('idle', 2.0, idle); REST = idle(0); DF = rest_channels(rig, REST)
def run(t):
    w = S2 * t / .8; s_ = lambda x, k=1: math.sin(k * w - x); d = {'hips.loc': (.022 * s_(0), 0, .035 + .030 * s_(0, 2)), 'hips': (20 + 2.5 * s_(.3, 2), 3 * s_(0), 5 * s_(0)), 'spine': (7 + 2 * s_(.8, 2), 0, -4 * s_(0)), 'chest': (4 + 2 * s_(1.2, 2), 0, -5 * s_(.3)), 'head': (-22 - 2 * s_(1, 2), 0, 4 * s_(.2)), 'hood': (26 + 9 * s_(1.8, 2), 0, 5 * s_(1)),
     'armL': (30 + 12 * s_(.2), -14 + 3 * s_(1, 2), 0), 'armR': (30 - 12 * s_(.2), 14 - 3 * s_(1, 2), 0), 'foreL': (-14 + 9 * s_(.9), 0, 0), 'foreR': (-14 - 9 * s_(.9), 0, 0), 'handL': (14 + 8 * s_(1.4), 0, 0), 'handR': (14 - 8 * s_(1.4), 0, 0), 'sleeveL': (22 + 14 * s_(1.9, 2), 0, 6 * s_(1)), 'sleeveR': (22 + 14 * s_(2.4, 2), 0, 6 * s_(1)), 'sash': (34 + 12 * s_(1.6, 2), 0, 8 * s_(1))}
    skirt(0, 5 + 3 * s_(1.6, 2), 0, 0, 5 + 5 * s_(2.6, 2), 0, 6 * s_(.8), d); d['skirtF_1'] = (12 + 5 * s_(1.2, 2), 0, 5 * s_(.8)); d['skirtF_2'] = (16 + 7 * s_(2.2, 2), 0, 0); d['skirtB_1'] = (15 + 6 * s_(1.4, 2), 0, 5 * s_(.8)); d['skirtB_2'] = (15 + 10 * s_(2.5, 2), 0, 8 * s_(1.4))
    for q, sg in (('L', -1), ('R', 1)): v = d['skirt%s_1' % q]; d['skirt%s_1' % q] = (11 + 5 * s_(1.3, 2), v[1], v[2]); v = d['skirt%s_2' % q]; d['skirt%s_2' % q] = (13 + 8 * s_(2.3, 2), v[1], 0)
    return d
rig.bake('run', .8, run)
act = lambda n, dur, k, lag=None, hold=False: rig.bake(n, dur, action(rig, REST, DF, k, dur, lag, hold=hold, mirror=False))
LG = {'skirt': .03, 'sleeve': .025, 'hood': .03, 'sash': .03}
act('cast', .5, [
 (.05, {'hips.loc': (0, .03, .02), 'spine': (-4, 0, -10), 'chest': (-6, 0, -16), 'head': (4, 0, 20), 'foreR.ik': (-.30, .02, 1.24), 'foreR.pole': (-1, .6, -.5), 'handR.abs': (-60, 0, 0), 'armL': (-10, 10, 0), 'foreL': (-40, 0, 14), 'sleeveR': (10, 0, 0)}),
 (.15, {'hips.loc': (.02, -.11, .02), 'hips': (8, 0, 8), 'spine': (8, 0, 16), 'chest': (6, 0, 26), 'head': (-10, 0, -40), 'foreR.ik': (-.03, -.62, 1.40), 'foreR.pole': (-.7, .1, -.8), 'handR.abs': (-150, 0, 0), 'armL': (26, -6, 0), 'foreL': (-14, 0, 14), 'sleeveR': (70, 0, 0), 'hood': (-14, 0, 0), 'skirtB_1': (-6, 0, 6), 'skirtB_2': (-8, 0, 0), 'skirtF_1': (-16, 0, 6), 'skirtF_2': (-14, 0, 0)}),
 (.23, {'hips.loc': (.02, -.09, .02), 'hips': (7, 0, 6), 'spine': (7, 0, 13), 'chest': (5, 0, 21), 'head': (-9, 0, -32), 'foreR.ik': (-.05, -.59, 1.41), 'foreR.pole': (-.7, .1, -.8), 'handR.abs': (-154, 0, 0), 'armL': (20, -4, 0), 'sleeveR': (44, 0, 0), 'hood': (16, 0, 0), 'skirtB_1': (16, 0, 4), 'skirtB_2': (16, 0, 0), 'skirtF_1': (-6, 0, 4)}),
 (.38, {'hips.loc': (0, .008, .032), 'spine': (-1, 0, -3), 'chest': (-3, 0, -4), 'head': (4, 0, 5), 'foreR.ik': (-.36, -.28, 1.12), 'handR.abs': (-80, 0, 0)})], LG)
rig.bake('cast2', .7, action(rig, REST, DF, [
 (.20, {'hips.loc': (0, .06, .07), 'hips': (-4, 0, 0), 'spine': (-9, 0, 0), 'chest': (-12, 0, 0), 'head': (-6, 0, 0), 'foreL.ik': (.24, -.02, 1.92), 'foreL.pole': (1, .2, -.2), 'handL.abs': (-170, 0, 0), 'sleeveL': (30, 0, 0), 'skirtF_1': (-4, 0, 0), 'skirtB_1': (-2, 0, 0)}),
 (.34, {'hips.loc': (0, -.11, .01), 'hips': (10, 0, 0), 'spine': (12, 0, 0), 'chest': (12, 0, 0), 'head': (-16, 0, 0), 'foreL.ik': (.13, -.60, 1.32), 'foreL.pole': (1, .2, -.5), 'handL.abs': (-148, 0, 0), 'sleeveL': (72, 0, 0), 'hood': (-16, 0, 0), 'skirtF_1': (-18, 0, 0), 'skirtF_2': (-14, 0, 0), 'skirtB_1': (-6, 0, 0)}),
 (.44, {'hips.loc': (0, -.09, .01), 'hips': (9, 0, 0), 'spine': (10, 0, 0), 'chest': (10, 0, 0), 'head': (-14, 0, 0), 'foreL.ik': (.15, -.57, 1.32), 'foreL.pole': (1, .2, -.5), 'handL.abs': (-152, 0, 0), 'sleeveL': (44, 0, 0), 'hood': (18, 0, 0), 'skirtF_1': (-6, 0, 0), 'skirtB_1': (18, 0, 0), 'skirtB_2': (16, 0, 0)}),
 (.58, {'hips.loc': (0, .01, .03), 'spine': (0, 0, 0), 'chest': (-3, 0, 0), 'head': (4, 0, 0), 'foreL.ik': (.34, -.30, 1.14), 'handL.abs': (-90, 0, 0)})], .7, LG))
act('fall', 1.0, [
 (.12, {'hips.loc': (0, .06, .07), 'spine': (-12, 0, 6), 'chest': (-14, 0, 8), 'head': (-20, 0, 8), 'armL': (-30, -30, 0), 'armR': (-40, 34, 0), 'foreL': (-30, 0, 10), 'foreR': (-24, 0, -10), 'hood': (-10, 0, 0)}),
 (.45, {'hips.loc': (.02, -.02, -.42), 'hips': (12, 4, 0), 'spine': (20, 4, 4), 'chest': (18, 4, 4), 'head': (12, 8, 0), 'armL': (-6, -24, 0), 'armR': (-10, 26, 0), 'foreL': (-26, 0, 10), 'foreR': (-24, 0, -10), 'hood': (-20, 0, 0), 'skirtF_1': (-44, 0, 0), 'skirtF_2': (-28, 0, 0), 'skirtB_1': (40, 0, 0), 'skirtB_2': (28, 0, 0), 'skirtL_1': (0, -40, 0), 'skirtL_2': (0, -28, 0), 'skirtR_1': (0, 40, 0), 'skirtR_2': (0, 28, 0), 'sash': (-30, 0, 0)}),
 (.72, {'hips.loc': (.05, -.06, -.76), 'hips': (26, 10, 0), 'spine': (38, 10, 6), 'chest': (34, 8, 6), 'head': (30, 14, 4), 'armL': (-40, -30, 0), 'armR': (-48, 36, 0), 'foreL': (-20, 0, 10), 'foreR': (-16, 0, -10), 'handL': (20, 0, 0), 'handR': (24, 0, 0), 'hood': (24, 0, 0), 'skirtF_1': (-86, 0, 0), 'skirtF_2': (-8, 0, 0), 'skirtB_1': (30, 0, 0), 'skirtB_2': (4, 0, 0), 'skirtL_1': (0, -66, 0), 'skirtL_2': (0, -6, 0), 'skirtR_1': (0, 62, 0), 'skirtR_2': (0, 6, 0), 'sash': (-70, 0, 0)}),
 (.84, {'hips.loc': (.05, -.06, -.73), 'hips': (24, 9, 0), 'spine': (36, 10, 6), 'chest': (31, 8, 6), 'head': (24, 14, 4)}),
 (1.0, {'hips.loc': (.05, -.06, -.77), 'hips': (27, 10, 0), 'spine': (40, 11, 6), 'chest': (36, 9, 6), 'head': (34, 16, 4), 'hood': (12, 0, 0)})], {'skirt': .0, 'hood': .0}, hold=True)
export('mage.glb')
