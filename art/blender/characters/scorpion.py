"""Чаян: скорпион в панцире. Все части жёстко привязаны к костям, как у настоящего членистоногого."""
import os, sys; HERE_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE_)
import lib; from lib import *
lib.OUT = os.path.normpath(HERE_ + '/../../../apps/client/public/models').replace('\\', '/') + '/'
reset()
TP = [(0, .60, .47), (0, .90, .60), (0, 1.06, .87), (0, 1.00, 1.17), (0, .76, 1.36), (0, .45, 1.39), (0, .13, 1.17)]      # суставы хвоста
TB = ['t1', 't2', 't3', 't4', 't5', 'sting']; TR = [.158, .146, .134, .124, .116]
LEG = [((.25, -.36, .42), (.66, -.50, .74), (.90, -.80, .0)), ((.28, -.18, .42), (.74, -.26, .82), (1.04, -.36, .0)), ((.28, .02, .42), (.74, .10, .84), (1.05, .24, .0)), ((.25, .20, .42), (.66, .42, .86), (.92, .80, .0))]
ARM = [(.17, -.52, .42), (.46, -.80, .46), (.57, -1.02, .57), (.49, -1.30, .58), (.30, -1.62, .54)]
bones = [('root', None, (0, .1, 0), (0, .1, .25)), ('body', 'root', (0, .12, .42), (0, -.45, .42)), ('hind', 'body', (0, .12, .42), (0, .60, .47))]
for i, b in enumerate(TB): bones.append((b, 'hind' if i == 0 else TB[i - 1], TP[i], TP[i + 1]))
for i, (a, b) in enumerate((('armL', 'body'), ('foreL', 'armL'), ('clawL', 'foreL'), ('pinL', 'clawL'))): bones.append((a, b, ARM[i], ARM[i + 1], True))
for i, (a, b, c) in enumerate(LEG): bones += [('leg%dL' % (i + 1), 'body', a, b, True), ('shin%dL' % (i + 1), 'leg%dL' % (i + 1), b, c, True)]
rig = Rig(bones)
mat('body', (.085, .078, .115), .42); mat('glow', (.9, .02, .05), .5, emit=hexc('#ff3355'), strength=4); mat('trim', hexc('#d8a044'), .35, .8); mat('horn', hexc('#5a4a44'), .45)
P = []
def add(p, sy=False, glow=False):
    if glow or p.mat == 'glow': p.ao = p.occ = False
    P.append(p)
    if sy: P.append(p.mirrored())
    return p
# сечение щита: килем вверх, брюхо плоское
def sect(n=18, keel=1.10, flat=-.55):
    o = []
    for j in range(n):
        a = 2 * math.pi * j / n; c, s = math.cos(a), math.sin(a); o.append((keel if j == 0 else max(c, flat), s * (1 + .10 * max(0, .5 - abs(c)))))
    return o
SC = sect()
def plate(y0, y1, z0, z1, rz, rx, bone, k0=.80, m='body', prof=SC):
    """щит: спереди уже, задний край нависает над следующим"""
    t = [0, .30, .75, .93, 1.]; k = [k0, .97, 1.0, 1.05, .90]
    return sweep([(0, lerp(y0, y1, u), lerp(z0, z1, u)) for u in t], [(rz * q, rx * q) for q in k], len(prof), m, prof=prof, sharp=32).bind(bone)
def band(y, z, rz, rx, w, bone, m, prof=SC):
    return sweep([(0, y - w / 2, z), (0, y - w / 4, z), (0, y + w / 4, z), (0, y + w / 2, z)], [(rz * .94, rx * .94), (rz, rx), (rz, rx), (rz * .94, rx * .94)], len(prof), m, prof=prof, sharp=40).bind(bone)
