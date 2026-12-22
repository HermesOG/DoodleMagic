import sys; sys.path.insert(0, 'D:/Claude Code/MagicGG/art/blender/characters')
from lib import *; from mathutils import Euler
reset()
def rot(x=0, y=0, z=0): return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix()
SH = (.80, .02, 2.58); EB = (1.14, .14, 1.80); WR = (1.12, -.24, 1.08); KN = (1.09, -.34, .84); HP = (.30, .12, 1.26); KE = (.47, -.12, .72); AN = (.47, .10, .17)
rig = Rig([('root', None, (0, .1, 0), (0, .1, .4)), ('hips', 'root', (0, .12, 1.28), (0, .12, 1.55)), ('spine', 'hips', (0, .12, 1.55), (0, .08, 1.98)), ('belly', 'spine', (0, .0, 1.70), (0, -.42, 1.70)),
 ('chest', 'spine', (0, .08, 1.98), (0, -.05, 2.62)), ('neck', 'chest', (0, -.10, 2.66), (0, -.46, 2.78)), ('head', 'neck', (0, -.46, 2.78), (0, -.98, 2.76)), ('jaw', 'head', (0, -.60, 2.66), (0, -.96, 2.52)),
 ('armL', 'chest', SH, EB, True), ('foreL', 'armL', EB, WR, True), ('handL', 'foreL', WR, KN, True), ('fingL_1', 'handL', KN, (1.08, -.42, .64), True), ('fingL_2', 'fingL_1', (1.08, -.42, .64), (1.05, -.32, .50), True),
 ('thumbL', 'handL', (.98, -.34, .98), (.90, -.50, .78), True), ('gripL', 'handL', (1.03, -.42, .78), (.95, -.55, .74), True),
 ('legL', 'hips', HP, KE, True), ('shinL', 'legL', KE, AN, True), ('footL', 'shinL', AN, (.47, -.26, .06), True), ('toeL', 'footL', (.47, -.26, .06), (.47, -.48, .05), True),
 ('clothF', 'hips', (0, -.28, 1.26), (0, -.34, .80)), ('clothB', 'hips', (0, .42, 1.26), (0, .50, .80))])
s = SDF((-1.55, -1.12, -.05), (1.55, .78, 3.25), .021)
s.ell((0, .10, 1.30), (.42, .32, .27), .05, 'hips')
s.ell((0, -.02, 1.68), (.47, .40, .38), .14, 'spine'); s.ell((0, -.12, 1.62), (.36, .34, .30), .10, 'belly')
s.ell((0, .04, 2.24), (.72, .47, .50), .16, 'chest'); s.cone((-.50, .10, 2.62), (.50, .10, 2.62), .30, .30, .14, 'chest'); s.ell((0, .22, 2.66), (.46, .30, .30), .12, 'chest')
s.ell((.31, -.36, 2.36), (.36, .17, .24), .07, 'chest', rot=rot(10, 0, 16), sym=True)
s.ell((.52, .24, 2.16), (.28, .22, .44), .08, 'chest', rot=rot(0, 14, 0), sym=True)                     # lats
s.ell((.87, .03, 2.56), (.32, .34, .36), .07, 'armL', rot=rot(0, -18, 0), sym=True)
s.limb([(.82, .02, 2.56), (1.02, .08, 2.20), EB], [.27, .225, .165], .05, 'armL', sym=True)
s.ell((1.00, -.06, 2.16), (.17, .17, .27), .05, 'armL', rot=rot(4, 22, 0), sym=True); s.ell((1.06, .24, 2.14), (.17, .16, .30), .05, 'armL', rot=rot(0, 20, 0), sym=True)
s.limb([EB, (1.19, .04, 1.52), WR], [.185, .285, .165], .05, 'foreL', sym=True); s.ell((1.05, -.08, 1.56), (.17, .19, .28), .05, 'foreL', rot=rot(-22, 0, 0), sym=True); s.cone((1.16, .26, 1.80), (1.18, .20, 1.58), .10, .13, .06, 'foreL', sym=True)
s.cone(WR, (1.09, -.33, .90), .150, .185, .05, 'handL', flat=((1, .1, 0), .72), sym=True)
FG = []
for i, (x, y) in enumerate(((1.02, -.52), (1.08, -.43), (1.11, -.32), (1.10, -.21))):
    r = (.078, .082, .078, .068)[i]; a = (x, y, .85); b = (x + .02, y - .03, .65); c = (x - .07, y + .02, .51); FG.append((a, b, c, r))
    s.limb([a, b, c], [r, r * .95, r * .74], .028, ['fingL_1', 'fingL_2'], sym=True, n=5); s.ell((x + .015, y, .86), (r * 1.12,) * 3, .03, 'handL', sym=True)
