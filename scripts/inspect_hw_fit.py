"""Inspect initial HW fitting against source boots and TP sheath attachment."""
import bpy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from math import radians
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1]);OUT=ROOT/('reports/fit-review-before' if '--baseline' in sys.argv else 'reports/fit-review');OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/('work/hw-fit-baseline/hw-tp.blend' if '--baseline' in sys.argv else 'work/hw-prototype/hw-tp.blend')))
scene=bpy.context.scene
body=[o for o in scene.objects if o.type=='MESH']
rig=next(o for o in scene.objects if o.type=='ARMATURE')
visible=set(json.loads((ROOT/'reports/hw-fit.json').read_text())['visible_slots'])
for o in body:o.hide_render=int(o.name.split('-')[1]) not in visible
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
root=ET.parse(ROOT/'work/stock-dae/al.dae').getroot()
invbind={}
for skin in root.findall('.//c:skin',ns):
 name_ref=skin.find("c:joints/c:input[@semantic='JOINT']",ns).get('source')[1:]
 matrix_ref=skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']",ns).get('source')[1:]
 names=skin.find(f"c:source[@id='{name_ref}']/c:Name_array",ns).text.split()
 values=list(map(float,skin.find(f"c:source[@id='{matrix_ref}']/c:float_array",ns).text.split()))
 for i,n in enumerate(names):invbind[n]=Matrix([values[i*16+j*4:i*16+j*4+4] for j in range(4)])
values=list(map(float,root.find(".//c:node[@sid='pod']/c:matrix",ns).text.split()))
pod_local=Matrix([values[j*4:j*4+4] for j in range(4)])
pod=rig.matrix_world@invbind['backbone2'].inverted()@pod_local
assert (pod.translation-(rig.matrix_world@rig.data.bones['pod'].head_local)).length<.001
if '--baseline' not in sys.argv:pod=pod@Matrix.Translation((1.5,5.5,0))
old=set(bpy.data.objects)
bpy.ops.wm.collada_import(filepath=str(ROOT/'work/equipment-dae/al_poda/al_poda.dae'),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False)
equipment=[o for o in bpy.data.objects if o not in old]
sheath=[o for o in equipment if o.type=='MESH']
for o in sheath:
 o.parent=None;o.modifiers.clear();o.matrix_world=pod
 for m in o.data.materials:
  if m.use_nodes:
   tex=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
   if tex:m.node_tree.nodes.active=tex[0]
# Measure the sheath center line against the replacement and original body.
vertices=[o.matrix_world@v.co for o in body if not o.hide_render for v in o.data.vertices]
report={'pod_matrix':[list(row) for row in pod],'sheath':{},'boot':{}}
for o in sheath:
 points=[o.matrix_world@v.co for v in o.data.vertices]
 report['sheath'][o.name]={'bounds':[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]]}
# Pinpoint extreme heel vertices and the retained shading splits.
boot=next(o for o in body if o.name=='mesh-15')
boot.data.calc_normals_split()
points=[boot.matrix_world@v.co for v in boot.data.vertices]
report['boot']['bounds']=[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]]
report['boot']['rear_vertices']=sorted([{'index':v.index,'point':list(p),'weights':{boot.vertex_groups[g.group].name:g.weight for g in v.groups}} for v,p in zip(boot.data.vertices,points)],key=lambda x:x['point'][1],reverse=True)[:20]
report['boot']['custom_normals']=boot.data.has_custom_normals
(OUT/'inspection.json').write_text(json.dumps(report,indent=2))
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE'
scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.background_type='WORLD'
scene.world=bpy.data.worlds.new('FitReviewWorld');scene.world.color=(.06,.06,.06)
scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
scene.render.resolution_x=1100;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';scene.camera=camera
for name,location,target,scale in [
 ('back',(110,290,170),(0,10,130),105),
 ('back-side',(230,100,155),(0,10,132),100),
 ('boots-back',(70,180,48),(0,0,24),72),
 ('boots-side',(180,0,40),(0,-1,23),70)]:
 camera.location=location;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale
 scene.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'equipment-check.blend'))
print('FIT_REVIEW_RENDERED')
