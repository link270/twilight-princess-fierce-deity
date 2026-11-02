import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_grip_runtime.py').read_text(encoding='utf-8-sig').split("for code in 'BE':")[0],globals())
poser=old.make_articulated_hand_poser(joints,'L','E',binds['handL'].inverted(),source);base=np.array([tuple(poser(p,w)) for p,w in zip(p0,weights)]);align=targets['E']@rest.inverted();axis=np.array(targets['E'].to_3x3()@Vector((1,0,0)));dest=np.array([tuple(align@Vector(p)) for p in base]);reports=[]
for method in ('linear','slerp'):
 for shift in (0,-1,-2,-3,-4,-5,-6,-7):
  if method=='linear':q=base+factor[:,None]*(dest+axis*shift-base)
  else:
   quat=align.to_quaternion();pp=np.array(pivot);q=np.array([tuple(pivot+Quaternion((1,0,0,0)).slerp(quat,float(f))@(Vector(p)-pivot)+Vector(axis*shift*f)) for p,f in zip(base,factor)])
  out=np.array([tuple(C@Vector(p)) for p in q]);edge=finger_edge_metrics(b['raw'],out,b['faces'],weights);physical=direct_phalanx_geometry_metrics(b['raw'],out,weights,hand_local_points=p0);reports.append({'method':method,'axial_shift':shift,'edge':edge,'physical':physical['passed']});print(method,shift,edge['max_edge_stretch'],edge['p95_edge_stretch'],physical['passed'],flush=True)
(ROOT/'reports/grip-runtime-cuff-shifts.json').write_text(json.dumps(reports,indent=2))