TH = [(1.00, -.36, .99), (.90, -.50, .87), (.89, -.60, .74)]; s.limb(TH, [.088, .082, .060], .035, 'thumbL', sym=True, n=5)
s.limb([HP, (.44, -.04, 1.0), KE], [.30, .275, .185], .07, 'legL', sym=True); s.ell((.50, -.18, 1.02), (.18, .17, .26), .05, 'legL', sym=True); s.ell(( .47, -.21, .73), (.13, .10, .13), .05, 'shinL', sym=True)
s.limb([KE, (.49, .08, .48), AN], [.18, .20, .115], .05, 'shinL', sym=True); s.ell((.50, .16, .50), (.14, .13, .21), .05, 'shinL', sym=True)
s.cone((.47, .13, .11), (.47, -.20, .11), .115, .150, .05, 'footL', sym=True)
TO = [(.35, -.36, .075), (.47, -.41, .075), (.59, -.36, .075)]
for t in TO: s.cone((.47 + (t[0] - .47) * .7, -.18, .10), t, .095, .078, .03, 'toeL', sym=True)
# neck + head sunk forward
s.limb([(0, .02, 2.62), (0, -.28, 2.74), (0, -.52, 2.80)], [.34, .27, .22], .10, ['neck', 'neck'])
s.ell((0, -.63, 2.87), (.205, .245, .20), .06, 'head'); s.ell((0, -.80, 2.76), (.165, .17, .115), .05, 'head')
s.cone((.03, -.885, 2.915), (.20, -.74, 2.965), .050, .056, .035, 'head', sym=True)                         # heavy brow
s.cone((.145, -.82, 2.78), (.19, -.62, 2.80), .055, .065, .04, 'head', sym=True)                              # cheekbones
s.cone((0, -.90, 2.89), (0, -.965, 2.795), .038, .058, .03, 'head'); s.ell((.052, -.945, 2.785), (.038, .042, .032), .02, 'head', sym=True)      # broad nose
s.ell((.100, -.865, 2.862), (.062, .06, .030), .02, None, 'sub', rot=rot(0, -20, 18), sym=True)
s.cone((0, -.45, 2.585), (0, -1.08, 2.60), .115, .115, .03, None, 'sub')                                        # mouth
s.cone((.20, -.60, 2.86), (.40, -.50, 2.93), .055, .012, .03, 'head', flat=((0, 1, .3), .45), sym=True)            # ears
# muscle cuts
def cut(a, b, r0, r1, k=.045, sy=True): s.cone(a, b, r0, r1, k, None, 'sub', sym=sy)
cut((0, -.60, 2.55), (0, -.50, 1.98), .050, .030, .06, False); cut((.06, -.56, 2.10), (.52, -.42, 2.14), .040, .035); cut((0, -.52, 1.94), (0, -.49, 1.50), .022, .016, .06, False)
cut((.03, -.50, 1.86), (.30, -.42, 1.90), .022, .018); cut((.03, -.52, 1.70), (.32, -.40, 1.73), .022, .018); cut((.44, -.30, 1.94), (.52, .02, 1.72), .030, .025)
cut((.62, -.38, 2.62), (.80, -.30, 2.22), .034, .024); cut((.86, -.24, 2.28), (1.08, -.12, 2.02), .018, .016); cut((1.18, .10, 2.32), (1.24, .16, 2.02), .024, .02); cut((0, .58, 2.7), (0, .46, 1.6), .045, .035, .08, False)
cut((1.08, -.26, 1.72), (1.02, -.34, 1.32), .020, .014); cut((.36, -.30, 1.18), (.42, -.33, .86), .022, .016); cut((.10, .52, 2.44), (.62, .46, 2.30), .03, .03)
# chest crater for the core
CO = A(0, -.545, 2.23); s.ell(CO, (.150, .13, .165), .045, None, 'sub')
s.disp(lambda P: .010 * noise3(P, 1.6, 5) + .004 * noise3(P, 4.5, 8))
def det(P):
    d = .95 * (P[:, 1] < -.52) * (P[:, 2] > 2.58) * (np.abs(P[:, 0]) < .42); d = np.maximum(d, .35 * smooth(1.05, .85, P[:, 2]) * (np.abs(P[:, 0]) > .8)); return np.maximum(d, .3 * (np.abs(P[:, 0]) < .3) * (P[:, 1] < -.35) * (P[:, 2] > 2) * (P[:, 2] < 2.5))
body = s.mesh(2650, 'body', detail=det, rig=rig, kw=.055); body.facet = .38; bv = body.bvh()
j = SDF((-.32, -1.12, 2.36), (.32, -.38, 2.86), .012)
j.limb([(.165, -.58, 2.72), (.170, -.72, 2.615), (.115, -.90, 2.565), (0, -.965, 2.560)], [.062, .062, .062, .060], .03, 'jaw', sym=True); j.ell((0, -.76, 2.565), (.13, .20, .040), .04, 'jaw'); j.cone((0, -.92, 2.53), (0, -.985, 2.475), .050, .025, .04, 'jaw')
jaw = j.mesh(240, 'body', rig=rig); jaw.facet = .38; P = [body, jaw]
mat('body', (.095, .085, .115), .5); mat('glow', (.9, .02, .05), .5, emit=hexc('#ff3355'), strength=4); mat('trim', hexc('#d99a34'), .34, 1.0); mat('horn', hexc('#cbb79a'), .45); mat('cloth', hexc('#9a3040'), .85, double=True)
def add(p, b=None, mirror=False, glow=False):
    if b: p.bind(b)
    if glow: p.ao = False; p.occ = False
    P.append(p)
    if mirror: P.append(p.mirrored())
    return p
# horns: sweep out, up and forward, ringed
HC = ((.45, .38, .36), (1, .97, .92))
for sx in (1, -1):
    add(horn([(sx * .11, -.60, 3.00), (sx * .30, -.52, 3.10), (sx * .52, -.50, 3.20), (sx * .66, -.62, 3.36), (sx * .62, -.82, 3.50), (sx * .50, -.96, 3.545)], .105, 'horn', 7, 14, rings=.62, ringamp=.075, col=HC, pw=.75), 'head')
