import sys; sys.path.insert(0, 'D:/Claude Code/MagicGG/art/blender/characters')
from dragon_lib import *; from mathutils import Euler
reset(); dragon_mats()
def rot(x=0, y=0, z=0): return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix()
def bf(V, bvh, eps=0): pass
s = SDF((-2.1, -7.4, -1.95), (2.1, .5, 2.3), .040)
s.limb([(0, .30, 0), (0, -.9, .08), (0, -1.9, .30)], [1.42, 1.36, 1.10], .30)
s.ell((0, -2.30, .74), (1.06, 1.12, .92), .25)
s.limb([(0, -3.0, .56), (0, -4.4, .34), (0, -5.6, .24), (0, -6.45, .36)], [.84, .60, .47, .48], .22)
s.ell((0, -6.50, .46), (.60, .50, .42), .16); s.ell((.36, -6.56, .72), (.27, .40, .25), .09, rot=rot(-14, 0, 12), sym=True)
s.limb([(.26, -6.2, .78), (.28, -5.2, .70), (.44, -3.8, 1.10)], [.12, .15, .20], .12, sym=True)
s.cone((0, -6.5, 1.06), (0, -3.95, 1.30), .12, .16, .16, op='sub')
s.limb([(.20, -4.12, 1.02), (.66, -3.62, 1.26), (1.10, -2.95, 1.56), (1.40, -2.38, 1.84)], [.20, .27, .20, .04], .09, sym=True)     # brow
s.ell((.82, -3.40, .82), (.36, .46, .24), .08, op='sub', rot=rot(0, -14, 20), sym=True)
s.cone((.86, -3.15, .98), (.62, -3.85, .92), .07, .05, .05, op='add', sym=True)
s.limb([(.58, -4.3, .42), (.92, -3.2, .46), (1.16, -2.3, .40)], [.13, .22, .28], .14, sym=True)                               # cheekbone
s.ell((.94, -2.05, -.20), (.44, .80, .66), .25, sym=True)
s.limb([(.30, -6.72, .06), (.50, -6.25, .02), (.52, -5.2, .0), (.66, -4.1, -.02), (.90, -3.0, -.10)], [.15, .19, .13, .13, .15], .09, sym=True)     # lip
s.ell((.50, -6.10, .10), (.20, .34, .22), .10, sym=True)                                                            # fang root bulge
for i in range(3): s.cone((.44 + .03 * i, -5.75 + .55 * i, .44 + .02 * i), (.62 + .06 * i, -5.45 + .55 * i, .22), .035, .03, .07, op='sub', sym=True)      # snarl wrinkles
s.cone((.42, -2.75, -.66), (.36, -7.5, -.58), .54, .48, .06, op='sub', sym=True)
s.limb([(.36, -7.02, .74), (.44, -6.76, .82), (.54, -6.45, .78)], [.11, .11, .06], .05, op='sub', sym=True)              # nostrils
s.disp(lambda P: .022 * noise3(P, .55, 5))
def det(P): return np.clip(.75 * (P[:, 1] < -2.6) + .15 * (P[:, 1] < -5.9), 0, .9)
head = s.mesh(3000, 'scale', detail=det, nblend=.7); head.facet = .28; head.col *= .72; hb = head.bvh(); P = [head]
HG = A(0, -2.30, -.42)
j = SDF((-1.45, -7.0, -1.95), (1.45, -1.4, .25), .036)
j.limb([(.84, -2.25, -.46), (.82, -3.3, -.66), (.60, -4.9, -.64), (.38, -6.05, -.52)], [.32, .25, .19, .19], .12, sym=True)
j.ell((0, -6.18, -.55), (.44, .40, .20), .12); j.ell((0, -4.4, -.76), (.60, 1.9, .15), .15); j.limb([(0, -2.0, -.92), (0, -3.4, -.92), (0, -5.0, -.80)], [.42, .30, .14], .25)
j.cone((0, -6.2, -.68), (0, -6.42, -.98), .20, .07, .14)
j.disp(lambda P: .016 * noise3(P, .6, 9)); jaw = j.mesh(1000, 'scale', nblend=.7); jaw.facet = .28; jaw.col *= .72; jb = jaw.bvh(); J = [jaw]
# ------------------------------------------------ mouth glow, tongue, teeth
P.append(glowp(icos((0, -4.55, -.08), (.44, 1.95, .13), sub=2))); P.append(glowp(icos((0, -2.75, -.34), (.66, .70, .36), sub=2)))
J.append(glowp(icos((0, -4.35, -.62), (.44, 1.75, .11), sub=2)))
tg = sweep(catmull([(0, -2.9, -.50), (0, -4.0, -.38), (0, -5.0, -.42), (0, -5.75, -.30), (0, -6.2, -.36)], 10), np.c_[np.array([.09, .10, .10, .095, .09, .08, .07, .055, .04, .02]), np.array([.26, .28, .27, .25, .22, .18, .14, .10, .06, .02])], 6, 'belly', cap=(False, False), sharp=60); tg.col *= A(.62, .42, .50); J.append(tg)
def along(Pc, t): Q = catmull(Pc, 60); x = t * 59; i = min(int(x), 58); return lerp(Q[i], Q[i + 1], x - i), unit(Q[i + 1] - Q[i])
UL = [(.16, -6.80, -.02), (.40, -6.45, -.07), (.50, -5.7, -.06), (.54, -4.9, -.07), (.64, -4.1, -.09), (.78, -3.3, -.16)]
LL = [(.12, -6.42, -.42), (.34, -6.12, -.40), (.44, -5.5, -.46), (.55, -4.7, -.48), (.68, -3.9, -.50), (.78, -3.2, -.44)]
UT = [(.03, .30, .070), (.095, .36, .080), (.19, .86, .135), (.285, .34, .085), (.36, .50, .100), (.44, .40, .090), (.52, .46, .095), (.60, .34, .085), (.68, .36, .085), (.76, .28, .075), (.84, .24, .07)]
LT = [(.04, .30, .065), (.135, .70, .115), (.24, .34, .080), (.32, .46, .095), (.41, .34, .085), (.50, .40, .085), (.59, .30, .08), (.68, .32, .08), (.77, .25, .07)]
tc = lambda a: lambda V: lerp(A(.55, .46, .42), A(1, 1, .97), np.clip(np.linalg.norm(V - a, axis=1) / .30, 0, 1)[:, None])
for (C, T, sg, L_) in ((UL, UT, -1, P), (LL, LT, 1, J)):
    for t, L, r in T:
        q, d = along(C, t); q = q - A(0, 0, sg * .07)
        for sx in (1, -1): L_.append(spike((sx * q[0], q[1], q[2]), (sx * .16, .10, sg), L + .07, r, 'horn', sides=5, n=3 if L > .6 else 2, bend=(-sx * .10, .22 if sg < 0 else .16, 0), sharp=60, flat=.8, up=(0, 1, 0)).tint(tc(q * A(sx, 1, 1))))
