"""Shared toolkit: numpy SDF sculpting, sweeps, surface ribbons, rig + pose baking, GLB export."""
import bpy, math, os, sys, time
import numpy as np
import openvdb as vdb
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

ROOT = 'D:/Claude Code/MagicGG/'
OUT = ROOT + 'apps/client/public/models/'
HERE = ROOT + 'art/blender/characters/'
FPS = 40          # every contract duration is a whole number of frames at 40 fps
T0 = time.time()

def log(*a):
    print('[%.1fs]' % (time.time() - T0), *a); sys.stdout.flush()

def A(*v): return np.array(v, float)
def unit(v):
    v = np.asarray(v, float); return v / max(1e-9, np.linalg.norm(v))
def lerp(a, b, t): return a + (b - a) * t
def smooth(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def mir(p): return A(-p[0], p[1], p[2])
def swapLR(n):
    if n is None: return None
    if n.endswith('L'): return n[:-1] + 'R'
    if n.endswith('R'): return n[:-1] + 'L'
    if 'L_' in n: return n.replace('L_', 'R_')
    if 'R_' in n: return n.replace('R_', 'L_')
    return n

def catmull(P, n, closed=False):
    """resample control points to n points (uniform in arc length), centripetal-ish catmull rom"""
    P = np.asarray(P, float); m = len(P)
    if m == 2:
        t = np.linspace(0, 1, n)[:, None]; return P[0] * (1 - t) + P[1] * t
    out = []
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    for i in range(1, m):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        for t in np.linspace(0, 1, 24, endpoint=(i == m - 1)):
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out = np.array(out)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out[:, :3], axis=0), axis=1))]
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, out[:, k]) for k in range(P.shape[1])], 1)

# ------------------------------------------------------------------ parts
class Part:
    def __init__(s, V, F, mat, N=None, UV=None, W=None, sharp=180, col=None, ao=True, occ=True, name=''):
        s.V = np.asarray(V, float); s.F = [tuple(int(i) for i in f) for f in F]; s.mat = mat; s.N = N; s.UV = UV
        s.W = W or {}; s.sharp = sharp; s.facet = 0.; s.ao = ao; s.occ = occ; s.name = name
        s.col = np.ones((len(s.V), 3)) if col is None else np.asarray(col, float)
    def bind(s, bone): s.W = {bone: np.ones(len(s.V))}; return s
    def bindf(s, fn):
        """fn(V)->dict bone->w"""
        s.W = fn(s.V); return s
    def tris(s): return sum(len(f) - 2 for f in s.F)
    def bvh(s): return BVHTree.FromPolygons([Vector(v) for v in s.V], s.F, all_triangles=False)
    def mirrored(s):
        N = None if s.N is None else s.N * A(-1, 1, 1)
        return Part(s.V * A(-1, 1, 1), [f[::-1] for f in s.F], s.mat, N, None if s.UV is None else s.UV.copy(),
                    {swapLR(b): w.copy() for b, w in s.W.items()}, s.sharp, s.col.copy(), s.ao, s.occ, s.name)
    def xf(s, M):
        M = np.array(M); s.V = s.V @ M[:3, :3].T + M[:3, 3]
        if s.N is not None: s.N = s.N @ M[:3, :3].T
        return s
    def tint(s, fn): s.col = s.col * fn(s.V); return s

def join(parts):
    V = []; F = []; UV = []; col = []; off = 0; W = {}; n = sum(len(p.V) for p in parts)
    hasuv = any(p.UV is not None for p in parts); N = [] if all(p.N is not None for p in parts) else None
    for p in parts:
        V.append(p.V); F += [tuple(i + off for i in f) for f in p.F]; col.append(p.col)
        if hasuv: UV.append(p.UV if p.UV is not None else np.zeros((len(p.V), 2)))
        if N is not None: N.append(p.N)
        for b, w in p.W.items(): W.setdefault(b, np.zeros(n))[off:off + len(p.V)] = w
        off += len(p.V)
    q = parts[0]
    return Part(np.vstack(V), F, q.mat, None if N is None else np.vstack(N), np.vstack(UV) if hasuv else None, W, q.sharp, np.vstack(col), q.ao, q.occ)

