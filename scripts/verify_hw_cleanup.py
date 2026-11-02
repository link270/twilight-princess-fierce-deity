"""Prove rounded boots are isolated and the accepted body/back stays exact."""
import bpy,hashlib,json,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1])
CURRENT=ROOT/'work/hw-prototype/hw-tp.blend'

def snapshot(path):
 bpy.ops.wm.open_mainfile(filepath=str(path))
 rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
 result={'bones':{b.name:{'matrix':[list(row) for row in b.matrix_local],
                         'parent':b.parent.name if b.parent else None} for b in rig.data.bones},'meshes':{}}
 visible=set(json.loads((ROOT/'reports/hw-fit.json').read_text())['visible_slots'])
 all_points=[];all_faces=[]
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  index=int(o.name.split('-')[1]);points=[o.matrix_world@v.co for v in o.data.vertices]
  weights=[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices]
  faces=[tuple(p.vertices) for p in o.data.polygons]
  uvs=[tuple(v.uv) for v in o.data.uv_layers.active.data]
  result['meshes'][index]={'positions':points,'weights':weights,'faces':faces,'uvs':uvs,
                          'materials':[m.name for m in o.data.materials]}
  if index in visible:
   offset=len(all_points);all_points.extend(points);all_faces.extend(tuple(v+offset for v in face) for face in faces)
 result['body_bvh']=BVHTree.FromPolygons(all_points,all_faces)
 return result

current_hash=hashlib.sha256(CURRENT.read_bytes()).hexdigest()
boot_proof=json.loads((ROOT/'reports/boot-rounding/validation.json').read_text())
assert boot_proof['passed'] and boot_proof['actual_model_matches_generated_rounding']
assert boot_proof['actual_model_sha256']==current_hash,'Boot proof is stale; rerun verify_boot_rounding.py'
for field in ('uvs_equal_to_linear_refinement','weights_equal_to_linear_refinement',
              'original_corner_weights_exact','cuff_and_sole_positions_exact','actual_faces_uvs_weights_exact'):
 assert boot_proof[field],field
assert boot_proof['triangle_reversals']==0
old=snapshot(ROOT/'work/hw-fit-baseline/hw-tp.blend')
new=snapshot(CURRENT)
assert old['bones']==new['bones'] and len(new['bones'])==35
assert set(old['meshes'])==set(new['meshes'])==set(range(18))
report={'passed':False,'mesh_changes':{},'bones_exact':True,
        'other_17_meshes_exact':True,'topology_changed_only_boots':True,
        'actual_model_sha256':current_hash,'boot_rounding_proof':'reports/boot-rounding/validation.json'}
for index,a in old['meshes'].items():
 b=new['meshes'][index]
 if index!=15:
  assert a==b,('Unexpected body mesh change',index)
  report['mesh_changes'][index]={'exact':True,'moved_vertices':0}
  continue
 assert len(a['positions'])==1088 and len(a['faces'])==1348
 assert len(b['positions'])==1488 and len(b['faces'])==2040
 assert a['weights']==b['weights'][:len(a['weights'])],'Original boot weights changed'
 assert a['materials']==b['materials']
 changes=[]
 for p,q in zip(a['positions'],b['positions']):
  delta=(q-p).length
  if delta>1e-5:
   assert 5<p.z<34 and p.y>2,('Unexpected boot deformation region',list(p))
   changes.append(delta)
 assert min(p.z for p in a['positions'])==min(p.z for p in b['positions'])
 report['mesh_changes'][index]={'original_vertices':len(a['positions']),'current_vertices':len(b['positions']),
  'original_triangles':len(a['faces']),'current_triangles':len(b['faces']),
  'moved_original_vertices':len(changes),'max_original_vertex_shift':max(changes,default=0),
  'original_corner_weights_exact':True,'triangle_normal_reversals':boot_proof['triangle_reversals'],
  'uvs_and_added_weights':'Verified against linear refinement by current-model boot proof'}
report['cuffs_and_soles_exact']=True
# These center-channel probes approximate the planned attachment placement.
# +X local points down; +Y local points outward. They are not collision proof.
clearance=[]
for z in (118,122,126,130,134,138):
 x=7.5+(z+1.5-135)*.62
 hit_a=old['body_bvh'].ray_cast(Vector((x,100,z)),Vector((0,-1,0)),200)[0]
 hit_b=new['body_bvh'].ray_cast(Vector((x,100,z)),Vector((0,-1,0)),200)[0]
 if hit_a and hit_b:
  clearance.append({'x':x,'z':z,'body_back_before_y':hit_a.y,'body_back_after_y':hit_b.y,
   'approximate_sheath_front_before_y':11.11,'approximate_planned_sheath_front_y':16.61,
   'approximate_planned_clearance':16.61-hit_b.y})
assert clearance
assert all(abs(p['body_back_before_y']-p['body_back_after_y'])<.0001 for p in clearance)
report['sheath_rest_pose_approximate_probes']=clearance
report['attachment_offset']={'joint':'pod','local_xyz':[1.5,5.5,0],
 'local_axes':'+X down, +Y outward','acceptance':'Small clipping is accepted; positive clearance is not required.'}
report['body_back_unchanged']=True
report['scope']='Rest-pose preservation and current-model boot proof; approximate attachment probes do not guarantee animation clearance.'
assert hashlib.sha256(CURRENT.read_bytes()).hexdigest()==current_hash,'Current model changed during validation'
report['passed']=True
(ROOT/'reports/hw-fit-cleanup-validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
