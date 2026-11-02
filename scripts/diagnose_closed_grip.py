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
from hand_geometry_metrics import direct_phalanx_geometry_metrics
results=[];artifacts={};settings={}
handle=np.load(ROOT/'work/reports/anatomical-hands/held-handle-surfaces.npz')
for profile,target,cliplimit in [('Closed1',-.05,.45),('Closed2',-.20,.65),('Closed3',-.35,.80)]:
 for side in 'LR':
  b=batch[side];p0=np.array([tuple(Ci@q) for q in b['raw']]);ph=np.column_stack((p0,np.ones(len(p0))));weights=b['source_weights']
  poser=make_articulated_hand_poser(joints,side,'B' if side=='L' else 'C',binds['hand'+side].inverted(),ROOT/'work/source-candidates/hyrule-warriors/model.dae')
  frames={n:np.array(m) for n,m in poser.frames.items()};inverses={n:np.linalg.inv(m) for n,m in frames.items()};allnames=sorted(frames)
  wm=np.array([[w.get(n,0) for n in allnames] for w in weights]);remaining=1-wm.sum(axis=1);factor=np.clip((p0[:,0]-1)/2,0,1);factor=factor*factor*(3-2*factor)
  normals=np.zeros_like(p0)
  for f in b['faces']:
   a,c,d=p0[f];n=np.cross(c-a,d-a)
   for vi in f:normals[vi]+=n
  normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-12)
  sign=1 if side=='L' else -1;tree=BVHTree.FromPolygons([Vector(q) for q in handle[side+'_vertices']],handle[side+'_faces'].tolist(),all_triangles=True)
  stock=next(p for p in poses if 'al_hand'+side+('B' if side=='L' else 'C')+'_m' in p['material']);stocktree=BVHTree.FromPolygons([Ci@q for q in stock['points']],stock['faces'],all_triangles=True)
  chains={'index':(0x1b,0x23,0x2d),'middle':(0x1d,0x25,0x2f),'ring':(0x27,0x31,0x35),'little':(0x29,0x33,0x37),'thumb':(0x19,0x21,0x2b)}
  chains={k:tuple(i+(side=='R') for i in v) for k,v in chains.items()}
  def rot(angle,axis):return np.array(Matrix.Rotation(np.deg2rad(angle),4,axis))
  def rotations(kind,angles):
   rs={n:np.array(m) for n,m in poser.rotations.items()};ids=chains[kind]
   if kind=='thumb':
    rs[f'b_{ids[0]:04X}']=rot(sign*angles[1],'Z')@rot(sign*angles[0],'Y')@rot(angles[4],'X')
    rs[f'b_{ids[1]:04X}']=rot(-sign*angles[2],'Z');rs[f'b_{ids[2]:04X}']=rot(-sign*angles[3],'Z')
   else:
    for i,a in zip(ids,angles):rs[f'b_{i:04X}']=rot(-sign*a,'Z')
   return rs
  def state(kind,angles):
   rs=rotations(kind,angles);skin={}
   def calc(n):
    if n in skin:return skin[n]
    par=poser.parents[n];inherited=calc(par) if par in frames else np.eye(4);skin[n]=inherited@frames[n]@rs.get(n,np.eye(4))@inverses[n];return skin[n]
   for n in allnames:calc(n)
   return skin
  def output(skin,ids):
   q=p0[ids]*remaining[ids,None];norm=normals[ids]*remaining[ids,None]
   for col,n in enumerate(allnames):
    ws=wm[ids,col,None]
    if np.max(ws)>0:q+=(ph[ids]@skin[n].T)[:,:3]*ws;norm+=(normals[ids]@skin[n][:3,:3].T)*ws
   q=p0[ids]+factor[ids,None]*(q-p0[ids]);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-9);return q,norm
  chosen={};digitreports=[]
  for kind in ('index','middle','ring','little','thumb'):
   bone=f'b_{chains[kind][-1]:04X}';ids=np.array([i for i,w in enumerate(weights) if w.get(bone,0)>.95]);pad=normals[ids]@frames[bone][:3,1]<-.25
   whole=np.array([i for i,w in enumerate(weights) if sum(w.get(f'b_{v:04X}',0) for v in chains[kind][1:])>.95])
   lo,hi=handle[side+'_y_contact'];lo=float(lo);hi=float(hi);cache={}
   # Keep the thumb outside the fixed palm surface, permitting natural skin contact.
   thumbnames={f'b_{i:04X}' for i in chains['thumb']};palmfaces=[f for f in b['faces'] if all(sum(w for n,w in weights[i].items() if n in thumbnames)<.1 for i in f)]
   palmpts,_=output(state('thumb',poser.report['thumb_angles_degrees']),np.arange(len(p0)));palmtree=BVHTree.FromPolygons([Vector(q) for q in palmpts],palmfaces,all_triangles=True)
   def evaluate(angles,detail=False):
    key=tuple(np.round(angles,4))
    if key in cache and not detail:return cache[key][0]
    skin=state(kind,angles);q,norm=output(skin,ids);wholeq,_=output(skin,whole);samples=[]
    for point,normal in zip(q[pad],norm[pad]):
     near,hn,face,d=tree.find_nearest(Vector(point));signed=float((Vector(point)-near).dot(hn));samples.append((signed,float(normal@hn),float(d)))
    ss=np.array([s[0] for s in samples]);ds=np.array([s[2] for s in samples]);order=np.argsort(ds)[:max(4,int(.75*len(ds)))];facing=np.mean([(samples[i][1]+1)**2 for i in order]);gaps=np.mean((ss[order]-target)**2)
    penetration=[]
    for point in wholeq:
     if lo<=point[1]<=hi:
      near,hn,face,d=tree.find_nearest(Vector(point));penetration.append(float((Vector(point)-near).dot(hn)))
    pen=np.array(penetration or [0.]);bad=np.minimum(pen+cliplimit,0);stockdist=np.array([stocktree.find_nearest(Vector(p))[3] for p in q[pad]])
    score=5*gaps+.35*facing+40*np.mean(bad**2)+.015*np.mean(stockdist**2)
    palmsigned=[]
    if kind=='thumb':
     for point in wholeq:
      near,pn,face,d=palmtree.find_nearest(Vector(point));palmsigned.append(float((Vector(point)-near).dot(pn)))
     score+=30*np.mean(np.minimum(np.array(palmsigned)+.6,0)**2)
     # Raise the opposing thumb toward index level instead of hanging below grip.
     score+=1.5*max(.75-q.mean(axis=0)[1],0)**2+.0001*(angles[3]-40)**2
    else:
     score+=.00015*(sum(angles)-155)**2+.002*max(angles[2]-angles[1]-15,0)**2
    result={'angles':list(map(float,angles)),'score':float(score),'pad_signed_gap_mean':float(np.mean(ss[order])),'pad_unsigned_gap_mean':float(np.mean(ds[order])),'pad_contact_vertices':int(np.sum(ds<.45)),'pad_vertices':len(samples),'pad_facing_dot':float(np.mean([samples[i][1] for i in order])),'min_signed_handle':float(pen.min()),'min_signed_palm':min(palmsigned,default=None),'tip_centroid':q.mean(axis=0).tolist(),'stock_pose_pad_distance_rms':float(np.sqrt(np.mean(stockdist**2)))}
    cache[key]=(score,result);return result if detail else score
   start=list(poser.report['thumb_angles_degrees']) if kind=='thumb' else list(poser.report['finger_angles_degrees'][kind])
   bounds=[(0,55),(-65,20),(10,75),(15,80),(-30,65)] if kind=='thumb' else [(20,85),(25,105),(20,85)]
   seeds=[start,[10,-15,45,45,25]] if kind=='thumb' else [start,[55,65,40],[65,75,45]]
   alternatives=[]
   for initial in seeds:
    a=np.array(initial,dtype=float)
    for step in (12,5,2):
     for iteration in range(5):
      changed=False
      for k,(low,high) in enumerate(bounds):
       values=sorted(set(float(np.clip(a[k]+step*t,low,high)) for t in [-2,-1,0,1,2]));best=min(values,key=lambda v:evaluate(np.array([v if j==k else x for j,x in enumerate(a)])))
       if best!=a[k]:a[k]=best;changed=True
      if not changed:break
    alternatives.append(evaluate(a,True))
   best=min(alternatives,key=lambda r:r['score']);chosen[kind]=best['angles'];digitreports.append({'digit':kind,'before':evaluate(start,True),'chosen':best})
   poser.rotations={n:Matrix(r.tolist()) for n,r in rotations(kind,best['angles']).items()}
   print(profile,side,kind,best['angles'],'gap',round(best['pad_signed_gap_mean'],3),'contact',best['pad_contact_vertices'],'min',round(best['min_signed_handle'],3),flush=True)
  skin=state('thumb',chosen['thumb']);outlocal,_=output(skin,np.arange(len(p0)));out=np.array([tuple(C@Vector(q)) for q in outlocal]);key=profile+'_'+side;artifacts[key]=out
  physical=direct_phalanx_geometry_metrics(b['raw'],out,weights,hand_local_points=p0);edge=finger_edge_metrics(b['raw'],out,b['faces'],weights)
  results.append({'candidate':profile,'side':side,'contact_target':target,'permitted_compression':cliplimit,'digits':digitreports,'settings':chosen,'physical':physical,'edge':edge});settings[key]=chosen;assert physical['passed']
np.savez_compressed(ROOT/'work/closed-grip-candidates.npz',**artifacts);(ROOT/'reports/closed-grip-candidates.json').write_text(json.dumps(results,indent=2))
for profile in ('Closed1','Closed2','Closed3'):
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'))
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  mat=o.data.materials[0].name
  if not any('al_hand'+s+c+'_m' in mat for s in 'LR' for c in 'BC'):continue
  side='L' if 'al_handL' in mat else 'R';inv=o.matrix_world.inverted()
  for v,q in zip(o.data.vertices,artifacts[profile+'_'+side]):v.co=inv@Vector(q)
  o.data.update()
 bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/f'work/hand-{profile}.blend'))
 text=(ROOT/'scripts/render_hand_contacts.py').read_text().replace("ROOT/'work/hw-animation/al_hands/al_hands.blend'",f"ROOT/'work/hand-{profile}.blend'").replace("'reports/hand-contacts'",f"'reports/hand-contacts-{profile}'")
 exec(compile(text,'closed-grip-render','exec'),globals())
print('CLOSED_GRIP_3_CANDIDATES_COMPLETE')
