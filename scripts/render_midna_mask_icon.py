"""Render the editable mask model as a small, outlined Twilight Princess HUD icon."""
import bpy
import sys
from pathlib import Path
from mathutils import Vector

root=Path(sys.argv[sys.argv.index('--')+1])
out=root/'work/midna-mask'
bpy.ops.wm.open_mainfile(filepath=str(out/'midna-mask-preview.blend'))
mask=bpy.data.objects['mesh-0']
world=mask.matrix_world.copy();mask.parent=None;mask.matrix_world=world
for obj in list(bpy.data.objects):
    if obj!=mask:bpy.data.objects.remove(obj,do_unlink=True)
material=mask.data.materials[0]
material.use_nodes=True
nodes=material.node_tree.nodes;nodes.clear()
texture=nodes.new('ShaderNodeTexImage');texture.image=bpy.data.images.load(str(out/'majora_hw.png'))
diffuse=nodes.new('ShaderNodeBsdfPrincipled')
diffuse.inputs['Roughness'].default_value=1
diffuse.inputs['Specular'].default_value=0
diffuse.inputs['Emission Strength'].default_value=.35
output=nodes.new('ShaderNodeOutputMaterial')
for name in ('Base Color','Emission'):
    material.node_tree.links.new(texture.outputs['Color'],diffuse.inputs[name])
material.node_tree.links.new(diffuse.outputs['BSDF'],output.inputs['Surface'])
bpy.ops.object.camera_add(location=(0,-200,69))
camera=bpy.context.object;camera.rotation_euler=(Vector((0,-10,69))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO';camera.data.ortho_scale=56
scene=bpy.context.scene;scene.camera=camera
scene.render.engine='BLENDER_EEVEE'
scene.eevee.use_gtao=True;scene.eevee.gtao_distance=3;scene.eevee.gtao_factor=.8
scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.7,.7,.7,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.7
bpy.ops.object.light_add(type='AREA',location=(-30,-70,130))
bpy.context.object.data.energy=4500;bpy.context.object.data.size=70
bpy.context.object.rotation_euler=(Vector((0,-10,69))-bpy.context.object.location).to_track_quat('-Z','Y').to_euler()
scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100
scene.render.filepath=str(out/'hud-render.png')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'hud-icon.blend'))
bpy.ops.render.render(write_still=True)
