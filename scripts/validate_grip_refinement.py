import sys,json,numpy as np,bpy
from pathlib import Path
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
from refine_hw_hands import refine_grip,grip_spec
C=world.copy();Ci=C.inverted();expected=np.load(ROOT/'work/hand-grip-candidates-smooth.npz');reports=[]
for p in poses:
 side='L' if 'al_handL' in p['material'] else 'R';code=p['material'].split('al_hand')[1][1];b=batch[side]
 c=cages[side];baseline=make_hand_deformer(b['cp'],c['faces'],c['uvs'],p['points'],p['faces'],p['uvs']).map_points(b['normalized']);rawlocal=[Ci@q for q in b['raw']]
 new=np.array([tuple(C@refine_grip(Ci@Vector(q),ref,side,code)) for q,ref in zip(baseline,rawlocal)])
 metrics=finger_edge_metrics(b['raw'],new,b['faces'],b['source_weights']);extra=np.linalg.norm(new-baseline,axis=1)
 fixed=max((float(extra[i]) for i,q in enumerate(rawlocal) if q.x<=4),default=0)
 key=p['material']+'_J';candidate_error=float(np.max(np.linalg.norm(new-expected[key],axis=1))) if key in expected else None
 contacts=[]
 if code in 'BC':
  cx,cz=(9.66428,3.01864) if side=='L' else (10.3439,-3.24927)
  outlocal=np.array([tuple(Ci@Vector(q)) for q in new]);oldlocal=np.array([tuple(Ci@Vector(q)) for q in baseline])
  for index in (0x2d,0x2f,0x35,0x37):
   if side=='R':index+=1
   mask=np.array([w.get(f'b_{index:04X}',0)>.95 for w in b['source_weights']]);before=np.linalg.norm(oldlocal[mask][:,[0,2]]-[cx,cz],axis=1);after=np.linalg.norm(outlocal[mask][:,[0,2]]-[cx,cz],axis=1)
   contacts.append({'tip_bone':f'b_{index:04X}','before_min_axis_radius':float(before.min()),'after_min_axis_radius':float(after.min())})
 passed=metrics['max_edge_stretch']<=2.3 and metrics['p95_edge_stretch']<=1.6 and fixed<1e-5 and (candidate_error is None or candidate_error<1e-5)
 if code not in 'BC':passed=passed and float(extra.max())<1e-5
 reports.append({'material':p['material'],'passed':passed,'finger_edges':metrics,'grip_extra_shift_reference_x_le_4':fixed,
  'non_grip_max_shift':float(extra.max()) if code not in 'BC' else None,'matches_rendered_candidate_J_max_error':candidate_error,'saved_scene_error':float(np.max(np.linalg.norm(new-np.array(old_hands[p['material']]['points']),axis=1))),'tip_contacts':contacts})
r={'passed':all(x['passed'] for x in reports),'grip_settings':grip_spec(),'poses':reports,
'contact_preview':['reports/hand-contacts-J/L-B-al_swa-0.png','reports/hand-contacts-J/L-B-al_swa-1.png','reports/hand-contacts-J/R-C-al_shb-1.png'],
'contact_limit':'Geometry wraps verified held equipment frames; animation-specific clipping still requires runtime visual inspection'}
(ROOT/'reports/hand-grip-validation.json').write_text(json.dumps(r,indent=2));print(json.dumps({'passed':r['passed'],'poses':len(reports),'max':max(x['finger_edges']['max_edge_stretch'] for x in reports),'p95':max(x['finger_edges']['p95_edge_stretch'] for x in reports)},indent=2));assert r['passed']
