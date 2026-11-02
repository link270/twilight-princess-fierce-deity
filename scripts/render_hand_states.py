"""Render the generated G idle and C combat hand meshes without equipment."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]);OUT=ROOT/'reports/hand-states-current';OUT.mkdir(exist_ok=True)
for side,code in [('L','G'),('R','G'),('L','C'),('R','C')]:
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'))
 scene=bpy.context.scene
 for obj in scene.objects:
  if obj.type=='MESH':obj.hide_render=('al_hand'+side+code+'_m') not in obj.data.materials[0].name
 scene.world=bpy.data.worlds.new('HandStateWorld');scene.world.color=(.05,.05,.05)
 scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.background_type='WORLD'
 scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
 scene.render.resolution_x=850;scene.render.resolution_y=800;scene.render.resolution_percentage=100
 bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=29;scene.camera=camera
 camera.location=(26,-40,27) if side=='L' else (26,40,-27)
 camera.rotation_euler=(Vector((8,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
 scene.render.filepath=str(OUT/(side+'-'+code+'.png'));bpy.ops.render.render(write_still=True)
print('GENERATED_IDLE_AND_EMPTY_COMBAT_HANDS_RENDERED')
