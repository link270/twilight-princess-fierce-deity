"""Validate all actual saved v026 hand meshes against source FK and v025 scope."""
import sys,json,hashlib,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
from refine_hw_hands import make_articulated_hand_poser
from hand_geometry_metrics import direct_phalanx_geometry_metrics
joints=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text());C=world.copy();Ci=C.inverted();source=ROOT/'work/source-candidates/hyrule-warriors/model.dae'
locals={s:np.array([tuple(Ci@q) for q in batch[s]['raw']]) for s in 'LR'};outputs={}
slots=[('L',c,'m'+str(i)+'al_handL'+c+'_m') for i,c in enumerate('BCEFG')]+[('R',c,'m'+str(i+5)+'al_handR'+c+'_m') for i,c in enumerate('BCDEFG')]
for side,code,key in slots:
 poser=make_articulated_hand_poser(joints,side,code,binds['hand'+side].inverted(),source);outputs[key]=np.array([tuple(C@poser(p,w)) for p,w in zip(locals[side],batch[side]['source_weights'])])
expected=outputs.copy();proof=[];saved_scene_meshes={}
scene_path=ROOT/'work/hw-animation/al_hands/al_hands.blend';bpy.ops.wm.open_mainfile(filepath=str(scene_path))
for obj in bpy.data.objects:
 if obj.type!='MESH':continue
 mat=obj.data.materials[0].name
 if mat not in expected:continue
 side='L' if 'al_handL' in mat else 'R';bb=batch[side];q=np.array([tuple(obj.matrix_world@v.co) for v in obj.data.vertices]);assert q.shape==expected[mat].shape,(mat,q.shape,expected[mat].shape)
 saved_scene_meshes[mat]={'world':q.copy(),'local':np.array([tuple(v.co) for v in obj.data.vertices]),'matrix':np.array(obj.matrix_world)}
 delta=float(np.linalg.norm(q-expected[mat],axis=1).max());assert delta<1e-5,(mat,delta)
 physical=direct_phalanx_geometry_metrics(bb['raw'],q,bb['source_weights'],hand_local_points=locals[side]);assert physical['passed'],mat
 edge=finger_edge_metrics(bb['raw'],q,bb['faces'],bb['source_weights']);maxedge,p95=(4.3,1.55) if 'al_handLC' in mat else (3.5,1.4);assert edge['max_edge_stretch']<=maxedge and edge['p95_edge_stretch']<=p95,mat
 fixed=locals[side][:,0]<=1;raw=np.array(bb['raw']);cuff=float(np.linalg.norm(q-raw,axis=1)[fixed].max(initial=0));assert cuff<1e-5,(mat,cuff)
 proof.append({'material':mat,'source_helper_max_delta':delta,'phalanx_geometry':physical,'edges':edge,'saved_cuff_max_rounding_delta':cuff})
assert len(proof)==11,len(proof)
# Reconstruct the two actual body A buckets from the original animation seed,
# matching only original source face ownership/order, never trusting fit reports.
from hw_parts import component as classify_component
body_expected={};body_reference={};body_weights={};body_faces={};body_local={}
for side in 'LR':
 bind=binds['hand'+side];inverse=bind.inverted();poser=make_articulated_hand_poser(joints,side,'A',inverse,ROOT/'work/source-candidates/hyrule-warriors/model.dae');lookup={};points=[];raw=[];ws=[];fs=[];lp=[]
 for source_entry in seed:
  for face in source_entry['faces']:
   if classify_component(source_entry['mesh'],face,source_entry['weights']) is not None:continue
   sums={}
   for vi in face:
    for name,weight in source_entry['body_weights'][vi].items():sums[name]=sums.get(name,0)+weight
   if max(sums,key=sums.get)!='hand'+side:continue
   ids=[]
   for vi in face:
    key=(source_entry['mesh'],vi)
    if key not in lookup:
     point=Vector(source_entry['positions'][vi]);local=inverse@point;original_weights=source_entry['weights'][vi];posed=bind@poser(local,original_weights) if local.x>1 else point.copy();lookup[key]=len(points);points.append(tuple(posed));raw.append(tuple(point));lp.append(tuple(local));ws.append(original_weights)
    ids.append(lookup[key])
   fs.append(ids)
 body_expected[side]=np.array(points);body_reference[side]=np.array(raw);body_weights[side]=ws;body_faces[side]=fs;body_local[side]=np.array(lp)
