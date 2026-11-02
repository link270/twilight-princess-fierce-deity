"""Disposable true-pad handle contact optimization; no product edits."""
import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
from refine_hw_hands import make_articulated_hand_poser
joints=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text());C=world.copy();Ci=C.inverted()
# Actual visible grip side faces, excluding cap/guard geometry.
face_ids={'L':[13,14,67,68,91,92,104,145],'R':[98,99,100,137,138,141,142,197]}
equip={};equipment_display={}
for side,name,weapon in [('L','al_swa','weaponL'),('R','al_shb','weaponR')]:
 er,meshes=load(ROOT/'work/equipment-dae'/name/(name+'.dae'))
 vals=list(map(float,xml.find(".//c:node[@sid='"+weapon+"']/c:matrix",NS).text.split()));attach=Matrix([vals[i*4:i*4+4] for i in range(4)])
 o=meshes[0];o.data.calc_loop_triangles();ps=np.array([tuple(attach@er.matrix_world.inverted()@o.matrix_world@v.co) for v in o.data.vertices]);fs=np.array([tuple(t.vertices) for t in o.data.loop_triangles]);sel=fs[face_ids[side]]
 center=np.mean(ps[np.unique(sel)],axis=0);polys=[]
 for f in sel:
  f=f.copy();p=ps[f];normal=np.cross(p[1]-p[0],p[2]-p[0]);radial=p.mean(axis=0)-center;radial[1]=0
  if normal@radial<0:f=f[::-1]
  polys.append(f.tolist())
 equip[side]=(BVHTree.FromPolygons([Vector(p) for p in ps],polys,all_triangles=True),ps,polys,center)
 equipment_display[side]=(ps,fs)
