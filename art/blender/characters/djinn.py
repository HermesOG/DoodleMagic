import sys; sys.path.insert(0, 'D:/Claude Code/MagicGG/art/blender/characters')
from dragon_lib import *; from mathutils import Euler
reset()
def rot(x=0, y=0, z=0): return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix()
SH = (.215, .015, 1.700); EB = (.405, .085, 1.415); WR = (.440, -.185, 1.265); HD = unit(A(-.08, -1, .10))
TL = [(0, .015, 1.20), (.02, .075, .92), (-.05, .06, .66), (.045, -.02, .40), (.0, .05, .10)]
bones = [('root', None, (0, 0, 0), (0, 0, .2)), ('hips', 'root', (0, .015, 1.20), (0, .01, 1.34)), ('spine', 'hips', (0, .01, 1.34), (0, .01, 1.52)), ('chest', 'spine', (0, .01, 1.52), (0, .01, 1.76)), ('neck', 'chest', (0, .02, 1.77), (0, 0, 1.86)), ('head', 'neck', (0, 0, 1.86), (0, -.02, 2.02)),
 ('armL', 'chest', SH, EB, True), ('foreL', 'armL', EB, WR, True), ('handL', 'foreL', WR, tuple(A(*WR) + HD * .10), True), ('fingL_1', 'handL', tuple(A(*WR) + HD * .10), tuple(A(*WR) + HD * .17), True), ('fingL_2', 'fingL_1', tuple(A(*WR) + HD * .17), tuple(A(*WR) + HD * .26), True), ('thumbL', 'handL', tuple(A(*WR) + HD * .03), tuple(A(*WR) + HD * .10 + A(-.05, 0, -.02)), True), ('palmL', 'handL', tuple(A(*WR) + HD * .06 + A(0, 0, -.07)), tuple(A(*WR) + HD * .06 + A(0, 0, -.13)), True)]
for i in range(4): bones.append(('tail%d' % (i + 1), 'hips' if i == 0 else 'tail%d' % i, TL[i], TL[i + 1]))
rig = Rig(bones); P = []
mat('body', (.085, .078, .125), .42); mat('glow', (.9, .02, .05), .5, emit=hexc('#ff3355'), strength=4); mat('trim', hexc('#b98a3c'), .38, 1.0); mat('smoke', hexc('#65568f'), .8)
s = SDF((-.62, -.60, 1.02), (.62, .32, 2.10), .0085)
s.ell((0, .015, 1.21), (.085, .075, .10), .03, 'hips'); s.limb([(0, .015, 1.24), (0, .01, 1.36), (0, .0, 1.50)], [.080, .074, .10], .03, ['hips', 'spine'])
s.ell((0, .015, 1.595), (.168, .115, .145), .05, 'chest'); s.cone((-.15, .02, 1.695), (.15, .02, 1.695), .062, .062, .04, 'chest'); s.ell((.075, -.070, 1.625), (.085, .042, .058), .02, 'chest', rot=rot(8, 0, 14), sym=True)
s.ell((.12, .06, 1.56), (.07, .06, .12), .03, 'chest', sym=True); s.ell((.222, .015, 1.685), (.070, .072, .078), .025, 'armL', sym=True)
s.limb([SH, (.31, .055, 1.55), EB], [.058, .050, .036], .02, 'armL', sym=True); s.ell((.30, .02, 1.57), (.038, .040, .075), .015, 'armL', rot=rot(0, 30, 0), sym=True)
s.limb([EB, (.430, -.02, 1.36), WR], [.038, .049, .026], .015, 'foreL', sym=True)
up = unit(A(.22, .1, 1) - HD * (A(.22, .1, 1) @ HD)); sd = np.cross(HD, up); pt = lambda f, a, b=0.: A(*WR) + HD * f + sd * a + up * b; inw = 1 if sd[0] < 0 else -1      # sd*inw points to the body
s.cone(pt(0, 0), pt(.085, 0), .025, .038, .012, 'handL', flat=(up, .55), sym=True)
FG = []
for k, (a, L) in enumerate(((.033, .150), (.012, .172), (-.011, .162), (-.032, .132))):
    a *= inw; q = [pt(.085, a, .003), pt(.085 + L * .50, a * 1.35, .008), pt(.085 + L, a * 1.62, -.030)]; FG.append(q); s.limb(q, [.0145, .0125, .0088], .007, ['fingL_1', 'fingL_2'], sym=True, n=5); s.ell(q[1], (.0145,) * 3, .006, 'fingL_2', sym=True)
