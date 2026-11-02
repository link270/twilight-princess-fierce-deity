import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
from refine_hw_hands import make_articulated_hand_poser
joints=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text());C=world.copy();Ci=C.inverted()
presets={'K':{'index':[45,35,40],'middle':[45,35,45],'ring':[45,30,40],'little':[40,15,30]},
 'L':{'index':[40,35,45],'middle':[40,40,45],'ring':[40,30,40],'little':[35,15,35]},
 'M':{'index':[45,30,40],'middle':[45,30,45],'ring':[40,25,40],'little':[35,15,30]}}
presets['N']={'index':[35,30,35],'middle':[40,35,40],'ring':[35,25,35],'little':[30,10,25]}
presets['O']=presets['N']
reports=[];artifacts={}
for p in poses:
 side='L' if 'al_handL' in p['material'] else 'R';code=p['material'].split('al_hand')[1][1];b=batch[side]
 if code not in 'BC':continue
 local=[Ci@q for q in b['raw']]
 for label,angles in presets.items():
  if label in ('N','O') and side=='L':angles=presets['L']
  poser=make_articulated_hand_poser(joints,side,code,binds['hand'+side].inverted(),ROOT/'work/source-candidates/hyrule-warriors/model.dae',finger_angles=angles,**({'thumb_angles':[30,-40,30,5]} if label=='O' else {}))
  outlocal=np.array([tuple(poser(q,w)) for q,w in zip(local,b['source_weights'])]);out=np.array([tuple(C@Vector(q)) for q in outlocal]);metrics=finger_edge_metrics(b['raw'],out,b['faces'],b['source_weights']);tips=[];cx,cz=(9.66428,3.01864) if side=='L' else (10.3439,-3.24927)
  for index in (0x2d,0x2f,0x35,0x37):
   if side=='R':index+=1
   mask=np.array([w.get(f'b_{index:04X}',0)>.95 for w in b['source_weights']]);ps=outlocal[mask];r=np.linalg.norm(ps[:,[0,2]]-[cx,cz],axis=1)
   tips.append({'bone':f'b_{index:04X}','centroid':ps.mean(axis=0).tolist(),'min_radius':float(r.min()),'mean_radius':float(r.mean())})
  reports.append({'material':p['material'],'candidate':label,'angles':angles,'metrics':metrics,'tips':tips});artifacts[p['material']+'_'+label]=out
(ROOT/'reports/hand-fk-grip-candidates.json').write_text(json.dumps(reports,indent=2));np.savez_compressed(ROOT/'work/hand-fk-grip-candidates.npz',**artifacts)
for label in presets:
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hand-fk-default.blend'))
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  key=o.data.materials[0].name+'_'+label
  if key not in artifacts:continue
  inv=o.matrix_world.inverted()
  for v,q in zip(o.data.vertices,artifacts[key]):v.co=inv@Vector(q)
  o.data.update()
 bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'work'/('hand-fk-candidate-'+label+'.blend')))
print('FK_GRIP_CANDIDATES_COMPLETE')
