import sys,json,bpy,numpy as np
from pathlib import Path
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
rows={}
for side,b in batch.items():
 actual=old_hands['m0al_handLB_m' if side=='L' else 'm6al_handRC_m']['points']
 row=[]
 for i in range(0x19,0x39):
  name=f'b_{i:04X}';ws=np.array([w.get(name,0) for w in b['source_weights']])
  if ws.sum()<1:continue
  raw=np.array(b['raw']);out=np.array(actual);idx=np.flatnonzero(ws>.95)
  row.append({'bone':name,'weight_sum':float(ws.sum()),'raw_mean':((ws[:,None]*raw).sum(axis=0)/ws.sum()).tolist(),
    'pose_mean':((ws[:,None]*out).sum(axis=0)/ws.sum()).tolist()})
 rows[side]=row
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.collada_import(filepath=str(ROOT/'work/source-candidates/hyrule-warriors/model.dae'),keep_bind_info=True,auto_connect=False,find_chains=False)
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
rows['finger_bones']={b.name:{'parent':b.parent.name if b.parent else None,'head':list(rig.matrix_world@b.head_local)} for b in rig.data.bones if 0x19<=int(b.name[2:],16)<=0x38}
for name in ('weaponL','weaponR'):
 values=list(map(float,xml.find(".//c:node[@sid='"+name+"']/c:matrix",NS).text.split()));rows[name]=[values[j*4:j*4+4] for j in range(4)]
(ROOT/'reports/hand-finger-landmarks.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
