import sys; sys.path.insert(0, 'D:/Claude Code/MagicGG/art/blender/characters')
from lib import *; from textile import ikat
reset(); tex = ikat(HERE + 'ikat.png')
rad = math.radians
def Rx(a): return Matrix.Rotation(rad(a), 3, 'X')
def Ry(a): return Matrix.Rotation(rad(a), 3, 'Y')
def Rz(a): return Matrix.Rotation(rad(a), 3, 'Z')
# right hand, local space: wrist at 0, fingers +Y, back of the hand +Z, thumb -X
RPY0 = (4, 36, 9)
def place(v): return Rz(v[2]) @ Rx(v[1]) @ Ry(v[0])      # roll thumb-up, pitch up, yaw inwards
WR = A(.246, .418, -.218); EL = A(.398, .188, -.322); SH = A(.27, -.07, -.27)
PL = np.array(place(RPY0)); toW = lambda p: PL @ A(*p) + WR; toL = lambda p: PL.T @ (A(*p) - WR)
SPEC = {  # mcp, seg lengths, radii (mcp, pip, dip, tip), curls, spread(+ = toward the thumb)
 2: ((-.0315, .0905, .0045), (.0460, .0285, .0225), (.0106, .0090, .0078, .0064), (6, 22, 12), 8),
 3: ((-.0100, .0965, .0085), (.0510, .0325, .0240), (.0109, .0092, .0080, .0066), (13, 27, 15), 1.5),
 4: ((.0115, .0920, .0065), (.0470, .0300, .0230), (.0103, .0087, .0076, .0063), (19, 31, 17), -5),
 5: ((.0315, .0815, .0010), (.0370, .0230, .0200), (.0092, .0077, .0067, .0056), (22, 33, 18), -14)}
J = {}   # joints local: finger -> 4 points, frame matrix
for f, (m, L, R, C, sp) in SPEC.items():
    p = A(*m); P = [p]; c = 0; yaw = np.array(Rz(sp))
    for l, cu in zip(L, C): c += cu; p = p + yaw @ A(0, math.cos(rad(c)), -math.sin(rad(c))) * l; P.append(p)
    J[f] = (P, yaw)
TP = [A(-.0230, .0170, -.0070), A(-.0500, .0500, -.0170), A(-.0650, .0830, -.0230), A(-.0700, .1120, -.0270)]
ty = unit(TP[3] - TP[1]); tn = A(-.62, .05, .78); tn = unit(tn - ty * (tn @ ty)); J[1] = (TP, np.stack([np.cross(ty, tn), ty, tn], 1))
PALM = A(.000, .062, -.078)
bones = [('root', None, (0, -.1, -.3), (0, 0, -.3))]
def side(n, s):   # s=-1 mirrors
    m = (lambda p: p) if s > 0 else mir
    bones.extend([('arm' + n, 'root', m(SH), m(EL)), ('fore' + n, 'arm' + n, m(EL), m(WR)), ('hand' + n, 'fore' + n, m(WR), m(toW((0, .09, 0)))), ('cuff' + n, 'fore' + n, m(lerp(EL, WR, .42)), m(lerp(EL, WR, .80))),
      ('palm' + n, 'hand' + n, m(toW(PALM)), m(toW(PALM + A(0, 0, -.04))))])
    for f in range(1, 6):
        P = J[f][0]
        for k in range(3): bones.append(('f%d%s_%d' % (f, n, k + 1), 'hand' + n if k == 0 else 'f%d%s_%d' % (f, n, k), m(toW(P[k])), m(toW(P[k + 1]))))
side('L', -1); side('R', 1); rig = Rig(bones); SM = Matrix(((-1, 0, 0), (0, 1, 0), (0, 0, 1)))
for f in range(1, 6):
    F = Matrix(PL @ J[f][1])
    for k in (1, 2, 3): rig.frame['f%dR_%d' % (f, k)] = F; rig.frame['f%dL_%d' % (f, k)] = SM @ F @ SM
rig.place = {'handR': place, 'handL': lambda v: SM @ place(v) @ SM}; rig.place0 = {k: v(RPY0) for k, v in rig.place.items()}