# small second pair, tusks, teeth
for sx in (1, -1):
    add(horn([(sx * .15, -.74, 2.985), (sx * .20, -.80, 3.07), (sx * .19, -.90, 3.13)], .032, 'horn', 5, 4, col=HC), 'head')
    add(horn([(sx * .115, -.935, 2.585), (sx * .165, -1.00, 2.70), (sx * .175, -.97, 2.83), (sx * .150, -.92, 2.90)], .040, 'horn', 6, 7, col=((.6, .5, .42), (1, 1, .95))), 'jaw')
    for x, y, z, L in ((.035, -.965, 2.60, .055), (.072, -.950, 2.60, .06), (.150, -.86, 2.615, .06), (.165, -.79, 2.63, .05)): add(spike((sx * x, y, z), (0, -.05, 1), L, .018, 'horn', sides=4, n=2), 'jaw')
    for x, y, z, L in ((.028, -.945, 2.715, .055), (.082, -.925, 2.712, .105), (.125, -.865, 2.712, .06), (.150, -.80, 2.715, .05)): add(spike((sx * x, y, z), (0, -.05, -1), L, .020, 'horn', sides=4, n=2), 'head')
    e = sweep([(sx * .042, -.895, 2.850), (sx * .080, -.890, 2.862), (sx * .118, -.868, 2.876), (sx * .150, -.835, 2.892)], np.array([.004, .020, .018, .003]), 6, 'glow'); add(e, 'head', glow=True)
m = SDF((-.3, -1.1, 2.4), (.3, -.4, 2.85), .018); m.ell((0, -.76, 2.655), (.125, .16, .055), .02, 'jaw'); mi = m.mesh(80, 'glow', rig=rig); add(mi, 'jaw', glow=True)
# core: faceted gem in the crater, ringed with shards
V, F = [], []
import bmesh
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1); cv = [A(*v.co) * A(.105, .075, .120) + A(0, -.475, 2.23) for v in bm.verts]; cf = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); add(Part(cv, cf, 'glow', sharp=10), 'chest', glow=True)
for i in range(9):
    a = i / 9 * 6.283 + .2; d = A(math.cos(a), 0, math.sin(a)); q = CO + d * A(.150, 0, .168); h = bv.find_nearest(Vector(q)); add(shard(np.array(h[0]) + A(0, .03, 0), d * .45 + A(0, -1, 0), .085 + .035 * ((i * 7) % 3), .036, .020, 'body', up=d), 'chest')
# claws
for a, b, c, r in FG: add(spike(A(*c) + A(.01, -.01, .02), unit(A(*c) - A(*b)) + A(-.1, .0, -.1), .135, r * .66, 'horn', sides=4, n=3, bend=(-.35, .1, 0)).tint(lambda V: A(.55, .48, .46)), 'fingL_2', True)
add(spike(TH[2], A(-.1, -.5, -1), .125, .046, 'horn', sides=5, n=3, bend=(.0, .3, 0)).tint(lambda V: A(.55, .48, .46)), 'thumbL', True)
for t in TO: add(spike(A(*t) + A(0, -.03, .01), ((t[0] - .47) * 1.4, -1, .05), .15, .055, 'horn', sides=4, n=2, bend=(0, 0, -.35)).tint(lambda V: A(.55, .48, .46)), 'toeL', True)
# back + shoulder horn plates (asymmetric)
for a, d, L, w, b in (((.90, .02, 2.90), (.45, .15, .9), .34, .085, 'armL'), ((1.08, .04, 2.78), (.85, .15, .6), .26, .075, 'armL'), ((.74, .16, 2.94), (.1, .45, .9), .24, .07, 'chest'),
                    ((-.92, .02, 2.90), (-.5, .2, .85), .28, .08, 'armR'), ((-.76, .20, 2.92), (-.1, .5, .85), .20, .065, 'chest'), ((-1.12, .06, 2.70), (-.95, .2, .35), .17, .06, 'armR'),
                    ((0, .30, 2.94), (0, .55, .85), .26, .08, 'chest'), ((0, .46, 2.74), (0, .8, .55), .27, .08, 'chest'), ((0, .52, 2.48), (0, .95, .3), .23, .07, 'chest'), ((0, .50, 2.20), (0, 1, .15), .18, .06, 'chest')):
    h = bv.find_nearest(Vector(a)); q = np.array(h[0]) - unit(d) * .05; add(spike(q, d, L, w, 'horn', sides=5, n=3, bend=(0, -.0, .22), pw=.85).tint(lambda V: A(.62, .56, .54)), b)
for sx in (1, -1): add(spike((sx * 1.15, .27, 1.82), (sx * .15, 1, .35), .24, .075, 'horn', sides=5, n=3, bend=(0, 0, .3)).tint(lambda V: A(.62, .56, .54)), 'foreL' if sx > 0 else 'foreR')
# gold
def ring(c, ax, hw, th, n, b, mirror=False, ref=(0, 1, 0), rm=.6, bev=.35):
    pr = [(-hw, -.012), (-hw, th * .75), (-hw * .72, th), (hw * .72, th), (hw, th * .75), (hw, -.012)]; p = fitted_ring(bv, c, ax, pr, n, 'trim', ref=ref, rmax=rm, sharp=32).bind(b); P.append(p); 
    if mirror: P.append(p.mirrored())
    return p
