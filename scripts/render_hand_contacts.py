"""Inspect current grip meshes against TP's original held equipment frames."""
import bpy,sys,xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]);STOCK='--stock' in sys.argv
OUT=ROOT/('reports/hand-contacts-stock' if STOCK else 'reports/hand-contacts');OUT.mkdir(exist_ok=True)
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'};xml=ET.parse(ROOT/'work/stock-dae/al.dae').getroot()
for side,code,equipment,weapon in [('L','B','al_swa','weaponL'),('R','C','al_shb','weaponR')]:
 if STOCK:
  bpy.ops.wm.read_factory_settings(use_empty=True)
  bpy.ops.wm.collada_import(filepath=str(ROOT/'work/component-stock/al_hands/al_hands.dae'),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False)
 else:bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'))
 scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
 for o in scene.objects:
  if o.type=='MESH':o.hide_render=('al_hand'+side+code+'_m') not in o.data.materials[0].name
 values=list(map(float,xml.find(".//c:node[@sid='"+weapon+"']/c:matrix",ns).text.split()));local=Matrix([values[j*4:j*4+4] for j in range(4)])
 attachment=rig.matrix_world@local
 old=set(bpy.data.objects)
 bpy.ops.wm.collada_import(filepath=str(ROOT/'work/equipment-dae'/equipment/(equipment+'.dae')),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False)
 objs=[o for o in bpy.data.objects if o not in old];er=next(o for o in objs if o.type=='ARMATURE');erworld=er.matrix_world.copy()
 for o in objs:
  if o.type!='MESH':continue
  world=o.matrix_world.copy();o.parent=None;o.modifiers.clear();o.matrix_world=attachment@erworld.inverted()@world
  for m in o.data.materials:
   if m.use_nodes:
    images=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
    if images:m.node_tree.nodes.active=images[0]
 scene.world=bpy.data.worlds.new('ContactWorld');scene.world.color=(.05,.05,.05)
 scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE'
 scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.background_type='WORLD'
 scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
 scene.render.resolution_x=1000;scene.render.resolution_y=900;scene.render.resolution_percentage=100
 bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=38;scene.camera=camera
 views=((28,-35,24),(28,35,-20)) if side=='L' else ((28,35,25),(28,35,-20))
 for i,where in enumerate(views):
  camera.location=where;camera.rotation_euler=(Vector((8,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
  scene.render.filepath=str(OUT/(side+'-'+code+'-'+equipment+'-'+str(i)+'.png'));bpy.ops.render.render(write_still=True)
print('HAND_CONTACT_REFERENCES_RENDERED')
