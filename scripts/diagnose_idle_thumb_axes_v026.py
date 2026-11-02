import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_idle_thumbs_v026.py').read_text(encoding='utf-8-sig').split("for side in 'LR':")[0],globals())
side='L';code='G';bb=batch[side];lp=np.array([tuple(Ci@p) for p in bb['raw']]);ws=bb['source_weights'];palmfaces=[f for f in bb['faces'] if all(lp[i,0]>3 and sum(v for n,v in ws[i].items() if n.startswith('b_') and 0x19<=int(n[2:],16)<=0x38 and int(n[2:],16) not in (0x1f,0x20))<.1 for i in f)];thumbnames={'b_0019','b_0021','b_002B'};nonthumbfaces=[f for f in bb['faces'] if all(sum(ws[i].get(n,0) for n in thumbnames)<.1 for i in f)];tipids=[i for i,w in enumerate(ws) if w.get('b_002B',0)>.95];shaftids=[i for i,w in enumerate(ws) if w.get('b_0021',0)+w.get('b_002B',0)>.95];results=[]
for y in [10,20,30,40]:
 for z in [-15,-30,-45]:
  angles=[y,z,12,6,0];p=old.make_articulated_hand_poser(joints,side,code,binds['hand'+side].inverted(),source,thumb_angles=angles);q=np.array([tuple(p(v,w)) for v,w in zip(lp,ws)]);palm=BVHTree.FromPolygons([Vector(v) for v in q],palmfaces,all_triangles=True);nonthumb=BVHTree.FromPolygons([Vector(v) for v in q],nonthumbfaces,all_triangles=True);ds=[palm.find_nearest(Vector(q[i]))[3] for i in tipids];signed=[]
  for i in shaftids:
   hit,n,f,d=nonthumb.find_nearest(Vector(q[i]));signed.append(float((Vector(q[i])-hit).dot(n)))
  tip=q[tipids].mean(axis=0);r={'angles':angles,'tip':tip.tolist(),'tip_palm_median':float(np.median(ds)),'signed_min':min(signed),'deep_penetrations':sum(v<-.35 for v in signed)};results.append(r);print(angles,'tip',np.round(tip,2),'gap',round(r['tip_palm_median'],2),'min',round(min(signed),2),'deep',r['deep_penetrations'],flush=True)
(OUT/'axis-direction-check.json').write_text(json.dumps(results,indent=2))