# ------------------------------------------------ sculpt (local space, right)
el = toL(EL); fd = unit(el)
s = SDF((-.105, -.155, -.095), (.085, .215, .06), .00125)
wf = (0, 0, 1)
s.limb([el * .55, el * .30, el * .10, (0, .004, -.001)], [.040, .034, .0268, .0255], .012, 'foreR', flat=(wf, .80))
s.cone((-.012, .000, -.001), (-.017, .040, -.002), .0175, .0165, .014, 'handR'); s.cone((.012, .000, -.001), (.018, .040, -.003), .0165, .0150, .014, 'handR')
for f, (m, L, R, C, sp) in SPEC.items():
    m = A(*m); b = A(m[0] * .55, .020, -.001); s.cone(b, m - A(0, .004, .0035), .0125, R[0] * 1.04, .012, 'handR')
s.cone((-.030, .082, -.004), (.030, .073, -.007), .0095, .0088, .012, 'handR')               # palm pad under knuckles
s.ell((-.0270, .0400, -.0135), (.0155, .0300, .0135), .012, 'handR', rot=Rz(20))            # thenar
s.ell((.0265, .0370, -.0115), (.0130, .0330, .0125), .012, 'handR', rot=Rz(-6))              # hypothenar
s.cone((0, .035, -.034), (0, .070, -.034), .013, .013, .018, None, 'sub')                    # hollow of the palm
for f, (m, L, R, C, sp) in SPEC.items():
    P, yaw = J[f]; r0, r1, r2, r3 = R; bn = ['f%dR_%d' % (f, k) for k in (1, 2, 3)]
    up = [yaw @ A(0, math.sin(rad(sum(C[:i + 1]))), math.cos(rad(sum(C[:i + 1])))) for i in range(3)]
    for i in range(3):
        a, b = P[i], P[i + 1]; ra, rb = R[i], R[i + 1]; mid = lerp(a, b, .5) - up[i] * ra * .10
        s.cone(a, mid, ra * (1. if i else .97), (ra + rb) * .465, .006 if i else .008, bn[i]); s.cone(mid, b, (ra + rb) * .465, rb * 1.0, .004, bn[i])
    s.ell(P[1] + up[1] * R[1] * .16, (R[1] * .98, R[1] * 1.10, R[1] * .98), .004, bn[1])            # pip knuckle
    s.ell(P[3] - (P[3] - P[2]) * .34 - up[2] * r3 * .30, (r3 * 1.10, r3 * 1.75, r3 * .98), .005, bn[2], rot=Matrix(np.stack([np.cross(unit(P[3] - P[2]), up[2]), unit(P[3] - P[2]), up[2]], 1)))   # finger pulp
    s.ell(P[0] + A(0, -.003, r0 * .28), (r0 * .92, r0 * 1.15, r0 * .86), .006, 'handR')           # mcp knuckle
    b = A(P[0][0] * .42, .016, .0115); s.cone(b, P[0] + A(0, -.010, r0 * .62), .0030, .0036, .007, 'handR')    # tendon
for a, b in ((2, 3), (3, 4), (4, 5)):                                                 # valleys between knuckles
    q = (J[a][0][0] + J[b][0][0]) / 2 + A(0, .004, .0140); s.cone(q, q + A(0, -.022, .001), .0045, .002, .006, None, 'sub')
# thumb
s.limb([TP[0], lerp(TP[0], TP[1], .55) + A(-.001, 0, -.001), TP[1]], [.0165, .0148, .0118], .012, 'f1R_1')
s.cone(TP[1], lerp(TP[1], TP[2], .5), .0118, .0100, .005, 'f1R_2'); s.cone(lerp(TP[1], TP[2], .5), TP[2], .0100, .0102, .004, 'f1R_2')
s.cone(TP[2], TP[3], .0100, .0078, .004, 'f1R_3'); s.ell(lerp(TP[2], TP[3], .60) - tn * .0022, (.0100, .0165, .0082), .005, 'f1R_3', rot=Matrix(J[1][1]))
s.ell(TP[1] + tn * .003, (.0112, .0125, .0108), .005, 'f1R_2'); s.ell(TP[2] + tn * .0018, (.0098, .0105, .0095), .004, 'f1R_3')
s.cone((-.030, .072, -.010), (-.046, .066, -.013), .0062, .0052, .010, 'handR')                   # web thumb-index
s.ell((.0205, -.004, .0105), (.0075, .0085, .0065), .008, 'foreR')                                   # ulna bump
def det(P): return np.clip(smooth(.055, .10, P[:, 1]) * .7 + smooth(-.045, -.055, P[:, 0]) * .6 + .15 * (P[:, 1] > 0), 0, .9)
skin = s.mesh(2420, 'skin', detail=det, rig=rig, kw=.0032, sym=False, nblend=.75, wsmooth=3); bv = skin.bvh()
# tint: warm knuckles + fingertips, rosy palm
def tint(V):
    w = np.zeros(len(V))
    for f in range(1, 6):
        P = J[f][0]
        for q, r in ((P[3], .016), (P[1], .010), (P[0], .012)): w = np.maximum(w, np.exp(-((np.linalg.norm(V - q, axis=1) / r) ** 2)))
    return A(.93, .90, .88) * (1 - w[:, None]) + A(1.0, .78, .72) * w[:, None]
