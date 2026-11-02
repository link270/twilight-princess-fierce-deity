"""Focused boot geometry proof and matching before/after renders (no exports)."""
import bpy, hashlib, json, sys
from pathlib import Path
from mathutils import Vector
from collections import defaultdict
ROOT = Path(sys.argv[sys.argv.index('--')+1])
sys.path.insert(0,str(ROOT/'scripts'))
from round_hw_boots import round_boot_rear
OUT = ROOT/'reports/boot-rounding'; OUT.mkdir(parents=True,exist_ok=True)
BASELINE = ROOT/'work/hw-animation-baseline/hw-tp.blend'
CURRENT = ROOT/'work/hw-prototype/hw-tp.blend'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
current_hash=digest(CURRENT)

def snapshot(o):
 return {'positions':[o.matrix_world@v.co for v in o.data.vertices],
  'faces':[tuple(p.vertices) for p in o.data.polygons],
  'uvs':[tuple(d.uv) for d in o.data.uv_layers.active.data],
  'weights':[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices],
  'materials':[m.name for m in o.data.materials]}
bpy.ops.wm.open_mainfile(filepath=str(CURRENT))
actual={o.name:snapshot(o) for o in bpy.context.scene.objects if o.type=='MESH'}
bpy.ops.wm.open_mainfile(filepath=str(BASELINE))
# The preserved blend is byte-identical; resolve its relocated relative images
# only in this disposable session so review renders retain the accepted atlas.
for image in bpy.data.images:
 if image.source=='FILE':
  candidate=ROOT/'work/hw-prototype'/Path(image.filepath).name
  if candidate.is_file():image.filepath=str(candidate);image.reload()
scene=bpy.context.scene
boot=bpy.data.objects['mesh-15']
assert (len(boot.data.vertices),len(boot.data.polygons))==(1088,1348)
others={o.name:snapshot(o) for o in scene.objects if o.type=='MESH' and o!=boot}
original=snapshot(boot)
baseline=boot.copy();baseline.data=boot.data.copy();baseline.name='boot-original';scene.collection.objects.link(baseline)
reference=boot.copy();reference.data=boot.data.copy();reference.name='boot-simple-reference';scene.collection.objects.link(reference)
round_boot_rear(reference,strength=0)
simple=snapshot(reference)
report=round_boot_rear(boot)
rounded=snapshot(boot)
actual_boot=actual['mesh-15']
for key in ('faces','uvs','weights','materials'):
 assert actual_boot[key]==rounded[key],('Current model mismatch',key)
assert len(actual_boot['positions'])==len(rounded['positions'])
current_position_error=max((a-b).length for a,b in zip(actual_boot['positions'],rounded['positions']))
assert current_position_error<=1e-5,current_position_error
for key in ('faces','uvs','weights','materials'):
 assert simple[key]==rounded[key],key
for name,data in others.items():
 assert data==snapshot(bpy.data.objects[name]),name
 assert data==actual[name],('Current non-boot mesh differs',name)
assert original['materials']==rounded['materials']
assert report['original_ground_z']==report['rounded_ground_z']
assert len(original['positions'])<len(rounded['positions'])
# Source corners retain exact skinning; added points match linear reference.
assert original['weights']==rounded['weights'][:len(original['weights'])]
assert max(abs(sum(w.values())-1) for w in rounded['weights'])<1e-5
changed=[]; seam=defaultdict(list); mincos=1
for i,(a,b) in enumerate(zip(simple['positions'],rounded['positions'])):
 d=b-a;seam[tuple(round(x,4) for x in a)].append(d)
 if d.length>1e-5:
  assert 5<a.z<34 and a.y>2,(i,list(a))
  changed.append(i)
# Cuff and sole atlas corners remain fixed, including within the height window.
for poly in boot.data.polygons:
 for li in poly.loop_indices:
  uv=boot.data.uv_layers.active.data[li].uv
  x,y=(uv.x%1)*1024,(1-(uv.y%1))*1024
  if not (740<=x<=1024 and 375<=y<=650):
   vi=boot.data.loops[li].vertex_index
   assert (simple['positions'][vi]-rounded['positions'][vi]).length<1e-6
# UV seams are duplicated vertices and must retain coincident positions.
max_seam=max(((a-b).length for ds in seam.values() for a in ds for b in ds),default=0)
assert max_seam<1e-4,max_seam
for tri in rounded['faces']:
 a,b,c=[simple['positions'][i] for i in tri]; n=(b-a).cross(c-a)
 a,b,c=[rounded['positions'][i] for i in tri]; m=(b-a).cross(c-a)
 if n.length>1e-9:
  assert m.length>n.length*.05
  cosine=n.normalized().dot(m.normalized());mincos=min(mincos,cosine);assert cosine>0
report.update(passed=True,uvs_equal_to_linear_refinement=True,weights_equal_to_linear_refinement=True,
 original_corner_weights_exact=True,other_body_meshes_exact=True,materials_exact=True,
 cuff_and_sole_positions_exact=True,max_coincident_seam_delta=max_seam,
 minimum_verified_normal_cosine=mincos,
 baseline_path=str(BASELINE.relative_to(ROOT)),baseline_sha256=digest(BASELINE),
 actual_model_path=str(CURRENT.relative_to(ROOT)),actual_model_sha256=current_hash,
 actual_model_matches_generated_rounding=True,current_max_position_error=current_position_error,
 actual_faces_uvs_weights_exact=True,
 scope='Rest-pose geometry and synthetic bend only; no game export or live mod changes.')
bpy.data.objects.remove(reference,do_unlink=True)
baseline.hide_render=True;baseline.hide_viewport=True
visible=set(json.loads((ROOT/'reports/hw-fit.json').read_text())['visible_slots'])
for o in scene.objects:
 if o.type=='MESH' and o.name.startswith('mesh-'):o.hide_render=int(o.name.split('-')[1]) not in visible
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE'
scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.background_type='WORLD'
scene.world=bpy.data.worlds.new('BootRoundReview');scene.world.color=(.06,.06,.06)
scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
scene.render.resolution_x=1100;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';scene.camera=camera
for name,location,target,scale in [('back',(70,180,48),(0,0,24),72),('side',(180,0,40),(0,-1,23),70)]:
 camera.location=location;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale
 for state in ('before','after'):
  boot.hide_render=state=='before';baseline.hide_render=state=='after';baseline.hide_viewport=False
  scene.render.filepath=str(OUT/(name+'-'+state+'.png'));bpy.ops.render.render(write_still=True)
# Compare interpolation under the same synthetic lower-leg bend.
rig=next(o for o in scene.objects if o.type=='ARMATURE')
from math import radians
rig.pose.bones['legL2'].rotation_mode='XYZ';rig.pose.bones['legL2'].rotation_euler.x=radians(-40)
rig.pose.bones['footL'].rotation_mode='XYZ';rig.pose.bones['footL'].rotation_euler.x=radians(20)
boot.hide_render=False;baseline.hide_render=True
scene.render.filepath=str(OUT/'side-bend.png');bpy.ops.render.render(write_still=True)
assert digest(CURRENT)==current_hash,'Current model changed during validation'
(OUT/'validation.json').write_text(json.dumps(report,indent=2))
print('BOOT_ROUNDING_VALIDATION',json.dumps(report))
