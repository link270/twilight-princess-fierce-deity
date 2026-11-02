import bpy,json,sys,xml.etree.ElementTree as ET,collections,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1]);sys.path.insert(0,str(ROOT/'scripts'))
from refine_hw_hands import normalize_open_hand,make_hand_deformer,finger_edge_metrics,normalization_spec
NS={'c':'http://www.collada.org/2005/11/COLLADASchema'}
def load(path):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.wm.collada_import(filepath=str(path),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False)
 return next(o for o in bpy.data.objects if o.type=='ARMATURE'),sorted((o for o in bpy.data.objects if o.type=='MESH'),key=lambda o:int(o.name.split('-')[1].split('.')[0]))
def data(o):
 o.data.calc_loop_triangles()
 return {'points':[o.matrix_world@v.co for v in o.data.vertices],'faces':[tuple(t.vertices) for t in o.data.loop_triangles],
 'uvs':[[tuple(o.data.uv_layers.active.data[li].uv) for li in t.loops] for t in o.data.loop_triangles],'material':o.data.materials[0].name}
xml=ET.parse(ROOT/'work/stock-dae/al.dae').getroot();invbind={}
for skin in xml.findall('.//c:skin',NS):
 nr=skin.find("c:joints/c:input[@semantic='JOINT']",NS).get('source')[1:];mr=skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']",NS).get('source')[1:]
 names=skin.find(f"c:source[@id='{nr}']/c:Name_array",NS).text.split();vals=list(map(float,skin.find(f"c:source[@id='{mr}']/c:float_array",NS).text.split()))
 for i,n in enumerate(names):invbind[n]=Matrix([vals[i*16+j*4:i*16+j*4+4] for j in range(4)])
rig,meshes=load(ROOT/'work/stock-dae/al.dae');binds={n:rig.matrix_world@m.inverted() for n,m in invbind.items()}
cages={s:next(data(o) for o in meshes if 'al_hand'+s+'A_m' in o.data.materials[0].name) for s in 'LR'}
seed=json.loads((ROOT/'work/hw-animation/animation-seed.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'))
old_hands={o.data.materials[0].name:data(o) for o in bpy.data.objects if o.type=='MESH'}
rig,meshes=load(ROOT/'work/component-stock/al_hands/al_hands.dae');world=rig.matrix_world.copy();poses=[data(o) for o in meshes]
batch={}
for side in 'LR':
 hand_local=binds['hand'+side].inverted();raw=[];normalized=[];faces=[];finger_edges=set();offset=0;source_id=[];source_weights=[]
 for d in seed:
  lookup={}
  for f in d['faces']:
   weights=collections.defaultdict(float)
   for vi in f:
    for n,w in d['body_weights'][vi].items():weights[n]+=w
   if max(weights,key=weights.get)!='hand'+side:continue
   ids=[]
   for vi in f:
    if vi not in lookup:
     q=hand_local@Vector(d['positions'][vi]);lookup[vi]=len(raw);raw.append(world@q);normalized.append(world@normalize_open_hand(q,side));source_id.append(d['mesh']);source_weights.append(d['weights'][vi])
    ids.append(lookup[vi])
   faces.append(ids)
   if d['mesh']=='sm_6':
    for a,b in zip(ids,ids[1:]+ids[:1]):finger_edges.add(tuple(sorted((a,b))))
 cp=[world@hand_local@q for q in cages[side]['points']]
 batch[side]={'raw':raw,'normalized':normalized,'faces':faces,'finger_edges':finger_edges,'source_id':source_id,'source_weights':source_weights,'cp':cp}
