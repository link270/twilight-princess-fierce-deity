import sys,json,numpy as np,bpy
from pathlib import Path
from math import radians
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
C=world.copy();Ci=C.inverted();presets={'A':((10,40,80),(None,4.2,3.2)),'B':((15,50,100),(None,4.,3.)),'C':((0,30,70),(None,4.6,3.6))}
reports=[];artifacts={};data_cache={}
for p in poses:
 side='L' if 'al_handL' in p['material'] else 'R';code=p['material'].split('al_hand')[1][1]
 if code not in 'BC':continue
 b=batch[side];posed=np.array(old_hands[p['material']]['points']);local=np.array([tuple(Ci@Vector(q)) for q in posed]);center=np.array([9.66428,2.13627,3.01864]) if side=='L' else np.array([10.3439,.019325,-3.24927]);direction=1 if side=='L' else -1
 chains=[(0x1b,0x23,0x2d),(0x1d,0x25,0x2f),(0x27,0x31,0x35),(0x29,0x33,0x37)]
 if side=='R':chains=[tuple(i+1 for i in chain) for chain in chains]
 for label,(angles,radii) in presets.items():
  output=local.copy();changes=np.zeros_like(local);transforms={};contacts=[]
  for finger,chain in enumerate(chains):
   for stage,index in enumerate(chain):
    name=f'b_{index:04X}';ws=np.array([w.get(name,0.) for w in b['source_weights']]);mean=(ws[:,None]*local).sum(axis=0)/ws.sum()
    angle=radians(angles[stage]*direction);cs,sn=np.cos(angle),np.sin(angle);rot=np.array([[cs,0,-sn],[0,1,0],[sn,0,cs]])
    radial=mean-center;oldrad=np.linalg.norm(radial[[0,2]]);target=center+rot@radial
    if radii[stage] is not None:target[[0,2]]=center[[0,2]]+(target-center)[[0,2]]*radii[stage]/oldrad
    target[1]=mean[1];translation=target-rot@mean
    transformed=local@rot.T+translation
    changes+=(transformed-local)*ws[:,None]
    transforms[name]={'rotation':rot.tolist(),'translation':translation.tolist(),'weighted_mean':mean.tolist(),'target_mean':target.tolist()}
  output+=changes
  points=np.array([tuple(C@Vector(q)) for q in output]);metrics=finger_edge_metrics(b['raw'],points,b['faces'],b['source_weights'])
  for finger,chain in enumerate(chains):
   mask=np.array([w.get(f'b_{chain[-1]:04X}',0.)>.95 for w in b['source_weights']]);rad=np.linalg.norm((output-center)[mask][:,[0,2]],axis=1)
   contacts.append({'finger':finger,'tip_min_radius':float(rad.min()),'tip_max_radius':float(rad.max()),'tip_mean_radius':float(rad.mean())})
  reports.append({'material':p['material'],'candidate':label,'metrics':metrics,'contacts':contacts,'transforms':transforms})
  artifacts[p['material']+'_'+label]=points
np.savez_compressed(ROOT/'work/hand-grip-candidates.npz',**artifacts)
(ROOT/'reports/hand-grip-candidates.json').write_text(json.dumps(reports,indent=2));print(json.dumps([{'mat':r['material'],'candidate':r['candidate'],'max':r['metrics']['max_edge_stretch'],'p95':r['metrics']['p95_edge_stretch']} for r in reports],indent=2))
for label in presets:
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'))
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  key=o.data.materials[0].name+'_'+label
  if key not in artifacts:continue
  inv=o.matrix_world.inverted()
  for v,q in zip(o.data.vertices,artifacts[key]):v.co=inv@Vector(q)
  o.data.update()
 bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'work'/('hand-grip-candidate-'+label+'.blend')))
