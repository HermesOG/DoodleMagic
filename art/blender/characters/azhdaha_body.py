import sys; sys.path.insert(0, 'D:/Claude Code/MagicGG/art/blender/characters')
from dragon_lib import *
def shell(ys, rs_, n, m, half=None, zsq=1., inward=False):
    """loft of rings around Y. belly sector (|a-pi|<half) gets the belly material"""
    V = []; 
    for y, r in zip(ys, rs_): V += [A(math.sin(2 * math.pi * k / n) * r, y, math.cos(2 * math.pi * k / n) * r) for k in range(n)]
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(ys) - 1) for k in range(n)]
    p = Part(V, F, m); fixwind2(p); return p
def fixwind2(p):
    f = p.F[0]; n = np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[2]] - p.V[f[0]]); c = p.V[list(f)].mean(0); 
    if n @ A(c[0], 0, c[2]) < 0: p.F = [g[::-1] for g in p.F]
    return p
def body_piece(P, y0, y1, r0, r1, ny, nscale, rows, rscale, seed, bell=48, plates=3, sides=14, n=6):
    """skin (dark) + staggered scales on the back + wide belly plates below"""
    rs = np.random.RandomState(seed); R = lambda y: lerp(r0, r1, (y - y0) / (y1 - y0))
    sh = shell(np.linspace(y0, y1, ny), [R(y) * .985 for y in np.linspace(y0, y1, ny)], sides, 'scale'); sh.col *= .55; P.append(sh)
    for i in range(rows):
        y = lerp(y0, y1, (i + .42) / rows); r = R(y); w = 2 * math.pi * r * (360 - 2 * bell) / 360 / nscale
        for k in range(nscale):
            a = math.radians(-(180 - bell) + (360 - 2 * bell) * (k + (.5 if i % 2 else .0) + .25) / nscale); 
            if abs(a) < .09: a = .09 * (1 if a >= 0 else -1)
            nn = A(math.sin(a), 0, math.cos(a)); P.append(scale_plate(nn * r * 1.0 + A(0, y, 0), nn, A(0, 1, 0), w * 1.12, (y1 - y0) / rows * 1.45, .105 * r / 1.5, col=rs.uniform(.78, 1.0)))
    L = (y1 - y0) / plates
    for i in range(plates):
        V = []
        for u, o in ((-.10, .0), (.80, .10), (1.02, .085), (1.02, -.02)):
            y = y0 + (i + u) * L
            for k in range(n + 1): s = k / n * 2 - 1; a = math.pi + math.radians(bell + 5) * s; r = R(min(y, y1)) + o * r0 / 1.5 * (1 - .75 * s ** 4); V.append(A(math.sin(a) * r, y - .10 * L * (1 - abs(s)) * (-1), math.cos(a) * r))
        F = [(q * (n + 1) + k, q * (n + 1) + k + 1, (q + 1) * (n + 1) + k + 1, (q + 1) * (n + 1) + k) for q in range(3) for k in range(n)]; p = Part(V, F, 'belly', sharp=35); f = F[3]; nn = np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[2]] - p.V[f[0]])
        if nn[2] > 0: p.F = [g[::-1] for g in F]
        p.col = np.repeat(np.repeat(np.array([.55, 1.0, .95, .5]), n + 1)[:, None], 3, 1); P.append(p)
def crack_ring(P, y, r, w, n, seed, amp=.10, gap=None):
    rs = np.random.RandomState(seed); V = []; Y = y + rs.uniform(-1, 1, n) * amp; Y[::2] -= amp * .6; W = w * rs.uniform(.55, 1.15, n)
    for k in range(n):
        a = 2 * math.pi * k / n; d = A(math.sin(a), 0, math.cos(a)); V += [d * r + A(0, Y[k] - W[k] / 2, 0), d * (r + .035) + A(0, Y[k], 0), d * r + A(0, Y[k] + W[k] / 2, 0)]
    F = [(k * 3 + i, ((k + 1) % n) * 3 + i, ((k + 1) % n) * 3 + i + 1, k * 3 + i + 1) for k in range(n) for i in range(2)]; p = fixwind2(Part(V, F, 'glow')); P.append(glowp(p))
def crack_line(P, pts, w, m='glow', off=.05):
    """pts (angle deg from top, y, r)"""
    V = []; Q = [A(math.sin(math.radians(a)) * r, y, math.cos(math.radians(a)) * r) for a, y, r in pts]; n = len(Q)
    for i, q in enumerate(Q):
        T = unit(Q[min(i + 1, n - 1)] - Q[max(i - 1, 0)]); N = unit(A(q[0], 0, q[2])); S = np.cross(N, T); k = w * (1 - (i / (n - 1)) ** 2 * .95); V += [q - S * k / 2 + N * off, q + N * (off + .03), q + S * k / 2 + N * off]
    F = [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(n - 1) for k in range(2)]; P.append(glowp(fixwind2(Part(V, F, m))))
