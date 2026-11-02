import bpy,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]);OUT=ROOT/'reports/closed-grip-empty-C';OUT.mkdir(exist_ok=True)
for variant in ('Closed1','stock'):
 for side in 'LR':
  if variant=='stock':
   bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.collada_import(filepath=str(ROOT/'work/component-stock/al_hands/al_hands.dae'),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False)
  else:bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hand-Closed1.blend'))
  scene=bpy.context.scene
  for o in scene.objects:
   if o.type=='MESH':
    o.hide_render=('al_hand'+side+'C_m') not in o.data.materials[0].name
    for m in o.data.materials:
     if m.use_nodes:
      images=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
      if images:m.node_tree.nodes.active=images[0]
  scene.world=bpy.data.worlds.new('EmptyHandWorld');scene.world.color=(.05,.05,.05);scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE';scene.display.shading.show_cavity=True;scene.display.shading.show_shadows=True;scene.display.shading.background_type='WORLD';scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast';scene.render.resolution_x=1000;scene.render.resolution_y=900;scene.render.resolution_percentage=100
  bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=29;scene.camera=camera
  views=((26,-40,27),(26,40,-27)) if side=='L' else ((26,40,-27),(26,-40,27))
  for i,where in enumerate(views):
   camera.location=where;camera.rotation_euler=(Vector((8,0,0))-camera.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(OUT/(variant+'-'+side+'C-'+str(i)+'.png'));bpy.ops.render.render(write_still=True)
