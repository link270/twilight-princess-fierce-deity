import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_grip_runtime.py').read_text(encoding='utf-8-sig').split("for code in 'BE':")[0],globals())
poser=old.make_articulated_hand_poser(joints,'L','E',binds['handL'].inverted(),source);base=np.array([tuple(poser(p,w)) for p,w in zip(p0,weights)]);align=targets['E']@rest.inverted();dest=np.array([tuple(align@Vector(p)) for p in base]);reports=[]
for full in (1.05,1.25,1.5,1.75,2.,2.25,2.5,2.75,3.):
 f=np.clip((p0[:,0]-1)/(full-1),0,1);f=f*f*(3-2*f);q=base+f[:,None]*(dest-base);out=np.array([tuple(C@Vector(p)) for p in q]);edge=finger_edge_metrics(b['raw'],out,b['faces'],weights);physical=direct_phalanx_geometry_metrics(b['raw'],out,weights,hand_local_points=p0);reports.append({'full':full,'edge':edge,'physical':physical['passed']});print(full,edge['max_edge_stretch'],edge['p95_edge_stretch'],physical['passed'],flush=True)
(ROOT/'reports/grip-runtime-cuff-transitions.json').write_text(json.dumps(reports,indent=2))