# ------------------------------------------------ eyes
for sx in (1, -1):
    R = rot(-14, sx * -20, sx * 24); c = A(sx * .765, -3.44, .835); P.append(glowp(icos(c, (.20, .37, .135), R, 2)))
    f = np.array(R) @ A(sx * 1, -.62, .08); pu = icos(c + unit(f) * .215, (.055, .045, .150), rot(0, sx * -18, sx * 62), 1, 'scale'); pu.col *= .15; pu.ao = False; P.append(pu)
# ------------------------------------------------ horns: S-curve swept back, ringed, with a tine; gold rings
HC = ((.38, .31, .32), (1, .96, .88)); HP_ = [(.58, -2.40, 1.35), (.90, -1.95, 1.95), (1.36, -1.10, 2.65), (1.76, .15, 3.02), (1.85, 1.55, 3.12), (1.58, 2.85, 3.50), (1.36, 3.65, 4.25)]
for sx in (1, -1):
    Q = [(sx * a, b, c) for a, b, c in HP_]; P.append(horn(Q, .40, 'horn', 9, 24, rings=.74, ringamp=.085, pw=.72, col=HC)); C_ = catmull(Q, 60)
    for k, hw in ((6, .10), (9, .045), (25, .075)): t = k / 59; P.append(ringband(C_[k], C_[k + 1] - C_[k - 1], .40 * ((1 - t) ** .72 * .98 + .02) * 1.03, hw, .05, 12))
    b = C_[20]; P.append(horn([b, b + A(sx * .22, .20, .60), b + A(sx * .20, .75, 1.15), b + A(sx * .02, 1.45, 1.45)], .20, 'horn', 7, 8, rings=.4, ringamp=.05, col=((.7, .64, .6), (1, .97, .9))))
    P.append(horn([(sx * 1.02, -1.98, -.42), (sx * 1.45, -1.55, -.62), (sx * 1.75, -.85, -.66), (sx * 1.82, -.15, -.45)], .20, 'horn', 7, 8, rings=.5, ringamp=.06, col=HC))       # jaw horn
    for (a, d, L, r) in (((.80, -3.40, 1.62), (.25, .75, .75), .42, .10), ((1.12, -2.90, 1.84), (.35, .85, .7), .52, .11), ((.48, -3.80, 1.38), (.12, .75, .8), .30, .08)): P.append(spike((sx * a[0], a[1], a[2] - .04), (sx * d[0], d[1], d[2]), L, r, 'horn', sides=6, n=3, bend=(0, .25, -.05)).tint(lambda V: A(.72, .66, .62)))
    P.append(spike((sx * .30, -6.50, .92), (sx * .2, .8, .75), .34, .10, 'horn', sides=6, n=3, bend=(0, .2, 0)).tint(lambda V: A(.75, .68, .64)))
