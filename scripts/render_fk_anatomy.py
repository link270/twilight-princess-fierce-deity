import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
poses=np.load(ROOT/'work/hand-fk-default.npz');bpy.ops.wm.read_factory_settings(use_empty=True)
materials=[]
for name,color in [('palm',(.30,.34,.40,1)),('digits',(.82,.70,.49,1)),('thumb',(.86,.41,.19,1))]:
 m=bpy.data.materials.new(name);m.diffuse_color=color;materials.append(m)
def create(label,ps,side,x,z):
 b=batch[side];mesh=bpy.data.meshes.new(label);mesh.from_pydata(np.asarray(ps).tolist(),[],b['faces']);mesh.materials.clear()
 for m in materials:mesh.materials.append(m)
 thumb={0x19,0x21,0x2b} if side=='L' else {0x1a,0x22,0x2c}
 for poly,face in zip(mesh.polygons,b['faces']):
  tw=sum(w for vi in face for name,w in b['source_weights'][vi].items() if int(name[2:],16) in thumb)
  finger=all(b['source_id'][vi]=='sm_6' for vi in face);poly.material_index=2 if tw>.5 else (1 if finger else 0);poly.use_smooth=True
 o=bpy.data.objects.new(label,mesh);bpy.context.collection.objects.link(o);o.location=(x,0,z)
 c=bpy.data.curves.new(label,'FONT');c.body=label;c.size=1.3;text=bpy.data.objects.new(label,c);bpy.context.collection.objects.link(text);text.location=(x,-15,z-11);text.rotation_euler=(1.5707963,0,0)
for row,(label,key) in enumerate([('REST',None),('IDLE A','idle-{}A'),('GRIP B','m{}al_hand{}B_m'),('GRIP C','m{}al_hand{}C_m')]):
 for col,side in enumerate('LR'):
  if key is None:ps=batch[side]['raw']
  elif label=='IDLE A':ps=poses[key.format(side)]
  elif label=='GRIP B':ps=poses[key.format(0 if side=='L' else 5,side)]
  else:ps=poses[key.format(1 if side=='L' else 6,side)]
  create(side+' '+label,ps,side,col*35,(3-row)*27)
scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_cavity=True;scene.display.shading.show_shadows=True;scene.display.shading.background_type='WORLD';scene.world=bpy.data.worlds.new('Anatomy');scene.world.color=(.055,.055,.055)
scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast';scene.render.resolution_x=1500;scene.render.resolution_y=1900;scene.render.resolution_percentage=100
bpy.ops.object.camera_add(location=(28,-120,90));cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=120;cam.rotation_euler=(Vector((28,0,38))-cam.location).to_track_quat('-Z','Y').to_euler();scene.camera=cam
scene.render.filepath=str(ROOT/'reports/hand-fk-anatomy-palm.png');bpy.ops.render.render(write_still=True)
cam.location=(28,120,15);cam.rotation_euler=(Vector((28,0,38))-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(ROOT/'reports/hand-fk-anatomy-back.png');bpy.ops.render.render(write_still=True)
