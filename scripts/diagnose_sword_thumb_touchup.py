"""Finite sword-only thumb art-direction trials; shield/fingers remain U."""
import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
from refine_hw_hands import make_articulated_hand_poser
from hand_geometry_metrics import direct_phalanx_geometry_metrics
sidecar=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text());C=world.copy();Ci=C.inverted();b=batch['L'];raw=[Ci@q for q in b['raw']]
handle=np.load(ROOT/'work/reports/anatomical-hands/held-handle-surfaces.npz');tree=BVHTree.FromPolygons([Vector(q) for q in handle['L_vertices']],handle['L_faces'].tolist(),all_triangles=True)
thumbids=np.array([i for i,w in enumerate(b['source_weights']) if w.get('b_002B',0)>.95]);thumbnames={'b_0019','b_0021','b_002B'}
otherids=np.array([i for i,w in enumerate(b['source_weights']) if sum(v for n,v in w.items() if n in thumbnames)<1e-8])
normals=np.zeros((len(raw),3));p0=np.array([tuple(q) for q in raw])
for f in b['faces']:
 a,c,d=p0[f];n=np.cross(c-a,d-a)
 for vi in f:normals[vi]+=n
normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-9)
reports=[];artifacts={};baseline=None
for label,angles in [('U',[5,-35,28.5,28,15]),('V',[5,-32,28.5,28,15]),('W',[5,-29,28.5,28,15]),('X',[7,-29,28.5,28,15])]:
 poser=make_articulated_hand_poser(sidecar,'L','B',binds['handL'].inverted(),ROOT/'work/source-candidates/hyrule-warriors/model.dae',thumb_angles=angles)
 local=np.array([tuple(poser(q,w)) for q,w in zip(raw,b['source_weights'])]);out=np.array([tuple(C@Vector(q)) for q in local]);artifacts[label]=out
 if baseline is None:baseline=local.copy()
 pad=normals[thumbids]@np.array(poser.frames['b_002B'])[:3,1]<-.25;padids=thumbids[pad];samples=[]
 for i in padids:
  point=Vector(local[i]);near,hn,face,dist=tree.find_nearest(point);pn=poser.skin['b_002B'].to_3x3()@Vector(normals[i]);samples.append((float((point-near).dot(hn)),float(dist),float(pn.dot(hn))))
 order=np.argsort([x[1] for x in samples])[:len(samples)//2];shaft=poser.skin['b_002B'].to_3x3()@poser.frames['b_002B'].to_3x3().col[0]
 whole=[i for i,w in enumerate(b['source_weights']) if w.get('b_0021',0)+w.get('b_002B',0)>.95];signed=[]
 for i in whole:
  if -11<=local[i,1]<=3.5:
   point=Vector(local[i]);near,hn,face,dist=tree.find_nearest(point);signed.append(float((point-near).dot(hn)))
 physical=direct_phalanx_geometry_metrics(b['raw'],out,b['source_weights'],hand_local_points=raw)
 report={'candidate':label,'thumb_angles':angles,'thumb_tip_centroid':local[thumbids].mean(axis=0).tolist(),'thumb_tip_centroid_delta':(local[thumbids].mean(axis=0)-baseline[thumbids].mean(axis=0)).tolist(),'distal_shaft_direction':list(shaft),'closest_half_pad_gap':float(np.mean([samples[i][0] for i in order])),'pad_handle_normal_dot':float(np.mean([samples[i][2] for i in order])),'min_signed_handle_distance':min(signed),'non_thumb_max_shift':float(np.max(np.linalg.norm(local[otherids]-baseline[otherids],axis=1))),'physical':physical,'poser':poser.report}
 reports.append(report);assert physical['passed'];print(label,report['thumb_tip_centroid_delta'],report['closest_half_pad_gap'],report['min_signed_handle_distance'],flush=True)
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'))
 for o in bpy.data.objects:
  if o.type!='MESH' or 'al_handLB_m' not in o.data.materials[0].name:continue
  inv=o.matrix_world.inverted()
  for vertex,q in zip(o.data.vertices,out):vertex.co=inv@Vector(q)
  o.data.update()
 path=ROOT/f'work/hand-fk-sword-thumb-{label}.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path))
 text=(ROOT/'scripts/render_hand_contacts.py').read_text().replace("ROOT/'work/hw-animation/al_hands/al_hands.blend'",f"ROOT/'work/hand-fk-sword-thumb-{label}.blend'").replace("'reports/hand-contacts'",f"'reports/hand-contacts-sword-thumb-{label}'").replace("[('L','B','al_swa','weaponL'),('R','C','al_shb','weaponR')]","[('L','B','al_swa','weaponL')]")
 exec(compile(text,'finite-sword-contact-render','exec'),globals())
(ROOT/'reports/sword-thumb-touchup-trials.json').write_text(json.dumps({'scope':'Only L-B thumb CMC localZ varies; other angles/fingers/shield unchanged','candidates':reports},indent=2));np.savez_compressed(ROOT/'work/sword-thumb-touchup-trials.npz',**artifacts)