# ------------------------------------------------------------------ sdf
class SDF:
    def __init__(s, lo, hi, vox):
        s.lo = A(*lo); s.vox = vox; s.n = np.ceil((A(*hi) - s.lo) / vox).astype(int) + 1
        s.d = np.full(s.n, 9.0, np.float32); s.prims = []
    def _reg(s, lo, hi, m):
        a = np.clip(np.floor((lo - m - s.lo) / s.vox).astype(int), 0, s.n)
        b = np.clip(np.ceil((hi + m - s.lo) / s.vox).astype(int) + 1, 0, s.n)
        sl = tuple(slice(i, j) for i, j in zip(a, b))
        ax = [(s.lo[k] + np.arange(a[k], b[k]) * s.vox).astype(np.float32) for k in range(3)]
        return sl, np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    def _apply(s, f, lo, hi, k, bone, op):
        if (hi < lo).any(): return
        sl, P = s._reg(lo, hi, k + 4 * s.vox)
        if P.size == 0: return
        q = f(P).astype(np.float32); d = s.d[sl]
        if op == 'sub':
            q = -q; h = np.maximum(k - np.abs(d - q), 0) / max(k, 1e-6); s.d[sl] = np.maximum(d, q) + h * h * k * .25
        else:
            h = np.maximum(k - np.abs(d - q), 0) / max(k, 1e-6); s.d[sl] = np.minimum(d, q) - h * h * k * .25
            if bone: s.prims.append((f, bone))
    def cone(s, a, b, ra, rb, k=.02, bone=None, op='add', flat=None, sym=False):
        a, b = A(*a), A(*b)
        ab = b - a; L2 = max(1e-9, ab @ ab)
        fx = None
        if flat is not None: fx = (unit(flat[0]), 1. / flat[1] - 1.)
        def f(P):
            pa = P - a
            if fx is not None: pa = pa + (pa @ fx[0])[..., None] * (fx[0] * fx[1])
            ab2 = ab if fx is None else ab + (ab @ fx[0]) * fx[0] * fx[1]
            t = np.clip((pa @ ab2) / max(1e-9, ab2 @ ab2), 0, 1)
            return np.linalg.norm(pa - t[..., None] * ab2, axis=-1) - (ra + (rb - ra) * t)
        r = max(ra, rb); s._apply(f, np.minimum(a - ra, b - rb), np.maximum(a + ra, b + rb), k, bone, op)
        if sym: s.cone(mir(a), mir(b), ra, rb, k, swapLR(bone), op, None if flat is None else (mir(flat[0]), flat[1]))
    def ell(s, c, r, k=.02, bone=None, op='add', rot=None, sym=False):
        c = A(*c); r = A(*r); R = np.eye(3) if rot is None else np.array(rot.to_matrix() if hasattr(rot, 'to_matrix') else rot)
        def f(P):
            q = (P - c) @ R
            k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1)
            return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
        e = np.abs(R) @ r
        s._apply(f, c - e, c + e, k, bone, op)
        if sym:
            S = np.diag([-1., 1, 1]); s.ell(mir(c), r, k, swapLR(bone), op, S @ R @ S)
    def limb(s, P, r, k=.02, bone=None, sym=False, n=None, flat=None, op='add'):
        """smooth chain through points P with radii r. bone may be list per control segment"""
        P = np.asarray(P, float); r = np.asarray(r, float)
        n = n or (len(P) - 1) * 4 + 1
        Q = catmull(np.c_[P, r], n)
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        for i in range(n - 1):
            b = bone
            if isinstance(bone, (list, tuple)):
                mid = (Q[i, :3] + Q[i + 1, :3]) / 2
                j = np.argmin([np.linalg.norm(mid - (P[q] + P[q + 1]) / 2) / max(1e-6, seg[q + 1] - seg[q]) for q in range(len(P) - 1)]); b = bone[j]
            s.cone(Q[i, :3], Q[i + 1, :3], Q[i, 3], Q[i + 1, 3], k, b, op, flat, sym)
    def plane_cut(s, p, n, k=.01):
        """remove the half space in direction n beyond p"""
        p = A(*p); n = unit(n)
        ax = [(s.lo[i] + np.arange(s.n[i]) * s.vox).astype(np.float32) for i in range(3)]
        q = (ax[0][:, None, None] - p[0]) * n[0] + (ax[1][None, :, None] - p[1]) * n[1] + (ax[2][None, None, :] - p[2]) * n[2]
        h = np.maximum(k - np.abs(s.d - q), 0) / k; s.d = (np.maximum(s.d, q) + h * h * k * .25).astype(np.float32)
    def disp(s, fn, band=None):
        """add fn(P) near the surface"""
        idx = np.argwhere(np.abs(s.d) < (band or 6 * s.vox)); P = s.lo + idx * s.vox
        s.d[tuple(idx.T)] += fn(P).astype(np.float32)
    def sample(s, P):
        g = np.clip((np.asarray(P) - s.lo) / s.vox, 0, s.n - 1.001); i = g.astype(int); f = g - i; r = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                    r = r + w * s.d[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz]
        return r
    def grad(s, P, h=1.0):
        P = np.asarray(P); e = s.vox * h; g = np.zeros_like(P)
        for k in range(3):
            o = np.zeros(3); o[k] = e; g[:, k] = s.sample(P + o) - s.sample(P - o)
        return g / np.maximum(1e-9, np.linalg.norm(g, axis=1))[:, None]
    def blur(s, it=1):
        for _ in range(it):
            d = np.clip(s.d, -9, 6 * s.vox); 
            for ax in range(3): d = (np.roll(d, 1, ax) + 2 * d + np.roll(d, -1, ax)) * .25
            m = np.abs(s.d) < 5 * s.vox; s.d[m] = d[m]
    def mesh(s, tris, mat, detail=None, rig=None, kw=.03, sym=True, nblend=.6, wsmooth=2, hops=1):
        g = vdb.FloatGrid(9.0); g.copyFromArray(s.d); g.transform = vdb.createLinearTransform(voxelSize=s.vox)
        V, Q = g.convertToQuads(0.0); V = V.astype(float) + s.lo; Q = Q.astype(int)
        # orientation by signed volume
        a, b, c, d = V[Q[:, 0]], V[Q[:, 1]], V[Q[:, 2]], V[Q[:, 3]]
        if (np.cross(b - a, c - a) * a).sum() + (np.cross(c - a, d - a) * a).sum() < 0: Q = Q[:, ::-1]
        for _ in range(2): V = V - s.grad(V) * s.sample(V)[:, None] * .8
        me = bpy.data.meshes.new('t'); me.from_pydata(V.tolist(), [], Q.tolist()); ob = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(ob)
        hi = 2 * len(Q)
        m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, tris / hi); m.use_collapse_triangulate = True
        if sym: m.use_symmetry = True; m.symmetry_axis = 'X'
        if detail is not None:
            w = np.clip(detail(V), 0, 1); vg = ob.vertex_groups.new(name='d')
            for lv in np.unique(np.round(w, 2)):
                if lv > 0: vg.add(np.where(np.round(w, 2) == lv)[0].tolist(), float(lv), 'REPLACE')
            m.vertex_group = 'd'; m.invert_vertex_group = True; m.vertex_group_factor = 1.0
            # ratio drifts when weighted: search
        for it in range(5):
            ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh(); nt = sum(len(p.vertices) - 2 for p in em.polygons)
            if abs(nt - tris) < .05 * tris or detail is None: break
            m.ratio = min(1, max(1e-4, m.ratio * (tris / nt) ** 1.0)); ob.update_tag()
        v = np.empty(len(em.vertices) * 3); em.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        F = list({tuple(sorted(p.vertices)): tuple(p.vertices) for p in em.polygons}.values()); ev.to_mesh_clear(); bpy.data.objects.remove(ob)
        for _ in range(2): v = v - s.grad(v) * np.clip(s.sample(v), -2 * s.vox, 2 * s.vox)[:, None] * .7
        gn = s.grad(v, 1.5); p = Part(v, F, mat)
        mn = vnormals(v, F); N = gn * nblend + mn * (1 - nblend); bad = (gn * mn).sum(1) < 0; N[bad] = mn[bad]
        p.N = N / np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]
        if rig: p.W = s.weights(v, F, rig, kw, wsmooth, hops)
        log('sdf mesh', hi, '->', p.tris())
        return p
    def weights(s, V, F, rig, kw, it=2, hops=1):
        names = sorted({b for _, b in s.prims}); D = np.full((len(V), len(names)), 9.0)
        for f, b in s.prims: j = names.index(b); D[:, j] = np.minimum(D[:, j], f(V))
        best = D.argmin(1); allow = np.array([[rig.hop(a, b) <= hops for b in names] for a in names])
        W = np.exp(-(D - D.min(1)[:, None]) / kw) * allow[best]
        W = W / W.sum(1)[:, None]
        e = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))])
        for _ in range(it):
            S = np.zeros_like(W); c = np.zeros(len(V))
            np.add.at(S, e[:, 0], W[e[:, 1]]); np.add.at(S, e[:, 1], W[e[:, 0]]); np.add.at(c, e[:, 0], 1); np.add.at(c, e[:, 1], 1)
            W = .5 * W + .5 * S / np.maximum(c, 1)[:, None]
        return {n: W[:, j] for j, n in enumerate(names)}

