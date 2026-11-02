import sys, numpy as np, bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
final=np.load(ROOT/'work/hand-fk-default.npz')
bpy.ops.wm.read_factory_settings(use_empty=True)
materials=[]
for name,color in [('palm',(.30,.34,.40,1)),('digits',(.82,.70,.49,1)),('thumb',(.86,.41,.19,1))]:
 m=bpy.data.materials.new(name);m.diffuse_color=color;materials.append(m)
scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_cavity=True;scene.display.shading.show_shadows=True;scene.display.shading.background_type='WORLD';scene.world=bpy.data.worlds.new('ThumbQA');scene.world.color=(.055,.055,.055)
scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast';scene.render.resolution_x=1400;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=27;scene.camera=cam
for side,key in [('L','m0al_handLB_m'),('R','m6al_handRC_m')]:
 b=batch[side];thumb={0x19,0x21,0x2b} if side=='L' else {0x1a,0x22,0x2c}
 for label,points in [('rest',b['raw']),('grip',final[key])]:
  mesh=bpy.data.meshes.new(side+label);mesh.from_pydata(np.asarray(points).tolist(),[],b['faces'])
  for material in materials:mesh.materials.append(material)
  for poly,face in zip(mesh.polygons,b['faces']):
   tw=sum(w for vi in face for name,w in b['source_weights'][vi].items() if int(name[2:],16) in thumb)
   digit=all(b['source_id'][vi]=='sm_6' for vi in face);poly.material_index=2 if tw>.5 else (1 if digit else 0);poly.use_smooth=True
  obj=bpy.data.objects.new(side+label,mesh);bpy.context.collection.objects.link(obj)
  cam.location=(12,-45 if side=='L' else 45,18 if side=='L' else -18)
  cam.rotation_euler=(Vector((10,0,1 if side=='L' else -1))-cam.location).to_track_quat('-Z','Y').to_euler()
  scene.render.filepath=str(ROOT/f'reports/hand-fk-{side}-thumb-{label}.png');bpy.ops.render.render(write_still=True)
  bpy.data.objects.remove(obj,do_unlink=True)