results=[];artifacts={}
for side in 'LR':
 b=batch[side];p0=np.array([tuple(Ci@q) for q in b['raw']]);ph=np.column_stack((p0,np.ones(len(p0))));weights=b['source_weights']
 poser=make_articulated_hand_poser(joints,side,'B' if side=='L' else 'C',binds['hand'+side].inverted(),ROOT/'work/source-candidates/hyrule-warriors/model.dae')
 frames={n:np.array(m) for n,m in poser.frames.items()};inverses={n:np.linalg.inv(m) for n,m in frames.items()};allnames=sorted(frames)
 wm=np.array([[w.get(n,0) for n in allnames] for w in weights]);remaining=1-wm.sum(axis=1)
 normals=np.zeros_like(p0)
 for f in b['faces']:
  a,c,d=p0[f];n=np.cross(c-a,d-a)
  for vi in f:normals[vi]+=n
 normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-12)
 sign=1 if side=='L' else -1;tree,ev,ef,center=equip[side]
 def rot(angle,axis):return np.array(Matrix.Rotation(np.deg2rad(angle),4,axis))
 def state(kind,angles):
  rs={n:np.array(m) for n,m in poser.rotations.items()}
  if kind=='thumb':
   ids=[0x19,0x21,0x2b];ids=[x+(side=='R') for x in ids]
   rs[f'b_{ids[0]:04X}']=rot(sign*angles[1],'Z')@rot(sign*angles[0],'Y')@rot(angles[4],'X')
   rs[f'b_{ids[1]:04X}']=rot(-sign*angles[2],'Z');rs[f'b_{ids[2]:04X}']=rot(-sign*angles[3],'Z')
  else:
   ids=[0x29,0x33,0x37];ids=[x+(side=='R') for x in ids]
   for i,a in zip(ids,angles):rs[f'b_{i:04X}']=rot(-sign*a,'Z')
  skin={}
  def calc(n):
   if n in skin:return skin[n]
   par=poser.parents[n];inherited=calc(par) if par in frames else np.eye(4)
   skin[n]=inherited@frames[n]@rs.get(n,np.eye(4))@inverses[n];return skin[n]
  for n in allnames:calc(n)
  return skin
 def output(skin,ids):
  q=p0[ids]*remaining[ids,None];norm=normals[ids]*remaining[ids,None]
  for col,n in enumerate(allnames):
   ws=wm[ids,col,None]
   if np.max(ws)>0:q+=(ph[ids]@skin[n].T)[:,:3]*ws;norm+=(normals[ids]@skin[n][:3,:3].T)*ws
  norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-9)
  return q,norm
 palmpoints,_=output(state('little',([35,15,35] if side=='L' else [30,10,25])),np.arange(len(p0)))
 thumbnames={f'b_{i+(side=="R"):04X}' for i in (0x19,0x21,0x2b)}
 palmfaces=[f for f in b['faces'] if all(sum(w for n,w in weights[i].items() if n in thumbnames)<.1 for i in f)]
 palmtree=BVHTree.FromPolygons([Vector(p) for p in palmpoints],palmfaces,all_triangles=True)
 for kind in ('thumb','little'):
  distal=0x2b if kind=='thumb' else 0x37;distal+=(side=='R');bone=f'b_{distal:04X}'
  ids=np.array([i for i,w in enumerate(weights) if w.get(bone,0)>.95]);axis=1
  # Atlas-verified thumb and finger ventral pad is original XML local-Y.
  proj=normals[ids]@frames[bone][:3,axis];pad=proj<-.25
  print(side,kind,'ids',len(ids),'pad',sum(pad),'normalprojrange',proj.min(),proj.max(),flush=True)
  if sum(pad)<3:raise ValueError('Insufficient source ventral pad vertices')
  whole=np.array([i for i,w in enumerate(weights) if sum(v for n,v in w.items() if n in ([f'b_{x+(side=="R"):04X}' for x in ([0x21,0x2b] if kind=='thumb' else [0x33,0x37])]))>.95])
  lo,hi=(-11.,3.5) if side=='L' else (-4.5,4.)
  cache={}
  def evaluate(angles,detail=False):
   key=tuple(np.round(angles,5))
   if key in cache and not detail:return cache[key][0]
   skin=state(kind,angles);q,norm=output(skin,ids);wholeq,_=output(skin,whole)
   samples=[]
   for point,normal in zip(q[pad],norm[pad]):
    near,hn,face,dist=tree.find_nearest(Vector(point));signed=float((Vector(point)-near).dot(hn));samples.append((signed,float(np.dot(normal,hn)),float(dist),list(point),list(near)))
   ss=np.array([x[0] for x in samples]);ds=np.array([x[2] for x in samples]);order=np.argsort(ds)[:max(3,len(ds)//2)]
   penetration=[]
   for point in wholeq:
    if lo<=point[1]<=hi:
     near,hn,face,dist=tree.find_nearest(Vector(point));penetration.append(float((Vector(point)-near).dot(hn)))
   pen=np.array(penetration or [0.]);bad=np.minimum(pen+.08,0)
   gaps=np.mean((ss[order]-.15)**2);facing=np.mean([(samples[i][1]+1)**2 for i in order]);yrange=np.mean(np.maximum(lo-q[pad,1],0)**2+np.maximum(q[pad,1]-hi,0)**2)
   palmsigned=[]
   if kind=='thumb':
    for point in wholeq:
     near,pn,face,dist=palmtree.find_nearest(Vector(point));palmsigned.append(float((Vector(point)-near).dot(pn)))
   palmbad=np.minimum(np.array(palmsigned or [0.])+.1,0)
   score=4*gaps+1.5*facing+1200*np.mean(bad**2)+3*yrange+300*np.mean(palmbad**2)
   # Favor a visibly articulated distal curl; contact still dominates.
   if kind=='thumb':score+=.00015*(angles[3]-35)**2
   result={'angles':list(map(float,angles)),'score':float(score),'contact_gap_mean':float(np.mean(ss[order])),'contact_unsigned_mean':float(np.mean(ds[order])),'contact_pad_normal_dot':float(np.mean([samples[i][1] for i in order])),'min_palm_signed':min(palmsigned,default=0.),'min_surface_signed':float(pen.min()),'near_pad_samples':int(np.sum(ds<.4)),'pad_samples':samples,'tip_centroid':q.mean(axis=0).tolist()}
   cache[key]=(score,result)
   return result if detail else score
  start=[30,-40,30,5,0] if kind=='thumb' else ([35,15,35] if side=='L' else [30,10,25])
  bounds=[(0,85),(-85,10),(0,95),(0,90),(-180,180)] if kind=='thumb' else [(10,65),(0,85),(0,90)]
  seeds=[start]
  if kind=='thumb':seeds += [[35,-35,20,30,r] for r in [-60,-30,30,60]]+[[20,-50,45,40,0],[50,-30,10,40,0]]
  candidates=[]
  for initial in seeds:
   a=np.array(initial,dtype=float)
   for step in [15,7.5,3,1.5]:
    for iteration in range(7):
     changed=False
     for k,(low,high) in enumerate(bounds):
      values=sorted(set([float(np.clip(a[k]+step*t,low,high)) for t in [-2,-1,0,1,2]]));best=min(values,key=lambda v:evaluate(np.array([v if j==k else x for j,x in enumerate(a)])))
      if best!=a[k]:a[k]=best;changed=True
     if not changed:break
   candidates.append(evaluate(a,True))
  best=min(candidates,key=lambda r:r['score']);before=evaluate(start,True)
  results.append({'side':side,'digit':kind,'baseline':before,'chosen':best,'alternatives':sorted(candidates,key=lambda r:r['score'])})
  skin=state(kind,best['angles']);out,_=output(skin,np.arange(len(p0)));artifacts[side+'_'+kind]=out
  print(side,kind,'BEFORE',before['score'],before['contact_gap_mean'],before['contact_pad_normal_dot'],'AFTER',best['angles'],best['score'],best['contact_gap_mean'],best['contact_pad_normal_dot'],best['min_surface_signed'],flush=True)
(ROOT/'reports/hand-fk-surface-contact-optimization.json').write_text(json.dumps(results,indent=2));np.savez_compressed(ROOT/'work/hand-fk-surface-contact-optimization.npz',**artifacts)