skin.tint(tint); P = [skin]
mat('skin', hexc('#c9946f'), .55); mat('robe', (1, 1, 1), .8, tex=tex); mat('trim', hexc('#e0a83c'), .32, 1.0); mat('glow', (1, .6, .2), .5, emit=(1, .62, .22), strength=4)
# nails
for f in range(1, 6):
    Q, fm = J[f]; y = unit(Q[3] - Q[2])
    if f == 1: up = tn - y * (tn @ y); r = .0086; c = Q[3] - y * .0055; L = .0125
    else: up = fm @ A(0, 0, 1); up = up - y * (up @ y); r = SPEC[f][2][3] * 1.02; c = Q[3] - y * .0045; L = r * 1.55
    up = unit(up); x = np.cross(y, up); V = []; 
    for i, (t, w) in enumerate(((-.5, .62), (-.38, .80), (.15, .86), (.62, .70), (.80, .30))):
        for a in (-52, -22, 0, 22, 52): 
            q = c + y * L * t + (x * math.sin(rad(a)) * w * 1.12 + up * math.cos(rad(a * w))) * (r * 1.02); h = bv.find_nearest(Vector(q)); n = np.array(h[1]); V.append(np.array(h[0]) + n * (.0007 if 0 < i < 4 and abs(a) < 50 else .0000))
    F = [(i * 5 + k, i * 5 + k + 1, i * 5 + k + 6, i * 5 + k + 5) for i in range(4) for k in range(4)]; n0 = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])
    if n0 @ up < 0: F = [q[::-1] for q in F]
    nl = Part(V, F, 'skin', sharp=180).bind('f%dR_3' % f); nl.ao = False; nl.col = nl.col * A(1.0, .90, .86); P.append(nl)
# runes on the back of hand and fingers
def rune(pts, w=.0021, n=7, taper=(0, 0), hub=False): P.append(ribbon(skin, bv, [A(*q) for q in pts], w, n=n, off=.0007, taper=taper, lift=.25, pw=.5))
Z = .035
def ring_(c, r, w, n=17, squash=1.25):
    pts = [(c[0] + r * math.sin(2 * math.pi * i / (n - 1)), c[1] + r * squash * math.cos(2 * math.pi * i / (n - 1)), Z) for i in range(n)]; rb = ribbon(skin, bv, pts, w, n=n, off=.0007, taper=(1, 1), lift=.25); P.append(rb)