TH = [pt(.018, .026 * inw, -.008), pt(.070, .066 * inw, -.018), pt(.125, .082 * inw, -.040)]; s.limb(TH, [.018, .014, .0095], .010, 'thumbL', sym=True, n=5)
s.limb([(0, .025, 1.72), (0, .012, 1.82), (0, -.005, 1.88)], [.062, .046, .046], .03, 'neck')
s.ell((0, .0, 1.945), (.070, .088, .085), .03, 'head'); s.limb([(0, -.045, 1.915), (0, -.070, 1.865), (0, -.082, 1.822)], [.052, .036, .014], .025, 'head')      # long face + pointed chin
s.cone((.008, -.092, 1.950), (.058, -.062, 1.972), .013, .015, .012, 'head', sym=True); s.cone((0, -.090, 1.945), (0, -.104, 1.898), .010, .012, .01, 'head'); s.cone((.045, -.070, 1.905), (.066, -.02, 1.925), .014, .02, .015, 'head', sym=True)
s.ell((.032, -.088, 1.930), (.022, .018, .012), .008, None, 'sub', rot=rot(0, -22, 18), sym=True); s.cone((-.022, -.103, 1.868), (.022, -.103, 1.868), .006, .006, .008, None, 'sub')
s.limb([(.060, .0, 1.925), (.115, .025, 1.955), (.180, .055, 2.005)], [.020, .016, .004], .012, 'head', sym=True, flat=((.2, -1, .2), .5))         # long ears
def cut(a, b, r0, r1, k=.012, sy=True): s.cone(a, b, r0, r1, k, None, 'sub', sym=sy)
cut((0, -.120, 1.68), (0, -.100, 1.30), .013, .009, .018, False); cut((.012, -.118, 1.572), (.13, -.075, 1.585), .010, .010); cut((.01, -.098, 1.47), (.07, -.07, 1.485), .008, .007); cut((.01, -.092, 1.40), (.065, -.065, 1.41), .008, .007); cut((.09, -.045, 1.50), (.06, -.06, 1.32), .010, .008); cut((0, .135, 1.70), (0, .095, 1.28), .016, .012, .025, False)
def det(V): return np.clip(.95 * (V[:, 2] > 1.83) * (np.abs(V[:, 0]) < .1) + .7 * (V[:, 1] < -.24), 0, .95)
body = s.mesh(1080, 'body', detail=det, rig=rig, kw=.014); body.facet = .4; bv = body.bvh(); P.append(body)
def add(p, b=None, mirror=False, glow=False):
    if b: p.bind(b)
    if glow: glowp(p)
    P.append(p)
    if mirror: P.append(p.mirrored())
    return p
# eyes + mouth
for sx in (1, -1): add(sweep([(sx * .010, -.0945, 1.926), (sx * .024, -.094, 1.931), (sx * .042, -.083, 1.939), (sx * .056, -.068, 1.947)], np.array([.0015, .0085, .0075, .001]), 6, 'glow'), 'head', glow=True)
add(sweep([(-.030, -.086, 1.878), (-.011, -.1005, 1.868), (.011, -.1005, 1.868), (.030, -.086, 1.878)], np.array([.001, .0065, .0065, .001]), 5, 'glow'), 'head', glow=True)
# claws
for q in FG: add(spike(q[2], unit(q[2] - q[1]) + A(0, 0, -.15), .062, .0088, 'body', sides=4, n=2, bend=(0, 0, -.25)), 'fingL_2', True)
add(spike(TH[2], TH[2] - TH[1], .045, .0095, 'body', sides=4, n=2, bend=(0, 0, -.2)), 'thumbL', True)
# crown: curved horns rising from a gold circlet
HC = ((.75, .72, .8), (1, 1, 1))
hz = lambda x, y: np.array(bv.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)), 2)[0])
for sx in (1, -1):
    a = hz(sx * .050, .005); add(horn([a - A(0, 0, .02), a + A(sx * .070, .035, .055), a + A(sx * .125, .040, .150), a + A(sx * .105, .015, .250), a + A(sx * .045, -.020, .315)], .0255, 'body', 6, 9, rings=.5, ringamp=.08, col=HC, pw=.7), 'head')
    a = hz(sx * .050, .045); add(horn([a - A(0, 0, .02), a + A(sx * .065, .085, .030), a + A(sx * .130, .165, .080), a + A(sx * .140, .215, .175)], .021, 'body', 6, 7, rings=.4, ringamp=.08, col=HC, pw=.7), 'head')
    a = hz(sx * .028, -.045); add(horn([a - A(0, 0, .015), a + A(sx * .014, -.028, .055), a + A(sx * .022, -.022, .125)], .0135, 'body', 5, 4, col=HC, pw=.8), 'head')