def noise3(P, f, seed=0):
    """cheap smooth value-ish noise from rotated sines, range about -1..1"""
    r = np.random.RandomState(seed); P = np.asarray(P); o = 0
    for i in range(5):
        d = unit(r.normal(size=3)); o = o + np.sin(P @ d * f * (0.7 + .25 * i) * 6.283 + r.uniform(0, 6.28)) * np.sin(P @ unit(r.normal(size=3)) * f * 5.1 + r.uniform(0, 6.28))
    return o / 2.5

# ------------------------------------------------------------------ normals
def _fn(V, F):
    out = np.zeros((len(F), 3))
    for i, f in enumerate(F):
        p = V[list(f)]; n = np.zeros(3)
        for k in range(1, len(f) - 1): n += np.cross(p[k] - p[0], p[k + 1] - p[0])
        out[i] = n
    return out
def vnormals(V, F):
    fn = _fn(V, F); key = {}; idx = np.array([key.setdefault(tuple(np.round(v, 5)), len(key)) for v in V]); S = np.zeros((len(key), 3))
    for f, n in zip(F, fn):
        for i in f: S[idx[i]] += n
    N = S[idx]; return N / np.maximum(1e-12, np.linalg.norm(N, axis=1))[:, None]
def loopnormals(V, F, ang):
    fn = _fn(V, F); un = fn / np.maximum(1e-12, np.linalg.norm(fn, axis=1))[:, None]; c = math.cos(math.radians(ang)) - 1e-6
    key = {}; idx = [key.setdefault(tuple(np.round(v, 5)), len(key)) for v in V]; adj = {}
    for fi, f in enumerate(F):
        for i in f: adj.setdefault(idx[i], []).append(fi)
    out = []
    for fi, f in enumerate(F):
        for i in f:
            a = adj[idx[i]]; n = sum((fn[j] for j in a if un[j] @ un[fi] >= c), np.zeros(3)); l = np.linalg.norm(n); out.append(n / l if l > 1e-12 else un[fi])
    return out

