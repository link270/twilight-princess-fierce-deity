"""Single bounded candidate: place rigid thumb across index side of sword grip."""
import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_grip_states.py').read_text(encoding='utf-8-sig').split("for profile,config in")[0],globals())
poser=make_articulated_hand_poser(joints,'L','B',binds['handL'].inverted(),source)
p0=localpoints['L'];weights=batch['L']['source_weights'];ids=[i for i,w in enumerate(weights) if w.get('b_002B',0)>.95];point=Vector(p0[ids].mean(axis=0));frames=poser.frames
root='b_0019';mcp='b_0021';tip='b_002B';pivot=[frames[n] for n in (root,mcp,tip)];inverse=[m.inverted() for m in pivot]
def fn(a):
 rotations=[Matrix.Rotation(np.deg2rad(a[1]),4,'Z')@Matrix.Rotation(np.deg2rad(a[0]),4,'Y')@Matrix.Rotation(np.deg2rad(a[4]),4,'X'),Matrix.Rotation(np.deg2rad(-a[2]),4,'Z'),Matrix.Rotation(np.deg2rad(-a[3]),4,'Z')]
 skin=Matrix.Identity(4)
 for f,r,fi in zip(pivot,rotations,inverse):skin=skin@f@r@fi
 q=np.array(skin@point);return float(np.linalg.norm(q-np.array([10.2,1.6,4.5]))**2)+.0001*sum((x-y)**2 for x,y in zip(a,[0,4,45,45,25])),q
bounds=[(-35,35),(-60,40),(0,80),(0,85),(-35,70)];solutions=[]
for seed in [[0,4,45,45,25],[0,-5,60,50,35],[0,-30,30,30,0],[0,10,20,20,50]]:
 a=np.array(seed,dtype=float)
 for step in [12,5,2,1]:
  for _ in range(8):
   old=a.copy()
   for k,(lo,hi) in enumerate(bounds):
    vals=[np.clip(a[k]+t*step,lo,hi) for t in [-2,-1,0,1,2]]
    a[k]=min(vals,key=lambda v:fn([v if i==k else x for i,x in enumerate(a)])[0])
   if np.array_equal(old,a):break
 solutions.append((fn(a)[0],a.tolist(),fn(a)[1].tolist()))
print('THUMB_TARGET_SOLUTIONS',solutions,flush=True)
thumb=min(solutions)[1]
profiles={'TightC':{'L':{'finger_angles':{'index':[40,50,66],'middle':[40,60,66],'ring':[36,54,67],'little':[22,47,63]},'thumb_angles':thumb},'R':{'finger_angles':{'index':[22,80,45],'middle':[21,85,42],'ring':[22,61,73],'little':[22,52,66]},'thumb_angles':[5,-24,23,67,36]}}}
# Reuse identical contact and strict geometry reporting plus two equipment views.
code=(ROOT/'scripts/diagnose_grip_states.py').read_text(encoding='utf-8-sig').split("for profile,config in",1)[1]
exec(compile('for profile,config in'+code,'grip-states-final-candidate','exec'),globals())
