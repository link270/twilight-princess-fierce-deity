"""Probe sword wrist transition without changing grip geometry or production assets."""
import sys,json,bpy,numpy as np,importlib.util
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_grip_runtime.py').read_text(encoding='utf-8-sig').split("for code in 'BE':")[0],globals())
spec=importlib.util.spec_from_file_location('wrist_v025',ROOT/'work/hw-feedback-v025-baseline/refine_hw_hands.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
from hand_geometry_metrics import direct_phalanx_geometry_metrics
report={'pure_segment_x_ranges':{},'candidates':[]};artifacts={}
for n in sorted({n for w in weights for n in w if 0x19<=int(n[2:],16)<=0x38}):
 ids=[i for i,w in enumerate(weights) if w.get(n,0)>.999]
 if ids:report['pure_segment_x_ranges'][n]=[float(p0[ids,0].min()),float(p0[ids,0].max())]
edges=np.array(sorted({tuple(sorted((a,b))) for f in b['faces'] for a,b in zip(f,list(f)[1:]+list(f)[:1])}));ref=np.linalg.norm(p0[edges[:,0]]-p0[edges[:,1]],axis=1);mask=(p0[edges[:,0],0]>1)&(p0[edges[:,1],0]>1)&(p0[edges[:,0],0]<9)&(p0[edges[:,1],0]<9)&(ref>.1)
for code in 'BE':
 poser=helper.make_articulated_hand_poser(joints,'L',code,binds['handL'].inverted(),source)
 current=np.array([tuple(poser(p,w)) for p,w in zip(p0,weights)])
 for full in (3.,4.,4.5,5.,7.):
  q=[]
  for point,ws in zip(p0,weights):
   p=Vector(point);out=sum(((poser.skin[n]@p if n in poser.skin else p)*w for n,w in ws.items()),Vector())/sum(ws.values())
   k=float(helper._smoothstep(1.,3.,p.x));posed=p+(out-p)*k
   f=float(helper._smoothstep(1.,full,p.x));pv,rot,identity,axis,slide=poser.sword_alignment
   dest=pv+identity.slerp(rot,f)@(posed-pv)+axis*(slide*f)
   if poser.normal_grip_offset is not None:dest+=poser.normal_grip_offset*f
   q.append(tuple(dest))
  q=np.array(q);artifacts[code+'_'+str(full)]=q;out=np.array([tuple(C@Vector(p)) for p in q]);physical=direct_phalanx_geometry_metrics(b['raw'],out,weights,hand_local_points=p0);ee=np.linalg.norm(q[edges[:,0]]-q[edges[:,1]],axis=1)/np.maximum(ref,1e-10)
  row={'code':code,'full':full,'physical_pass':physical['passed'],'physical_max_distance_error':physical['max_distance_ratio_error'],'physical_max_rigid_residual':physical['max_rigid_fit_residual'],'max_change':float(np.linalg.norm(q-current,axis=1).max()),'wrist_edge_max':float(ee[mask].max()),'wrist_edge_p95':float(np.percentile(ee[mask],95)),'finger_edges':finger_edge_metrics(b['raw'],out,b['faces'],weights)};report['candidates'].append(row);print('WRIST',row,flush=True)
selection={}
for code,full in [('B',4.),('E',4.5)]:
 before=artifacts[code+'_3.0'];after=artifacts[code+'_'+str(full)];protected=p0[:,0]>=4.5;fixed=p0[:,0]<=1
 assert np.array_equal(before[protected],after[protected]),'Grip core changed'
 assert np.array_equal(before[fixed],after[fixed]),'Fixed cuff changed'
 oldrow=next(v for v in report['candidates'] if v['code']==code and v['full']==3.)
 row=next(v for v in report['candidates'] if v['code']==code and v['full']==full)
 assert row['physical_pass'] and row['finger_edges']['max_edge_stretch']<=3.5 and row['finger_edges']['p95_edge_stretch']<=1.4
 assert row['wrist_edge_max']<oldrow['wrist_edge_max']
 selection[code]={'alignment_full_x':full,'wrist_edge_max_before':oldrow['wrist_edge_max'],'wrist_edge_max_after':row['wrist_edge_max'],'wrist_edge_p95_before':oldrow['wrist_edge_p95'],'wrist_edge_p95_after':row['wrist_edge_p95'],'max_transition_displacement':row['max_change'],'protected_grip_vertices':int(protected.sum()),'protected_grip_vertices_bit_exact':True,'fixed_cuff_vertices':int(fixed.sum()),'fixed_cuff_bit_exact':True,'finger_shape_rigid':True}
report['selected']=selection;report['passed']=True
np.savez_compressed(ROOT/'work/wrist-transition-v026.npz',**artifacts)

(ROOT/'reports/wrist-transition-v026').mkdir(exist_ok=True);(ROOT/'reports/wrist-transition-v026/diagnostic.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