# ------------------------------------------------------------------ sweeps
def frames(P, up=(0, 0, 1)):
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.maximum(1e-9, np.linalg.norm(T, axis=1))[:, None]
    u = A(*up); X = []; x = u - T[0] * (u @ T[0])
    if np.linalg.norm(x) < 1e-3: x = np.cross(T[0], A(1, 0, 0) if abs(T[0][0]) < .9 else A(0, 1, 0))
    for t in T: x = unit(x - t * (x @ t)); X.append(x)
    X = np.array(X); return T, X, np.cross(T, X)
def sweep(P, R, sides, mat, up=(0, 0, 1), prof=None, cap=(True, True), twist=0, uv=None, sharp=180, W=None, tip=False, phase=0, closed=False):
    """tube along P. R (n,) or (n,2) radii (along up-frame X, Y). prof: (sides,2) unit cross-section, overrides circle.
    tip: collapse last ring to a point. uv=(su,sv) duplicates the seam and writes uvs."""
    P = np.asarray(P, float); n = len(P); R = np.asarray(R, float) * np.ones((n,)) if np.ndim(R) < 2 else np.asarray(R, float)
    if R.ndim == 1: R = np.c_[R, R]
    T, X, Y = frames(P, up); m = sides + (1 if uv else 0); V = []; UV = []; F = []
    for i in range(n):
        tw = twist * i / (n - 1) + phase
        for j in range(m):
            if prof is None: a = 2 * math.pi * j / sides; c, s_ = math.cos(a), math.sin(a)
            else: c, s_ = prof[j % sides]
            c, s_ = c * math.cos(tw) - s_ * math.sin(tw), c * math.sin(tw) + s_ * math.cos(tw)
            V.append(P[i] + X[i] * c * R[i, 0] + Y[i] * s_ * R[i, 1]); UV.append((j / sides * (uv[0] if uv else 1), i / (n - 1) * (uv[1] if uv else 1)))
    last = n - 1 if not tip else n - 2
    for i in range(last if not tip else n - 2):
        for j in range(sides):
            a = i * m + j; b = i * m + (j + 1) % m; F.append((a, b, b + m, a + m))
    if tip:
        V = V[:(n - 1) * m] + [P[-1]]; UV = UV[:(n - 1) * m] + [(.5, 1)]; t = len(V) - 1
        for j in range(sides): F.append(((n - 2) * m + j, (n - 2) * m + (j + 1) % m, t))
    elif cap[1]:
        F.append(tuple((n - 1) * m + j for j in range(sides)))
    if cap[0]: F.append(tuple(j for j in range(sides))[::-1])
    p = Part(V, F, mat, UV=np.array(UV) if uv else None, sharp=sharp)
    if W: p.W = W
    p.shape = (n, m); return p
DIAMOND = [(1, 0), (0, 1), (-1, 0), (0, -1)]
def spike(a, d, L, r, mat, bend=(0, 0, 0), sides=6, n=4, flat=1., up=(0, 0, 1), sharp=50, prof=None, pw=1.0):
    """curved claw / tooth / thorn: from a along d, bending toward `bend`"""
    a = A(*a); d = unit(d); b = A(*bend); t = np.linspace(0, 1, n + 1)
    P = np.array([a + d * L * u + b * L * u * u for u in t]); R = r * (1 - t) ** pw + r * .02
    return sweep(P, np.c_[R, R * flat], sides, mat, up=up, tip=True, sharp=sharp, prof=prof, cap=(False, False))
def shard(a, d, L, w, th, mat, up=(0, 0, 1), belly=.3, bend=(0, 0, 0)):
    """faceted obsidian blade: diamond section, widest at `belly`"""
    a = A(*a); d = unit(d); b = A(*bend); t = np.array([0, belly, .7, 1.])
    P = np.array([a + d * L * u + b * L * u * u for u in t]); s_ = np.array([.62, 1, .55, 0.0])
    return sweep(P, np.c_[s_ * w, s_ * th], 4, mat, up=up, prof=DIAMOND, tip=True, sharp=20, cap=(False, False))
def horn(P, r0, mat, sides=8, n=14, rings=0, ringamp=.12, flat=1., up=(0, 0, 1), sharp=60, pw=.8, r1=.02, col=None):
    P = catmull(P, n + 1); t = np.linspace(0, 1, n + 1); R = r0 * ((1 - t) ** pw * (1 - r1) + r1)
    if rings: R = R * (1 + ringamp * np.where(np.arange(n + 1) % 2 == 0, 1, -1) * (t < rings))
    p = sweep(P, np.c_[R, R * flat], sides, mat, up=up, tip=True, sharp=sharp, cap=(False, False))
    if col is not None:
        g = np.r_[np.repeat(t[:-1], sides), 1]; p.col = p.col * (np.asarray(col[0])[None] * (1 - g)[:, None] + np.asarray(col[1])[None] * g[:, None])
    return p
