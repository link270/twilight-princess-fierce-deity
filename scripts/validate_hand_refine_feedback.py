"""Prove grip slot selection, exact isolation, rigid shafts and fixed cuffs."""
import sys,json,numpy as np,bpy,importlib.util,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
from refine_hw_hands import make_articulated_hand_poser
from hand_geometry_metrics import direct_phalanx_geometry_metrics
spec=importlib.util.spec_from_file_location('hand_refine_v024',ROOT/'work/hand-refine-v024-reference.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
joints=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text());C=world.copy();Ci=C.inverted();source=ROOT/'work/source-candidates/hyrule-warriors/model.dae'
changes={};physical={};cuffs={};edges={};outputs={};localoutputs={};baseline={};posers={};locals={s:np.array([tuple(Ci@q) for q in batch[s]['raw']]) for s in 'LR'}
slots=[('L',c,'m'+str(i)+'al_handL'+c+'_m') for i,c in enumerate('BCEFG')]+[('R',c,'m'+str(i+5)+'al_handR'+c+'_m') for i,c in enumerate('BCDEFG')]+[('L','A','body-LA'),('R','A','body-RA')]
for side,code,key in slots:
 b=batch[side];p0=locals[side];args=(joints,side,code,binds['hand'+side].inverted(),source)
 current=make_articulated_hand_poser(*args);prior=old.make_articulated_hand_poser(*args)
 q=np.array([tuple(current(p,w)) for p,w in zip(p0,b['source_weights'])]);a=np.array([tuple(prior(p,w)) for p,w in zip(p0,b['source_weights'])]);out=np.array([tuple(C@Vector(p)) for p in q]);outputs[key]=out;localoutputs[key]=q;baseline[key]=a;posers[key]=current
 changes[key]=float(np.linalg.norm(q-a,axis=1).max());physical[key]=direct_phalanx_geometry_metrics(b['raw'],out,b['source_weights'],hand_local_points=p0);edges[key]=finger_edge_metrics(b['raw'],out,b['faces'],b['source_weights']);cuffs[key]=float(np.linalg.norm(q-p0,axis=1)[p0[:,0]<=1].max(initial=0))
 assert physical[key]['passed'],key
 assert edges[key]['max_edge_stretch']<=(4.3 if side=='L' and code=='C' else 3.5),key
 assert edges[key]['p95_edge_stretch']<=(1.55 if side=='L' and code=='C' else 1.4),key
 assert cuffs[key]==0.,key
