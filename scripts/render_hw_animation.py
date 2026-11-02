"""Render the separated component assembly and controlled animation poses."""
import bpy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from math import radians
from mathutils import Matrix,Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]);OUT=ROOT/'reports/hw-animation-review';OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/hw-tp.blend'))
scene=bpy.context.scene;body=list(scene.objects);bodyrig=next(o for o in body if o.type=='ARMATURE')
visible=set(json.loads((ROOT/'reports/hw-animation-fit.json').read_text())['visible_slots'])
for o in body:
 if o.type=='MESH':o.hide_render=int(o.name.split('-')[1]) not in visible
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'};xml=ET.parse(ROOT/'work/stock-dae/al.dae').getroot();binds={}
for skin in xml.findall('.//c:skin',ns):
 nr=skin.find("c:joints/c:input[@semantic='JOINT']",ns).get('source')[1:];mr=skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']",ns).get('source')[1:]
 names=skin.find(f"c:source[@id='{nr}']/c:Name_array",ns).text.split();v=list(map(float,skin.find(f"c:source[@id='{mr}']/c:float_array",ns).text.split()))
 for i,n in enumerate(names):binds[n]=bodyrig.matrix_world@Matrix([v[i*16+j*4:i*16+j*4+4] for j in range(4)]).inverted()

def append(name):
 path=ROOT/'work/hw-animation'/name/(name+'.blend')
 with bpy.data.libraries.load(str(path),link=False) as (source,target):target.objects=source.objects
 objects=[o for o in target.objects if o]
 for o in objects:scene.collection.objects.link(o)
 return objects,next(o for o in objects if o.type=='ARMATURE')

parts={}
for name in ('al_head','al_face'):
 objs,rig=append(name);attachment=binds['head']@rig.matrix_world.inverted()
 roots=[o for o in objs if o.parent not in objs]
 for o in roots:o.matrix_world=attachment@o.matrix_world
 for o in objs:
  if o.type=='MESH':o.hide_render=len(o.data.polygons)<=1
 parts[name]=(objs,rig)
scene.world=bpy.data.worlds.new('AnimationReviewWorld');scene.world.color=(.055,.055,.055)
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE'
scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.background_type='WORLD'
scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
scene.render.resolution_x=1000;scene.render.resolution_y=900;scene.render.resolution_percentage=100
bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';scene.camera=camera

def render(name,location,target,scale):
 camera.location=location;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale
 scene.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)

render('face-rest',(60,-140,169),(0,-3,160),43)
face=parts['al_face'][1]
for name,axis,value in [('chin',2,8),('mouth',2,5),('mayuL',2,6),('mayuR',2,-6)]:
 b=face.pose.bones[name];b.rotation_mode='XYZ';b.rotation_euler[axis]=radians(value)
bpy.context.view_layer.update();render('face-deformed',(60,-140,169),(0,-3,160),43)
for b in face.pose.bones:b.rotation_euler=(0,0,0)
render('hat-rest',(180,100,179),(0,20,164),90)
hat=parts['al_head'][1]
for name,axis,value in [('z_cap1',2,15),('z_cap2',2,20),('z_cap3',2,-12),('hairL1',2,8)]:
 b=hat.pose.bones[name];b.rotation_mode='XYZ';b.rotation_euler[axis]=radians(value)
bpy.context.view_layer.update();render('hat-deformed',(180,100,179),(0,20,164),90)
for b in hat.pose.bones:b.rotation_euler=(0,0,0)
# Inspect one side of the stock-selected grip shapes at the actual wrist bind.
objs,rig=append('al_hands');attachment=binds['handL']@rig.matrix_world.inverted()
for o in [o for o in objs if o.parent not in objs]:o.matrix_world=attachment@o.matrix_world
for o in objs:
 if o.type=='MESH':o.hide_render=True
for o in body:
 if o.type=='MESH' and int(o.name.split('-')[1]) in (0,1):o.hide_render=True
for code in ('B','C','E','F','G'):
 for o in objs:
  if o.type=='MESH':o.hide_render=('al_handL'+code+'_m') not in o.data.materials[0].name
 render('hand-L-'+code,(95,-70,155),(80,0,137),37)
(root_report:=ROOT/'reports/hw-animation-assembly-preview.json').write_text(json.dumps({'rendered':['face-rest','face-deformed','hat-rest','hat-deformed','hand-L-B','hand-L-C','hand-L-E','hand-L-F','hand-L-G'],'shader':'Diffuse-only inspection; current in-game silver materials are unchanged.','runtime_visual_validation':'pending'},indent=2))
print('ANIMATION_PREVIEWS_RENDERED')