cc = (-.002, .054)
ring_(cc, .0125, .0018)
D = [(cc[0], cc[1] + .0085), (cc[0] + .0062, cc[1]), (cc[0], cc[1] - .0085), (cc[0] - .0062, cc[1])]
for i in range(4): a, b = D[i], D[(i + 1) % 4]; rune([(a[0], a[1], Z), (b[0], b[1], Z)], .0016, 3, (1, 1))
rune([(-.001, .0365, Z), (0, .024, Z), (.0005, .006, Z)], .0021, 5, (.9, 0))
for sx in (-1, 1): rune([(cc[0] + sx * .010, .043, Z), (sx * .013, .030, Z), (sx * .012, .014, Z)], .0017, 6, (.8, 0))
for f, (m, L, R, C, sp) in SPEC.items():
    Q, yaw = J[f]; up = [yaw @ A(0, math.sin(rad(sum(C[:i + 1]))), math.cos(rad(sum(C[:i + 1])))) * .03 for i in range(3)]
    ang = math.atan2(Q[0][0] - cc[0], Q[0][1] - cc[1]); st = (cc[0] + math.sin(ang) * .0135, cc[1] + math.cos(ang) * .0165, Z)
    rune([st, lerp(A(*st), Q[0] + A(0, 0, .03), .55), Q[0] + A(0, -.006, .03)], .0018, 5, (.8, .5))
    q = Q[0] + A(0, .002, .03); k = .0042; e = yaw @ A(1, 0, 0); g = yaw @ A(0, 1, 0)
    c_ = [Vector(bv.find_nearest(Vector(q + o_))[0]) + Vector(bv.find_nearest(Vector(q + o_))[1]) * .0008 for o_ in (g * k * 1.15, e * k * .8, -g * k * 1.15, -e * k * .8)]; dm = Part([np.array(x) for x in c_], [(0, 1, 2), (0, 2, 3)], 'glow')
    if np.cross(dm.V[1] - dm.V[0], dm.V[2] - dm.V[0])[2] < 0: dm.F = [x[::-1] for x in dm.F]
    dm.ao = False; dm.occ = False; bind_surface(dm, skin, bv); P.append(dm)
    rune([lerp(Q[0], Q[1], .24) + up[0], lerp(Q[0], Q[1], .55) + up[0], lerp(Q[0], Q[1], .86) + up[0]], .0020, 5, (.6, .3))
    rune([lerp(Q[1], Q[2], .22) + up[1], lerp(Q[1], Q[2], .85) + up[1]], .0017, 4, (.6, .2))
Q = TP; rune([lerp(Q[0], Q[1], .35) + tn * .03, lerp(Q[0], Q[1], .85) + tn * .03], .0019, 4, (0, .5)); rune([lerp(Q[1], Q[2], .2) + tn * .03, lerp(Q[1], Q[2], .85) + tn * .03], .0019, 4, (.6, .2))
# jewellery
def band(c, ax, prof, n, b, ref=(0, 0, 1), sharp=35, mat_='trim'): p = fitted_ring(bv, c, ax, prof, n, mat_, ref=ref, rmax=.05, sharp=sharp).bind(b); P.append(p); return p
wc = el * .085
band(wc, -fd, [(-.0062, .0004), (-.0062, .0022), (-.0045, .0034), (.0045, .0034), (.0062, .0022), (.0062, .0004)], 20, 'foreR')
band(wc - fd * .0115, -fd, [(-.0016, .0004), (0, .0026), (.0016, .0004)], 18, 'foreR'); band(wc + fd * .0115, -fd, [(-.0016, .0004), (0, .0026), (.0016, .0004)], 18, 'foreR')
h = bv.ray_cast(Vector(wc), Vector((0, 0, 1)), .05); gc = np.array(h[0]) + A(0, 0, .0030)
def gem(c, ax, r, h_, mt, b, n=8, up=(0, 1, 0), sq=1.):
    ax = unit(ax); u = unit(A(*up) - ax * (A(*up) @ ax)); v = np.cross(ax, u); V = []; 
    for hh, rr in ((0, 1.), (.55, .95), (1., .55)): V += [c + ax * h_ * hh + (u * math.cos(2 * math.pi * (i + .5) / n) * sq + v * math.sin(2 * math.pi * (i + .5) / n)) * r * rr for i in range(n)]
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(2) for i in range(n)] + [tuple(2 * n + i for i in range(n))]
    p = Part(V, F, mt, sharp=20).bind(b); fixwind(p); P.append(p); return p
g1 = gem(gc - A(0, 0, .0012), (0, 0, 1), .0085, .0022, 'trim', 'foreR', 8, sq=1.25); g2 = gem(gc, (0, 0, 1), .0058, .0040, 'glow', 'foreR', 8, sq=1.25); g2.ao = False; g2.occ = False
for f, t in ((3, .42), (5, .40)):
    Q = J[f][0]; a = unit(Q[1] - Q[0]); up = J[f][1] @ A(0, 0, 1); band(lerp(Q[0], Q[1], t), a, [(-.0024, .0002), (-.0020, .0014), (0, .0019), (.0020, .0014), (.0024, .0002)], 12, 'f%dR_1' % f, ref=up)
    if f == 3:
        up = unit(up - a * (up @ a)); h = bv.ray_cast(Vector(lerp(Q[0], Q[1], t)), Vector(up), .03); c = np.array(h[0]) + up * .0014; gem(c, up, .0052, .0014, 'trim', 'f3R_1', 6, up=a, sq=1.2); q = gem(c + up * .001, up, .0036, .0024, 'glow', 'f3R_1', 6, up=a, sq=1.2); q.ao = False; q.occ = False