# головогрудь
hd = add(sweep([(0, y, z) for y, z in ((-.70, .40), (-.66, .41), (-.51, .425), (-.30, .435), (-.14, .44), (-.10, .44))], [(.055, .12), (.105, .20), (.165, .285), (.212, .355), (.222, .378), (.195, .34)], 18, 'body', prof=SC, sharp=32).bind('body'))
# брюшные щиты
AB = [(-.12, .05, .222, .378), (.03, .19, .230, .390), (.17, .33, .218, .366), (.31, .46, .192, .312), (.44, .60, .160, .238)]
for i, (a, b, rz, rx) in enumerate(AB):
    bn = 'body' if i < 1 else 'hind'; z = .44 + .008 * i; add(plate(a, b, z, z + .006, rz, rx, bn)); add(band(b + .004, z, rz * .86, rx * .86, .030, bn, 'glow'))
    if i in (1, 3): add(band(b - .028, z + .004, rz * 1.065, rx * 1.065, .034, bn, 'trim'))
    for sx in (1, -1): add(shard((sx * rx * .92, lerp(a, b, .65), z + .03), (sx, .75, .10), .15 - .012 * i, .045, .020, 'body', up=(0, 0, 1)).bind(bn))
    add(shard((0, lerp(a, b, .45), z + rz * 1.02), (0, .95, .62), .15 - .01 * i, .018, .040, 'body', up=(1, 0, 0)).bind(bn))
# золотая накладка на щите: ромб в ромбе
def lozenge(y, L, W, h, m, th=.012):
    bv = hd.bvh(); V = []; F = []
    for q in ((0, -L), (W, 0), (0, L), (-W, 0)):
        for k, o in ((1, .002), (.93, th), (.60, th), (.56, .002)):
            hit = bv.ray_cast(Vector((q[0] * k, y + q[1] * k, 2)), Vector((0, 0, -1))); V.append((q[0] * k, y + q[1] * k, hit[0].z + o + h))
    for i in range(4):
        for k in range(3): a = i * 4 + k; b = ((i + 1) % 4) * 4 + k; F.append((a, b, b + 1, a + 1))
    p = Part(V, F, m, sharp=30); n = np.cross(p.V[F[1][1]] - p.V[F[1][0]], p.V[F[1][2]] - p.V[F[1][0]])
    if n[2] < 0: p.F = [f[::-1] for f in p.F]
    return p.bind('body')
add(lozenge(-.30, .19, .145, .0, 'trim')); add(lozenge(-.30, .075, .058, .004, 'glow'))
bvh = hd.bvh()
def cr(pts, w, n, seed, sy=True): add(ribbon(hd, bvh, pts, w, n=n, jit=.010, seed=seed, off=.004), sy)
cr([(.12, -.51, .62), (.21, -.38, .66), (.25, -.24, .66), (.22, -.13, .68)], .027, 9, 1); cr([(.22, -.28, .6), (.33, -.24, .54), (.36, -.18, .47)], .018, 6, 2)
# глаза, хелицеры, надбровья
for x, y, z, r in ((.050, -.570, .590, .032), (.108, -.640, .490, .024), (.155, -.600, .485, .019)): add(sweep([(x, y + r, z), (x, y, z), (x, y - r * .8, z), (x, y - r * 1.2, z)], [r * .7, r, r * .7, .001], 7, 'glow').bind('body'), True)
add(shard((.04, -.50, .612), (.20, -.95, .22), .15, .030, .020, 'body', up=(0, 0, 1)).bind('body'), True); add(shard((.14, -.46, .575), (.62, -.70, .25), .16, .034, .018, 'body', up=(0, 0, 1)).bind('body'), True)
add(horn([(.055, -.64, .37), (.075, -.75, .35), (.035, -.83, .30)], .040, 'horn', sides=6, n=5).bind('body'), True)
# хвост
def tube(a, b, r, ks, sides, m, bone, up=(1, 0, 0), sharp=34, flat=1.):
    a, b = A(*a), A(*b); t = [k for k, _ in ks]; R = np.array([(r * q * flat, r * q) for _, q in ks]); return sweep([a + (b - a) * u for u in t], R, sides, m, up=up, sharp=sharp).bind(bone)
BEAD = [(.03, .62), (.14, .92), (.42, 1.0), (.74, 1.12), (.90, 1.08), (.96, .74)]
for i in range(5):
    a, b = A(*TP[i]), A(*TP[i + 1]); r = TR[i]; d = unit(b - a); up = np.cross(A(1, 0, 0), d); out = up if up @ (a + b - A(0, 1.0, 1.7)) > 0 else -up
    add(tube(a, b, r, BEAD, 10, 'body', TB[i])); add(tube(a - d * .035, a + d * .035, r * .80, [(0, .9), (.3, 1), (.7, 1), (1, .9)], 10, 'glow', TB[i]))
    if i in (1, 3): add(tube(a, b, r * 1.19, [(.70, .95), (.73, 1.), (.84, 1.), (.87, .95)], 10, 'trim', TB[i]))
    for sx in (1, -1): add(shard(a + (b - a) * .55 + out * r * .8 + A(sx * r * .55, 0, 0), unit(out * .75 + d * .75 + A(sx * .35, 0, 0)), .15, .022, .034, 'body', up=(1, 0, 0)).bind(TB[i]))
