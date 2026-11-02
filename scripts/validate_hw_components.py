"""Independently validate HW component BMD reimports against saved source scenes."""
import bpy,json,sys,re
from pathlib import Path
from math import radians,degrees,acos
from mathutils.kdtree import KDTree
ROOT=Path(sys.argv[sys.argv.index('--')+1]);OUT=ROOT/'work/hw-animation'
TOL={'position':.002,'weight':.002,'uv':.006,'posed_position':.01,'visible_movement':.01}
POSES={
 'al_head':[('z_cap1',0,20),('z_cap2',1,20),('hairL1',2,8),('momiL',1,-8)],
 'al_face':[('chin',0,10),('mouth',0,8),('mayuL',1,8)],
 'al_hands':[('al_handsL',1,10),('al_handsR',1,-10)],
}

def mesh_number(o):return int(re.match(r'mesh-(\d+)',o.name).group(1))
def meshes(objects):return sorted((o for o in objects if o.type=='MESH'),key=mesh_number)
def points(o,evaluated=False):
 if evaluated:o=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
 return [o.matrix_world@v.co for v in o.data.vertices]
def weights(o):
 return [{o.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>1e-5} for v in o.data.vertices]
def tree_for(ps):
 tree=KDTree(len(ps))
 for i,p in enumerate(ps):tree.insert(p,i)
 tree.balance();return tree
def distance(a,b):
 tree=tree_for(b);return max((tree.find(v)[2] for v in a),default=0)
def bidistance(a,b):return max(distance(a,b),distance(b,a))
def coverage(o):
 result={}
 for ws in weights(o):
  for name,value in ws.items():
   entry=result.setdefault(name,{'vertices':0,'weight_sum':0.,'max_weight':0.})
   entry['vertices']+=1;entry['weight_sum']+=value;entry['max_weight']=max(entry['max_weight'],value)
 return result

def compare_direction(a,b):
 ap,bp=points(a),points(b);aw,bw=weights(a),weights(b);tree=tree_for(bp)
 weight_error=0.;uv_error=0.;normal_error=0.;missing=0
 b_uv={};b_normals={}
 normal_transform_a=a.matrix_world.to_3x3().inverted().transposed()
 normal_transform_b=b.matrix_world.to_3x3().inverted().transposed()
 for loop in b.data.loops:
  b_uv.setdefault(loop.vertex_index,[]).append(b.data.uv_layers.active.data[loop.index].uv.copy())
  b_normals.setdefault(loop.vertex_index,[]).append((normal_transform_b@loop.normal).normalized())
 for i,p in enumerate(ap):
  candidates=tree.find_range(p,TOL['position'])
  if not candidates:missing+=1;continue
  weight_error=max(weight_error,min(max((abs(aw[i].get(n,0)-bw[j].get(n,0)) for n in aw[i].keys()|bw[j].keys()),default=0) for _,j,_ in candidates))
 for loop in a.data.loops:
  candidates=tree.find_range(ap[loop.vertex_index],TOL['position'])
  if not candidates:continue
  uv=a.data.uv_layers.active.data[loop.index].uv
  uv_error=max(uv_error,min((uv-v).length for _,j,_ in candidates for v in b_uv[j]))
  normal=(normal_transform_a@loop.normal).normalized()
  normal_error=max(normal_error,min(degrees(acos(max(-1.,min(1.,normal.dot(n))))) for _,j,_ in candidates for n in b_normals[j]))
 return {'max_position_delta':distance(ap,bp),'max_weight_delta':weight_error,'max_uv_delta':uv_error,
         'max_normal_angle_degrees_diagnostic':normal_error,'vertices_without_position_candidate':missing}

