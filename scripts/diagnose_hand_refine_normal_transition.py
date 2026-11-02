import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_hand_refine_feedback.py').read_text(encoding='utf-8-sig').split('for profile in profiles:')[0],globals())
bb=batch['L'];lp=localpoints['L'];factor=np.clip((lp[:,0]-1)/2,0,1);factor=factor*factor*(3-2*factor);results=[]
for mcp,pip,dip in [(0,-3,-6),(5,-3,-8),(10,-3,-10)]:
 for x,z in [(.25,.35),(.35,.45),(.45,.55),(.55,.65),(.65,.75)]:
  p=basehelper.make_articulated_hand_poser(joints,'L','B',binds['handL'].inverted(),source);f={k:[a[0]+mcp,a[1]+pip,a[2]+dip] for k,a in p.report['finger_angles_degrees'].items()};p=basehelper.make_articulated_hand_poser(joints,'L','B',binds['handL'].inverted(),source,finger_angles=f);q=np.array([tuple(p(v,w)) for v,w in zip(lp,bb['source_weights'])]);q+=factor[:,None]*np.array(p.sword_alignment[1]@Vector((x,0,z)));out=np.array([tuple(C@Vector(v)) for v in q]);edge=finger_edge_metrics(bb['raw'],out,bb['faces'],bb['source_weights']);results.append({'mcp_delta':mcp,'pip_delta':pip,'dip_delta':dip,'shift':[x,0,z],'edge':edge});print(mcp,x,z,edge['max_edge_stretch'],edge['p95_edge_stretch'],flush=True)
(ROOT/'reports/hand-refine-LB-transition-check.json').write_text(json.dumps(results,indent=2))