for p in P: p.xf(np.vstack([np.c_[PL, WR], [0, 0, 0, 1]]))

# ------------------------------------------------ sleeve (world space, right)
ax = unit(WR - EL); La = np.linalg.norm(WR - EL); dn = A(0, 0, -1) - ax * (A(0, 0, -1) @ ax); dn = unit(dn); sd = np.cross(ax, dn); NS = 28
def sl(t, j, inner=0., extra=0.):
    """t 0 elbow .. 1 cuff edge; j angle index; returns point"""
    a = 2 * math.pi * j / NS; c, s_ = math.cos(a), math.sin(a)       # c=+1 is the hanging (bottom) side
    r = lerp(.054, .070, t ** 1.6) - inner; droop = .040 * t ** 2.6
    fold = (.0062 * math.sin(5 * a + 1.0) + .0040 * math.sin(3 * a - .6 + 3 * t)) * (.25 + .9 * t) + .0055 * math.sin(t * 19 + 1.3 * math.sin(a)) * (1 - t) * (.55 - .45 * c)
    r = r + fold + extra; h = lerp(-.06, .845, t) * La - .020 * t ** 3 * c - .004 * math.sin(2 * a) * t
    return EL + ax * h + dn * (c * r * (1 + .18 * t) + droop * (.55 + .45 * c)) + sd * s_ * r * (1 - .07 * t)
