import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_grip_states.py').read_text(encoding='utf-8-sig').split("for profile,config in")[0],globals())
original=getout
rotation=-4.
def getout(side,code,opts):
 poser,q,out=original(side,code,opts)
 if side=='R':
  pivot=np.array([9.22968,0,-2.34080]);matrix=np.array(Matrix.Rotation(np.deg2rad(rotation),3,'Y'));p0=localpoints[side];factor=np.clip((p0[:,0]-1)/2,0,1);factor=factor*factor*(3-2*factor)
  qq=(q-pivot)@matrix.T+pivot;q=q+factor[:,None]*(qq-q);out=np.array([tuple(C@Vector(p)) for p in q])
 return poser,q,out
left={'finger_angles':{'index':[40,50,66],'middle':[40,60,66],'ring':[36,54,67],'little':[22,47,63]},'thumb_angles':[12,-15,27,32,18]}
right={'finger_angles':{'index':[22,80,45],'middle':[21,85,42],'ring':[22,61,73],'little':[22,52,66]},'thumb_angles':[5,-24,23,67,36]}
profiles={'ShieldAngleMinus':{'L':left,'R':right}}
code=(ROOT/'scripts/diagnose_grip_states.py').read_text(encoding='utf-8-sig').split("for profile,config in",1)[1]
exec(compile('for profile,config in'+code,'shield-angle-render','exec'),globals())
