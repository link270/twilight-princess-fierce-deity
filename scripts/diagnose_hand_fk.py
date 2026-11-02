import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
from refine_hw_hands import make_articulated_hand_poser
from hand_geometry_metrics import direct_phalanx_geometry_metrics
sidecar=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text());C=world.copy();Ci=C.inverted();reports=[];artifacts={}
for pose in poses+ [{'material':'idle-LA'},{'material':'idle-RA'}]:
 mat=pose['material'];side='L' if ('al_handL' in mat or mat=='idle-LA') else 'R';code='A' if mat.startswith('idle') else mat.split('al_hand')[1][1];b=batch[side]
 poser=make_articulated_hand_poser(sidecar,side,code,binds['hand'+side].inverted(),ROOT/'work/source-candidates/hyrule-warriors/model.dae')
 local=[Ci@q for q in b['raw']];out=np.array([tuple(C@poser(q,w)) for q,w in zip(local,b['source_weights'])]);metrics=finger_edge_metrics(b['raw'],out,b['faces'],b['source_weights'])
 fixed=max(((Vector(q)-ref).length for q,ref in zip(out,b['raw']) if (Ci@ref).x<=1),default=0)
 groups={}
 for i,(q,weights) in enumerate(zip(local,b['source_weights'])):
  if q.x<3 or len(weights)!=1:continue
  name,weight=next(iter(weights.items()))
  if weight>.99999 and name in poser.rotations:groups.setdefault(name,[]).append(i)
 shape_errors=[]
 for name,ids in groups.items():
  if len(ids)<4:continue
  before=np.array(b['raw'])[ids];after=out[ids]
  sig0=np.linalg.svd(before-before.mean(axis=0),compute_uv=False);sig1=np.linalg.svd(after-after.mean(axis=0),compute_uv=False)
  if min(sig0)>1e-5:shape_errors.append({'bone':name,'vertices':len(ids),'relative_singular_value_error':float(np.max(np.abs(sig1/sig0-1)))})
 report={'material':mat,'poser':poser.report,'finger_edges':metrics,'max_cuff_shift':fixed,'same_bone_shape_checks':shape_errors,
  'max_same_bone_cross_section_relative_error':max((v['relative_singular_value_error'] for v in shape_errors),default=0)}
 report['direct_phalanx_geometry']=direct_phalanx_geometry_metrics(b['raw'],out,b['source_weights'],hand_local_points=[tuple(q) for q in local])
 limits=(4.3,1.55) if mat=='m1al_handLC_m' else (3.5,1.4)
 report['finger_edge_limits']={'max':limits[0],'p95':limits[1]}
 report['passed']=bool(report['direct_phalanx_geometry']['passed'] and fixed<1e-8 and metrics['max_edge_stretch']<=limits[0] and metrics['p95_edge_stretch']<=limits[1] and poser.report['max_joint_chain_length_error']<.001 and poser.report['max_skin_rotation_orthogonality_error']<.001 and poser.report['max_skin_rotation_determinant_error']<.001)
 reports.append(report);artifacts[mat]=out
 print(mat,'edge',metrics['max_edge_stretch'],metrics['p95_edge_stretch'],'length',poser.report['max_joint_chain_length_error'],'shape',report['max_same_bone_cross_section_relative_error'],flush=True)
np.savez_compressed(ROOT/'work/hand-fk-default.npz',**artifacts)
(ROOT/'reports/hand-fk-default-validation.json').write_text(json.dumps({'passed':len(reports)==13 and all(r['passed'] for r in reports),'poses':reports},indent=2))
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'))
for o in bpy.data.objects:
 if o.type!='MESH':continue
 key=o.data.materials[0].name;inv=o.matrix_world.inverted()
 for vertex,q in zip(o.data.vertices,artifacts[key]):vertex.co=inv@Vector(q)
 o.data.update()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'work/hand-fk-default.blend'))

assert len(reports)==13 and all(r['passed'] for r in reports), 'Physical hand geometry gates failed'
print('ALL_13_V022_ARTICULATED_HANDS_PHYSICAL_VALIDATION_PASSED')