def fitted_ring(bvh, c, ax, prof, sides, mat, ref=(0, 0, 1), rmax=2., sharp=40, smoothr=2, rfix=None):
    """band hugging the body: for each angle ray-cast from outside in; prof = [(h along axis, dr outward)...] closed loop"""
    c = A(*c); ax = unit(ax); x = A(*ref); x = x - ax * (x @ ax); x = unit(x if np.linalg.norm(x) > 1e-3 else np.cross(ax, A(1, 0, 0))); y = np.cross(ax, x)
    hs = sorted({round(h, 4) for h, _ in prof}); rad = {}
    for h in hs:
        rr = []
        for j in range(sides):
            a = 2 * math.pi * j / sides; d = x * math.cos(a) + y * math.sin(a)
            if rfix: rr.append(rfix); continue
            hit = bvh.ray_cast(Vector(c + ax * h + d * 1e-4), Vector(d), rmax)   # first surface from the inside out
            rr.append(hit[3] if hit[0] is not None else np.nan)
        rr = np.array(rr); bad = np.isnan(rr); rr[bad] = np.nanmedian(rr) if (~bad).any() else .1
        for _ in range(smoothr): rr = np.maximum(rr, (np.roll(rr, 1) + rr * 2 + np.roll(rr, -1)) / 4)
        rad[h] = rr
    m = len(prof); V = []; F = []
    for j in range(sides):
        a = 2 * math.pi * j / sides; d = x * math.cos(a) + y * math.sin(a)
        for h, dr in prof: V.append(c + ax * h + d * (rad[round(h, 4)][j] + dr))
    for j in range(sides):
        for k in range(m):
            a = j * m + k; b = j * m + (k + 1) % m; j2 = (j + 1) % sides; F.append((a, b, j2 * m + (k + 1) % m, j2 * m + k))
    p = Part(V, F, mat, sharp=sharp); return fixwind(p)
def fixwind(p):
    v = 0
    for f in p.F:
        a = p.V[f[0]]
        for k in range(1, len(f) - 1): v += np.cross(p.V[f[k]] - a, p.V[f[k + 1]] - a) @ (a - p.V.mean(0))
    if v < 0: p.F = [f[::-1] for f in p.F]
    return p
def ribbon(body, bvh, pts, w, mat='glow', off=.003, n=10, jit=0., seed=0, taper=(0., 0.), lift=0.35, samples=None, pw=.6):
    """glowing crack hugging `body`: way points -> projected on surface, width w tapering at the ends, ridge raised in the middle"""
    r = np.random.RandomState(seed); P = catmull(pts, n); 
    hits = [bvh.find_nearest(Vector(p)) for p in P]; P = np.array([h[0] for h in hits]); N = np.array([h[1] for h in hits])
    T = np.gradient(P, axis=0); T /= np.maximum(1e-9, np.linalg.norm(T, axis=1))[:, None]; S = np.cross(N, T); S /= np.maximum(1e-9, np.linalg.norm(S, axis=1))[:, None]
    if jit:
        j = r.uniform(-1, 1, n) * jit; j[1::2] = np.abs(j[1::2]); j[0::2] = -np.abs(j[0::2]); j[0] = j[-1] = 0
        P = P + S * j[:, None]
    t = np.linspace(0, 1, n); ww = w * (taper[0] + (1 - taper[0]) * np.minimum(1, t / .35) ** pw) * (taper[1] + (1 - taper[1]) * np.minimum(1, (1 - t) / .65) ** pw)
    ww = np.maximum(ww, w * .04) * (1 + (r.uniform(-.25, .25, n) if jit else 0))
    V = []; Nn = []
    for i in range(n):
        for k, o in ((-.5, 0), (0, lift), (.5, 0)):
            q = P[i] + S[i] * ww[i] * k; loc, nn, _, _ = bvh.find_nearest(Vector(q)); V.append(np.array(loc) + np.array(nn) * (off + o * ww[i] * .5)); Nn.append(np.array(nn))
    F = []
    for i in range(n - 1):
        for k in range(2): a = i * 3 + k; F.append((a, a + 1, a + 4, a + 3))
    # orient outward
    a, b, c = [np.array(V[i]) for i in F[0][:3]]
    if np.cross(b - a, c - a) @ Nn[0] < 0: F = [f[::-1] for f in F]
    p = Part(V, F, mat, ao=False, occ=False); bind_surface(p, body, bvh); return p
def bind_surface(p, body, bvh):
    """copy skin weights from the nearest point of body"""
    names = list(body.W); W = np.zeros((len(p.V), len(names))); B = np.stack([body.W[n] for n in names], 1)
    for i, v in enumerate(p.V):
        loc, nn, fi, _ = bvh.find_nearest(Vector(v)); f = body.F[fi]; d = np.array([1 / (1e-5 + np.linalg.norm(body.V[k] - np.array(loc))) for k in f]); d /= d.sum()
        W[i] = d @ B[list(f)]
    p.W = {n: W[:, j] for j, n in enumerate(names) if W[:, j].max() > 1e-4}; return p

# ------------------------------------------------------------------ rig + posing
def eul(v):
    """degrees about armature X, then Y, then Z"""
    x, y, z = [math.radians(a) for a in v]
    return Quaternion((0, 0, 1), z) @ Quaternion((0, 1, 0), y) @ Quaternion((1, 0, 0), x)
def basis(d, n):
    y = Vector(d).normalized(); z = Vector(n); z = (z - y * z.dot(y)).normalized(); x = y.cross(z); return Matrix((x, y, z)).transposed()