a, b = A(*TP[5]), A(*TP[6]); d = unit(b - a); add(tube(a, a + d * .25, .150, [(0, .45), (.15, .80), (.45, 1.0), (.75, .86), (1, .42)], 12, 'body', 'sting', sharp=40)); add(tube(a + d * .055, a + d * .19, .157, [(0, .92), (.2, 1.), (.32, 1.), (.4, .9)], 12, 'trim', 'sting'))
add(horn([a + d * .17, a + d * .30 + A(0, -.03, .01), a + d * .43 + A(0, -.035, -.05), a + d * .52 + A(0, .0, -.13)], .078, 'glow', sides=8, n=9, pw=.7).bind('sting')); add(horn([a + d * .15 + A(0, .05, -.03), a + d * .27 + A(0, .06, -.05), a + d * .34 + A(0, .06, -.10)], .026, 'horn', sides=6, n=4).bind('sting'))
# клешни
J = [(0, .55), (.12, .85), (.5, 1.0), (.86, 1.1), (.97, .7)]
add(tube(ARM[0], ARM[1], .090, J, 8, 'body', 'armL', up=(0, 0, 1)), True); add(tube(ARM[1], ARM[2], .104, J, 8, 'body', 'foreL', up=(0, 0, 1)), True); add(tube(A(*ARM[1]) + A(-.01, .02, -.01), A(*ARM[1]) + A(.02, -.03, .01), .080, [(0, .9), (.5, 1), (1, .9)], 8, 'glow', 'foreL'), True)
add(shard(A(*ARM[1]) + A(.05, .02, .05), (.75, .45, .55), .17, .036, .022, 'body').bind('foreL'), True); add(shard(A(*ARM[2]) + A(.05, .03, .06), (.70, .60, .55), .15, .034, .020, 'body').bind('foreL'), True)
CS = lambda q: tuple(A(.57, -1.0, .57) + (A(*q) - A(.57, -1.0, .57)) * 1.22); PM = [CS(q) for q in ((.57, -1.00, .57), (.585, -1.07, .575), (.575, -1.17, .585), (.545, -1.28, .585), (.515, -1.37, .575))]; pm = add(sweep(PM, [(.065, .065), (.140, .140), (.182, .196), (.170, .190), (.086, .108)], 12, 'body', up=(0, 0, 1), sharp=36).bind('clawL'), True)
add(tube(PM[0], A(*PM[1]) + A(0, -.03, .005), .138, [(.05, .60), (.18, .72), (.52, .97), (.62, .98)], 12, 'trim', 'clawL', up=(0, 0, 1)), True)
F1 = [CS(q) for q in ((.605, -1.30, .575), (.645, -1.45, .58), (.600, -1.62, .565), (.480, -1.76, .54))]; F2 = [CS(q) for q in ((.465, -1.31, .575), (.405, -1.42, .58), (.385, -1.55, .565), (.425, -1.69, .545))]
add(horn(F1, .108, 'horn', sides=8, n=9, flat=.72, pw=.62).bind('clawL'), True); add(horn(F2, .094, 'horn', sides=8, n=9, flat=.72, pw=.62).bind('pinL'), True)
for k, (F, b, s) in enumerate(((F1, 'clawL', -1), (F2, 'pinL', 1))):
    Q = catmull(F, 9)
    for q in (3, 4, 5, 6): add(spike(Q[q] + A(s * .038, 0, 0), (s, -.25, 0), .066, .022, 'horn', sides=4, n=2).bind(b), True)
