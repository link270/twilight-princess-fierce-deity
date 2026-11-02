import sys,json,numpy as np,bpy
from pathlib import Path
from math import radians
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
C=world.copy();Ci=C.inverted();presets={'G':(90,.70,5.,19.),'H':(75,.70,5.,19.),'I':(105,.70,5.,19.),'J':(85,.75,4.,20.)}
reports=[];artifacts={}
for p in poses:
 side='L' if 'al_handL' in p['material'] else 'R';code=p['material'].split('al_hand')[1][1]
 if code not in 'BC':continue
 b=batch[side];posed=np.array(old_hands[p['material']]['points']);local=np.array([tuple(Ci@Vector(q)) for q in posed]);center=np.array([9.66428,2.13627,3.01864]) if side=='L' else np.array([10.3439,.019325,-3.24927]);direction=1 if side=='L' else -1
 chains=[(0x1b,0x23,0x2d),(0x1d,0x25,0x2f),(0x27,0x31,0x35),(0x29,0x33,0x37)]
 if side=='R':chains=[tuple(i+1 for i in chain) for chain in chains]
 thumb={0x19,0x21,0x2b} if side=='L' else {0x1a,0x22,0x2c}
 mask=np.array([sum(w for name,w in weights.items() if name.startswith('b_') and 0x19<=int(name[2:],16)<=0x38 and int(name[2:],16) not in thumb) for weights in b['source_weights']])
 for label,(angle,pull,start,end) in presets.items():
  t=np.clip((np.array(b['raw'])[:,0]-start)/(end-start),0,1);t=t*t*(3-2*t)
  angles=np.deg2rad(angle)*direction*t;cs,sn=np.cos(angles),np.sin(angles)
  r=local-center;x,z=r[:,0].copy(),r[:,2].copy();scale=1.-pull*t
  out=local.copy();out[:,0]=center[0]+(cs*x-sn*z)*scale;out[:,2]=center[2]+(sn*x+cs*z)*scale
  points=np.array([tuple(C@Vector(q)) for q in out]);metrics=finger_edge_metrics(b['raw'],points,b['faces'],b['source_weights']);contacts=[]
  for finger,chain in enumerate(chains):
   keep=np.array([w.get(f'b_{chain[-1]:04X}',0.)>.95 for w in b['source_weights']]);rad=np.linalg.norm((out-center)[keep][:,[0,2]],axis=1)
   contacts.append({'finger':finger,'tip_min_radius':float(rad.min()),'tip_mean_radius':float(rad.mean())})
  reports.append({'material':p['material'],'candidate':label,'options':[angle,pull,start,end],'metrics':metrics,'contacts':contacts});artifacts[p['material']+'_'+label]=points
np.savez_compressed(ROOT/'work/hand-grip-candidates-smooth.npz',**artifacts)
(ROOT/'reports/hand-grip-candidates-smooth.json').write_text(json.dumps(reports,indent=2));print(json.dumps([{'mat':r['material'],'candidate':r['candidate'],'max':r['metrics']['max_edge_stretch'],'p95':r['metrics']['p95_edge_stretch']} for r in reports],indent=2))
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
