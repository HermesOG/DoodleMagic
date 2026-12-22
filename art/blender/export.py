import bpy,os
H=os.path.dirname(os.path.abspath(__file__)); PUB=H+'/../../apps/client/public/models'; bpy.ops.wm.open_mainfile(filepath=H+'/level_uv.blend')
bpy.data.objects['static'].data.uv_layers.active_index=0
bpy.ops.export_scene.gltf(filepath=PUB+'/level.glb',export_format='GLB',export_materials='EXPORT',export_texcoords=True,export_normals=True,export_yup=True,export_animations=False,export_image_format='NONE')
print('GLB',os.path.getsize(PUB+'/level.glb')/1e6)