pb = pm.bvh()
def cp(pts, w, n, seed): add(ribbon(pm, pb, pts, w, n=n, jit=.008, seed=seed, off=.004), True)
cp([(.60, -1.12, .85), (.60, -1.24, .88), (.56, -1.36, .85), (.53, -1.44, .7)], .038, 8, 4); cp([(.59, -1.23, .88), (.70, -1.27, .78), (.80, -1.29, .62)], .025, 6, 5); cp([(.80, -1.12, .55), (.82, -1.24, .52), (.76, -1.38, .54)], .027, 6, 6)
# ноги
for i, (a, b, c) in enumerate(LEG):
    n = str(i + 1); a, b, c = A(*a), A(*b), A(*c); add(tube(a, b, .072, [(0, .7), (.15, 1.05), (.55, .85), (.88, 1.05), (.98, .7)], 7, 'body', 'leg%sL' % n, up=(0, 0, 1)), True)
    m = lerp(b, c, .5) + A(.045, 0, .03); add(sweep([b + (0, 0, .015), lerp(b, m, .3), m, lerp(m, c, .55), c], [.052, .068, .052, .034, .005], 7, 'body', up=(0, 1, 0), sharp=36).bind('shin%sL' % n), True)
    add(tube(lerp(a, b, .955), lerp(b, c, .05), .050, [(0, .9), (.5, 1.1), (1, .9)], 7, 'glow', 'shin%sL' % n, up=(0, 1, 0)), True); add(shard(b + A(0, 0, .02), (.55, 0, .85), .15, .030, .018, 'body', up=(0, 1, 0)).bind('leg%sL' % n), True)
    if i in (1, 2): add(tube(lerp(a, b, .62), lerp(a, b, .74), .077, [(0, .95), (.2, 1), (.8, 1), (1, .95)], 7, 'trim', 'leg%sL' % n, up=(0, 0, 1)), True)
g = lambda V: (lerp(A(.70, .66, .78), A(1.05, 1.02, 1.02), smooth(.1, 1.1, V[:, 2])[:, None]))
assemble('scorpion', P, rig, ao_dist=.28, grad=g)

# ---------------------------------------------------------------- движения
S2 = 2 * math.pi; R0 = [math.degrees(math.atan2(TP[i + 1][2] - TP[i][2], TP[i + 1][1] - TP[i][1])) % 360 for i in range(6)]
def tail(des, side=0., roll=0.):
    """des: углы звеньев от «назад» через «вверх» к «вперёд»"""
    o = {}; pr = 0
    for i, b in enumerate(TB): d = des[i] - R0[i]; o[b] = (d - pr, roll, side); pr = d
    return o
FT = [c for _, _, c in LEG]
def feet(fn=None):
    o = {}
    for i, f in enumerate(FT):
        for s, n in ((1, 'L'), (-1, 'R')): q = fn(i, s) if fn else (0, 0, 0); o['shin%d%s.ik' % (i + 1, n)] = (s * f[0] + q[0], f[1] + q[1], max(0, f[2] + q[2]))
    return o
def idle(t):
    w = S2 * t / 1.6; b = math.sin(w); p = feet(lambda i, s: (0, 0, .07 * math.exp(-((t - (.45 if i == 0 else 1.1)) / .07) ** 2) * (1 if (i == 0 and s > 0) or (i == 2 and s < 0) else 0)))
    p.update(tail([R0[i] + 5 * math.sin(w - .5 * i) for i in range(6)], 3.2 * math.sin(w - .8))); p.update({'body.loc': (0, 0, .022 * b), 'body': (1.5 * b, 0, 0), 'hind': (-2 * b, 0, 0),
     'armL': (4 * b, 0, 5 * math.sin(w - .6)), 'armR': (4 * math.sin(w - .3), 0, -5 * math.sin(w - 1)), 'clawL': (3 * b, 0, 4 * math.sin(w)), 'clawR': (-3 * b, 0, -4 * math.sin(w - .5)), 'pinL': (0, 0, -9 - 9 * math.sin(2 * w)), 'pinR': (0, 0, 9 + 9 * math.sin(2 * w + 1.3))})
    return p
rig.bake('idle', 1.6, idle)
D = .4
def run(t):
    w = S2 * t / D
    def f(i, s):
        ph = (t / D + (0 if (i + (s > 0)) % 2 else .5) + .06 * i) % 1
        if ph < .5: u = ph / .5; return (0, lerp(-.19, .19, u), 0)
        u = (ph - .5) / .5; return (s * .05 * math.sin(math.pi * u), lerp(.19, -.19, u * u * (3 - 2 * u)), .20 * math.sin(math.pi * u))
    p = feet(f); p.update(tail([R0[i] - 6 + 4 * math.sin(2 * w - .6 * i) for i in range(6)], 3 * math.sin(w - .5))); p.update({'body.loc': (.015 * math.sin(w), 0, -.03 + .022 * math.sin(2 * w)), 'body': (3 + 1.5 * math.sin(2 * w), 2.5 * math.sin(w), 3 * math.sin(w)), 'hind': (0, 0, -4 * math.sin(w)),
     'armL': (8 + 4 * math.sin(w), 0, 10), 'armR': (8 - 4 * math.sin(w), 0, -10), 'pinL': (0, 0, -16), 'pinR': (0, 0, 16)}); return p