class Rig:
    def __init__(s, bones, name='rig'):
        """bones: list (name, parent, head, tail) ; names ending with L get mirrored to R when tagged ('name', parent, h, t, True)"""
        full = []
        for b in bones:
            full.append(b[:4])
        for b in bones:
            if len(b) > 4 and b[4]: full.append((swapLR(b[0]), swapLR(b[1]), mir(b[2]), mir(b[3])))
        s.par = {b[0]: b[1] for b in full}
        done = []; todo = list(full)
        while todo:
            for b in list(todo):
                if b[1] is None or b[1] in done: done.append(b[0]); todo.remove(b)
        s.order = done
        ad = bpy.data.armatures.new(name); s.ob = bpy.data.objects.new(name, ad); bpy.context.collection.objects.link(s.ob)
        bpy.context.view_layer.objects.active = s.ob; bpy.ops.object.mode_set(mode='EDIT')
        info = {b[0]: b for b in full}
        for n in done:
            _, p, h, t = info[n]; eb = ad.edit_bones.new(n); eb.head = Vector(h); eb.tail = Vector(t); eb.roll = 0
            if p: eb.parent = ad.edit_bones[p]; eb.use_connect = False
        bpy.ops.object.mode_set(mode='OBJECT')
        s.rest = {b.name: b.matrix_local.copy() for b in ad.bones}; s.H = {n: Vector(info[n][2]) for n in done}; s.T = {n: Vector(info[n][3]) for n in done}
        s.R = {n: s.rest[n].to_3x3() for n in done}; s.acts = []; s.frame = {}; s.place = {}; s.place0 = {}
        for pb in s.ob.pose.bones: pb.rotation_mode = 'QUATERNION'
    def hop(s, a, b):
        def up(x):
            r = [x]
            while s.par[x]: x = s.par[x]; r.append(x)
            return r
        ua, ub = up(a), up(b)
        for i, x in enumerate(ua):
            if x in ub: return max(i, ub.index(x)) if i and ub.index(x) else i + ub.index(x)
        return 99
    def solve(s, pose):
        """pose: name->(deg xyz in armature axes, relative to parent); name.loc, name.abs, name.ik (tail target), name.pole"""
        D = {}; HP = {}   # delta rotation (3x3) and head position
        ikq = {}
        for n in s.order:
            p = s.par[n]
            Dp = D[p] if p else Matrix.Identity(3)
            hp = (HP[p] + Dp @ (s.H[n] - s.H[p])) if p else s.H[n].copy()
            if n + '.loc' in pose: hp = hp + Dp @ Vector(pose[n + '.loc'])
            fr = s.frame.get(n)
            if n in pose: e = eul(pose[n]).to_matrix(); q = Dp @ (fr @ e @ fr.transposed() if fr else e)
            else: q = Dp.copy()
            if n in ikq: q = ikq[n]
            if n + '.abs' in pose: q = eul(pose[n + '.abs']).to_matrix()
            if n + '.rpy' in pose: q = s.place[n](pose[n + '.rpy']) @ s.place0[n].transposed()
            low = next((c for c in s.order if s.par[c] == n and c + '.ik' in pose), None)
            if low:
                T = Vector(pose[low + '.ik']); a = (s.H[low] - s.H[n]).length; b = (s.T[low] - s.H[low]).length
                v = T - hp; d = min(max(v.length, abs(a - b) + 1e-3), a + b - 1e-3); u = v.normalized()
                r0 = (s.H[low] - s.H[n]); r1 = (s.T[low] - s.H[low]); ru = (s.T[low] - s.H[n]).normalized(); rp = (r0 - ru * r0.dot(ru)).normalized()
                pl = Vector(pose[low + '.pole']) if low + '.pole' in pose else rp
                pp = (pl - u * pl.dot(u)).normalized(); c = (a * a + d * d - b * b) / (2 * a * d); el = hp + u * a * c + pp * a * math.sqrt(max(0, 1 - c * c))
                nr = rp.cross(ru); np_ = pp.cross(u)
                q = basis(el - hp, np_) @ basis(r0, nr).transposed(); ikq[low] = basis(hp + u * d - el, np_) @ basis(r1, nr).transposed()
            D[n] = q; HP[n] = hp
        return D, HP
    def bake(s, name, dur, fn):
        n = int(round(dur * FPS)); act = bpy.data.actions.new(name); act.use_fake_user = True
        if not s.ob.animation_data: s.ob.animation_data_create()
        s.ob.animation_data.action = act
        rotk = {b: [] for b in s.order}; lock = {b: [] for b in s.order}
        for f in range(n + 1):
            D, HP = s.solve(fn(f / FPS))
            for b in s.order:
                p = s.par[b]; Rp = D[b] @ s.R[b]
                M = Matrix.Translation(HP[b]) @ Rp.to_4x4()
                if p: PM = Matrix.Translation(HP[p]) @ (D[p] @ s.R[p]).to_4x4(); bs = (PM @ (s.rest[p].inverted() @ s.rest[b])).inverted() @ M
                else: bs = s.rest[b].inverted() @ M
                q = bs.to_quaternion()
                if rotk[b] and rotk[b][-1].dot(q) < 0: q.negate()
                rotk[b].append(q); lock[b].append(bs.to_translation())
        for b in s.order:
            base = 'pose.bones["%s"].' % b
            for path, data, k in (('rotation_quaternion', rotk[b], 4), ('location', lock[b], 3)):
                arr = np.array([tuple(x) for x in data])
                if path == 'location' and np.abs(arr).max() < 1e-6: continue
                for i in range(k):
                    fc = act.fcurve_ensure_for_datablock(s.ob, base + path, index=i); fc.keyframe_points.add(n + 1)
                    co = np.empty((n + 1) * 2); co[0::2] = np.arange(n + 1); co[1::2] = arr[:, i]; fc.keyframe_points.foreach_set('co', co)
                    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
                    fc.update()
        s.acts.append((name, dur)); s.ob.animation_data.action = None
        for pb in s.ob.pose.bones: pb.matrix_basis = Matrix.Identity(4)