a = hz(0, -.050); add(horn([a - A(0, 0, .015), a + A(0, -.040, .070), a + A(0, -.028, .170)], .0165, 'body', 5, 5, col=HC, pw=.8), 'head')
add(fitted_ring(bv, (0, .002, 1.982), unit(A(0, .22, 1)), [(-.011, 0), (-.008, .008), (.008, .010), (.012, 0)], 20, 'trim', ref=(0, 1, 0), rmax=.14, sharp=35), 'head')
def gem(c, ax, r, h_, mt, b, n=6, sq=1.4, up_=(0, 0, 1)):
    ax = unit(ax); u = unit(A(*up_) - ax * (A(*up_) @ ax)); v = np.cross(ax, u); V = []
    for hh, rr in ((0, 1.), (.55, .92), (1., .45)): V += [A(*c) + ax * h_ * hh + (u * math.cos(2 * math.pi * i / n) * sq + v * math.sin(2 * math.pi * i / n)) * r * rr for i in range(n)]
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(2) for i in range(n)] + [tuple(2 * n + i for i in range(n))]; add(fixwind(Part(V, F, mt, sharp=20)), b, glow=mt == 'glow')
h = bv.ray_cast(Vector((0, -.4, 1.985)), Vector((0, 1, 0)), 1); gem(np.array(h[0]) + A(0, -.006, .002), (0, -1, .3), .012, .010, 'glow', 'head')
# ornate collar: draped gold plate over shoulders + hanging leaf plates
NCc = 18
def drape(a, r, o, fr=1.):
    x, y = math.sin(a) * r * 1.12, .018 - math.cos(a) * r * .80; h = bv.ray_cast(Vector((x, y, 1.80)), Vector((0, 0, -1)), .6)
    zt = h[0][2] if h[0] is not None else 1.60; zt = max(zt, 1.735 - 1.25 * max(0, r - .075)); return A(x, y, zt + o)
RG = [(.064, .008), (.071, .036), (.088, .022), (.120, .023), (.150, .034), (.160, .044), (.176, .030), (.172, .004)]; V = [drape(2 * math.pi * k / NCc, r, o) for r, o in RG for k in range(NCc)]; F = [(i * NCc + k, i * NCc + (k + 1) % NCc, (i + 1) * NCc + (k + 1) % NCc, (i + 1) * NCc + k) for i in range(len(RG) - 1) for k in range(NCc)]
co = Part(V, F, 'trim', sharp=35); q = co.V[list(F[NCc * 2])]; 
if np.cross(q[1] - q[0], q[2] - q[0])[2] < 0: co.F = [f[::-1] for f in F]
add(co, 'chest')
for k in range(12):
    a = 2 * math.pi * (k + .0) / 12; b = drape(a, .172, .010); out = unit(A(math.sin(a), -math.cos(a) * .8, 0)); L = .115 if k == 0 else (.085 if k in (1, 11) else .062); d = unit(out * .42 + A(0, 0, -1)); h = bv.find_nearest(Vector(b + d * L)); 
    p = shard(b, d, L, .025, .009, 'trim', up=np.cross(d, out), belly=.45); add(p, 'chest')
for k in range(10):      # raised petals on the plate, fanning out from the neck
    a = 2 * math.pi * (k + .5) / 10; b0 = drape(a, .080, .036); b1 = drape(a, .160, .040); add(shard(b0, b1 - b0, float(np.linalg.norm(b1 - b0)), .026, .009, 'trim', up=A(math.cos(a), math.sin(a), 0), belly=.55), 'chest')