rig.bake('run', D, run)
REST = idle(0); DF = rest_channels(rig, REST)
def K(keys, dur, hold=False): return action(rig, REST, DF, keys, dur, None, hold)
def leg(dx=0, dy=0): return {'shin%dL.ik' % (i + 1): (f[0] + dx, f[1] + dy, f[2]) for i, f in enumerate(FT)}
rig.bake('sting', .9, K([
 (.16, {'body.loc': (0, .16, .02), 'body': (-9, 0, 0), 'hind': (4, 0, 0), **tail([8, 40, 78, 112, 142, 172]), 'armL': (-14, 0, 26), 'clawL': (-6, 0, 16), 'pinL': (0, 0, -30)}),
 (.40, {'body.loc': (0, .20, .05), 'body': (-12, 0, 0), 'hind': (5, 0, 0), **tail([4, 34, 70, 102, 130, 158]), 'armL': (-18, 0, 30), 'clawL': (-8, 0, 18), 'pinL': (0, 0, -34)}),
 (.475, {'body.loc': (0, -.42, -.05), 'body': (8, 0, 0), 'hind': (-4, 0, 0), **tail([84, 124, 156, 174, 186, 204]), 'armL': (0, 0, 14), 'clawL': (4, 0, -8), 'pinL': (0, 0, 4)}),
 (.575, {'body.loc': (0, -.46, -.08), 'body': (11, 0, 0), 'hind': (-4, 0, 0), **tail([92, 132, 164, 186, 202, 222]), 'armL': (0, 0, 16), 'clawL': (4, 0, -8), 'pinL': (0, 0, 6)}),
 (.725, {'body.loc': (0, -.12, -.04), 'body': (4, 0, 0), **tail([50, 88, 126, 160, 188, 218]), 'armL': (4, 0, 4), 'pinL': (0, 0, -6)})], .9))
rig.bake('dig', .5, K([(.10, {'body.loc': (0, .08, .06), 'body': (-12, 0, 0), **tail([10, 46, 86, 124, 156, 190]), 'armL': (-24, 0, 14), 'clawL': (-10, 0, 0), 'pinL': (0, 0, -24)}), (.25, {'body.loc': (0, -.06, -.08), 'body': (22, 0, 0), 'hind': (8, 0, 0), **tail([40, 80, 120, 160, 195, 232]), 'armL': (34, 0, -8), 'clawL': (26, 0, 0), 'pinL': (0, 0, 0), **leg(-.10)}),
 (.375, {'body.loc': (0, -.06, -.04), 'body': (20, 6, 8), 'armL': (-6, 0, 16), 'clawL': (-4, 0, 0), **leg(-.16)}), (.5, {'body.loc': (0, -.06, -.12), 'body': (26, 0, 0), 'hind': (8, 0, 0), 'armL': (34, 0, -8), 'clawL': (26, 0, 0), **leg(-.2)})], .5, True))
rig.bake('hit', .25, K([(.05, {'body.loc': (.03, .14, .05), 'body': (-14, 8, 6), **tail([18, 52, 92, 130, 162, 200], 8), 'armL': (-16, 0, 20), 'armR': (-20, 0, -12), 'pinL': (0, 0, -30)}), (.125, {'body.loc': (.02, .10, -.03), 'body': (4, -4, 3), 'armL': (-4, 0, 8)})], .25))
def daze(t):
    w = S2 * t / 1.; b = math.sin(w); p = feet(lambda i, s: (s * .10, 0, 0)); p.update(tail([16 + 3 * b, 42, 74 + 4 * b, 112, 156 + 6 * b, 206], 9 * math.sin(w - .6))); p.update({'body.loc': (.03 * math.sin(w), 0, -.17 + .012 * b), 'body': (7 + 2 * b, 5 * math.sin(w), 4 * math.sin(w)), 'armL': (20, 0, 14 + 4 * b), 'armR': (22, 0, -14 + 4 * b), 'clawL': (8, 0, 4), 'clawR': (8, 0, -4), 'pinL': (0, 0, -26), 'pinR': (0, 0, 26)}); return p
rig.bake('daze', 1., daze)
export('scorpion.glb')