# ------------------------------------------------ webbed ear fans
for sx in (1, -1):
    m_ = lambda L: [(sx * a, b, c) for a, b, c in L]
    ro = m_([(.98, -1.72, 1.18), (1.16, -1.62, .82), (1.24, -1.55, .42), (1.22, -1.50, .02), (1.10, -1.45, -.34)])
    ti = m_([(1.95, -.05, 2.75), (2.75, .55, 1.95), (3.02, .95, .85), (2.75, .95, -.35), (2.05, .60, -1.30)]); be = m_([(.10, -.30, .22), (.22, -.28, .18), (.28, -.26, .05), (.26, -.26, -.06), (.18, -.2, -.16)])
    w_, R_ = web(ro, ti, be, scal=.26, na=6, nc=4); P.append(w_)
    for i, r in enumerate(R_): e = r[-1] + unit(r[-1] - r[-2]) * .28; P.append(horn(np.vstack([r[::2], e]), .095, 'horn', 5, 7, col=((.42, .34, .36), (1, .92, .84)), pw=.7))
# ------------------------------------------------ mane crest + side locks (fin blades)
for i in range(6):
    y = -2.95 + .58 * i; h = hb.ray_cast(Vector((0, y, 4)), Vector((0, 0, -1)), 8); z = h[0][2]; L = (.75, 1.25, 1.75, 2.0, 1.85, 1.5)[i]
    P.append(lock([(0, y - .15, z - .15), (0, y + L * .10, z + L * .45), (0, y + L * .48, z + L * .86), (0, y + L * 1.05, z + L * 1.02)], .27, .055, 'fin', 6, up=(0, -.7, .7), belly=.22))
for sx in (1, -1):
    for a, b, c, d, w in (((.55, -1.75, 1.35), (.95, -.9, 1.75), (1.10, .1, 1.75), (1.05, 1.0, 2.05), .20), ((1.02, -1.25, .95), (1.55, -.3, 1.15), (1.75, .7, 1.0), (1.70, 1.55, 1.25), .22), ((1.22, -1.15, .3), (1.80, -.25, .15), (1.95, .75, -.05), (1.85, 1.55, .15), .21),
                       ((1.12, -1.2, -.45), (1.60, -.35, -.75), (1.70, .55, -.95), (1.55, 1.25, -.85), .19), ((.80, -1.35, -.95), (1.05, -.55, -1.40), (1.05, .25, -1.65), (.90, .9, -1.65), .16)):
        P.append(lock([(sx * q[0], q[1], q[2]) for q in (a, b, c, d)], w, .05, 'fin', 7, up=(0, 0, 1), belly=.25))
# whiskers, beard
for sx in (1, -1):
    W = catmull([(sx * .50, -6.45, .28), (sx * 1.05, -6.95, .22), (sx * 1.75, -6.85, -.25), (sx * 2.30, -5.95, -.62), (sx * 2.50, -4.8, -.30), (sx * 2.75, -3.75, .22), (sx * 3.15, -2.9, .12), (sx * 3.45, -2.2, -.30)], 21); t = np.linspace(0, 1, 21)
    w_ = sweep(W, .115 * (1 - t) ** .75 + .008, 5, 'fin', tip=True, cap=(False, False)); w_.col *= np.r_[np.repeat(lerp(.55, 1, t[:-1]), 5), 1][:, None]; P.append(w_)
    J.append(lock([(sx * .22, -6.10, -.72), (sx * .36, -5.85, -1.15), (sx * .40, -5.35, -1.50), (sx * .34, -4.7, -1.62)], .12, .045, 'fin', 6, up=(1, 0, 0)))
    J.append(lock([(sx * .62, -4.4, -.80), (sx * .80, -4.0, -1.10), (sx * .92, -3.4, -1.28), (sx * .92, -2.8, -1.25)], .13, .04, 'fin', 5, up=(0, 0, 1))); J.append(lock([(sx * .78, -3.4, -.86), (sx * 1.02, -2.9, -1.15), (sx * 1.15, -2.2, -1.32), (sx * 1.12, -1.6, -1.25)], .15, .045, 'fin', 5, up=(0, 0, 1)))
