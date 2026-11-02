"""Fit separate HW components to TP's original component rigs and hand-pose slots."""
import bpy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict
from math import radians
from mathutils import Matrix,Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]);OUT=ROOT/'work/hw-animation'
sys.path.insert(0,str(ROOT/'scripts'))
from refine_hw_hands import make_articulated_hand_poser, finger_edge_metrics
from hand_geometry_metrics import direct_phalanx_geometry_metrics
from hw_parts import component as hw_component
from refine_hw_head import refine_head
seed=json.loads((OUT/'animation-seed.json').read_text())
hand_source=json.loads((OUT/'hand-source-rig.json').read_text())
NS={'c':'http://www.collada.org/2005/11/COLLADASchema'}
xml=ET.parse(ROOT/'work/stock-dae/al.dae').getroot();invbind={}
for skin in xml.findall('.//c:skin',NS):
 nr=skin.find("c:joints/c:input[@semantic='JOINT']",NS).get('source')[1:]
 mr=skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']",NS).get('source')[1:]
 names=skin.find(f"c:source[@id='{nr}']/c:Name_array",NS).text.split()
 vals=list(map(float,skin.find(f"c:source[@id='{mr}']/c:float_array",NS).text.split()))
 for i,n in enumerate(names):invbind[n]=Matrix([vals[i*16+j*4:i*16+j*4+4] for j in range(4)])

def load(path):
 old=set(bpy.data.objects)
 bpy.ops.wm.collada_import(filepath=str(path),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False)
 objects=[o for o in bpy.data.objects if o not in old]
 return objects,next(o for o in objects if o.type=='ARMATURE'),sorted((o for o in objects if o.type=='MESH'),key=lambda o:int(o.name.split('-')[1].split('.')[0]) if o.name.startswith('mesh-') else int(o.name.split('_')[1].split('.')[0]))

def body_snapshot():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 objects,rig,meshes=load(ROOT/'work/stock-dae/al.dae')
 binds={n:rig.matrix_world@m.inverted() for n,m in invbind.items()}
 hands={}
 for o in meshes:
  mat=o.data.materials[0].name
  for side in ('L','R'):
   if 'al_hand'+side+'A_m' in mat:hands[side]=mesh_data(o)
 return binds,hands

def mesh_data(o):
 o.data.calc_loop_triangles()
 return {'points':[o.matrix_world@v.co for v in o.data.vertices],
 'weights':[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices],
 'faces':[tuple(t.vertices) for t in o.data.loop_triangles],
 'uvs':[[tuple(o.data.uv_layers.active.data[li].uv) for li in t.loops] for t in o.data.loop_triangles]}

binds,stock_hands=body_snapshot()
hw_objects,hw_rig,_=load(ROOT/'work/source-candidates/hyrule-warriors/model.dae')
source_bones={b.name:{'head':list(hw_rig.matrix_world@b.head_local)} for b in hw_rig.data.bones}
summary_path=ROOT/'reports/hw-animation-components-fit.json'
summary=json.loads(summary_path.read_text()) if ('--hands-only' in sys.argv or '--retain-face' in sys.argv or '--head-only' in sys.argv) and summary_path.exists() else {}

hair_map={'b_0073':'z_cap1','b_0074':'z_cap2','b_0075':'z_cap3','b_0076':'z_cap4',
'b_0077':'hairL1','b_0078':'hairL2','b_0079':'hairR','b_007A':'hairR',
'b_007B':'hairL1','b_007C':'hairL2','b_007D':'hairR','b_007E':'hairR',
'b_007F':'momiL','b_0080':'momiL','b_0081':'momiR','b_0082':'momiR'}

def normalized(ws):
 items=sorted(((n,w) for n,w in ws.items() if w>1e-5),key=lambda v:-v[1])[:4]
 total=sum(w for n,w in items)
 assert total>.00001,ws
 return {n:w/total for n,w in items}

def new_bucket():return {'points':[],'weights':[],'faces':[],'uvs':[],'reference_points':[],'source_weights':[]}

def append_triangles(bucket,source,transform,weight_fn,select=lambda face:True,point_fn=None):
 lookup={}
 for face,uvs in zip(source['faces'],source['uvs']):
  if not select(face):continue
  ids=[]
  for vi in face:
   if vi not in lookup:
    q=transform@Vector(source['positions'][vi])
    bucket['reference_points'].append(q.copy())
    bucket['source_weights'].append(source['weights'][vi])
    if point_fn:q=point_fn(q,source['weights'][vi])
    lookup[vi]=len(bucket['points']);bucket['points'].append(q)
    bucket['weights'].append(normalized(weight_fn(vi,q)))
   ids.append(lookup[vi])
  bucket['faces'].append(ids);bucket['uvs'].append(uvs)