gem(drape(0, .172, .012) + A(0, -.022, -.045), (0, -1, .35), .016, .012, 'glow', 'chest', 6, 1.5)
for k in range(6): a = 2 * math.pi * k / 6; q = drape(a, .140, .026); gem(q, (0, 0, 1), .0085, .006, 'glow', 'chest', 4, 1., up_=(math.sin(a), -math.cos(a), 0))
# bracers: fitted sleeve + rims + fin, belt ring where flesh turns into smoke
fa = unit(A(*WR) - A(.430, -.02, 1.36)); c0 = lerp(A(.430, -.02, 1.36), A(*WR), .48)
br = fitted_ring(bv, c0, fa, [(-.075, 0), (-.075, .010), (-.060, .012), (-.050, .006), (.045, .006), (.060, .012), (.060, 0)], 12, 'trim', ref=(0, 0, 1), rmax=.09, sharp=35).bind('foreL'); P += [br, br.mirrored()]
for t, L in ((-.05, .12), (.0, .09)): q = c0 + fa * t + A(.040, .012, .012); add(shard(q, A(.35, .85, .45), L, .018, .008, 'trim', up=fa), 'foreL', True)
add(fitted_ring(bv, (0, .012, 1.262), (0, 0, 1), [(-.022, 0), (-.018, .012), (0, .017), (.018, .012), (.022, 0)], 18, 'trim', ref=(0, 1, 0), rmax=.2, sharp=40), 'hips')
for k in range(6): a = 2 * math.pi * k / 6; o = A(math.sin(a), -math.cos(a), 0); add(shard(A(0, .012, 1.250) + o * .092, o * .40 + A(0, 0, -1), .105 if k % 3 == 0 else .070, .020, .007, 'trim', up=np.cross(o, A(0, 0, 1)), belly=.4), 'hips')
# ------------------------------------------------ smoke tail: fluted, twisting, tapering; wisps coil around it
def tailw(V):
    z = V[:, 2]; n = len(V); zz = [q[2] for q in TL]; W = {'hips': smooth(1.10, 1.26, z)}; rest = 1 - W['hips']; mid = [(zz[i] + zz[i + 1]) / 2 for i in range(4)]
    w = [np.interp(z, [mid[i + 1] if i < 3 else -9, mid[i], mid[i - 1] if i else 9], [0 if i < 3 else 1, 1, 0 if i else 1]) for i in range(4)]
    for i in range(4): W['tail%d' % (i + 1)] = w[i] * rest
    return W
TS = np.linspace(0, 1, 41); cp = catmull([(0, .015, 1.27), (0, .015, 1.17), (.02, .085, .92), (-.065, .07, .66), (.055, -.03, .40), (.01, .02, .20), (-.02, .06, .04)], 41)
RHO = lambda u: np.interp(u, [0, .12, .30, .50, .70, .88, 1], [.026, .070, .118, .104, .070, .044, .030]); RSO = lambda u: np.interp(u, [0, .12, .30, .50, .70, .88, 1], [.056, .082, .104, .088, .062, .036, .012])
ctr = lambda u: np.array([np.interp(u, TS, cp[:, k]) for k in range(3)])
def helix(u, a0, rho, turns=1.45): a = a0 + turns * 2 * math.pi * u; return ctr(u) + A(math.cos(a), math.sin(a), 0) * rho, A(math.cos(a), math.sin(a), 0), A(-math.sin(a), math.cos(a), 0)
for j, te in enumerate((1.0, .96, .91)):
    a0 = 2 * math.pi * j / 3 + .5; n = 14; Q = []; R_ = []
    for i in range(n):
        v = i / (n - 1); u = v * te; fl = float(smooth(.80, 1., v)); q, o, tn_ = helix(u, a0, RHO(u) + .10 * fl); Q.append(q + A(0, 0, .05 * fl ** 2)); R_.append(RSO(u) * (1 - v ** 5) * (1 - .35 * fl) + .001)
    p = sweep(np.array(Q), np.array(R_), 7, 'smoke', up=(0, 0, 1), tip=True, cap=(False, False)); v = np.linspace(0, 1, n); p.col *= np.r_[np.repeat(lerp(.55, 1.0, v[:-1]), 7), 1][:, None]; add(p.bindf(tailw))
co_ = sweep(np.array([ctr(u) for u in np.linspace(.10, .86, 11)]), np.interp(np.linspace(.10, .86, 11), [0, .12, .3, .5, .7, .86], [.03, .060, .086, .074, .046, .002]), 6, 'glow', tip=True, cap=(False, False)); add(co_.bindf(tailw), glow=True)
for u, a, L, w in ((.16, .2, .26, .040), (.27, 2.3, .30, .046), (.38, 4.4, .30, .046), (.50, .9, .28, .040), (.61, 3.2, .24, .034), (.73, 5.2, .20, .028)):      # tongues peeling off the coils
    a1 = a - 1.45 * 2 * math.pi * u * 0; o = A(math.cos(a1), math.sin(a1), 0); tn_ = A(-math.sin(a1), math.cos(a1), 0); r = RHO(u) + RSO(u); q = ctr(u) + o * r * .80
    add(lock([q - tn_ * .06, q + tn_ * L * .35 + o * .02 + A(0, 0, -.03), q + tn_ * L * .75 + o * L * .30 + A(0, 0, .0), q + tn_ * L * .95 + o * L * .62 + A(0, 0, L * .42)], w, .018, 'smoke', 5, up=(0, 0, 1), belly=.35, c0=.7).bindf(tailw))