ts = np.array([0, .12, .24, .36, .47, .58, .70, .835, .845, .92, 1.]);
def grid(fn, ts, mt, uv, flip=False, col=None):
    V = [fn(t, j) for t in ts for j in range(NS + 1)]; UV = [(j / NS * uv[0], t * uv[1]) for t in ts for j in range(NS + 1)]; m = NS + 1
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(len(ts) - 1) for j in range(NS)]
    q = F[len(F) // 2]; n = np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]]); t_ = ts[len(ts) // 2]; ctr = EL + ax * La * .4
    if (n @ (V[q[0]] - ctr) < 0) != flip: F = [f[::-1] for f in F]
    p = Part(V, F, mt, UV=np.array(UV)); tt = np.array([t for t in ts for j in range(NS + 1)]); 
    if col: p.col = p.col * np.array([col(t) for t in tt])
    w = smooth(.35, 1.0, tt); wa = .5 * smooth(.20, 0., tt); p.W = {'armR': wa, 'foreR': (1 - w) * (1 - wa), 'cuffR': w}; return p
P.append(grid(lambda t, j: sl(t, j), ts, 'robe', (3., 3.), False, lambda t: A(1, 1, 1) if t < .84 else A(.42, .36, .40)))
P.append(grid(lambda t, j: sl(t, j, .0035), np.linspace(.40, 1, 4), 'robe', (3., 3.), True, lambda t: A(.40, .36, .42) * lerp(.35, 1, t)))
P[-1].occ = False
# upper arm part of the sleeve, so that raised arms never show an open end
us = [0, .16, .34, .62, 1.0]; ud = unit(SH - EL); V = []; UV = []
for u in us:
    if u == 0: V += [sl(0, j) for j in range(NS + 1)]
    else:
        d_ = unit(lerp(-ax, ud, min(1, .35 + u * 1.6))); dn2 = unit(dn - d_ * (dn @ d_)); sd2 = np.cross(-d_, dn2); c_ = lerp(EL, SH, u); r_ = .060 + .010 * u
        V += [c_ + (dn2 * math.cos(2 * math.pi * j / NS) + sd2 * math.sin(2 * math.pi * j / NS)) * r_ * (1 + .05 * math.sin(5 * 2 * math.pi * j / NS + 1.0)) for j in range(NS + 1)]
    UV += [(j / NS * 3, -u * 3.) for j in range(NS + 1)]
F = [(i * (NS + 1) + j, i * (NS + 1) + j + 1, (i + 1) * (NS + 1) + j + 1, (i + 1) * (NS + 1) + j) for i in range(len(us) - 1) for j in range(NS)]; cs = [np.mean(V[i * (NS + 1):(i + 1) * (NS + 1)], axis=0) for i in range(len(us))]
if sum(np.sign(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ (V[f[0]] - cs[f[0] // (NS + 1)])) for f in F) < 0: F = [f[::-1] for f in F]
ua_ = Part(V, F, 'robe', UV=np.array(UV)); tt = np.repeat(us, NS + 1); wa = .5 + .5 * smooth(0, .4, tt); ua_.W = {'armR': wa, 'foreR': 1 - wa}; P.append(ua_)
def cord(t, r, dr=0., n=NS):
    c = np.array([sl(t, j, extra=dr) for j in range(n)]); V = []; m = 4
    for i in range(n):
        T = unit(c[(i + 1) % n] - c[i - 1]); o = unit(c[i] - (EL + ax * ((c[i] - EL) @ ax) + dn * .02)); o = unit(o - T * (o @ T)); b = np.cross(T, o); V += [c[i] + (o * math.cos(2 * math.pi * k / m) + b * math.sin(2 * math.pi * k / m)) * r for k in range(m)]
    F = [(i * m + k, i * m + (k + 1) % m, ((i + 1) % n) * m + (k + 1) % m, ((i + 1) % n) * m + k) for i in range(n) for k in range(m)]; p = fixwind(Part(V, F, 'trim')); w = float(smooth(.35, 1, t)); p.W = {'foreR': np.full(len(V), 1 - w), 'cuffR': np.full(len(V), w)}; P.append(p)
cord(1.0, .0030, -.0010); cord(.84, .0024, .0012)
# embroidered zigzag + diamonds between the cords (gold on cloth)
def emb(path, w, closed=False):
    pts = [sl(t, j, extra=.0026) for t, j in path]; V = []; n = len(pts)
    for i, p in enumerate(pts):
        T = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]); o = unit(p - (EL + ax * ((p - EL) @ ax) + dn * .02)); S = unit(np.cross(o, T)); V += [p - S * w / 2, p + o * w * .35, p + S * w / 2]
    F = [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(n - 1) for k in range(2)]; o = pts[0] - (EL + ax * ((pts[0] - EL) @ ax) + dn * .02)
    if np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]]) @ o < 0: F = [f[::-1] for f in F]
    p = Part(V, F, 'trim', sharp=30); tt = np.repeat([t for t, _ in path], 3); w_ = smooth(.35, 1, tt); p.W = {'foreR': 1 - w_, 'cuffR': w_}; P.append(p)
for q in (0, 1): emb([(.858 + (.122 if (i + q) % 2 else 0.0), i * NS / 28.) for i in range(29)], .0034)
for i in range(14):
    j = (i * 2 + 1) * NS / 28.; t = .919; k = .030; V = [sl(t + k, j, extra=.0016), sl(t, j + .42, extra=.001), sl(t - k, j, extra=.0016), sl(t, j - .42, extra=.0016), sl(t, j, extra=.0046)]; o = V[4] - (EL + ax * La * .7 + dn * .02); F = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    if np.cross(V[1] - V[0], V[4] - V[0]) @ o < 0: F = [f[::-1] for f in F]
    p = Part(V, F, 'trim', sharp=20); w = float(smooth(.35, 1, t)); p.W = {'foreR': np.full(5, 1 - w), 'cuffR': np.full(5, w)}; P.append(p)
P += [p.mirrored() for p in P]
assemble('hands', P, rig, ao_dist=.055, ao_dark=(.34, .22, .24), ao_pow=1.0, rays=48)