fa = unit(A(*WR) - A(1.19, .04, 1.52)); wc = lerp(A(1.19, .04, 1.52), A(*WR), .62)
ring(wc, fa, .115, .040, 16, 'foreL', True); 
def rim(c, ax, r_, n, b, mirror=True, ref=(0, 1, 0), rm=.6):
    p = fitted_ring(bv, c, ax, [(-r_, .02), (0, r_ * 2.1), (r_, .02)], n, 'trim', ref=ref, rmax=rm, sharp=60).bind(b); P.append(p)
    if mirror: P.append(p.mirrored())
rim(wc - fa * .118, fa, .028, 14, 'foreL'); rim(wc + fa * .118, fa, .028, 14, 'foreL')
ua = unit(A(1.12, .13, 1.85) - A(.95, .05, 2.30)); rim(lerp(A(1.02, .08, 2.20), A(*EB), .22), ua, .034, 14, 'armL'); rim(lerp(A(1.02, .08, 2.20), A(*EB), .42), ua, .024, 14, 'armL')
la = unit(A(*AN) - A(.49, .08, .48)); rim(lerp(A(.49, .08, .48), A(*AN), .72), la, .040, 14, 'shinL')
bp = ring((0, .08, 1.335), (0, 0, 1), .062, .045, 22, 'hips', rm=1.); rim((0, .08, 1.405), (0, 0, 1), .022, 20, 'hips', False, rm=1.); rim((0, .08, 1.265), (0, 0, 1), .022, 20, 'hips', False, rm=1.)
h = bv.ray_cast(Vector((0, 0, 1.33)), Vector((0, -1, 0)), 2); by = h[0][1]
def disc(c, ax, r, prof, n, mt, b, up=(0, 0, 1), glow=False):
    ax = unit(ax); u = unit(A(*up) - ax * (A(*up) @ ax)); v = np.cross(ax, u); V = []
    for rr, hh in prof: V += [A(*c) + ax * hh + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * r * rr for i in range(n)]
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n)] + [tuple((len(prof) - 1) * n + i for i in range(n))]; return add(fixwind(Part(V, F, mt, sharp=30)), b, glow=glow)
disc((0, by - .02, 1.335), (0, -1, 0), .150, [(1, 0), (1, .05), (.84, .075), (.70, .050), (.52, .050)], 14, 'trim', 'hips'); disc((0, by - .068, 1.335), (0, -1, 0), .078, [(1, 0), (.8, .03), (.35, .05)], 8, 'glow', 'hips', glow=True)
for i in range(8): a = i / 8 * 6.283; add(spike((.128 * math.cos(a), by - .06, 1.335 + .128 * math.sin(a)), (math.cos(a), -.2, math.sin(a)), .075, .030, 'trim', sides=4, n=1, sharp=20), 'hips')     # sun-like buckle
# loincloth: pleated skirt with a crisp lozenge pattern in vertex colour, longer front and back panels
NC = 36; NR = 5; dark = A(.16, .10, .22); lite = A(1, .93, .80); red = A(1, .62, .55); rad0 = []
for i in range(NC + 1):
    a = 2 * math.pi * i / NC; d = Vector((math.sin(a), -math.cos(a), 0)); h = bv.ray_cast(Vector((0, .08, 1.24)), d, 1.2); rad0.append(h[3] if h[0] else .42)
rad0 = np.array(rad0); rad0[-1] = rad0[0]; rad0 = np.minimum(rad0, .56)
def sk(i, k):
    a = 2 * math.pi * i / NC; t = k / NR; f = max(0, math.cos(a)) ** 10 + max(0, -math.cos(a)) ** 10; L = .34 + .30 * f + .035 * (1 if i % 3 == 0 else -.5) * (t > .99)
    r = rad0[i % NC] + .035 + (.16 - .05 * f) * t ** .8 + .020 * math.cos(math.pi * 2 * i / 3) * (.3 + t); return A(math.sin(a) * r, .08 - math.cos(a) * r, 1.29 - L * t)
V = []; F = []; C = []; W = {'hips': [], 'clothF': [], 'clothB': [], 'legL': [], 'legR': []}
for i in range(NC):
    for k in range(NR):
        q = [sk(i, k), sk(i + 1, k), sk(i + 1, k + 1), sk(i, k + 1)]; b = len(V); V += q; F += [(b, b + 3, b + 2, b + 1)]
        c = (dark, red, lite, red)[(k + abs(i % 6 - 3)) % 4]; C += [c] * 4
        for (ii, kk) in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)):
            a = 2 * math.pi * ii / NC; t = kk / NR; wf = max(0, math.cos(a)) ** 3 * t; wb = max(0, -math.cos(a)) ** 3 * t; wl = max(0, math.sin(a)) * t * .85; wr = max(0, -math.sin(a)) * t * .85
            wf *= .9; wb *= .9; W['clothF'].append(wf); W['clothB'].append(wb); W['legL'].append(wl); W['legR'].append(wr); W['hips'].append(max(0, 1 - wf - wb - wl - wr))