options=[('cubic_1e6',{'kernel':'cubic','regularization':1e-6}),('cubic_1e5',{'kernel':'cubic','regularization':1e-5}),('cubic_1e7',{'kernel':'cubic','regularization':1e-7}),('cubic_1e4',{'kernel':'cubic','regularization':1e-4}),('cubic_1e3',{'kernel':'cubic','regularization':1e-3})]
reports=[];artifacts={}
for pose in poses:
 side='L' if 'al_handL' in pose['material'] else 'R';b=batch[side];cage=cages[side]
 tree=BVHTree.FromPolygons(pose['points'],pose['faces'],all_triangles=True)
 for label,optionset in options:
  d=make_hand_deformer(b['cp'],cage['faces'],cage['uvs'],pose['points'],pose['faces'],pose['uvs'],**optionset)
  for normalize in (False,True):
   src=b['normalized'] if normalize else b['raw'];out=d.map_points(src);ratios=[]
   for a,c in b['finger_edges']:
    length=(b['raw'][a]-b['raw'][c]).length
    if length>.05:ratios.append(float(np.linalg.norm(out[a]-out[c])/length))
   distances=[tree.find_nearest(Vector(p))[3] for p,mesh in zip(out,b['source_id']) if mesh=='sm_6']
   cuff=[float(np.linalg.norm(out[i]-np.array(p))) for i,p in enumerate(b['raw']) if p.x<=1]
   r={'material':pose['material'],'candidate':label,'normalize':normalize,'max_finger_edge_stretch':max(ratios),'p95_finger_edge_stretch':float(np.percentile(ratios,95)),
    'finger_edges_over_2x':sum(x>2 for x in ratios),'finger_stock_surface_max_distance':max(distances),'finger_stock_surface_p95_distance':float(np.percentile(distances,95)),
    'max_cuff_movement_x_le_1':max(cuff,default=0),'bounds':[out.min(axis=0).tolist(),out.max(axis=0).tolist()],'deformer':d.report}
   r['production_finger_edge_metrics']=finger_edge_metrics(b['raw'],out,b['faces'],b['source_weights'])
   reports.append(r)
   artifacts[pose['material']+'_'+label+('_fit' if normalize else '_raw')]=out
   print(pose['material'],label,normalize,round(r['max_finger_edge_stretch'],3),round(r['p95_finger_edge_stretch'],3),round(max(distances),3),flush=True)
 for key in ('raw','normalized','faces'):artifacts[side+'_'+key]=np.asarray(b[key])
 artifacts[pose['material']+'_stock_points']=np.asarray(pose['points']);artifacts[pose['material']+'_stock_faces']=np.asarray(pose['faces'])
np.savez_compressed(ROOT/'work/hand-refinement-candidates.npz',**artifacts)
(ROOT/'reports/hand-refinement-candidates.json').write_text(json.dumps({'blender':bpy.app.version_string,'normalization':normalization_spec(),'candidates':reports},indent=2));print('HAND_REFINEMENT_CANDIDATES_COMPLETE')



selected=[r for r in reports if r['candidate']=='cubic_1e4' and r['normalize']]
open_fit=[]
for side,b in batch.items():
 tree=BVHTree.FromPolygons(b['cp'],cages[side]['faces'],all_triangles=True)
 masks=[i for i,mesh in enumerate(b['source_id']) if mesh=='sm_6']
 dsraw=[tree.find_nearest(b['raw'][i])[3] for i in masks]
 dsnorm=[tree.find_nearest(b['normalized'][i])[3] for i in masks]
 qraw=np.array(b['raw']);qnorm=np.array(b['normalized'])
 shifts=np.linalg.norm(qnorm-qraw,axis=1)
 identity=make_hand_deformer(b['cp'],cages[side]['faces'],cages[side]['uvs'],b['cp'],cages[side]['faces'],cages[side]['uvs'])
 identity_error=float(np.max(np.linalg.norm(identity.map_points(b['normalized'])-qnorm,axis=1)))
 open_fit.append({'side':side,'raw_finger_stock_distance_max':max(dsraw),'normalized_finger_stock_distance_max':max(dsnorm),
  'raw_finger_stock_distance_p90':float(np.percentile(dsraw,90)),'normalized_finger_stock_distance_p90':float(np.percentile(dsnorm,90)),
  'max_normalization_movement':float(max(shifts)), 'cuff_x_le_1_max_normalization_movement':max((float(shifts[i]) for i,p in enumerate(b['raw']) if p.x<=1),default=0),
  'identity_cage_map_error':identity_error})
old_metrics=[]
for pose in poses:
 side='L' if 'al_handL' in pose['material'] else 'R';b=batch[side]
 old_metrics.append({'material':pose['material'],'metrics':finger_edge_metrics(b['raw'],old_hands[pose['material']]['points'],b['faces'],b['source_weights'])})
summary={'passed':all(r['production_finger_edge_metrics']['max_edge_stretch']<=2.3 and r['production_finger_edge_metrics']['p95_edge_stretch']<=1.6 and r['max_cuff_movement_x_le_1']<1e-9 for r in selected),
 'blender':bpy.app.version_string,'selected':{'kernel':'cubic','regularization':1e-4,'normalize':True},'normalization':normalization_spec(),
 'actual_geometry_gate':{'max_finger_edge_stretch':2.3,'p95_finger_edge_stretch':1.6,'cuff_x_le_1_movement':1e-9},'open_fit':open_fit,'selected_poses':selected,'old_geometry_metrics':old_metrics,
 'limitations':['No collision/contact guarantee; weapon-grip runtime check pending','Regularized cage fit is approximate; max cage error is reported','Shared normalization only applies to explicitly selected hand vertices']}
(ROOT/'reports/hand-refinement-validation.json').write_text(json.dumps(summary,indent=2));assert summary['passed'];print('HAND_REFINEMENT_VALIDATED')