# ------------------------------------------------ animation: state channels per hand (written for the right hand)
W0 = WR
def hand_pose(n, p, o, c, sx, wobble=0.):
    """p wrist offset (x is outwards), o rpy, c=(curl add, spread add, thumb add)"""
    s_ = 1 if n == 'R' else -1; w = W0 + A(*p); d = {}
    d['fore%s.ik' % n] = (s_ * w[0], w[1], w[2]); d['fore%s.pole' % n] = (s_ * .75, -.1, -.65); d['hand%s.rpy' % n] = tuple(o)
    d['arm%s.loc' % n] = (s_ * p[0] * .55, p[1] * .75, p[2] * .75)
    for f, k in ((2, .85), (3, 1.0), (4, 1.08), (5, 1.15)):
        cu = c[0] * k + sx[f - 2]; sp = {2: 1, 3: .15, 4: -.6, 5: -1.25}[f] * c[1]
        q = [(-cu * .80, 0, sp), (-cu * 1.0, 0, 0), (-cu * .62, 0, 0)]
        for i in range(3): v = q[i]; d['f%d%s_%d' % (f, n, i + 1)] = v if s_ > 0 else (v[0], -v[1], -v[2])
    for i, m in enumerate((.35, .8, .9)): v = (-c[2] * m, 0, (c[1] * .5 if i == 0 else 0)); d['f1%s_%d' % (n, i + 1)] = v if s_ > 0 else (v[0], -v[1], -v[2])
    return d
RS = {'p': (0, 0, 0), 'o': RPY0, 'c': (0, 0, 0)}
def make(name, dur, right, left, loop=False, lagL=0.):
    """right/left: [(t, {'p','o','c'})]"""
    ks = {}
    for n, k in (('R', right), ('L', left)): ks[n] = Keys([(0, RS)] + list(k) + [(dur, RS)], dur)
    def fn(t):
        d = {}
        for n in 'RL':
            tt = max(0, t - (lagL if n == 'L' else 0)); 
            if lagL and n == 'L': tt = min(dur, tt * dur / (dur - lagL))
            st = ks[n](tt); st2 = ks[n](max(0, tt - .045)); env = math.sin(math.pi * min(1, max(0, t / dur)))
            d.update(hand_pose(n, st['p'], st['o'], ks[n](max(0, tt - .012))['c'], [env * x for x in ((-4, 1, 4, 7) if n == 'R' else (3, -3, 2, 8))]))
            dv = (np.array(st2['p']) - np.array(st['p'])) * .42 * env; s_ = 1 if n == 'R' else -1; L_ = np.linalg.norm(dv); dv = dv * min(1, .035 / max(L_, 1e-6)); d['cuff%s.loc' % n] = (s_ * dv[0], dv[1], dv[2])
        return d
    rig.bake(name, dur, fn)
def idle(t):
    w = 2 * math.pi * t / 3; d = {}
    for n, f in (('R', 0.), ('L', 1.35)):
        s1 = math.sin(w + f) - math.sin(f) * 0; s2 = math.sin(2 * w + f + .5)
        p = (.0035 * math.sin(w + f + 1.2), .005 * math.sin(w + f - .6), .0075 * math.sin(w + f) + .0015 * s2); o = (RPY0[0] + 3 * math.sin(w + f - .8), RPY0[1] + 2.6 * math.sin(w + f - .5), RPY0[2] + 1.5 * math.sin(w + f + .4))
        wave = [5.5 * math.sin(2 * w + f - i * .75) + 3 * math.sin(w + f - i * .5) for i in range(4)]
        d.update(hand_pose(n, p, o, (2 * math.sin(w + f - 1), 2 * math.sin(w + f), 4 * math.sin(w + f - 2)), wave)); s_ = 1 if n == 'R' else -1; d['cuff%s.loc' % n] = (s_ * .002 * math.sin(w + f - 1.4), 0, .004 * math.sin(w + f - 1.3))
    return d
# one shots must blend with idle: shift them so t=0 / t=end equal idle(0)
RSk = {n: idle(0) for n in 'RL'}
rig.bake('idle', 3.0, idle)
still = [(.1, RS)]
push = (18, 74, 6)          # palm forward, fingers up
thr = [(.03, dict(p=(.012, -.030, -.006), o=(50, 40, 12), c=(22, -3, 14))), (.09, dict(p=(-.085, .135, .062), o=(16, 66, 10), c=(-22, 9, -16))), (.13, dict(p=(-.080, .125, .058), o=(18, 70, 9), c=(-18, 8, -14))),
       (.21, dict(p=(-.010, -.022, -.012), o=(58, 16, 15), c=(12, 0, 6))), (.28, dict(p=(.002, .008, .005), o=(50, 27, 14), c=(-3, 1, 0)))]
