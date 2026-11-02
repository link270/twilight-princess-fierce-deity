import bpy,json,sys,math,collections
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1])
sys.path.insert(0,str(ROOT/'scripts'))
from hw_parts import component as classify
def load(path):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.wm.collada_import(filepath=str(path),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False)
 return sorted((o for o in bpy.data.objects if o.type=='MESH'),key=lambda o:int(o.name.replace('_','-').split('-')[1].split('.')[0]))
def data(o):
 o.data.calc_loop_triangles()
 return {'points':[o.matrix_world@v.co for v in o.data.vertices], 'faces':[tuple(t.vertices) for t in o.data.loop_triangles],
 'weights':[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices], 'material':o.data.materials[0].name}
def bounds(ps):return [[min(p[i] for p in ps) for i in range(3)],[max(p[i] for p in ps) for i in range(3)]]
def components(d):
 ps=d['points'];face=d['faces'];groups={};ids=[];neighbors=collections.defaultdict(set)
 for p in ps:
  key=tuple(round(x,4) for x in p)
  ids.append(groups.setdefault(key,len(groups)))
 for f in face:
  for a,b in zip(f,f[1:]+f[:1]):neighbors[ids[a]].add(ids[b]);neighbors[ids[b]].add(ids[a])
 remain=set(ids);out=[]
 while remain:
  root=next(iter(remain));todo=[root];seen={root}
  while todo:
   a=todo.pop()
   for b in neighbors[a]-seen:seen.add(b);todo.append(b)
  remain-=seen;vis=[i for i,x in enumerate(ids) if x in seen]
  p=[ps[i] for i in vis];ws=collections.defaultdict(float)
  for i in vis:
   for n,w in d['weights'][i].items():ws[n]+=w
  out.append({'vertices':len(vis),'triangles':sum(all(ids[v] in seen for v in f) for f in face),'bounds':bounds(p),
   'center':list(sum(p,Vector())/len(p)),'weights':dict(ws),'vertex_ids':vis})
 return sorted(out,key=lambda x:-x['triangles'])
