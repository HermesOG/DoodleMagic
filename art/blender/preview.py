import bpy,os,math,sys
from mathutils import Vector as V
H=os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.open_mainfile(filepath=H+'/level.blend'); T=H+'/../../apps/client/public/tex/'
SZ=dict(brick=2,bannai=2,girih=1,band=1,dome=1,floor=4,rock=4,ground=4,wood=1,medal=1); ALIAS=dict(stone='rock',bark='rock')
for m in bpy.data.materials:
    m.use_nodes=True; nt=m.node_tree; b=nt.nodes.get('Principled BSDF') or nt.nodes.new('ShaderNodeBsdfPrincipled'); n=ALIAS.get(m.name,m.name)
    if m.name=='gold': b.inputs['Base Color'].default_value=(.9,.6,.2,1); b.inputs['Metallic'].default_value=1; b.inputs['Roughness'].default_value=.35
    elif m.name=='lamp': b.inputs['Emission Color'].default_value=(1,.6,.2,1); b.inputs['Emission Strength'].default_value=6
    elif m.name=='water': b.inputs['Base Color'].default_value=(.02,.2,.25,1); b.inputs['Roughness'].default_value=.05
    elif n in SZ:
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(T+n+'_a.webp'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/SZ[n],)*3; uv=nt.nodes.new('ShaderNodeUVMap'); uv.uv_map='UVMap'
        nt.links.new(uv.outputs[0],mp.inputs[0]); nt.links.new(mp.outputs[0],t.inputs[0]); nt.links.new(t.outputs[0],b.inputs['Base Color'])
bpy.data.objects['collision'].hide_render=True; s=bpy.context.scene
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; bg=w.node_tree.nodes.get('Background') or w.node_tree.nodes[0]; bg.inputs[0].default_value=(.25,.3,.5,1); bg.inputs[1].default_value=.9
su=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); su.data.energy=3; su.data.color=(1,.7,.45); s.collection.objects.link(su); su.rotation_euler=V((0,-1,-.42)).to_track_quat('-Z','Y').to_euler()
c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera=c; c.data.angle=math.radians(95); c.data.clip_end=900
s.render.engine='BLENDER_EEVEE'; s.eevee.taa_render_samples=8; s.render.resolution_x=960; s.render.resolution_y=540; s.render.image_settings.file_format='JPEG'
V_=dict(gate=((0,-9,1.7),(0,30,9)),madrasa=((3,12,1.7),(0,-30,10)),west=((6,6,1.7),(-30,-2,6)),east=((-8,0,1.7),(30,0,9)),air=((55,75,52),(0,-5,0)),under=((95,-60,-14),(0,0,2)))
for k in (sys.argv[sys.argv.index('--')+1:] or V_):
    p,t=V_[k]; c.location=p; c.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler(); s.render.filepath=H+f'/../preview/lv_{k}.jpg'; bpy.ops.render.render(write_still=True)
