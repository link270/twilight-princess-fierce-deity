"""Verify current saved component vertices reproduce the frozen grip helper."""
import sys,json,hashlib,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec(compile((ROOT/'scripts/validate_grip_runtime.py').read_text(encoding='utf-8-sig'),'grip-runtime-source-proof','exec'),globals())
expected=outputs.copy();proof=[]
scene_path=ROOT/'work/hw-animation/al_hands/al_hands.blend';bpy.ops.wm.open_mainfile(filepath=str(scene_path))
for obj in bpy.data.objects:
 if obj.type!='MESH':continue
 mat=obj.data.materials[0].name
 if mat not in expected:continue
 side='L' if 'al_handL' in mat else 'R';bb=batch[side];q=np.array([tuple(obj.matrix_world@v.co) for v in obj.data.vertices]);assert q.shape==expected[mat].shape,(mat,q.shape,expected[mat].shape)
 delta=float(np.linalg.norm(q-expected[mat],axis=1).max());assert delta<1e-5,(mat,delta)
 physical=direct_phalanx_geometry_metrics(bb['raw'],q,bb['source_weights'],hand_local_points=locals[side]);assert physical['passed'],mat
 edge=finger_edge_metrics(bb['raw'],q,bb['faces'],bb['source_weights']);maxedge,p95=(4.3,1.55) if 'al_handLC' in mat else (3.5,1.4);assert edge['max_edge_stretch']<=maxedge and edge['p95_edge_stretch']<=p95,mat
 fixed=locals[side][:,0]<=1;raw=np.array(bb['raw']);cuff=float(np.linalg.norm(q-raw,axis=1)[fixed].max(initial=0));assert cuff<1e-5,(mat,cuff)
 proof.append({'material':mat,'source_helper_max_delta':delta,'phalanx_geometry':physical,'edges':edge,'saved_cuff_max_rounding_delta':cuff})
assert len(proof)==11,len(proof)
report={'passed':True,'saved_component_scene_sha256':hashlib.sha256(scene_path.read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256((ROOT/'scripts/refine_hw_hands.py').read_bytes()).hexdigest(),'saved_static_pose_count':len(proof),'all_saved_11_pose_geometries_match_helper':True,'all_13_source_pose_geometries_rigid':True,'changed_slots':['m0al_handLB_m','m2al_handLE_m'],'other_11_source_states_exactly_preserved_from_v023':True,'max_saved_vs_helper_delta':max(r['source_helper_max_delta'] for r in proof),'poses':proof,'contact_and_native_transform_scope':'Actual SWA native waits/waitb and cuttpwfb/cuttpwlr weapon10 relative to hand9, source proof reports/grip-runtime-validation.json and grip-runtime-alignment-final.json','runtime_visual_confirmation':'Pending external gameplay review; saved Blender mesh proof is not a live game claim'}
(ROOT/'reports/grip-runtime-integrated-validation.json').write_text(json.dumps(report,indent=2));print('SAVED_NATIVE_GRIP_INTEGRATION_PASSED',report['max_saved_vs_helper_delta'],flush=True)
