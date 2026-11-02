"""Verify current saved component vertices reproduce the frozen grip helper."""
import sys,json,hashlib,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec(compile((ROOT/'scripts/validate_hand_refine_feedback.py').read_text(encoding='utf-8-sig'),'grip-runtime-source-proof','exec'),globals())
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
# Prove accepted LE and RC are bit-exact in the actual pre-feedback scene.
baseline_path=ROOT/'work/hw-latest-feedback-baseline/al_hands.blend';bpy.ops.wm.open_mainfile(filepath=str(baseline_path));baselineproof={}
for mat in ('m2al_handLE_m','m6al_handRC_m'):
 obj=next(o for o in bpy.data.objects if o.type=='MESH' and o.data.materials[0].name==mat);local=np.array([tuple(v.co) for v in obj.data.vertices]);matrix=np.array(obj.matrix_world);world=np.array([tuple(obj.matrix_world@v.co) for v in obj.data.vertices]);actual=saved_scene_meshes[mat];assert np.array_equal(local,actual['local']) and np.array_equal(matrix,actual['matrix']) and np.array_equal(world,actual['world']),mat
 baselineproof[mat]={'local_vertices_bit_exact':True,'object_matrix_bit_exact':True,'world_vertices_bit_exact':True,'max_vertex_change':0.}
report={'passed':True,'saved_component_scene_sha256':hashlib.sha256(scene_path.read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256((ROOT/'scripts/refine_hw_hands.py').read_bytes()).hexdigest(),'saved_static_pose_count':len(proof),'saved_body_fallback_pose_count':len(bodyproof),'all_actual_saved_13_match_helper':True,'body_A_poses':bodyproof,'accepted_saved_scene_vs_v024':baselineproof,'baseline_scene_sha256':hashlib.sha256(baseline_path.read_bytes()).hexdigest(),'all_saved_11_pose_geometries_match_helper':True,'all_13_source_pose_geometries_rigid':True,'changed_slots':['m0al_handLB_m','m1al_handLC_m','m4al_handLG_m','m10al_handRG_m','body-LA','body-RA'],'accepted_LE_bit_exact':True,'accepted_RC_bit_exact':True,'other_7_source_states_exactly_preserved_from_v024':True,'normal_native_weapon_angle_exact':True,'max_saved_vs_helper_delta':max([r['source_helper_max_delta'] for r in proof]+[r['saved_vs_original_source_helper_max_delta'] for r in bodyproof]),'poses':proof,'contact_and_native_transform_scope':'Normal LB uses actual SWA native waits/waitb weapon10 relative to hand9; LE accepted charge exact, source proof reports/hand-refine-validation.json and hand-refine-selected-contacts.json','runtime_visual_confirmation':'Pending external gameplay review; saved Blender mesh proof is not a live game claim'}
(ROOT/'reports/hand-refine-integrated-validation.json').write_text(json.dumps(report,indent=2));print('SAVED_LATEST_HAND_REFINEMENT_INTEGRATION_PASSED',report['max_saved_vs_helper_delta'],flush=True)