reports=[]
for component,pose in POSES.items():
 report={'component':component,'passed':False,'expected':str(OUT/component/(component+'.blend')),
         'decoded':str(OUT/component/'reimport'/(component+'.dae'))}
 try:
  bpy.ops.wm.open_mainfile(filepath=report['expected'])
  expected_objects=list(bpy.context.scene.objects);expected=meshes(expected_objects)
  erig=next(o for o in expected_objects if o.type=='ARMATURE')
  before=set(bpy.data.objects)
  bpy.ops.wm.collada_import(filepath=report['decoded'],keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False)
  actual_objects=[o for o in bpy.data.objects if o not in before];actual=meshes(actual_objects)
  arig=next(o for o in actual_objects if o.type=='ARMATURE')
  report['expected_bones']=[b.name for b in erig.data.bones];report['converted_bones']=[b.name for b in arig.data.bones]
  report['bone_layout_equal']=report['expected_bones']==report['converted_bones']
  report['mesh_count_equal']=len(expected)==len(actual);report['expected_meshes']=len(expected);report['converted_meshes']=len(actual)
  if not report['mesh_count_equal']:raise ValueError('Component mesh count changed')
  mesh_reports=[];rest_expected=[];rest_actual=[]
  for a,b in zip(expected,actual):
   for o in (a,b):
    o.data.use_auto_smooth=True;o.data.auto_smooth_angle=3.141592653589793
    o.data.calc_normals_split();o.data.calc_loop_triangles()
   left=compare_direction(a,b);right=compare_direction(b,a)
   mesh={'shape':mesh_number(a),'expected_name':a.name,'converted_name':b.name,
         'expected_materials':[m.name for m in a.data.materials],'converted_materials':[m.name for m in b.data.materials],
         'expected_vertices':len(a.data.vertices),'converted_vertices':len(b.data.vertices),
         'expected_triangles':len(a.data.loop_triangles),'converted_triangles':len(b.data.loop_triangles),
         'expected_to_converted':left,'converted_to_expected':right,
         'expected_weight_coverage':coverage(a),'converted_weight_coverage':coverage(b)}
   mesh['passed']=mesh['expected_triangles']==mesh['converted_triangles'] and all(
    d['max_position_delta']<=TOL['position'] and d['max_weight_delta']<=TOL['weight'] and
    d['max_uv_delta']<=TOL['uv'] and d['vertices_without_position_candidate']==0 for d in (left,right))
   mesh_reports.append(mesh);rest_expected.append(points(a,True));rest_actual.append(points(b,True))
  report['meshes']=mesh_reports
  missing_bones=[name for name,_,_ in pose if name not in erig.pose.bones or name not in arig.pose.bones]
  if missing_bones:raise ValueError('Synthetic pose bones missing: '+str(missing_bones))
  for rig in (erig,arig):
   for bone in rig.pose.bones:bone.rotation_mode='XYZ';bone.rotation_euler=(0.,0.,0.)
   for name,axis,angle in pose:rig.pose.bones[name].rotation_euler[axis]=radians(angle)
  bpy.context.view_layer.update()
  pose_reports=[]
  for index,(a,b) in enumerate(zip(expected,actual)):
   posed_a,posed_b=points(a,True),points(b,True)
   moves_a=[(p-q).length for p,q in zip(posed_a,rest_expected[index])]
   moves_b=[(p-q).length for p,q in zip(posed_b,rest_actual[index])]
   pose_reports.append({'shape':mesh_number(a),'bidirectional_max_distance':bidistance(posed_a,posed_b),
    'expected_max_vertex_movement':max(moves_a,default=0),'converted_max_vertex_movement':max(moves_b,default=0),
    'expected_moving_vertices':sum(v>TOL['visible_movement'] for v in moves_a),
    'converted_moving_vertices':sum(v>TOL['visible_movement'] for v in moves_b)})
  report['synthetic_pose']={'bones':[{'name':n,'axis':axis,'degrees':angle} for n,axis,angle in pose],
                            'meshes':pose_reports,'max_distance':max(x['bidirectional_max_distance'] for x in pose_reports)}
  # The head cap and facial skin are shape 0. Hands are static pose meshes on two rigid joints.
  required=pose_reports if component=='al_hands' else pose_reports[:1]
  report['required_visible_parts_move']=all(x['expected_moving_vertices']>0 and x['converted_moving_vertices']>0 for x in required)
  report['passed']=report['bone_layout_equal'] and all(m['passed'] for m in mesh_reports) and report['required_visible_parts_move'] and report['synthetic_pose']['max_distance']<=TOL['posed_position']
 except Exception as error:
  report['error']=str(error)
 reports.append(report)
result={'passed':all(r['passed'] for r in reports),'blender':bpy.app.version_string,'tolerance':TOL,
        'normal_angles_diagnostic_only':True,'runtime_visual_validation':'pending','components':reports}
path=ROOT/'reports/hw-animation-components-validation.json';path.write_text(json.dumps(result,indent=2))
print(json.dumps({'passed':result['passed'],'components':[{'component':r['component'],'passed':r['passed'],'error':r.get('error'),'pose_max':r.get('synthetic_pose',{}).get('max_distance')} for r in reports]},indent=2))
assert result['passed'], result
print('HW_COMPONENTS_INDEPENDENT_REIMPORT_VALIDATED')