J.append(lock([(0, -6.40, -.88), (0, -6.30, -1.40), (0, -5.85, -1.90), (0, -5.15, -2.10)], .17, .06, 'fin', 7, up=(1, 0, 0)))
# ------------------------------------------------ scales
def rays(y, a, zc=.1, bv=hb): h = bv.ray_cast(Vector((0, y, zc)), Vector((math.sin(a), 0, math.cos(a))), 4); return (np.array(h[0]), np.array(h[1])) if h[0] else (None, None)
rs = np.random.RandomState(3)
for r in range(9):
    y = -2.68 + .32 * r; n = 17
    for k in range(n):
        a = math.radians(lerp(-128, 128, (k + (.5 if r % 2 else 0)) / (n - .5))); q, nn = rays(y, a, .5 if y < -1.8 else (.22 if y < -1.2 else .08)); sz = lerp(.72, 1.0, min(1, max(0, (y + 2.7) / 1.0)))
        if q is None or abs(a) < .10 or (y < -1.9 and abs(a) > 2.0): continue
        P.append(scale_plate(q, nn, A(0, 1, .0), .46 * sz, .62 * sz, .085 * sz, col=rs.uniform(.8, 1.0)))
for sx in (1, -1):    # snout + cheek scale rows
    for i in range(9): y = -5.95 + .27 * i; h = hb.ray_cast(Vector((sx * (.30 + .018 * i), y, 3)), Vector((0, 0, -1)), 6); P.append(scale_plate(h[0], h[1], A(sx * .1, 1, .1), .24 + .012 * i, .38 + .012 * i, .055, col=rs.uniform(.85, 1)))
    for r, (z0, z1) in enumerate(((.42, .52), (.20, .22))):
        for i in range(7): y = -4.75 + .30 * i + .15 * r; h = hb.ray_cast(Vector((sx * 3, y, lerp(z0, z1, i / 6))), Vector((-sx, 0, 0)), 4); P.append(scale_plate(h[0], h[1], A(0, 1, 0), .27, .42, .05, col=rs.uniform(.8, 1)))
    for i in range(9): y = -5.7 + .37 * i; h = jb.ray_cast(Vector((sx * 3, y, -.72)), Vector((-sx, 0, 0)), 4); J.append(scale_plate(h[0], h[1], A(0, 1, 0), .24 + .012 * i, .46, .05, col=rs.uniform(.8, 1)))
# belly plates under the neck and the jaw
def bplates(L, bv, ys, zc, half, d, m='belly', lift=.05):
    for y in ys:
        V = []; n = 6
        for u, o in ((-.5, .004), (.42, lift), (.5, .0)):
            for k in range(n + 1): a = math.pi + math.radians(half) * (k / n * 2 - 1); h = bv.ray_cast(Vector((0, y + u * d + .06 * math.cos((k / n * 2 - 1) * 1.57) , zc)), Vector((math.sin(a), 0, math.cos(a))), 4); q = h[0] or Vector((0, y, zc - 1)); V.append(np.array(q) + np.array(h[1] if h[0] else (0, 0, -1)) * o)
        F = [(r * (n + 1) + k, r * (n + 1) + k + 1, (r + 1) * (n + 1) + k + 1, (r + 1) * (n + 1) + k) for r in range(2) for k in range(n)]; p = Part(V, F, m, sharp=40)
        if np.cross(p.V[F[3][1]] - p.V[F[3][0]], p.V[F[3][2]] - p.V[F[3][0]])[2] > 0: p.F = [f[::-1] for f in F]
        L.append(p)
bplates(P, hb, [-1.15, -.72, -.29, .12], 0., 46, .50); bplates(J, jb, [-5.5, -5.0, -4.5, -4.0, -3.5, -3.0, -2.5], -.62, 40, .55, lift=.035)
# ------------------------------------------------ gold: brow edging, snout filigree, sun disc on the forehead
def rib(pts, w, m, n, bvh=hb, body=head, lift=.35, taper=(0, 0), off=.012, jit=0, seed=0, L=P):
    b = {'x': np.ones(len(body.V))}; body.W = b; p = ribbon(body, bvh, pts, w, mat=m, n=n, off=off, taper=taper, lift=lift, jit=jit, seed=seed); p.W = {}; body.W = {}
    if m == 'trim': p.ao = True; p.sharp = 40
    L.append(p)