sk_ = Part(V, F, 'cloth', col=C); sk_.W = {k: np.array(v) for k, v in W.items()}; fixwind(sk_); sk_.N = vnormals(sk_.V, sk_.F); P.append(sk_)
if 0: inn = Part(sk_.V.copy() - sk_.N * .012, [f[::-1] for f in sk_.F], 'cloth', col=np.array(C) * .35, W={k: v.copy() for k, v in sk_.W.items()}); inn.occ = False; inn.N = -sk_.N; P.append(inn)
# cracks: radiate from the core, run down the arms and legs
def cr(pts, w, n=8, seed=0, jit=.03, taper=(0, 0)): P.append(ribbon(body, bv, pts, w, n=n, jit=jit, seed=seed, off=.008, taper=taper))
cr([(.12, -.55, 2.30), (.34, -.60, 2.44), (.60, -.45, 2.56), (.86, -.33, 2.70)], .070, 11, 1, .03, (1, 0)); cr([(-.12, -.55, 2.28), (-.30, -.60, 2.34), (-.52, -.5, 2.34), (-.72, -.32, 2.22), (-.76, -.05, 2.05)], .066, 11, 2, .03, (1, 0))
cr([(-.07, -.55, 2.38), (-.18, -.58, 2.52), (-.34, -.42, 2.68), (-.44, -.2, 2.86)], .055, 8, 3, .025, (1, 0)); cr([(.02, -.55, 2.06), (.07, -.52, 1.90), (.0, -.52, 1.72), (.10, -.48, 1.52)], .064, 9, 4, .028, (1, 0))
cr([(.11, -.52, 2.13), (.26, -.48, 1.98), (.42, -.36, 1.86)], .044, 7, 5, .02, (1, 0)); cr([(-.10, -.52, 2.12), (-.22, -.48, 1.96), (-.22, -.46, 1.78), (-.36, -.34, 1.64)], .046, 8, 6, .02, (1, 0))
cr([(.42, -.52, 2.44), (.46, -.52, 2.30), (.58, -.42, 2.2)], .034, 5, 7, .015, (.8, 0))
cr([(.98, -.24, 2.46), (1.14, -.14, 2.26), (1.20, -.0, 2.05)], .052, 7, 8, .025); cr([(-1.10, -.22, 2.56), (-1.20, -.08, 2.34), (-1.22, .06, 2.12)], .056, 7, 9, .025)
cr([(1.24, -.10, 1.74), (1.36, -.16, 1.56), (1.30, -.28, 1.42)], .058, 7, 10, .025); cr([(-1.28, -.05, 1.78), (-1.40, -.12, 1.60), (-1.36, -.22, 1.44)], .056, 7, 11, .025); cr([(-1.38, -.10, 1.62), (-1.28, -.26, 1.54), (-1.14, -.30, 1.50)], .040, 6, 12, .02, (.7, 0))
cr([(.56, -.30, 1.10), (.52, -.34, .92), (.56, -.30, .74)], .044, 6, 13, .02); cr([(-.42, -.34, 1.02), (-.54, -.30, .88), (-.50, -.30, .70), (-.56, -.12, .5)], .046, 7, 14, .02)
cr([(.18, .58, 2.62), (.30, .56, 2.40), (.22, .54, 2.12), (.32, .42, 1.86)], .056, 9, 15, .025); cr([(-.20, .58, 2.70), (-.36, .54, 2.48), (-.30, .54, 2.22)], .050, 7, 16, .025)
for p in P: p.V[:, 2] = np.maximum(p.V[:, 2], 0)
g = lambda V: lerp(A(.55, .52, .66), A(1., 1., 1.), smooth(.2, 2.7, V[:, 2])[:, None])
assemble('div', P, rig, ao_dist=.55, grad=g)

# ---------------------------------------------------------------- animation
S2 = 2 * math.pi
FT = {'shinL.ik': (.50, .04, .17), 'shinR.ik': (-.50, .16, .17), 'footL.abs': (0, 0, 4), 'footR.abs': (0, 0, -6)}
def idle(t):
    w = S2 * t / 2; b = math.sin(w); d = lambda x: math.sin(w - x); p = dict(FT)
    p.update({'hips.loc': (.015 * math.sin(w + 1), 0, -.06 + .025 * b), 'hips': (2, 0, 0), 'spine': (3 - 2.5 * b, 0, 0), 'belly.loc': (0, -.045 * d(-.4), .01 * b), 'chest': (4 - 5 * d(.25), 0, 1.5 * d(1)), 'neck': (2 + 3.5 * d(.5), 0, 0), 'head': (-4 + 2.5 * d(.9), 2 * d(1.4), 3 * d(2)), 'jaw': (7 - 6 * d(-.3), 0, 0),
      'armL.loc': (.012 * b, 0, .045 * d(.2)), 'armR.loc': (-.012 * b, 0, .045 * d(.35)), 'armL': (-6 + 3 * d(.8), -6 - 2.5 * b, 0), 'armR': (-2 + 3 * d(1.0), 6 + 2.5 * b, 0), 'foreL': (-12 + 4 * d(1.2), 0, 0), 'foreR': (-16 + 4 * d(1.4), 0, 0), 'handL': (4 * d(1.6), 0, 0), 'handR': (4 * d(1.8), 0, 0),
      'fingL_1': (6 * d(1.5), 0, 0), 'fingR_1': (6 * d(2.2), 0, 0), 'clothF': (-2 * d(.6), 0, 0), 'clothB': (2 * d(.9), 0, 0)})
    return p
rig.bake('idle', 2.0, idle)
REST = idle(0); DF = rest_channels(rig, REST); DF['gripL.loc'] = (0, 0, 0)
class Loop:
    def __init__(s, D, ch):
        s.D = D; s.ch = {}; s.K = Keys([], 3)
        for c, (off, k) in ch.items(): q = sorted([((p + off) % 1, np.array(v, float)) for p, v in k], key=lambda x: x[0]); s.ch[c] = [(p - 1, v) for p, v in q] + q + [(p + 1, v) for p, v in q]
    def __call__(s, t): p = (t / s.D) % 1; return {c: tuple(s.K.ev(k, p)) for c, k in s.ch.items()}
