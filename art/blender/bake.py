import bpy,os,math,sys,json,numpy as np
from mathutils import Vector as V
H=os.path.dirname(os.path.abspath(__file__)); PUB=H+'/../../apps/client/public/models'; bpy.ops.wm.open_mainfile(filepath=H+'/level.blend'); s=bpy.context.scene
RES=2048; SMP=int(os.environ.get('SMP','160'))
st=bpy.data.objects['static']; bpy.ops.object.select_all(action='DESELECT'); st.select_set(True); bpy.context.view_layer.objects.active=st
lm=st.data.uv_layers.new(name='LM'); st.data.uv_layers.active=lm
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(50),island_margin=0.0012,area_weight=0.2); bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.wm.save_as_mainfile(filepath=H+'/level_uv.blend',compress=True)
s.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices()
for d in p.devices: d.use=d.type=='OPTIX'
s.cycles.device='GPU'; s.cycles.samples=SMP; s.cycles.max_bounces=4; s.cycles.diffuse_bounces=3; s.render.bake.margin=6
img=bpy.data.images.new('lm',RES,RES,float_buffer=True); 
for m in bpy.data.materials:
    m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); d=nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(.62,.62,.62,1); nt.links.new(d.outputs[0],o.inputs[0])
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=img; nt.nodes.active=t
for o in bpy.data.objects:
    if o.name!='static': o.hide_render=True
L=json.load(open(PUB+'/level.json')); lights=[]
for x,y,z,k in L['lanterns']: lights.append(((x,-z,y),k,.35))
for x,y,z in L['braziers']: lights.append(((x,-z,y+.5),3.2,.6))
def bake(flt):
    bpy.ops.object.select_all(action='DESELECT'); st.select_set(True); bpy.context.view_layer.objects.active=st
    bpy.ops.object.bake(type='DIFFUSE',pass_filter=flt,uv_layer='LM',use_clear=True); a=np.empty(RES*RES*4,np.float32); img.pixels.foreach_get(a); return a.reshape(RES,RES,4)[::-1,:,:3].copy()
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; bg=[n for n in w.node_tree.nodes if n.type=='BACKGROUND'][0]; bg.inputs[0].default_value=(1,0,0,1); bg.inputs[1].default_value=1
ls=[]
for (x,y,z),k,r in lights:
    l=bpy.data.lights.new('p','POINT'); l.energy=95*k; l.shadow_soft_size=r; l.color=(0,1,0); o=bpy.data.objects.new('p',l); o.location=(x,y,z); s.collection.objects.link(o); ls.append(o)
    # лампа не должна перекрывать сама себя
bpy.data.materials['lamp'].node_tree.nodes.clear(); nt=bpy.data.materials['lamp'].node_tree; o=nt.nodes.new('ShaderNodeOutputMaterial'); d=nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(d.outputs[0],o.inputs[0]); t=nt.nodes.new('ShaderNodeTexImage'); t.image=img; nt.nodes.active=t
A=bake({'DIRECT','INDIRECT'}); print('A',A.max(0).max(0),A.mean(0).mean(0),flush=True)
for o in ls: o.hide_render=True
bg.inputs[1].default_value=0; su=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); su.data.energy=3.14; su.data.angle=.12; su.data.color=(0,0,1); s.collection.objects.link(su); su.rotation_euler=V((0,-1,-.42)).to_track_quat('-Z','Y').to_euler()
B=bake({'INDIRECT'}); print('B',B.max(0).max(0),flush=True)
np.savez_compressed(H+'/lm_raw.npz',a=A.astype(np.float16),b=B[:,:,2].astype(np.float16))
