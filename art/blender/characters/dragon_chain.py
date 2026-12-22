"""test: head + 38 segments + tail along a curve, eclipse-like back light -> art/preview/characters/dragon_chain.jpg"""
import bpy, math, sys, numpy as np
from mathutils import Vector, Matrix, Quaternion
M = 'D:/Claude Code/MagicGG/apps/client/public/models/'; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def load(n):
    a = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=M + n); return [o for o in bpy.data.objects if o not in a and o.type == 'MESH']
hd = load('azhdaha_head.glb'); sg = load('azhdaha_seg.glb')[0]; tl = load('azhdaha_tail.glb')[0]
f = lambda s: Vector((26 * math.sin(s * .062), s * .30 - 10, 6 + 7 * math.sin(s * .085 + .6) + s * .06))
S = [f(s) for s in np.linspace(0, 160, 4000)]; L = np.r_[0, np.cumsum([(S[i + 1] - S[i]).length for i in range(len(S) - 1)])]
def at(d): i = int(np.searchsorted(L, d)); i = min(max(i, 1), len(S) - 2); return S[i], (S[i + 1] - S[i - 1]).normalized()
def put(o, d):
    p, t = at(d); y = t; x = y.cross(Vector((0, 0, 1))).normalized(); z = x.cross(y); o.matrix_world = Matrix.Translation(p) @ Matrix((x, y, z)).transposed().to_4x4()
h0 = next(o for o in hd if o.name.startswith('azh')); jaw = next(o for o in hd if o.name.startswith('jaw')); put(h0, .2); jaw.rotation_mode = 'XYZ'; jaw.rotation_euler = (.35, 0, 0)
sp = 2.3; N = 38
for i in range(N):
    o = sg if i == 0 else sg.copy(); 
    if i: sc.collection.objects.link(o)
    put(o, 1.5 + i * sp)
put(tl, 1.5 + N * sp - 1.0)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.016, .022, .062, 1)
def sun(rot, col, e): l = bpy.data.lights.new('s', 'SUN'); l.color = col; l.energy = e; o = bpy.data.objects.new('s', l); sc.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]
sun((-60, 0, -28), (1, .6, .32), 6); sun((48, 0, -40), (.52, .64, 1), 2.6)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (-14, -42, 7); tgt = Vector((9, 8, 9)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(62); cam.data.clip_end = 500
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 1300; sc.render.resolution_y = 640; sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'JPEG'; sc.render.filepath = 'D:/Claude Code/MagicGG/art/preview/characters/dragon_chain.jpg'; bpy.ops.render.render(write_still=True); print('SHEET ok')