mxl = lambda k: [(p, (-v[0], v[1], v[2])) for p, v in k]; mxr = lambda k: [(p, (v[0], -v[1], -v[2])) for p, v in k]
foot = [(0, (.44, -.52, .19)), (.08, (.44, -.42, .17)), (.55, (.46, .46, .17)), (.66, (.46, .58, .34)), (.80, (.50, .10, .52)), (.93, (.46, -.46, .38))]
frot = [(0, (-16, 0, 4)), (.08, (0, 0, 4)), (.48, (4, 0, 4)), (.62, (42, 0, 4)), (.80, (22, 0, 4)), (.94, (-16, 0, 4))]
toe = [(0, (0, 0, 0)), (.45, (0, 0, 0)), (.60, (-34, 0, 0)), (.75, (0, 0, 0))]
armk = [(0, (34, -12, 0)), (.5, (-34, -10, 0)), (.25, (4, -8, 0)), (.75, (4, -12, 0))]; fork = [(0, (-10, 0, 0)), (.5, (-34, 0, 0)), (.25, (-22, 0, 0)), (.8, (-26, 0, 0))]
rig.bake('walk', 1.1, Loop(1.1, {'shinL.ik': (0, foot), 'shinR.ik': (.5, mxl(foot)), 'footL.abs': (0, frot), 'footR.abs': (.5, mxr(frot)), 'toeL': (0, toe), 'toeR': (.5, toe),
 'hips.loc': (0, [(.09, (.05, 0, -.20)), (.30, (.10, 0, -.05)), (.59, (-.05, 0, -.20)), (.80, (-.10, 0, -.05))]), 'hips': (0, [(.0, (7, 0, 9)), (.25, (5, 5, 0)), (.5, (7, 0, -9)), (.75, (5, -5, 0))]),
 'spine': (0, [(.0, (7, 0, -5)), (.12, (11, -3, -5)), (.25, (6, -4, 0)), (.5, (7, 0, 5)), (.62, (11, 3, 5)), (.75, (6, 4, 0))]), 'chest': (0, [(.03, (4, 0, -13)), (.15, (9, 0, -9)), (.28, (3, -3, 0)), (.53, (4, 0, 13)), (.65, (9, 0, 9)), (.78, (3, 3, 0))]),
 'neck': (0, [(.0, (-8, 0, 6)), (.14, (0, 0, 5)), (.3, (-9, 0, 0)), (.5, (-8, 0, -6)), (.64, (0, 0, -5)), (.8, (-9, 0, 0))]), 'head': (0, [(.0, (-6, 0, 5)), (.18, (4, 0, 3)), (.34, (-8, 0, 0)), (.5, (-6, 0, -5)), (.68, (4, 0, -3)), (.84, (-8, 0, 0))]),
 'jaw': (0, [(.0, (4, 0, 0)), (.16, (13, 0, 0)), (.4, (4, 0, 0)), (.66, (13, 0, 0)), (.9, (4, 0, 0))]), 'belly.loc': (0, [(.0, (0, 0, .02)), (.12, (0, -.02, -.05)), (.3, (0, 0, .03)), (.5, (0, 0, .02)), (.62, (0, -.02, -.05)), (.8, (0, 0, .03))]),
 'armL': (.03, armk), 'armR': (.53, mxr(armk)), 'foreL': (.08, fork), 'foreR': (.58, fork), 'handL': (.14, [(0, (8, 0, 0)), (.5, (-10, 0, 0))]), 'handR': (.64, [(0, (8, 0, 0)), (.5, (-10, 0, 0))]), 'armL.loc': (0, [(.12, (0, 0, -.05)), (.35, (0, 0, .04)), (.62, (0, 0, -.04)), (.85, (0, 0, .03))]), 'armR.loc': (0, [(.12, (0, 0, -.04)), (.35, (0, 0, .03)), (.62, (0, 0, -.05)), (.85, (0, 0, .04))]),
 'clothF': (0, [(.0, (-8, 0, 4)), (.2, (-26, 0, 0)), (.5, (-8, 0, -4)), (.7, (-26, 0, 0))]), 'clothB': (0, [(.1, (4, 0, 0)), (.35, (16, 0, 3)), (.6, (4, 0, 0)), (.85, (16, 0, -3))])}))