g = lambda V: lerp(A(.58, .54, .68), A(1., 1., 1.), smooth(-1.5, 1.3, V[:, 2])[:, None])
which = sys.argv[-1]
# ---------------------------------------------------------------- segment
reset(); dragon_mats(); P = []
body_piece(P, -1.02, 1.30, 1.43, 1.50, 3, 11, 4, 1, 5)
P.append(shell([-1.46, -1.22, -1.0], [1.26, 1.36, 1.42], 14, 'scale')); P[-1].col *= .5                     # neck of the segment, slides under the previous one
P.append(shell([1.28, 1.30, 1.10], [1.50, 1.40, 1.30], 14, 'scale')); P[-1].col *= .35                         # rear lip
crack_ring(P, -.90, 1.462, .15, 20, 3, amp=.085)
crack_line(P, [(38, -1.05, 1.47), (46, -.72, 1.50), (36, -.42, 1.51), (48, -.10, 1.53), (43, .22, 1.53)], .13); crack_line(P, [(-62, -1.05, 1.47), (-52, -.75, 1.50), (-66, -.40, 1.51), (-58, -.05, 1.53)], .12); crack_line(P, [(-104, -1.05, 1.47), (-96, -.6, 1.50), (-108, -.2, 1.51)], .10)
# dorsal sail: tall swept spine + membrane blade + a smaller echo
P.append(lock([(0, -.75, 1.36), (0, -.35, 2.02), (0, .30, 2.62), (0, 1.25, 2.98)], .42, .075, 'fin', 6, up=(0, -.6, .8), belly=.2))
P.append(horn([(0, -.95, 1.38), (0, -.62, 2.0), (0, -.02, 2.60), (0, .85, 2.98), (0, 1.40, 3.05)], .125, 'horn', 4, 5, col=((.42, .34, .36), (1, .94, .86)), pw=.75))
P.append(lock([(0, .35, 1.42), (0, .60, 1.85), (0, 1.02, 2.16), (0, 1.62, 2.26)], .24, .06, 'fin', 5, up=(0, -.6, .8), belly=.2))
for sx in (1, -1):
    P.append(spike((sx * 1.36, -.15, .62), (sx * .75, .75, .22), .72, .17, 'horn', sides=5, n=3, bend=(-sx * .10, .35, .05)).tint(lambda V: A(.78, .70, .68))); P.append(lock([(sx * 1.42, .15, -.38), (sx * 1.82, .70, -.45), (sx * 1.92, 1.45, -.40)], .20, .05, 'fin', 4, up=(0, 0, 1)))
    P.append(ringband((sx * 1.40, -.10, .645), (sx * .75, .75, .22), .165, .05, .03, 8))
for p in P: p.W = {}
assemble('azhdaha_seg', P, ao_dist=.7, grad=g); export('azhdaha_seg.glb', anim=False)
# ---------------------------------------------------------------- tail: origin at the front joint, runs to +Y
reset(); dragon_mats(); P = []
R = lambda y: 1.44 * (1 - y / 6.2) ** .80 + .02
P.append(shell([-.42, -.16, .06], [1.26, 1.36, 1.42], 12, 'scale')); P[-1].col *= .5; crack_ring(P, -.04, 1.425, .17, 16, 8)
yy = [0, .7, 1.4, 2.1, 2.8, 3.5, 4.2, 4.85]
for i in range(len(yy) - 1): 
    n = (11, 10, 9, 8, 7, 6, 5)[i]; body_piece(P, yy[i], yy[i + 1], R(yy[i]), R(yy[i + 1]), 2, n, 1, 1, 20 + i, plates=1, sides=10, n=4)
tip = shell([4.80, 5.2, 5.55], [R(4.8), R(5.2), .06], 7, 'scale'); P.append(tip)
for i, y in enumerate((.35, 1.15, 1.95, 2.75, 3.5)): r = R(y); L = (1.45, 1.30, 1.15, 1.0, .85)[i]; P.append(lock([(0, y - .3, r * .9), (0, y - .05, r + L * .50), (0, y + L * .45, r + L * .85), (0, y + L * 1.1, r + L * 1.02)], .27 * L ** .7, .055, 'fin', 4, up=(0, -.6, .8), belly=.2))
crack_line(P, [(40, .1, 1.45), (50, .6, 1.38), (38, 1.1, 1.30), (50, 1.7, 1.20), (42, 2.3, 1.05)], .13); crack_line(P, [(-55, .1, 1.45), (-46, .7, 1.36), (-60, 1.3, 1.26), (-50, 1.9, 1.14)], .12); crack_line(P, [(60, 2.2, 1.07), (48, 2.8, .95), (62, 3.4, .78), (52, 4.0, .62)], .09)
# flame fan at the tip: big webbed caudal fin in the vertical plane + two side blades
ro = [(0, 4.05, .50), (0, 4.55, .34), (0, 5.05, .12), (0, 5.05, -.12), (0, 4.55, -.34), (0, 4.05, -.50)]; ti = [(0, 5.05, 2.05), (0, 5.95, 1.65), (0, 6.75, .62), (0, 6.55, -.52), (0, 5.75, -1.30), (0, 4.95, -1.55)]; be = [(0, -.30, .10), (0, -.22, .16), (0, 0, .10), (0, 0, -.10), (0, -.2, -.14), (0, -.25, -.08)]
w_, R_ = web(ro, ti, be, scal=.30, na=4, nc=2); P.append(w_)
for r in R_: e = r[-1] + unit(r[-1] - r[-2]) * .22; P.append(horn(np.vstack([r[::2], r[-1:], e]), .075, 'horn', 4, 4, col=((.42, .34, .36), (1, .92, .84)), pw=.7))
for sx in (1, -1): P.append(lock([(sx * .30, 4.3, 0), (sx * .85, 4.75, .05), (sx * 1.10, 5.4, .0), (sx * 1.05, 6.1, .15)], .20, .05, 'fin', 4, up=(0, 0, 1)))
P.append(ringband((0, 4.2, 0), (0, 1, 0), R(4.2) + .04, .10, .05, 7)); 
for p in P: p.W = {}
assemble('azhdaha_tail', P, ao_dist=.7, grad=g); export('azhdaha_tail.glb', anim=False)