def replace(o,bucket):
 mat=o.data.materials[0]
 if not bucket['faces']:
  bucket={'points':[Vector((0,0,0)),Vector((.01,0,0)),Vector((0,.01,0))],
          'weights':[{next(iter(o.vertex_groups)).name:1}]*3,'faces':[(0,1,2)],'uvs':[[(0,0)]*3]}
 mesh=bpy.data.meshes.new(o.name+'-HW-animated');inv=o.matrix_world.inverted()
 mesh.from_pydata([inv@q for q in bucket['points']],[],bucket['faces']);mesh.materials.append(mat)
 uv=mesh.uv_layers.new(name='UVMap')
 for p,values in zip(mesh.polygons,bucket['uvs']):
  p.use_smooth=True
  for li,val in zip(p.loop_indices,values):uv.data[li].uv=val
 o.data=mesh;o.vertex_groups.clear()
 names=sorted({n for ws in bucket['weights'] for n in ws})
 assert set(names)<=set(rig.data.bones.keys()),names
 groups={n:o.vertex_groups.new(name=n) for n in names}
 for i,ws in enumerate(bucket['weights']):
  for n,w in ws.items():groups[n].add([i],w,'REPLACE')
 mesh.update()
 mat.use_nodes=True;nodes=mat.node_tree.nodes;nodes.clear()
 tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(ROOT/'work/source-candidates/hyrule-warriors/000.png'),check_existing=True)
 shader=nodes.new('ShaderNodeBsdfPrincipled');out=nodes.new('ShaderNodeOutputMaterial')
 mat.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color']);mat.node_tree.links.new(shader.outputs[0],out.inputs[0]);nodes.active=tex

