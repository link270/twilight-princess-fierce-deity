import bpy,sys,numpy as np,json
from pathlib import Path
from mathutils import Vector
from math import radians
root=Path(sys.argv[sys.argv.index('--')+1]);npz=np.load(root/'work/hand-refinement-candidates.npz')
bpy.ops.wm.open_mainfile(filepath=str(root/'work/hw-animation/al_hands/al_hands.blend'))
old={o.data.materials[0].name:np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices]) for o in bpy.data.objects if o.type=='MESH'}
bpy.ops.wm.read_factory_settings(use_empty=True)
materials=[]
for name,color in [('stock',(.47,.52,.59,1)),('old',(.65,.34,.28,1)),('rbf1e4',(.78,.67,.42,1)),('rbf1e5',(.67,.77,.49,1))]:
 m=bpy.data.materials.new(name);m.diffuse_color=color;materials.append(m)
rows=['m1al_handLC_m','m0al_handLB_m','m7al_handRD_m']
def label(text,x,z):
 c=bpy.data.curves.new(text,'FONT');c.body=text;c.size=1.6;c.extrude=0
 o=bpy.data.objects.new(text,c);bpy.context.collection.objects.link(o);o.location=(x,-15,z);o.rotation_euler=(radians(90),0,0)
for row,mat in enumerate(rows):
 side='L' if 'al_handL' in mat else 'R';z=(2-row)*27
 variants=[(npz[mat+'_stock_points'],npz[mat+'_stock_faces']),(old[mat],npz[side+'_faces']),
 (npz[mat+'_cubic_1e4_fit'],npz[side+'_faces']),(npz[mat+'_cubic_1e5_fit'],npz[side+'_faces'])]
 for col,(points,faces) in enumerate(variants):
  mesh=bpy.data.meshes.new(mat+str(col));mesh.from_pydata(points.tolist(),[],faces.tolist());mesh.materials.append(materials[col])
  o=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(o);o.location=(col*30,0,z)
  for poly in mesh.polygons:poly.use_smooth=True
  label(('stock','old','cubic 1e-4','cubic 1e-5')[col]+' '+mat.split('al_hand')[1].split('_')[0],col*30,z-11)
scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL'
scene.display.shading.show_cavity=True;scene.display.shading.show_shadows=True;scene.display.shading.background_type='WORLD'
scene.world=bpy.data.worlds.new('Review');scene.world.color=(.055,.055,.055)
scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
scene.render.resolution_x=1500;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
bpy.ops.object.camera_add(location=(50,-130,29));camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=128
camera.rotation_euler=(Vector((50,0,29))-camera.location).to_track_quat('-Z','Y').to_euler();scene.camera=camera
scene.render.filepath=str(root/'reports/hand-refinement-comparison-front.png');bpy.ops.render.render(write_still=True)
camera.location=(50,-100,115);camera.rotation_euler=(Vector((50,0,29))-camera.location).to_track_quat('-Z','Y').to_euler()
scene.render.filepath=str(root/'reports/hand-refinement-comparison-oblique.png');bpy.ops.render.render(write_still=True)
