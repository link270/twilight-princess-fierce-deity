import sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
p=np.load(ROOT/'work/sword-thumb-touchup-trials.npz');ci=world.inverted();b=batch['L'];names={'b_0019','b_0021','b_002B'};base=[ci@Vector(q) for q in p['U']];target=[ci@Vector(q) for q in p['W']]
faces=[f for f in b['faces'] if all(sum(w for n,w in b['source_weights'][i].items() if n in names)<.1 for i in f)];tree=BVHTree.FromPolygons(base,faces,all_triangles=True);signed=[]
for i,w in enumerate(b['source_weights']):
 if w.get('b_0021',0)+w.get('b_002B',0)<=.95:continue
 near,n,face,dist=tree.find_nearest(target[i]);signed.append((target[i]-near).dot(n))
print('W_MIN_PALM_SIGNED',min(signed))
