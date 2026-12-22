"""python verify.py : reads every GLB as raw glTF json (no Blender) -> names, tris, attributes, animation spans, loop seams"""
import json, struct, sys, glob, os, numpy as np
M = 'D:/Claude Code/MagicGG/apps/client/public/models/'
CT = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
for n in ('ghoul', 'djinn', 'div', 'azhdaha_head', 'azhdaha_seg', 'azhdaha_tail', 'mage', 'hands'):
    p = M + n + '.glb'
    if not os.path.exists(p): print(n, 'MISSING'); continue
    b = open(p, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + jl]); bn = b[20 + jl + 8:]
    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); c = NC[a['type']]; return np.frombuffer(bn, CT[a['componentType']], a['count'] * c, o).reshape(-1, c)
    tri = 0; at = set(); mats = []
    for m in g['meshes']:
        for q in m['primitives']: tri += g['accessors'][q['indices']]['count'] // 3; at |= set(q['attributes']); mats.append(g['materials'][q['material']]['name'])
    print('%-13s %4d KB tris %5d prims %d mats %s attrs %s img %s ext %s nodes(mesh) %s skin joints %s' % (n, len(b) // 1024, tri, len(mats), mats, sorted(at), [(i.get('name'), i['mimeType']) for i in g.get('images', [])], g.get('extensionsUsed'), [(x['name'], x.get('translation')) for x in g['nodes'] if 'mesh' in x], [len(s['joints']) for s in g.get('skins', [])]))
    for a in g.get('animations', []):
        t0 = 9; t1 = 0; seam = 0; ip = set(); paths = set()
        for c in a['channels']:
            s = a['samplers'][c['sampler']]; t = acc(s['input']); v = acc(s['output']); t0 = min(t0, t.min()); t1 = max(t1, t.max()); ip.add(s.get('interpolation', 'LINEAR')); paths.add(c['target']['path']); d = np.abs(v[0] - v[-1]).max()
            if c['target']['path'] == 'rotation': d = min(d, np.abs(v[0] + v[-1]).max())
            seam = max(seam, d)
        print('    %-7s %.3f..%.3f s  first/last diff %.4f  %s %s ch %d' % (a['name'], t0, t1, seam, ip, sorted(paths), len(a['channels'])))