# smoke plume of hair between the horns, shoulder wisps
for (a, b, c, d), w in ((((0, .055, 1.985), (0, .150, 2.050), (.025, .240, 2.045), (.0, .335, 2.120)), .040), (((.025, .070, 1.955), (.050, .165, 1.965), (.035, .255, 1.915), (.075, .345, 1.950)), .032), (((-.025, .070, 1.945), (-.060, .150, 1.930), (-.050, .235, 1.865), (-.095, .315, 1.870)), .030)): add(lock([a, b, c, d], w, .020, 'smoke', 6, up=(0, -.3, 1), belly=.3, c0=.65), 'head')
for sx in (1, -1): add(lock([(sx * .235, .055, 1.735), (sx * .300, .125, 1.800), (sx * .375, .150, 1.800), (sx * .440, .180, 1.865)], .034, .018, 'smoke', 5, up=(0, 0, 1), belly=.3, c0=.65), 'armL' if sx > 0 else 'armR')
# glow: chest sigil, arm lines, spiral groove in the tail
def cr(pts, w, n=8, seed=0, jit=.0, taper=(0, 0)): P.append(ribbon(body, bv, pts, w, n=n, jit=jit, seed=seed, off=.0025, taper=taper))
cr([(0, -.12, 1.555), (.0, -.12, 1.45), (0, -.10, 1.33), (0, -.09, 1.285)], .017, 7, 1, taper=(.6, 0)); 
for sx in (1, -1):
    cr([(sx * .012, -.12, 1.560), (sx * .070, -.12, 1.565), (sx * .130, -.09, 1.605), (sx * .150, -.06, 1.655)], .013, 8, 2, .003 if sx > 0 else .005, (.8, 0)); cr([(sx * .010, -.11, 1.50), (sx * .06, -.09, 1.475), (sx * .095, -.05, 1.49)], .010, 6, 3, .003, (.8, 0)); cr([(sx * .008, -.10, 1.42), (sx * .045, -.085, 1.395), (sx * .075, -.05, 1.40)], .009, 5, 4, .003, (.8, 0))
    cr([(sx * .265, -.045, 1.68), (sx * .315, -.02, 1.58), (sx * .375, .02, 1.48)], .013, 7, 5 + sx, .005); cr([(sx * .455, .04, 1.42), (sx * .468, -.03, 1.375)], .010, 4, 6, .003)
    Q0 = [pt(.012, 0, .05), pt(.05, .0, .05), pt(.085, .010 * inw, .05)]; cr([q * A(sx, 1, 1) for q in Q0], .010, 5, 7, 0, (.5, .3))
g = lambda V: lerp(A(.60, .56, .74), A(1., 1., 1.), smooth(.2, 1.9, V[:, 2])[:, None])
assemble('djinn', P, rig, ao_dist=.20, grad=g)
# ---------------------------------------------------------------- animation
S2 = 2 * math.pi
def tail(w, amp=1., d=None, back=0.):
    d = d if d is not None else {}
    for i in range(4): k = (i + 1); d['tail%d' % k] = (back + amp * (3 + 2.6 * i) * math.sin(w - .9 * i - .4), amp * (4 + 3.2 * i) * math.sin(w - .9 * i + 1.1), amp * 8 * math.sin(w - .8 * i))
    return d
def idle(t):
    w = S2 * t / 2; f = lambda x, k=1: math.sin(k * w - x)
    return tail(w, 1., {'hips.loc': (.018 * f(1.2), .010 * f(.4), .045 * f(0)), 'hips': (3 + 2 * f(.5), 1.5 * f(1.2), 3 * f(1.2)), 'spine': (-2 + 2 * f(.8), 0, 0), 'chest': (-3 + 2.5 * f(1.1), 0, -3 * f(1.4)), 'neck': (3 - 1.5 * f(1.2), 0, 0), 'head': (3 - 2 * f(1.6), 2 * f(1.0), -3 * f(1.9)),
     'armL': (4 + 4 * f(1.0), -5 - 3 * f(.6), 4 * f(1.2)), 'armR': (-2 + 4 * f(1.5), 5 + 3 * f(.9), 4 * f(1.7)), 'foreL': (-10 + 6 * f(1.6), 0, 5 * f(1.1)), 'foreR': (-18 + 6 * f(2.0), 0, 5 * f(1.6)), 'handL': (-6 + 8 * f(2.1), 14, 0), 'handR': (-10 + 8 * f(2.5), -16, 0),
     'fingL_1': (6 + 9 * f(2.5), 0, 0), 'fingR_1': (6 + 9 * f(2.9), 0, 0), 'fingL_2': (8 + 9 * f(3.0), 0, 0), 'fingR_2': (8 + 9 * f(3.4), 0, 0)})