selected={'m0al_handLB_m','m1al_handLC_m','m4al_handLG_m','m10al_handRG_m','body-LA','body-RA'};assert all(d==0 for key,d in changes.items() if key not in selected)
# Quantify the intended opposing thumb against index, not just against handle.
thumbindex={};side='L';b=batch[side];weights=b['source_weights'];indexbones={'b_001B','b_0023','b_002D'}
faces=[f for f in b['faces'] if all(sum(weights[i].get(n,0) for n in indexbones)>.6 for i in f)]
tids=[i for i,w in enumerate(weights) if w.get('b_002B',0)>.95]
for label,q in [('v024',baseline['m0al_handLB_m']),('selected',localoutputs['m0al_handLB_m'])]:
 tree=BVHTree.FromPolygons([Vector(p) for p in q],faces,all_triangles=True);ds=np.array([tree.find_nearest(Vector(q[i]))[3] for i in tids]);thumbindex[label]={'thumb_tip_to_index_surface_min':float(ds.min()),'nearest_half_mean':float(np.mean(np.sort(ds)[:len(ds)//2]))}
candidate=np.load(ROOT/'work/hand-refine-selected.npz');candidate_keys={'m0al_handLB_m':'Selected_LB','m1al_handLC_m':'Selected_LC','m4al_handLG_m':'Selected_LG','m10al_handRG_m':'Selected_RG','body-LA':'Selected_LA','body-RA':'Selected_RA'};candidate_delta={key:float(np.linalg.norm(outputs[key]-candidate[value],axis=1).max()) for key,value in candidate_keys.items()};assert max(candidate_delta.values())<1e-5
assert np.array_equal(localoutputs['m2al_handLE_m'],baseline['m2al_handLE_m']),'Accepted LE must remain bit-exact'
assert np.array_equal(localoutputs['m6al_handRC_m'],baseline['m6al_handRC_m']),'Shared RC must remain bit-exact'
assert posers['m0al_handLB_m'].report['runtime_weapon_alignment']['native_weapon_target_rotation_degrees']==[-90.,0.,69.993896484375]
cpp=ROOT/'vendor/dusklight-sdk-2.0.3/src/d/actor/d_a_alink.cpp';cut=ROOT/'vendor/dusklight-sdk-2.0.3/src/d/actor/d_a_alink_cut.inc';cppt=cpp.read_text();cutt=cut.read_text()
assert 'else if (mUnderFrameCtrl[0].getFrame() >= 6.0f) {\n        mLeftHandIndex = 100;' in cutt
assert 'if (mLeftHandIndex == 0x64)' in cppt and 'var_r30 = 2;' in cppt
assert 'mSwordModel->setBaseTRMtx(mpLinkModel->getAnmMtx(mLeftItemJntNo));' in cppt
report={'passed':True,'accepted_LE_bit_exact':True,'accepted_RC_bit_exact':True,'normal_weapon_angle_exact':True,'baseline_helper_sha256':hashlib.sha256((ROOT/'work/hand-refine-v024-reference.py').read_bytes()).hexdigest(),'candidate_vs_selected_max_distance':candidate_delta,'selected_slots':sorted(selected),'unchanged_slots':[k for k in changes if k not in selected],'max_change_by_slot':changes,'max_cuff_movement_by_slot':cuffs,'all_13_phalanx_checks_passed':all(p['passed'] for p in physical.values()),'max_core_distance_ratio_error':max(p['max_distance_ratio_error'] for p in physical.values()),'max_core_principal_scale_error':max(p['max_principal_scale_error'] for p in physical.values()),'max_core_rigid_fit_residual':max(p['max_rigid_fit_residual'] for p in physical.values()),'thumb_to_index_contact':thumbindex,'runtime_selection':{'charge_start':'ANM_CUT_TURN_CHARGE_START initially uses LB index0','charge_frame_6':'procCutTurnCharge sets mLeftHandIndex=100; setDrawHand maps 0x64 to LE material index2','charge_hold_and_move':'ANM_CUT_TURN_CHARGE and ANM_CUT_TURN_CHARGE_MOVE rows use hand index0x64, mapped LE','held_equipment':'setItemMatrix attaches sword to joint10, hand model to joint9. The animated child weapon10 has normal Z69.993896 and charged Z44.989014; original rest Z89.994507 was an invalid fixture for both states','LE_shared_items':['boomerang','dominion rod','whistle','horse item gestures'],'sources':{'charge':str(cut)+':1892','resolve':str(cpp)+':18966','equipment':str(cpp)+':5907','animation_rows':str(cpp)+':413'}},'physical':physical,'edges':edges,'selected_parameters':{k:posers[k].report for k in selected},'preview':'reports/hand-refine-Selected; normal LB actual native sword both sides; body A/G relaxed thumbs and LC empty fist both sides; RC unchanged with shield fixture','shared_RC_decision':'One- and two-degree closure candidates increased deep shield intersections from5 to9 and17; preserve accepted RC exactly','normal_grip_contact_report':'reports/hand-refine-selected-contacts.json','limitations':['Native hand-relative BCK weapon transform fixture; upstream arm/body motion cancels. Live runtime screenshot confirmation remains external','Small permitted grip intersections remain; source phalanx dimensions remain rigid','LE remains shared with the native cylindrical item gestures; no runtime selector modified']}
(ROOT/'reports/hand-refine-validation.json').write_text(json.dumps(report,indent=2));np.savez_compressed(ROOT/'work/hand-refine-validated.npz',**outputs)
print('ALL_13_RIGID_FIXED_CUFF_ISOLATION_PASSED',changes,'thumb_index',thumbindex,flush=True)
