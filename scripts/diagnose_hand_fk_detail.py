import sys,json,numpy as np,bpy,collections
from pathlib import Path
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
from refine_hw_hands import make_articulated_hand_poser
joints=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text());C=world.copy();Ci=C.inverted();reports=[]
for side,code in [('L','B'),('L','C'),('R','C')]:
 b=batch[side];source_ids=[]
 for d in seed:
  lookup={}
  for f in d['faces']:
   ws=collections.defaultdict(float)
   for vi in f:
    for n,w in d['body_weights'][vi].items():ws[n]+=w
   if max(ws,key=ws.get)!='hand'+side:continue
   for vi in f:
    if vi not in lookup:lookup[vi]=len(source_ids);source_ids.append((d['mesh'],vi))
 poser=make_articulated_hand_poser(joints,side,code,binds['hand'+side].inverted(),ROOT/'work/source-candidates/hyrule-warriors/model.dae')
 raw=[Ci@q for q in b['raw']];out=[poser(q,w) for q,w in zip(raw,b['source_weights'])]
 finger={i for i,ws in enumerate(b['source_weights']) if any(0x19<=int(n[2:],16)<=0x38 and w>.001 for n,w in ws.items())}
 edges={tuple(sorted((a,c))) for f in b['faces'] for a,c in zip(f,f[1:]+f[:1]) if a in finger and c in finger};worst=[]
 for a,c in edges:
  old=(raw[a]-raw[c]).length
  if old<.05:continue
  length=(out[a]-out[c]).length;worst.append({'source_ids':[source_ids[a],source_ids[c]],'old_length':old,'new_length':length,'ratio':length/old,
   'raw_points':[list(raw[a]),list(raw[c])],'posed_points':[list(out[a]),list(out[c])],'weights':[b['source_weights'][a],b['source_weights'][c]]})
 center=np.array([9.66428,3.01864]) if side=='L' else np.array([10.3439,-3.24927]);tips=[]
 for index in (0x2b,0x2d,0x2f,0x35,0x37):
  if side=='R':index+=1
  ids=[i for i,ws in enumerate(b['source_weights']) if ws.get(f'b_{index:04X}',0)>.95]
  ps=np.array([tuple(out[i]) for i in ids]);r=np.linalg.norm(ps[:,[0,2]]-center,axis=1)
  tips.append({'bone':f'b_{index:04X}','centroid':ps.mean(axis=0).tolist(),'min_radius':float(r.min()),'mean_radius':float(r.mean())})
 reports.append({'side':side,'code':code,'worst_edges':sorted(worst,key=lambda x:-x['ratio'])[:12],'tips':tips,
 'posed_joint_heads':{n:list(poser.skin[n]@f.translation) for n,f in poser.frames.items()}})
(ROOT/'reports/hand-fk-detail.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports,indent=2))