rig.bake('idle', 2.0, idle); REST = idle(0); DF = rest_channels(rig, REST)
def tl_(b1, b2, b3, b4): return {'tail1': (b1, 0, 0), 'tail2': (b2, 0, 0), 'tail3': (b3, 0, 0), 'tail4': (b4, 0, 0)}
sL = lambda d: {**{c: v for c, v in sym({c: v for c, v in d.items() if not c.startswith('tail')}).items()}, **{c: v for c, v in d.items() if c.startswith('tail')}}
rig.bake('cast', .9, action(rig, REST, DF, [(tm, sL(d)) for tm, d in [
 (.20, {'hips.loc': (0, .06, -.02), 'hips': (-4, 0, 0), 'spine': (-6, 0, 0), 'chest': (-8, 0, 0), 'head': (8, 0, 0), 'foreL.ik': (.17, -.36, 1.50), 'foreL.pole': (1, .3, -.4), 'handL.abs': (-14, 78, 16), 'fingL_1': (18, 0, 0), 'fingL_2': (22, 0, 0), **tl_(10, 8, 6, 6)}),
 (.38, {'hips.loc': (0, .12, .03), 'hips': (-9, 0, 0), 'spine': (-12, 0, 0), 'chest': (-13, 0, 0), 'neck': (4, 0, 0), 'head': (12, 0, 0), 'foreL.ik': (.115, -.17, 1.60), 'foreL.pole': (1, .4, -.3), 'handL.abs': (-34, 84, 22), 'fingL_1': (28, 0, 0), 'fingL_2': (34, 0, 0), **tl_(-6, -10, -12, -14)}),
 (.50, {'hips.loc': (0, -.16, .05), 'hips': (16, 0, 0), 'spine': (14, 0, 0), 'chest': (12, 0, 0), 'neck': (-14, 0, 0), 'head': (-18, 0, 0), 'foreL.ik': (.17, -1.08, 1.60), 'foreL.pole': (1, .1, -.4), 'handL.abs': (-74, 10, 0), 'fingL_1': (-24, 0, 0), 'fingL_2': (-10, 0, 0), **tl_(22, 20, 18, 16)}),
 (.60, {'hips.loc': (0, -.15, .03), 'hips': (15, 0, 0), 'spine': (13, 0, 0), 'chest': (12, 0, 0), 'neck': (-12, 0, 0), 'head': (-16, 0, 0), 'foreL.ik': (.23, -1.00, 1.52), 'foreL.pole': (1, .1, -.4), 'handL.abs': (-66, -4, -6), 'fingL_1': (-14, 0, 0), 'fingL_2': (-6, 0, 0), **tl_(26, 26, 28, 30)}),
 (.76, {'hips.loc': (0, -.02, .0), 'hips': (4, 0, 0), 'spine': (0, 0, 0), 'chest': (-1, 0, 0), 'head': (2, 0, 0), 'foreL.ik': (.42, -.34, 1.30), 'handL.abs': (-20, 6, 0), **tl_(6, 10, 16, 20)})]], .9, {'fing': .015, 'tail': .02}, mirror=False))
rig.bake('hit', .25, action(rig, REST, DF, [(.06, {'hips.loc': (.03, .14, .0), 'hips': (-10, 5, 6), 'spine': (-10, 0, 8), 'chest': (-16, 5, 14), 'neck': (-8, 0, 8), 'head': (-22, 10, 14), 'armL': (-14, -26, 0), 'armR': (-20, 30, 0), 'foreL': (-26, 0, 0), 'foreR': (-34, 0, 0), 'fingL_1': (-22, 0, 0), 'fingR_1': (-22, 0, 0), **tl_(-14, -12, -10, -8)}),
 (.14, {'hips.loc': (.015, .08, -.01), 'spine': (2, 0, 3), 'chest': (4, 1, 4), 'head': (6, 3, 4), **tl_(10, 12, 14, 16)})], .25, mirror=False))
export('djinn.glb')