class Keys:
    """keyframed channels -> pose dict. keys: [(t, {chan: tuple})]; pchip interpolation; loop wraps. lag: {bone substring: seconds}"""
    def __init__(s, keys, dur, loop=False, lag=None, base=None):
        s.dur = dur; s.loop = loop; s.lag = lag or {}; s.ch = {}
        for t, d in keys:
            for c, v in d.items(): s.ch.setdefault(c, []).append((t, np.array(v, float)))
        if loop:
            for c, k in s.ch.items():
                if k[-1][0] < dur - 1e-6: k.append((dur, k[0][1]))
        s.base = base
    def __call__(s, t):
        out = {}
        for c, k in s.ch.items():
            tt = t - next((v for q, v in s.lag.items() if c.startswith(q)), 0)
            if s.loop: tt = tt % s.dur
            out[c] = tuple(s.ev(k, tt))
        if s.base:
            for c, v in s.base(t).items(): out[c] = tuple(np.array(out.get(c, (0, 0, 0))) + np.array(v))
        return out
    def ev(s, k, t):
        if len(k) == 1: return k[0][1]
        T = [a for a, _ in k]
        if t <= T[0]: return k[0][1]
        if t >= T[-1]: return k[-1][1]
        i = max(j for j in range(len(T)) if T[j] <= t); h = T[i + 1] - T[i]; u = (t - T[i]) / h; dl = (k[i + 1][1] - k[i][1]) / h
        def slope(j):
            if s.loop and j in (0, len(T) - 1): a = (k[-1][1] - k[-2][1]) / (T[-1] - T[-2]); b = (k[1][1] - k[0][1]) / (T[1] - T[0])
            elif j == 0 or j == len(T) - 1: return np.zeros(3)
            else: a = (k[j][1] - k[j - 1][1]) / (T[j] - T[j - 1]); b = (k[j + 1][1] - k[j][1]) / (T[j + 1] - T[j])
            return np.where(a * b > 0, 2 * a * b / np.where(np.abs(a + b) < 1e-9, 1, a + b), 0)
        m0, m1 = slope(i), slope(i + 1); u2 = u * u; u3 = u2 * u
        return (2 * u3 - 3 * u2 + 1) * k[i][1] + (u3 - 2 * u2 + u) * h * m0 + (-2 * u3 + 3 * u2) * k[i + 1][1] + (u3 - u2) * h * m1

def mirror_pose(d):
    """mirror a pose dict across X"""
    o = {}
    for c, v in d.items():
        b, dot, suf = c.partition('.'); nb = swapLR(b); v = tuple(v)
        if suf in ('', 'abs'): o[nb + dot + suf] = (v[0], -v[1], -v[2])
        else: o[nb + dot + suf] = (-v[0], v[1], v[2])
    return o
def sym(d):
    """for channels of L bones add mirrored R"""
    o = dict(d); m = mirror_pose({c: v for c, v in d.items() if c.partition('.')[0].endswith('L') or 'L_' in c}); 
    for c, v in m.items(): o.setdefault(c, v)
    return o