sup = [(.09, dict(p=(.014, -.030, -.012), o=(56, 20, 15), c=(10, 0, 5))), (.22, dict(p=(-.004, .008, .004), o=(51, 26, 14), c=(-3, 0, 0)))]
make('castR', .35, thr, sup); make('castL', .35, sup, thr)
make('both', .7, *[[(.11, dict(p=(.020, -.085, .030), o=(38, 58, 4), c=(30, -4, 20))), (.22, dict(p=(-.090, .150, .066), o=(12, 72, 2), c=(-24, 11, -18))), (.33, dict(p=(-.080, .138, .060), o=(14, 74, 2), c=(-20, 9, -15))),
       (.48, dict(p=(.006, -.018, -.014), o=(60, 14, 16), c=(12, 0, 8))), (.59, dict(p=(-.002, .006, .004), o=(50, 27, 14), c=(-3, 0, 0)))]] * 2, lagL=.012)
make('slam', .8, *[[(.12, dict(p=(-.010, -.010, .130), o=(60, 70, 10), c=(34, -4, 26))), (.22, dict(p=(-.050, .010, .285), o=(40, 88, 14), c=(52, -6, 40))), (.30, dict(p=(-.085, .060, .150), o=(18, 34, 14), c=(16, 3, 10))),
       (.35, dict(p=(-.105, .125, .010), o=(6, -8, 12), c=(-16, 12, -12))), (.42, dict(p=(-.100, .118, -.012), o=(6, -4, 12), c=(-12, 13, -10))), (.50, dict(p=(-.090, .100, .014), o=(14, 4, 12), c=(2, 6, 0))), (.66, dict(p=(-.012, .010, -.008), o=(48, 20, 14), c=(5, 0, 3)))]] * 2, lagL=.01)
make('raise', .9, *[[(.13, dict(p=(-.030, .035, -.060), o=(80, -14, 14), c=(-6, 5, 0))), (.24, dict(p=(-.050, .075, -.010), o=(128, 6, 10), c=(6, 6, 0))), (.40, dict(p=(-.040, .090, .165), o=(148, 28, 2), c=(16, 7, 6))), (.52, dict(p=(-.036, .086, .176), o=(150, 30, 2), c=(20, 5, 10))),
       (.72, dict(p=(.004, .010, .020), o=(74, 26, 13), c=(6, 0, 4)))]] * 2, lagL=.02)
# ult: circle outwards, gather at the centre, burst
def circ(ph0):
    k = []
    for i in range(7):
        a = 2 * math.pi * i / 6 + ph0; r = .075 * (1 - .45 * i / 6); k.append((.12 + i * .085, dict(p=(-.045 - .012 * i + r * math.cos(a), .045 + .006 * i, .070 + r * math.sin(a)), o=(62 + 14 * math.sin(a), 38 + 10 * math.cos(a), 18 + 2 * i), c=(8 + 3 * i, 3, 8))))
    return k
burst = [(.76, dict(p=(-.148, .040, .112), o=(66, 40, 34), c=(36, -2, 26))), (.84, dict(p=(-.152, .010, .118), o=(66, 42, 36), c=(48, -4, 34))), (.90, dict(p=(.020, .120, .135), o=(4, 78, -16), c=(-26, 14, -20))), (1.00, dict(p=(.075, .135, .120), o=(-4, 80, -26), c=(-24, 14, -18))),
         (1.14, dict(p=(.070, .118, .100), o=(0, 76, -22), c=(-16, 11, -12))), (1.38, dict(p=(.008, -.010, -.004), o=(56, 20, 14), c=(8, 0, 6)))]
make('ult', 1.6, circ(math.pi / 2) + burst, circ(math.pi * 1.5) + burst)
make('dash', .4, *[[(.10, dict(p=(.075, -.110, -.030), o=(74, -22, -22), c=(-8, 5, -6))), (.17, dict(p=(.082, -.120, -.034), o=(78, -26, -24), c=(-4, 5, -4))), (.29, dict(p=(-.010, .022, .012), o=(46, 32, 16), c=(8, 0, 4)))]] * 2, lagL=.015)
export('hands.glb')
