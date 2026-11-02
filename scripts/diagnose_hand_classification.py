import json,sys,collections
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root/'scripts'))
from hw_parts import component as production_component
seed=json.loads((root/'work/hw-animation/animation-seed.json').read_text());fit=json.loads((root/'reports/hw-animation-fit.json').read_text());resolved=fit['resolved_mapping']
def classification(mesh,face,weights,lower):
 if mesh in ('sm_2','sm_3'):return 'face'
 if mesh=='sm_7' or mesh in ('sm_8','sm_9','sm_10','sm_11','sm_12','sm_13'):return 'head'
 names={n for vi in face for n,w in weights[vi].items() if w>.001};ids={int(n[2:],16) for n in names}
 if any(lower<=i<=0x62 for i in ids):return 'face'
 if any(0x73<=i<=0x82 for i in ids):return 'head'
 return 'body'
counts={x:collections.Counter() for x in ('old','candidate')};violations={x:[] for x in counts};changed=[]
for d in seed:
 for fi,f in enumerate(d['faces']):
  names={n for vi in f for n,w in d['weights'][vi].items() if w>.001}
  ancestors={resolved[n] for n in names}
  old=classification(d['mesh'],f,d['weights'],0x38);new=production_component(d['mesh'],f,d['weights']) or 'body'
  for key,kind in [('old',old),('candidate',new)]:
   counts[key][kind]+=1
   if kind=='face' and ancestors&{'handL','handR'}:violations[key].append({'mesh':d['mesh'],'face':fi,'hand_ancestors':sorted(ancestors&{'handL','handR'})})
  if old!=new:changed.append({'mesh':d['mesh'],'face':fi,'old':old,'candidate':new})
face_ids={f'b_{i:04X}':resolved.get(f'b_{i:04X}') for i in range(0x39,0x63)}
r={'candidate_pass':all(v=='head' for v in face_ids.values()) and not violations['candidate'],
'b0038_resolved_ancestor':resolved['b_0038'],'candidate_face_id_ancestors':face_ids,'counts':counts,
'old_hand_triangles_routed_to_face':len(violations['old']),'candidate_hand_triangles_routed_to_face':len(violations['candidate']),
'changed_triangles':changed,'old_violations':violations['old']}
(root/'reports/hand-failure-classification.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k not in ('changed_triangles','old_violations','candidate_face_id_ancestors')},indent=2));assert r['candidate_pass']