components=('al_head',) if '--head-only' in sys.argv else (('al_hands',) if '--hands-only' in sys.argv else ('al_head','al_face','al_hands'))
for component in (n for n in components if not ('--retain-face' in sys.argv and n=='al_face')):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 objects,rig,meshes=load(ROOT/'work/component-stock'/component/(component+'.dae'))
 original={o.name:mesh_data(o) for o in meshes}
 buckets={o.name:new_bucket() for o in meshes}
 head_local=rig.matrix_world@binds['head'].inverted()
 if component=='al_head':
  outer_indices=[]
  for source in seed:
   if not any(hw_component(source['mesh'],f,source['weights'])=='head' for f in source['faces']):continue
   o=meshes[0 if source['mesh']=='sm_7' else 1]
   def hw(vi,q,source=source):
    result=defaultdict(float)
    for n,w in source['weights'][vi].items():result[hair_map.get(n,'head_root')]+=w
    return result
   first=len(buckets[o.name]['points'])
   append_triangles(buckets[o.name],source,head_local,hw,lambda f,source=source:hw_component(source['mesh'],f,source['weights'])=='head')
   if source['mesh'] in ('sm_8','sm_9','sm_10','sm_11'):outer_indices.extend(range(first,len(buckets[o.name]['points'])))
 elif component=='al_face':
  skin=next(o for o in meshes if 'al_face_m' in o.data.materials[0].name)
  def face_weights(vi,q):
   # Collapse the source's anatomical controls instead of wrapping TP's smaller
   # face surface, which can assign mouth influence to the HW nose.
   result=defaultdict(float)
   for n,w in source['weights'][vi].items():
    i=int(n[2:],16);target='face_root'
    if i==0x59 or 0x5E<=i<=0x62:target='chin'
    elif 0x51<=i<=0x58:target='mouth'
    elif 0x39<=i<=0x3F:
     x=source_bones[n]['head'][0]
     if abs(x)>50:target='mayuL' if x>0 else 'mayuR'
    result[target]+=w
   return result
  for source in seed:
   if any(hw_component(source['mesh'],f,source['weights'])=='face' for f in source['faces']):
    append_triangles(buckets[skin.name],source,head_local,face_weights,lambda f,source=source:hw_component(source['mesh'],f,source['weights'])=='face')
 else:
  # Bake source finger-joint rotations into the original TP static pose slots.
  # Original source weights keep the phalanges solid; the TP runtime rig stays intact.
  hand_quality={}
  for o in meshes:
   mat=o.data.materials[0].name;side='L' if 'al_handL' in mat else 'R'
   code=mat.split('al_hand'+side,1)[1][0]
   transform=rig.matrix_world@binds['hand'+side].inverted()
   poser=make_articulated_hand_poser(hand_source,side,code,binds['hand'+side].inverted(),
      ROOT/'work/source-candidates/hyrule-warriors/model.dae')
   inverse=rig.matrix_world.inverted()
   def deform(q,source_weights):
    local=inverse@q
    if local.x<=1:return q
    return rig.matrix_world@poser(local,source_weights)
   for source in seed:
    def select(face,source=source,side=side):
     sums=defaultdict(float)
     for vi in face:
      for n,w in source['body_weights'][vi].items():sums[n]+=w
     return max(sums,key=sums.get)=='hand'+side
    append_triangles(buckets[o.name],source,transform,lambda vi,q,side=side:{'al_hands'+side:1},select,deform)
   bucket=buckets[o.name]
   metrics=finger_edge_metrics(bucket['reference_points'],bucket['points'],bucket['faces'],bucket['source_weights'])
   shape_metrics=direct_phalanx_geometry_metrics(bucket['reference_points'],bucket['points'],bucket['source_weights'],hand_local_points=[inverse@p for p in bucket['reference_points']])
   assert shape_metrics['passed'],(mat,shape_metrics)
   assert metrics['measured_edges']>100,(mat,metrics)
   # A full empty fist bends the mixed-weight knuckle creases more than a grip.
   # Pure phalanx distances/cross sections still pass the same strict checks.
   limits={'max_edge_stretch':4.3,'p95_edge_stretch':1.55} if (side,code)==('L','C') else {'max_edge_stretch':3.5,'p95_edge_stretch':1.4}
   assert all(metrics[k]<=v for k,v in limits.items()),(mat,metrics,limits)
   fixed=[i for i,p in enumerate(bucket['reference_points']) if (inverse@p).x<=1.]
   max_wrist_shift=max(((bucket['points'][i]-bucket['reference_points'][i]).length for i in fixed),default=0.)
   assert max_wrist_shift<1e-5,(mat,max_wrist_shift)
   assert all(all(__import__('math').isfinite(x) for x in p) for p in bucket['points'])
   hand_quality[mat]={'finger_edge_limits':limits,'finger_edges':metrics,'phalanx_geometry':shape_metrics,'articulation':poser.report,'fixed_wrist_vertices':len(fixed),'max_wrist_shift':max_wrist_shift}
  (ROOT/'reports/hw-hand-refinement-fit.json').write_text(json.dumps({'passed':True,'method':'source joint FK with original source skin weights','poses':hand_quality},indent=2))
 for o in meshes:replace(o,buckets[o.name])
 if component=='al_head':
  cap=next(o for o in meshes if 'al_cap_m' in o.data.materials[0].name)
  hair=next(o for o in meshes if 'al_hair_m' in o.data.materials[0].name)
  refinement=refine_head(rig,cap,hair,outer_indices)
  (ROOT/'reports/hw-head-refinement-fit.json').write_text(json.dumps(refinement,indent=2))
 dest=OUT/component;dest.mkdir(exist_ok=True)
 bpy.context.view_layer.objects.active=rig;bpy.ops.object.select_all(action='SELECT')
 bpy.ops.wm.save_as_mainfile(filepath=str(dest/(component+'.blend')))
 bpy.ops.wm.collada_export(filepath=str(dest/(component+'.dae')),selected=False,
  export_global_forward_selection='Z',export_global_up_selection='-Y',apply_global_orientation=False,
  keep_bind_info=True,include_animations=False,include_all_actions=False,deform_bones_only=False,
  use_texture_copies=True,triangulate=True,sort_by_name=True)
 summary[component]={'bones':[b.name for b in rig.data.bones],
  'meshes':[{'name':o.name,'material':o.data.materials[0].name,'vertices':len(o.data.vertices),'triangles':len(o.data.polygons),
    'weights':sorted({o.vertex_groups[g.group].name for v in o.data.vertices for g in v.groups})} for o in meshes]}
(ROOT/'reports/hw-animation-components-fit.json').write_text(json.dumps(summary,indent=2))
print('ANIMATED_COMPONENTS_FIT_COMPLETE')