body_path=ROOT/'work/hw-animation/hw-tp.blend';bpy.ops.wm.open_mainfile(filepath=str(body_path));bodyproof=[]
for side in 'LR':
 obj=next(o for o in bpy.data.objects if o.type=='MESH' and ('al_hand'+side+'A_m') in o.data.materials[0].name);q=np.array([tuple(obj.matrix_world@v.co) for v in obj.data.vertices]);assert q.shape==body_expected[side].shape,(side,q.shape,body_expected[side].shape);delta=float(np.linalg.norm(q-body_expected[side],axis=1).max());assert delta<3.1e-5,(side,delta)
 physical=direct_phalanx_geometry_metrics(body_reference[side],q,body_weights[side],hand_local_points=body_local[side]);assert physical['passed'],(side,physical)
 edge=finger_edge_metrics(body_reference[side],q,body_faces[side],body_weights[side]);assert edge['max_edge_stretch']<=3.5 and edge['p95_edge_stretch']<=1.4,(side,edge)
 fixed=body_local[side][:,0]<=1;cuff=float(np.linalg.norm(q-body_reference[side],axis=1)[fixed].max(initial=0));assert cuff<3.1e-5,(side,cuff)
 bodyproof.append({'material':'body-'+side+'A','vertices':len(q),'saved_vs_original_source_helper_max_delta':delta,'body_world_float32_serialization_tolerance':3.1e-5,'phalanx_geometry':physical,'edges':edge,'saved_cuff_rounding_delta':cuff})
# Check actual saved source contact vertices, not just poser parameters.
baseline_path=ROOT/'work/hw-feedback-v025-baseline/al_hands.blend';bpy.ops.wm.open_mainfile(filepath=str(baseline_path));scope={}
for obj in bpy.data.objects:
 if obj.type!='MESH':continue
 mat=obj.data.materials[0].name;side='L' if 'al_handL' in mat else 'R';code=mat.split('al_hand'+side,1)[1][0];local=np.array([tuple(v.co) for v in obj.data.vertices]);matrix=np.array(obj.matrix_world);actual=saved_scene_meshes[mat];assert np.array_equal(matrix,actual['matrix']),mat
 if side=='L' and code in 'BE':
  protected=locals[side][:,0]>=4.5;fixed=locals[side][:,0]<=1;assert np.array_equal(local[protected],actual['local'][protected]),(mat,'grip changed');assert np.array_equal(local[fixed],actual['local'][fixed]),(mat,'cuff changed')
  scope[mat]={'grip_vertices_bit_exact':int(protected.sum()),'cuff_vertices_bit_exact':int(fixed.sum()),'correction_confined_to_wrist':True}
 elif code!='G':
  assert np.array_equal(local,actual['local']),mat;scope[mat]={'entire_shape_bit_exact':True}
 else:scope[mat]={'thumb_only':'reports/idle-thumbs-v026/final-validation.json'}
report={'passed':True,'version':'0.2.6','saved_static_pose_count':len(proof),'saved_body_fallback_pose_count':len(bodyproof),'all_actual_saved_13_match_helper':True,'all_13_source_pose_geometries_rigid':True,'source_helper_sha256':hashlib.sha256((ROOT/'scripts/refine_hw_hands.py').read_bytes()).hexdigest(),'accepted_saved_scene_vs_v025':scope,'body_A_poses':bodyproof,'poses':proof,'max_saved_vs_helper_delta':max([r['source_helper_max_delta'] for r in proof]+[r['saved_vs_original_source_helper_max_delta'] for r in bodyproof]),'limitations':'Saved mesh/native-transform fixtures; live gameplay quality remains external.'}
(ROOT/'reports/hand-feedback-v026-integrated-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('V026_ALL_13_SAVED_HANDS_PASSED',report['max_saved_vs_helper_delta'])