def summary(d,stock=None):
 r={'material':d['material'],'bounds':bounds(d['points']),'components':components(d)}
 if stock:
  tree=BVHTree.FromPolygons(stock['points'],stock['faces'],all_triangles=True)
  ds=[tree.find_nearest(p)[3] for p in d['points']];ds.sort()
  r['stock_surface_distances']={'max':ds[-1],'p50':ds[len(ds)//2],'p95':ds[int(len(ds)*.95)]}
 return r
stockbody=load(ROOT/'work/stock-dae/al.dae');sh={}
for o in stockbody:
 for s in 'LR':
  if 'al_hand'+s+'A_m' in o.data.materials[0].name:sh[s]=data(o)
body=load(ROOT/'work/hw-animation/reimport/al.dae');body_reports=[]
for o in body:
 if any(n in o.data.materials[0].name for n in ('al_handLA','al_handRA','al_armL','al_armR')):body_reports.append(summary(data(o)))
stock=load(ROOT/'work/component-stock/al_hands/al_hands.dae');stock={i:data(o) for i,o in enumerate(stock)}
actual=load(ROOT/'work/hw-animation/al_hands/reimport/al_hands.dae');hands=[]
for i,o in enumerate(actual):hands.append(summary(data(o),stock[i]))
seed=json.loads((ROOT/'work/hw-animation/animation-seed.json').read_text());seed_reports=[]
for d in seed:
 for side in 'LR':
  faces=[];used=set()
  for f in d['faces']:
   ws=collections.defaultdict(float)
   for vi in f:
    for n,w in d['body_weights'][vi].items():ws[n]+=w
   if max(ws,key=ws.get)=='hand'+side:faces.append(tuple(f));used.update(f)
  if faces:
   source={'points':[Vector(p) for p in d['positions']],'faces':faces,'weights':d['weights'],'material':d['mesh']+'-'+side}
   # components() includes all vertices, so retain only those referenced by selected faces.
   order=sorted(used);remap={v:i for i,v in enumerate(order)}
   source['points']=[source['points'][v] for v in order];source['weights']=[source['weights'][v] for v in order];source['faces']=[tuple(remap[v] for v in f) for f in faces]
   seed_reports.append(summary(source,sh[side]))
face_meshes=load(ROOT/'work/hw-animation/al_face/reimport/al_face.dae')
face_reports=[summary(data(o)) for o in face_meshes if len(o.data.vertices)>3]
misclassified=[]
for d in seed:
 if d['mesh']!='sm_6':continue
 faces=[tuple(f) for f in d['faces'] if any(n=='b_0038' and w>.001 for v in f for n,w in d['weights'][v].items())]
 vis=sorted({v for f in faces for v in f})
 misclassified.append({'mesh':d['mesh'],'triangles_moved_to_face':len(faces),'vertices':len(vis),
  'body_world_bounds':bounds([Vector(d['positions'][v]) for v in vis]),
  'source_bones':sorted({n for v in vis for n in d['weights'][v]})})
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'))
hand_objects=sorted((o for o in bpy.data.objects if o.type=='MESH'),key=lambda o:int(o.name.split('-')[1].split('.')[0]))
posed_edge_stretch=[]
for o in hand_objects:
 side='L' if 'al_handL' in o.data.materials[0].name else 'R';dpose=data(o);output_cursor=0;finger_edges=[]
 for d in seed:
  used={};selected=[]
  for f in d['faces']:
   ws=collections.defaultdict(float)
   for vi in f:
    for n,w in d['body_weights'][vi].items():ws[n]+=w
   if max(ws,key=ws.get)!='hand'+side:continue
   selected.append(tuple(f))
   for vi in f:
    if vi not in used:used[vi]=output_cursor;output_cursor+=1
  if d['mesh']!='sm_6':continue
  es={tuple(sorted((a,b))) for f in selected for a,b in zip(f,f[1:]+f[:1])}
  for a,b in es:
   length=(Vector(d['positions'][a])-Vector(d['positions'][b])).length
   if length<.05:continue
   posed_length=(dpose['points'][used[a]]-dpose['points'][used[b]]).length
   finger_edges.append({'source_edge':[a,b],'source_length':length,'posed_length':posed_length,'stretch_ratio':posed_length/length,
    'source_bones':d['weights'][a]})
 assert output_cursor==len(dpose['points']),(o.name,output_cursor,len(dpose['points']))
 ratios=sorted(x['stretch_ratio'] for x in finger_edges)
 posed_edge_stretch.append({'material':dpose['material'],'max_stretch_ratio':ratios[-1],'p95_stretch_ratio':ratios[int(len(ratios)*.95)],
  'edges_over_2x':sum(x>2 for x in ratios),'worst_edges':sorted(finger_edges,key=lambda x:-x['stretch_ratio'])[:5]})
source=load(ROOT/'work/source-candidates/hyrule-warriors/model.dae')
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
lineage=[];b=rig.data.bones['b_0038']
while b:lineage.append(b.name);b=b.parent
projection=[]
for d in seed:
 if d['mesh']!='sm_6':continue
 for side in 'LR':
  cage=sh[side];tree=BVHTree.FromPolygons(cage['points'],cage['faces'],all_triangles=True)
  faces=[];used=set()
  for f in d['faces']:
   ws=collections.defaultdict(float)
   for vi in f:
    for n,w in d['body_weights'][vi].items():ws[n]+=w
   if max(ws,key=ws.get)=='hand'+side:faces.append(tuple(f));used.update(f)
  positions={v:Vector(d['positions'][v]) for v in used}
  closest={v:tree.find_nearest(p) for v,p in positions.items()}
  edges={tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1])}
  jumps=[]
  for a,b in edges:
   length=(positions[a]-positions[b]).length
   if length<.05:continue
   jump=(closest[a][0]-closest[b][0]).length
   if jump>1 and jump/length>5:
    jumps.append({'source_edge':[a,b],'source_length':length,'projected_length':jump,'stretch_ratio':jump/length,
                 'cage_faces':[closest[a][2],closest[b][2]],'source_bones_a':d['weights'][a],'source_bones_b':d['weights'][b]})
  projection.append({'side':side,'finger_vertices':len(used),'large_discontinuities':len(jumps),
   'worst_discontinuities':sorted(jumps,key=lambda x:-x['stretch_ratio'])[:12],
   'open_cage_bounds':bounds(cage['points']), 'source_finger_bounds':bounds(list(positions.values()))})
r={'body':body_reports,'hands':hands,'seed_hands':seed_reports,'converted_face':face_reports,'finger_projection':projection,'posed_finger_edge_stretch':posed_edge_stretch,
 'misclassified_finger':misclassified,'b0038_lineage':lineage,
 'stock_hand_poses':[{'material':d['material'],'bounds':bounds(d['points'])} for d in stock.values()]}
(ROOT/'reports/hand-failure-geometry.json').write_text(json.dumps(r,indent=2));print('HAND_GEOMETRY_DIAGNOSTIC_COMPLETE')
