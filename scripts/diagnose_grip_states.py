"""Bounded rigid-FK grip candidates; diagnostic fixtures only."""
import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
import importlib.util
# Keep candidate comparisons anchored to v022 after production helper changes.
spec=importlib.util.spec_from_file_location("grip_v022_candidates",ROOT/"work/grip-states-v022-reference.py");old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
make_articulated_hand_poser=old.make_articulated_hand_poser
from hand_geometry_metrics import direct_phalanx_geometry_metrics
joints=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text());C=world.copy();Ci=C.inverted()
source=ROOT/'work/source-candidates/hyrule-warriors/model.dae'
profiles={
 'TightA':{
 'L':{'finger_angles':{'index':[40,53,66],'middle':[40,62,66],'ring':[36,57,67],'little':[23,50,64]},'thumb_angles':[0,4,55,55,25]},
 'R':{'finger_angles':{'index':[23,82,45],'middle':[23,83,45],'ring':[23,65,70],'little':[24,55.5,68]},'thumb_angles':[5,-26,25,68,40]}},
 'TightB':{
 'L':{'finger_angles':{'index':[43,54,68],'middle':[43,64,68],'ring':[39,58,69],'little':[25,52,66]},'thumb_angles':[0,-5,60,50,35]},
 'R':{'finger_angles':{'index':[28,85,48],'middle':[25,87,50],'ring':[27,75,65],'little':[26,61,70]},'thumb_angles':[5,-20,35,65,40]}},
 'TightC':{
 'L':{'finger_angles':{'index':[40,50,66],'middle':[40,60,66],'ring':[36,54,67],'little':[22,47,63]},'thumb_angles':[12,-15,27,32,18]},
 'R':{'finger_angles':{'index':[22,80,45],'middle':[21,85,42],'ring':[22,61,73],'little':[22,52,66]},'thumb_angles':[5,-24,23,67,36],'hand_alignment_degrees':-4.}}
}
handle=np.load(ROOT/'work/reports/anatomical-hands/held-handle-surfaces.npz');artifacts={};reports=[];localpoints={}
for side in 'LR':localpoints[side]=np.array([tuple(Ci@q) for q in batch[side]['raw']])
def getout(side,code,opts):
 b=batch[side];opts=dict(opts);alignment=opts.pop('hand_alignment_degrees',0.);poser=make_articulated_hand_poser(joints,side,code,binds['hand'+side].inverted(),source,**opts)
 q=np.array([tuple(poser(p,w)) for p,w in zip(localpoints[side],b['source_weights'])])
 if alignment:
  pivot=np.array([9.22968,0.,-2.34080]);matrix=np.array(Matrix.Rotation(np.deg2rad(alignment),3,'Y'));factor=np.clip((localpoints[side][:,0]-1)/2,0,1);factor=factor*factor*(3-2*factor)
  rotated=(q-pivot)@matrix.T+pivot;q+=factor[:,None]*(rotated-q)
 out=np.array([tuple(C@Vector(p)) for p in q]);return poser,q,out
for profile,config in [('Baseline',{'L':{},'R':{}})]+list(profiles.items()):
 for side in 'LR':
  b=batch[side];code='B' if side=='L' else 'C';poser,q,out=getout(side,code,config[side]);artifacts[profile+'_'+side]=out
  tree=BVHTree.FromPolygons([Vector(p) for p in handle[side+'_vertices']],handle[side+'_faces'].tolist(),all_triangles=True)
  normals=np.zeros_like(localpoints[side])
  for f in b['faces']:
   a,c,d=localpoints[side][f];n=np.cross(c-a,d-a)
   for i in f:normals[i]+=n
  normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-12)
  chains={'index':0x2d,'middle':0x2f,'ring':0x35,'little':0x37,'thumb':0x2b};digits={}
  for name,index in chains.items():
   bone=f'b_{index+(side=="R"):04X}';axis=np.array(poser.frames[bone])[:3,1]
   ids=[i for i,w in enumerate(b['source_weights']) if w.get(bone,0)>.95 and normals[i]@axis<-.25]
   signed=[];distance=[]
   for i in ids:
    near,n,face,d=tree.find_nearest(Vector(q[i]));signed.append(float((Vector(q[i])-near).dot(n)));distance.append(float(d))
   chosen=np.argsort(distance)[:max(4,int(.75*len(ids)))];digits[name]={'pad_signed_gap_mean':float(np.mean(np.array(signed)[chosen])),'pad_unsigned_gap_mean':float(np.mean(np.array(distance)[chosen])),'pad_near_vertices':sum(d<.45 for d in distance),'pad_vertices':len(ids),'tip_centroid':q[ids].mean(axis=0).tolist()}
  physical=direct_phalanx_geometry_metrics(b['raw'],out,b['source_weights'],hand_local_points=localpoints[side]);edge=finger_edge_metrics(b['raw'],out,b['faces'],b['source_weights'])
  cuff=np.linalg.norm(q-localpoints[side],axis=1)[localpoints[side][:,0]<=1]
  reports.append({'candidate':profile,'side':side,'parameters':config[side],'digits':digits,'physical':physical,'edge':edge,'max_cuff_movement':float(cuff.max(initial=0))});assert physical['passed'];print(profile,side,digits,flush=True)
np.savez_compressed(ROOT/'work/grip-states-candidates.npz',**artifacts)
(ROOT/'reports/grip-states-candidates.json').write_text(json.dumps(reports,indent=2))
for profile in profiles:
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'))
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  mat=o.data.materials[0].name
  if 'al_handLB_m' not in mat and 'al_handRC_m' not in mat and 'al_handLE_m' not in mat:continue
  side='R' if 'al_handR' in mat else 'L';inv=o.matrix_world.inverted()
  for v,q in zip(o.data.vertices,artifacts[profile+'_'+side]):v.co=inv@Vector(q)
  o.data.update()
 bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/f'work/grip-states-{profile}.blend'))
 text=(ROOT/'scripts/render_hand_contacts.py').read_text().replace("ROOT/'work/hw-animation/al_hands/al_hands.blend'",f"ROOT/'work/grip-states-{profile}.blend'").replace("'reports/hand-contacts'",f"'reports/grip-states-{profile}'")
 exec(compile(text,'grip-states-render','exec'),globals())
print('GRIP_STATES_CANDIDATES_COMPLETE')
