"""blender -b -P preview.py -- file.glb out.jpg "views=front,side,tq,back;idle:0,.5;run:0,.1" [tile=340x340] [cols=4] [cam=fps] [over=mat:#hex] [zoom=1] [tex=1]
Re-imports the GLB (fresh check), prints a verification summary, renders a contact sheet in a game-like twilight."""
import bpy, sys, math, os, numpy as np, tempfile, time
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(__file__))
av = sys.argv[sys.argv.index('--') + 1:]; glb, out, spec = av[:3]; opt = dict(a.split('=', 1) for a in av[3:])
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 40
bpy.ops.import_scene.gltf(filepath=glb)
arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None); ms = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')]
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
if arm:
    for pb in arm.pose.bones: pb.custom_shape = None
nt = 0
for o in ms:
    o.data.calc_loop_triangles(); nt += len(o.data.loop_triangles)
pts = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]; lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
print('CHECK', os.path.basename(glb), os.path.getsize(glb) // 1024, 'KB  tris', nt, 'meshes', [(o.name, len(o.data.vertices), [m.name for m in o.data.materials], [round(x, 3) for x in o.matrix_world.translation]) for o in ms])
print('CHECK bbox', [round(x, 3) for x in lo], [round(x, 3) for x in hi], 'images', [(i.name, tuple(i.size)) for i in bpy.data.images if i.size[0]])
if arm: print('CHECK bones', len(arm.data.bones), ' '.join(b.name for b in arm.data.bones))
print('CHECK actions', [(a.name, round((a.frame_range[1] - a.frame_range[0]) / 40, 3)) for a in bpy.data.actions])
over = dict(x.split(':') for x in opt.get('over', '').split(',') if x)
def hexc(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c)
for m in bpy.data.materials:
    if not m.use_nodes: continue
    n = m.node_tree; b = next((x for x in n.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if not b: continue
    bc = b.inputs['Base Color']; mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    ca = n.nodes.new('ShaderNodeVertexColor')
    has = any(x.type in ('VERTEX_COLOR', 'ATTRIBUTE') and x is not ca for x in n.nodes)     # the importer already multiplies COLOR_0
    if has: mx.inputs[0].default_value = 0
    if bc.links: src = bc.links[0].from_socket; n.links.new(src, mx.inputs[6])
    else: mx.inputs[6].default_value = bc.default_value
    if m.name in over:
        if bc.links:
            m2 = n.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = 1; n.links.new(src, m2.inputs[6]); m2.inputs[7].default_value = (*hexc(over[m.name]), 1); n.links.new(m2.outputs[2], mx.inputs[6])
        elif m.name.startswith('glow'): b.inputs['Emission Color'].default_value = (*hexc(over[m.name]), 1); b.inputs['Emission Strength'].default_value = 4
        else: mx.inputs[6].default_value = (*hexc(over[m.name]), 1)
    n.links.new(ca.outputs[0], mx.inputs[7]); n.links.new(mx.outputs[2], bc)
# --- scene
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
if not bg.outputs[0].links: o_ = next((x for x in w.node_tree.nodes if x.type == 'OUTPUT_WORLD'), None) or w.node_tree.nodes.new('ShaderNodeOutputWorld'); w.node_tree.links.new(bg.outputs[0], o_.inputs[0])
bg.inputs[0].default_value = (.016, .022, .062, 1); bg.inputs[1].default_value = float(opt.get('amb', 1.0))
S = max(hi - lo); C = (lo + hi) / 2
def sun(rot, col, e):
    l = bpy.data.lights.new('s', 'SUN'); l.color = col; l.energy = e; l.angle = .1; o = bpy.data.objects.new('s', l); sc.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]; return o
fps = opt.get('cam') == 'fps'
# creature looks at -Y, camera in front: warm rim from behind (+Y), cool fill from front-left/top
if fps: sun((-62, 0, 14), (1, .62, .34), 4.0); sun((35, -40, 0), (.5, .62, 1), 1.2); sun((20, 35, 0), (.6, .7, 1), 1.0)
else: sun((-60, 0, -28), (1, .6, .32), 6.); sun((48, 0, -40), (.52, .64, 1), 2.6)
sc.render.engine = 'BLENDER_EEVEE'
try: sc.eevee.taa_render_samples = 16
except Exception: pass
tw, th = [int(x) for x in opt.get('tile', '340x340').split('x')]; sc.render.resolution_x = tw; sc.render.resolution_y = th; sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
zoom = float(opt.get('zoom', 1)); 
def look(az, el, z=1., c=None):
    c = Vector(c) if c else C; cam.data.lens_unit = 'FOV'; cam.data.angle = math.radians(28); r = S * .5 / math.tan(math.radians(14)) * 1.22 / zoom / z
    d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); cam.location = c + d * r; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.clip_end = 1000; cam.data.clip_start = .01
if fps:
    cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = math.radians(70); cam.location = (0, 0, 0); cam.rotation_euler = (math.radians(90), 0, 0); cam.data.clip_start = .01
if 'aim' in opt: cam.data.angle = math.radians(float(opt.get('fov', 26))); cam.rotation_euler = Vector([float(x) for x in opt['aim'].split('/')]).to_track_quat('-Z', 'Y').to_euler()
VIEW = {'front': (0, 6), 'side': (90, 5), 'tq': (38, 14), 'back': (180, 12), 'tqb': (145, 20), 'top': (0, 80), 'low': (25, -12), 'tq2': (-40, 8), 'left': (-90, 5)}
aset = {a.name: a for a in bpy.data.actions}; tmp = os.path.join(tempfile.gettempdir(), 'pv_%d.png' % os.getpid()); tiles = []
def blur(im, r):
    k = np.exp(-np.arange(-3 * r, 3 * r + 1) ** 2 / (2. * r * r)); k /= k.sum(); p = 3 * r
    x = np.pad(im, ((p, p), (0, 0), (0, 0)), 'edge'); x = sum(k[i] * x[i:i + im.shape[0]] for i in range(len(k))); y = np.pad(x, ((0, 0), (p, p), (0, 0)), 'edge'); return sum(k[i] * y[:, i:i + im.shape[1]] for i in range(len(k)))
def shot():
    sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(tmp); a = np.array(im.pixels[:], np.float32).reshape(th, tw, 4)[..., :3]; bpy.data.images.remove(im)
    if opt.get('bloom', '1') == '1': g = np.maximum(a - .62, 0) * (a.max(-1) > .8)[..., None]; a = np.minimum(1, a + blur(g, 4) * .9 + blur(g, 12) * .7)
    a[:2] = a[-2:] = .25; a[:, :2] = a[:, -2:] = .25; tiles.append(a)
def act(n):
    if n is None: arm.animation_data_create() if not arm.animation_data else None; arm.animation_data.action = None; [setattr(p, 'matrix_basis', Matrix.Identity(4)) for p in arm.pose.bones]; return
    if not arm.animation_data: arm.animation_data_create()
    for t in arm.animation_data.nla_tracks: t.mute = True
    a = aset[n]; arm.animation_data.action = a
    if len(a.slots): arm.animation_data.action_slot = a.slots[0]
jaw = bpy.data.objects.get('jaw'); jr = jaw.rotation_euler.copy() if jaw and jaw.rotation_mode != 'QUATERNION' else None
for item in spec.split(';'):
    k, _, v = item.partition('='); 
    if k == 'views':
        if arm: act(None)
        for x in v.split(','):
            x, _, cz = x.partition('@')     # view@zoom@x,y,z via slashes
            z, _, cc = cz.partition('@'); 
            if not fps: look(*VIEW[x], float(z or 1), [float(q) for q in cc.split('/')] if cc else None)
            shot()
    elif k == 'cam': camv = VIEW[v]; look(*camv)
    elif k == 'jaw':
        jaw.rotation_mode = 'XYZ'; jaw.rotation_euler = (math.radians(float(v)), 0, 0); bpy.context.view_layer.update()
    else:
        n, _, ts = item.partition(':')
        act(n)
        if not fps and '@' in ts: ts, _, vv = ts.partition('@'); look(*VIEW[vv], float(opt.get('azoom', .72)))
        for t in ts.split(','): f = float(t) * 40 + aset[n].frame_range[0]; sc.frame_set(int(f), subframe=f % 1); shot()
cols = int(opt.get('cols', 4)); rows = math.ceil(len(tiles) / cols); sheet = np.zeros((rows * th, cols * tw, 3), np.float32) + .02
for i, t in enumerate(tiles): r = rows - 1 - i // cols; c = i % cols; sheet[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = t
im = bpy.data.images.new('s', cols * tw, rows * th); im.pixels.foreach_set(np.concatenate([sheet, np.ones((*sheet.shape[:2], 1), np.float32)], -1).ravel()); im.file_format = 'JPEG' if out.endswith('jpg') else 'PNG'; im.filepath_raw = out; im.save(); print('SHEET', out, sheet.shape, len(tiles))