def act(name, dur, keys, lag=None): rig.bake(name, dur, action(rig, REST, DF, keys, dur, lag))
fist = {'fingL_1': (0, 62, 0), 'fingL_2': (0, 88, 0), 'thumbL': (-20, 30, 20)}
act('slam', 1.5, [
 (.18, {'hips.loc': (0, .10, -.26), 'hips': (14, 0, 0), 'spine': (14, 0, 0), 'chest': (16, 0, 0), 'neck': (-10, 0, 0), 'head': (-14, 0, 0), 'foreL.ik': (1.05, -.70, 1.30), 'foreL.pole': (.9, .5, -.2), 'handL.abs': (-20, 0, 0), 'jaw': (2, 0, 0), **fist}),
 (.50, {'hips.loc': (0, .06, .05), 'hips': (-8, 0, 0), 'spine': (-14, 0, 0), 'chest': (-20, 0, 0), 'neck': (-4, 0, 0), 'head': (4, 0, 0), 'belly.loc': (0, -.06, .02), 'foreL.ik': (.46, .06, 4.02), 'foreL.pole': (1, .1, -.1), 'handL.abs': (-190, 0, -20), 'jaw': (18, 0, 0), 'armL.loc': (-.05, 0, .16), 'clothF': (-10, 0, 0)}),
 (.76, {'hips.loc': (0, .12, .09), 'hips': (-11, 0, 0), 'spine': (-18, 0, 0), 'chest': (-25, 0, 0), 'neck': (-2, 0, 0), 'head': (6, 0, 0), 'belly.loc': (0, -.08, .03), 'foreL.ik': (.40, .34, 4.00), 'foreL.pole': (1, .1, -.1), 'handL.abs': (-212, 0, -20), 'jaw': (26, 0, 0), 'armL.loc': (-.05, 0, .18), 'shinL.ik': (.50, .02, .17)}),
 (.95, {'hips.loc': (0, -.30, -.42), 'hips': (25, 0, 0), 'spine': (20, 0, 0), 'chest': (21, 0, 0), 'neck': (-30, 0, 0), 'head': (-24, 0, 0), 'belly.loc': (0, .02, 0), 'foreL.ik': (.34, -1.95, .48), 'foreL.pole': (1, .2, .3), 'handL.abs': (-34, 0, -10), 'jaw': (34, 0, 0), 'armL.loc': (-.04, -.1, -.05), 'clothF': (-30, 0, 0), 'clothB': (30, 0, 0)}),
 (1.04, {'hips.loc': (0, -.28, -.47), 'hips': (27, 0, 0), 'spine': (23, 0, 0), 'chest': (24, 0, 0), 'neck': (-27, 0, 0), 'head': (-20, 0, 0), 'foreL.ik': (.42, -1.86, .42), 'handL.abs': (-30, 0, -10), 'jaw': (30, 0, 0), 'clothF': (-20, 0, 0), 'clothB': (10, 0, 0)}),
 (1.20, {'hips.loc': (0, -.16, -.32), 'hips': (24, 0, 0), 'spine': (20, 0, 0), 'chest': (20, 0, 0), 'neck': (-18, 0, 0), 'head': (-16, 0, 0), 'foreL.ik': (.72, -1.20, .66), 'handL.abs': (-20, 0, 0), 'jaw': (14, 0, 0)})], {'jaw': .01, 'cloth': .03, 'fing': 0})
rig.bake('throw', 1.3, action(rig, REST, DF, [
 (.26, {'hips.loc': (-.12, -.10, -.50), 'hips': (26, 0, -10), 'spine': (22, 0, -8), 'chest': (22, 14, -8), 'neck': (-26, 0, 8), 'head': (-22, 0, 8), 'foreR.ik': (-.86, -1.06, .60), 'foreR.pole': (-1, .3, .2), 'handR.abs': (-22, 0, 0), 'fingR_1': (0, 26, 0), 'fingR_2': (0, 10, 0), 'foreL.ik': (1.25, .10, 1.62), 'handL.abs': (10, -20, 0)}),
 (.38, {'hips.loc': (-.14, -.10, -.54), 'hips': (28, 0, -12), 'spine': (24, 0, -8), 'chest': (24, 16, -10), 'neck': (-26, 0, 8), 'head': (-22, 0, 8), 'jaw': (3, 0, 0), 'foreR.ik': (-.84, -1.04, .54), 'foreR.pole': (-1, .3, .2), 'handR.abs': (-16, 0, 0), 'fingR_1': (0, -34, 0), 'fingR_2': (0, -48, 0), 'foreL.ik': (1.28, .16, 1.66), 'handL.abs': (14, -20, 0)}),
 (.52, {'hips.loc': (-.10, .02, -.16), 'hips': (4, 0, -18), 'spine': (0, 0, -12), 'chest': (-4, 8, -18), 'neck': (-6, 0, 20), 'head': (-6, 0, 18), 'jaw': (18, 0, 0), 'foreR.ik': (-1.42, -.34, 2.30), 'foreR.pole': (-.6, .6, -.7), 'handR.abs': (-100, 0, 20), 'foreL.ik': (1.05, -.95, 1.95), 'handL.abs': (-60, 0, 0)}),
 (.66, {'hips.loc': (-.10, .16, -.06), 'hips': (-8, 0, -24), 'spine': (-10, 0, -18), 'chest': (-16, 0, -26), 'neck': (4, 0, 34), 'head': (0, 0, 26), 'jaw': (10, 0, 0), 'foreR.ik': (-1.10, .72, 3.26), 'foreR.pole': (-.9, .5, -.2), 'handR.abs': (-190, 0, 20), 'foreL.ik': (.88, -1.36, 2.30), 'handL.abs': (-80, 0, 0), 'shinL.ik': (.48, -.34, .24), 'footL.abs': (-10, 0, 4)}),
 (.80, {'hips.loc': (.06, -.26, -.20), 'hips': (18, 0, 16), 'spine': (14, 0, 14), 'chest': (16, 0, 24), 'neck': (-20, 0, -20), 'head': (-16, 0, -18), 'jaw': (32, 0, 0), 'foreR.ik': (-.34, -1.62, 2.66), 'foreR.pole': (-1, 0, .1), 'handR.abs': (-88, 0, -10), 'fingR_1': (0, 20, 0), 'fingR_2': (0, 18, 0), 'foreL.ik': (1.36, .10, 1.72), 'handL.abs': (0, 0, 0), 'shinL.ik': (.48, -.46, .17), 'footL.abs': (0, 0, 4), 'shinR.ik': (-.48, .34, .28), 'footR.abs': (34, 0, -6)}),
 (.94, {'hips.loc': (.08, -.30, -.34), 'hips': (28, 0, 22), 'spine': (22, 0, 16), 'chest': (26, 0, 26), 'neck': (-30, 0, -22), 'head': (-22, 0, -20), 'jaw': (20, 0, 0), 'foreR.ik': (.28, -1.36, 1.12), 'foreR.pole': (-1, .2, .3), 'handR.abs': (-10, 0, -20), 'foreL.ik': (1.38, .36, 1.70), 'handL.abs': (16, 0, 0), 'shinL.ik': (.48, -.46, .17), 'shinR.ik': (-.48, .38, .32), 'footR.abs': (40, 0, -6)}),
 (1.12, {'hips.loc': (.02, -.12, -.18), 'spine': (10, 0, 6), 'chest': (10, 0, 8), 'neck': (-10, 0, -6), 'head': (-10, 0, -6), 'foreR.ik': (-.74, -.86, 1.06), 'handR.abs': (-8, 0, 0), 'jaw': (8, 0, 0), 'shinL.ik': (.48, -.22, .26), 'shinR.ik': (-.49, .2, .17), 'footR.abs': (0, 0, -6)})], 1.3, {'cloth': .03}, mirror=False))