# ------------------------------------------------------------------ materials, assembly, export
MATS = {}
def mat(name, color, rough=.6, metal=0., emit=None, strength=1., tex=None, double=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    if tex: t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(tex); nt.links.new(t.outputs[0], b.inputs['Base Color'])
    m.use_backface_culling = not double; MATS[name] = m; return m
def hexc(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c)

def assemble(name, parts, rig=None, ao_dist=.35, ao_dark=(.16, .14, .24), ao_pow=1.1, rays=40, grad=None, parent=None):
    n = sum(len(p.V) for p in parts); V = np.vstack([p.V for p in parts]); F = []; mi = []; off = 0; used = []
    LN = []; UV = np.zeros((n, 2)); hasuv = False
    oV = []; oF = []; oo = 0
    for p in parts:
        if p.mat not in used: used.append(p.mat)
        if p.N is not None and p.facet:
            fnn = _fn(p.V, p.F)
            for f, q in zip(p.F, fnn):
                q = unit(q)
                for i in f: LN.append(tuple(unit(p.N[i] * (1 - p.facet) + q * p.facet)))
        elif p.N is not None: LN += [tuple(p.N[i]) for f in p.F for i in f]
        else: LN += [tuple(x) for x in loopnormals(p.V, p.F, p.sharp)]
        F += [tuple(i + off for i in f) for f in p.F]; mi += [used.index(p.mat)] * len(p.F)
        if p.UV is not None: UV[off:off + len(p.V)] = p.UV; hasuv = True
        if p.occ: oV += [Vector(v) for v in p.V]; oF += [tuple(i + oo for i in f) for f in p.F]; oo += len(p.V)
        off += len(p.V)
    bv = BVHTree.FromPolygons(oV, oF); rs = np.random.RandomState(1); off = 0; col = np.ones((n, 3)); dk = A(*ao_dark)
    base = []
    for i in range(rays):  # cosine hemisphere, stratified
        u = (i + .5) / rays; ph = i * 2.399963; rr = math.sqrt(u); base.append((rr * math.cos(ph), rr * math.sin(ph), math.sqrt(1 - u)))
    base = np.array(base); eps = ao_dist * .012
    for p in parts:
        VN = p.N if p.N is not None else vnormals(p.V, p.F)
        if p.ao:
            for i in range(len(p.V)):
                nn = VN[i]; t = unit(np.cross(nn, A(1, 0, 0) if abs(nn[0]) < .8 else A(0, 1, 0))); b = np.cross(nn, t); D = base[:, :1] * t + base[:, 1:2] * b + base[:, 2:] * nn; o = Vector(p.V[i] + nn * eps); h = 0.
                for d in D:
                    hit = bv.ray_cast(o, Vector(d), ao_dist)
                    if hit[0] is not None: h += 1 - (hit[3] / ao_dist) * .8
                a = max(0, 1 - h / rays) ** ao_pow; col[off + i] = dk + (1 - dk) * min(1, a * 1.12)
        col[off:off + len(p.V)] *= p.col; off += len(p.V)
    if grad is not None: 
        off = 0
        for p in parts:
            if p.ao: col[off:off + len(p.V)] *= grad(p.V)
            off += len(p.V)
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F); me.polygons.foreach_set('material_index', mi); me.polygons.foreach_set('use_smooth', [True] * len(F))
    for u in used: me.materials.append(MATS[u])
    if hasuv:
        ul = me.uv_layers.new(name='UVMap'); li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li); ul.data.foreach_set('uv', UV[li].ravel())
    ca = me.color_attributes.new('Color', 'BYTE_COLOR', 'POINT'); c4 = np.c_[np.clip(col, 0, 1), np.ones(n)]; ca.data.foreach_set('color', c4.ravel()); me.color_attributes.active_color = ca
    me.update(); bad = me.copy().validate(verbose=True); log('invalid geometry' if bad else 'mesh ok'); me.normals_split_custom_set(LN); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if rig:
        off = 0; acc = {}
        for p in parts:
            if not p.W: raise Exception('part without weights ' + p.mat)
            for b, w in p.W.items():
                assert b in rig.par, b
                acc.setdefault(b, np.zeros(n))[off:off + len(p.V)] = w
            off += len(p.V)
        names = [b for b in rig.order if b in acc]; W = np.stack([acc[b] for b in names], 1)
        if W.shape[1] > 4: th = -np.sort(-W, axis=1)[:, 3:4]; W = np.where(W >= th, W, 0)
        W[W < .01] = 0; W /= W.sum(1)[:, None]
        for j, b in enumerate(names):
            vg = ob.vertex_groups.new(name=b); nz = np.nonzero(W[:, j])[0]
            for i in nz: vg.add([int(i)], float(W[i, j]), 'REPLACE')
        ob.parent = rig.ob; m = ob.modifiers.new('arm', 'ARMATURE'); m.object = rig.ob
    if parent: ob.parent = parent
    log(name, 'tris', sum(len(f) - 2 for f in F), 'verts', n, {m: sum(p.tris() for p in parts if p.mat == m) for m in used}); return ob

def rest_channels(rig, pose):
    """absolute versions of a pose: default values for .ik and .abs channels"""
    D, H = rig.solve(pose); o = {}
    for b in rig.order:
        o[b + '.ik'] = tuple(H[b] + D[b] @ (rig.T[b] - rig.H[b])); o[b + '.abs'] = tuple(math.degrees(a) for a in D[b].to_euler('XYZ')); o[b + '.loc'] = (0, 0, 0)
        ch = next((c for c in rig.order if rig.par[c] == b), None)
        if rig.par[b]:
            u = (H[b] + D[b] @ (rig.T[b] - rig.H[b])) - H[rig.par[b]]; e = H[b] - H[rig.par[b]]
            if u.length > 1e-5: u.normalize(); pl = e - u * e.dot(u); o[b + '.pole'] = tuple(pl.normalized()) if pl.length > 1e-4 else (0, 1, 0)
    return o
def action(rig, rest, dflt, keys, dur, lag=None, hold=False, mirror=True):
    """one-shot: starts and ends on `rest`"""
    S = sym if mirror else dict; ch = {c for _, d in keys for c in S(d)} | set(rest)
    z = {c: rest.get(c, dflt.get(c, (0, 0, 0))) for c in ch}
    return Keys([(0, z)] + [(t, S(d)) for t, d in keys] + ([] if hold else [(dur, z)]), dur, lag=lag)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = FPS; MATS.clear()
def export(fn, anim=True):
    os.makedirs(OUT, exist_ok=True); p = OUT + fn
    for a in list(bpy.data.images):
        if a.users == 0: bpy.data.images.remove(a)
    bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', export_animations=anim, export_animation_mode='ACTIONS', export_force_sampling=True, export_frame_step=1,
        export_optimize_animation_size=True, export_vertex_color='ACTIVE', export_yup=True, export_apply=False, export_image_format='JPEG', export_image_quality=88,
        export_skins=True, export_def_bones=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False, export_draco_mesh_compression_enable=False, export_rest_position_armature=True)
    log('exported', p, os.path.getsize(p) // 1024, 'KB')