for sx in (1, -1):
    rib([(sx * .22, -4.15, 1.30), (sx * .60, -3.72, 1.55), (sx * 1.00, -3.10, 1.76), (sx * 1.24, -2.70, 1.92), (sx * 1.36, -2.46, 1.95)], .115, 'trim', 12, lift=.7, taper=(.5, .1))
    rib([(sx * .62, -4.0, 1.05), (sx * .98, -3.5, 1.18), (sx * 1.26, -2.95, 1.45), (sx * 1.42, -2.5, 1.72)], .060, 'trim', 9, lift=.7, taper=(.2, .1))
    rib([(sx * .12, -6.25, .95), (sx * .13, -5.4, 1.0), (sx * .16, -4.6, 1.1), (sx * .13, -4.25, 1.25)], .055, 'trim', 9, lift=.7, taper=(.1, .6))
    rib([(sx * .46, -6.85, .52), (sx * .62, -6.55, .38), (sx * .58, -6.15, .34), (sx * .56, -5.8, .52)], .050, 'trim', 8, lift=.7, taper=(.2, .1))
h = hb.ray_cast(Vector((0, -3.72, 4)), Vector((0, 0, -1)), 8); fc = np.array(h[0]); fn_ = unit(np.array(h[1]) * .6 + unit(A(0, -.45, 1)) * .4)
def disc(c, ax, r, prof, n, m, L=P, phase=0.):
    ax = unit(ax); u = unit(A(1, 0, 0) - ax * ax[0]); v = np.cross(ax, u); V = []
    for rr, hh in prof: V += [A(*c) + ax * hh + (u * math.cos(2 * math.pi * i / n + phase) + v * math.sin(2 * math.pi * i / n + phase)) * r * rr for i in range(n)]
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n)] + [tuple((len(prof) - 1) * n + i for i in range(n))]; p = fixwind(Part(V, F, m, sharp=30)); L.append(p); return p
disc(fc, fn_, .27, [(1, -.10), (1, .05), (.80, .09), (.66, .06)], 14, 'trim'); glowp(disc(fc + fn_ * .05, fn_, .175, [(1, 0), (.8, .06), (.35, .10)], 10, 'glow'))
uu = A(1, 0, 0); vv = np.cross(fn_, uu)
for i in range(10): a = i / 10 * 6.2832 + .314; d = uu * math.cos(a) + vv * math.sin(a); P.append(spike(fc + d * .24 + fn_ * .02, d + fn_ * .15, .20 if i % 2 else .13, .055, 'trim', sides=4, n=1, sharp=20, up=fn_))
# ------------------------------------------------ glowing cracks
cr = lambda pts, w, n, seed, taper=(0, 0), L=P, bvh=hb, body=head: glowp(rib(pts, w, 'glow', n, bvh, body, .3, taper, .03, .06, seed, L) or L[-1])
for sx, sd in ((1, 1), (-1, 21)):
    cr([(sx * .80, -4.35, .52), (sx * 1.0, -3.7, .30), (sx * 1.1, -3.0, .22), (sx * 1.4, -2.3, .02)], .10, 11, sd); cr([(sx * 1.0, -3.45, .30), (sx * 1.1, -3.1, .55), (sx * 1.3, -2.7, .66)], .065, 6, sd + 1, (.8, 0))
    cr([(sx * .56, -5.9, .40), (sx * .62, -5.4, .26), (sx * .66, -4.95, .36)], .065, 7, sd + 2); cr([(sx * .45, -2.6, 1.55), (sx * .62, -2.0, 1.5), (sx * .8, -1.4, 1.35)], .08, 7, sd + 3)
    cr([(sx * .62, -5.4, -.62), (sx * .80, -4.6, -.70), (sx * .95, -3.8, -.72)], .070, 9, sd + 4, L=J, bvh=jb, body=jaw)
g = lambda V: lerp(A(.60, .56, .70), A(1., 1., 1.), smooth(-1.6, 1.6, V[:, 2])[:, None])
for p in P + J: p.W = {}
hd = assemble('azhdaha_head', P, ao_dist=1.0, grad=g)
for p in J: p.V = p.V - HG
jw = assemble('jaw', J, ao_dist=.8, grad=g); jw.parent = hd; jw.location = HG
export('azhdaha_head.glb', anim=False)