def shake(t):
    e = float(smooth(.42, .55, t) * (1 - smooth(1.15, 1.4, t))); a = math.sin(t * 2 * math.pi * 9); b = math.sin(t * 2 * math.pi * 11.3 + 1)
    return {'head': (2.2 * e * a, 2.5 * e * b, 2.5 * e * a), 'chest': (1.2 * e * b, 0, 1.0 * e * a), 'jaw': (3 * e * a, 0, 0), 'armL.loc': (0, 0, .012 * e * a), 'armR.loc': (0, 0, .012 * e * b), 'belly.loc': (0, .02 * e * a, 0)}
K = action(rig, REST, DF, [
 (.32, {'hips.loc': (0, .06, -.30), 'hips': (16, 0, 0), 'spine': (18, 0, 0), 'chest': (24, 0, 0), 'neck': (10, 0, 0), 'head': (12, 0, 0), 'jaw': (0, 0, 0), 'belly.loc': (0, .07, .02), 'foreL.ik': (.62, -.92, 1.75), 'foreL.pole': (1, .2, -.3), 'handL.abs': (-70, 0, -40), 'armL.loc': (-.05, 0, .06), **fist}),
 (.56, {'hips.loc': (0, -.06, -.12), 'hips': (-6, 0, 0), 'spine': (-14, 0, 0), 'chest': (-18, 0, 0), 'neck': (8, 0, 0), 'head': (4, 0, 0), 'jaw': (44, 0, 0), 'belly.loc': (0, -.10, .04), 'foreL.ik': (1.86, -.30, 1.92), 'foreL.pole': (.6, .7, -.6), 'handL.abs': (-60, -40, 10), 'armL.loc': (.06, 0, .12), 'fingL_1': (0, -22, 0), 'fingL_2': (0, 30, 0), 'thumbL': (0, -20, 0), 'clothF': (-14, 0, 0)}),
 (1.18, {'hips.loc': (0, -.10, -.15), 'hips': (-4, 0, 0), 'spine': (-12, 0, 0), 'chest': (-15, 0, 0), 'neck': (2, 0, 0), 'head': (0, 0, 0), 'jaw': (46, 0, 0), 'belly.loc': (0, -.03, .02), 'foreL.ik': (1.92, -.20, 1.80), 'foreL.pole': (.6, .7, -.6), 'handL.abs': (-50, -46, 10), 'armL.loc': (.06, 0, .10), 'fingL_1': (0, -26, 0), 'fingL_2': (0, 34, 0), 'thumbL': (0, -24, 0), 'clothF': (-8, 0, 0)}),
 (1.50, {'hips.loc': (0, 0, -.18), 'hips': (6, 0, 0), 'spine': (8, 0, 0), 'chest': (10, 0, 0), 'neck': (0, 0, 0), 'head': (0, 0, 0), 'jaw': (12, 0, 0), 'belly.loc': (0, .03, 0), 'foreL.ik': (1.26, -.44, 1.12), 'handL.abs': (-24, 0, 0)})], 1.8, {'cloth': .03, 'fing': .02})
K.base = shake; rig.bake('roar', 1.8, K)
rig.bake('hit', .3, action(rig, REST, DF, [(.07, {'hips.loc': (.02, .12, -.08), 'hips': (-5, 3, 6), 'spine': (-8, 0, 8), 'chest': (-12, 5, 14), 'neck': (-6, 0, 8), 'head': (-16, 8, 12), 'jaw': (26, 0, 0), 'belly.loc': (0, .06, 0), 'armL': (16, -16, 0), 'armR': (6, 18, 0), 'foreL': (-34, 0, 0), 'foreR': (-40, 0, 0), 'clothF': (-14, 0, 0)}),
 (.16, {'hips.loc': (.01, .07, -.11), 'spine': (4, 0, 3), 'chest': (8, 1, 4), 'head': (4, 2, 3), 'jaw': (14, 0, 0), 'armL': (2, -8, 0), 'armR': (2, 8, 0)})], .3, mirror=False))
export('div.glb')
