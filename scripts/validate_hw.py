"""Independent Blender re-import checks for the HW prototype (no runtime claim)."""
import bpy
import json
from math import radians,acos,degrees
from mathutils import Vector
from mathutils.kdtree import KDTree
from pathlib import Path
import sys
ROOT=Path(sys.argv[sys.argv.index('--')+1]);ANIMATION='--animation' in sys.argv
PREFIX='hw-animation' if ANIMATION else 'hw'
OUT=ROOT/('work/hw-animation' if ANIMATION else 'work/hw-prototype')
bpy.ops.wm.read_factory_settings(use_empty=True)

def load(path):
    old=set(bpy.data.objects)
    bpy.ops.wm.collada_import(filepath=str(path),keep_bind_info=True,custom_normals=True,
                             auto_connect=False,find_chains=False)
    objects=[o for o in bpy.data.objects if o not in old]
    meshes=sorted((o for o in objects if o.type=='MESH'),key=lambda o:int(o.name.split('-')[1].split('.')[0]))
    return objects,meshes,next(o for o in objects if o.type=='ARMATURE')

def weights(obj):
    return [{obj.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>.00001}
            for v in obj.data.vertices]

def points(obj,evaluated=False):
    if evaluated:
        obj=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [obj.matrix_world@v.co for v in obj.data.vertices]

def differences(left,right):
    tree=KDTree(len(right))
    for i,v in enumerate(right):tree.insert(v,i)
    tree.balance()
    return max(tree.find(v)[2] for v in left)

# The tested exporter preserves TP coordinates while writing orientation metadata that
# Blender re-applies on import. Compare against the saved pre-export scene instead.
bpy.ops.wm.open_mainfile(filepath=str(OUT/'hw-tp.blend'))
expected_objs=list(bpy.context.scene.objects)
expected=sorted((o for o in expected_objs if o.type=='MESH'),key=lambda o:int(o.name.split('-')[1]))
erig=next(o for o in expected_objs if o.type=='ARMATURE')
actual_objs,actual,arig=load(OUT/'reimport/al.dae')
assert len(expected)==len(actual)==18
mesh_reports=[]
for a,b in zip(expected,actual):
    ap,bp=points(a),points(b)
    aw,bw=weights(a),weights(b)
    a.data.use_auto_smooth=True;b.data.use_auto_smooth=True
    a.data.auto_smooth_angle=3.141592653589793;b.data.auto_smooth_angle=3.141592653589793
    a.data.calc_normals_split();b.data.calc_normals_split()
    max_distance=max(differences(ap,bp),differences(bp,ap))
    weight_error=0
    tree=KDTree(len(bp))
    for i,p in enumerate(bp):tree.insert(p,i)
    tree.balance()
    for i,p in enumerate(ap):
        candidates=tree.find_range(p,.002)
        assert candidates,(a.name,i)
        error=min(max(abs(aw[i].get(n,0)-bw[j].get(n,0)) for n in aw[i].keys()|bw[j].keys())
                  for _,j,_ in candidates)
        weight_error=max(weight_error,error)
    a.data.calc_loop_triangles();b.data.calc_loop_triangles()
    # UV coordinates are fixed-point in BMD, so permit one quantization step.
    uv_error=0;normal_error=0
    b_uv={};b_normals={}
    an=a.matrix_world.to_3x3().inverted().transposed()
    bn=b.matrix_world.to_3x3().inverted().transposed()
    for loop in b.data.loops:
        b_normals.setdefault(loop.vertex_index,[]).append((bn@loop.normal).normalized())
        b_uv.setdefault(loop.vertex_index,[]).append(b.data.uv_layers.active.data[loop.index].uv.copy())
    for loop in a.data.loops:
        uv=a.data.uv_layers.active.data[loop.index].uv
        candidates=tree.find_range(ap[loop.vertex_index],.002)
        normal=(an@loop.normal).normalized()
        normal_error=max(normal_error,min(degrees(acos(max(-1,min(1,normal.dot(value))))) for _,j,_ in candidates for value in b_normals[j]))
        uv_error=max(uv_error,min((uv-value).length for _,j,_ in candidates for value in b_uv[j]))
    mesh_reports.append({'shape':len(mesh_reports),'max_position_delta':max_distance,
        'max_weight_delta':weight_error,'max_uv_delta':uv_error,'max_normal_angle_degrees':normal_error,
        'expected_triangles':len(a.data.loop_triangles),'converted_triangles':len(b.data.loop_triangles)})

posed=[]
for pose in [ [('armL1',1,-65),('armR1',1,65),('armL2',2,45),('legL1',0,25),('legL2',0,-40),('head',1,20)],
              [('armL1',2,40),('armR2',0,80),('legR1',2,-35),('legR2',0,70),('backbone2',0,20)] ]:
    for rig in (erig,arig):
        for bone in rig.pose.bones:bone.rotation_mode='XYZ';bone.rotation_euler=(0,0,0)
        for name,axis,degrees in pose:rig.pose.bones[name].rotation_euler[axis]=radians(degrees)
    bpy.context.view_layer.update()
    posed.append(max(max(differences(points(a,True),points(b,True)),differences(points(b,True),points(a,True)))
                     for a,b in zip(expected,actual)))
for rig in (erig,arig):
    for bone in rig.pose.bones:bone.rotation_euler=(0,0,0)
bpy.context.view_layer.update()
passed=all(x['max_position_delta']<=.002 and x['max_weight_delta']<=.002 and x['max_uv_delta']<=.006
           and x['expected_triangles']==x['converted_triangles'] for x in mesh_reports) and max(posed)<=.01
result={'passed':passed,'meshes':mesh_reports,'synthetic_pose_max_distances':posed,
        'tolerance':{'position':.002,'weight':.002,'uv':.006,'posed_position':.01,'normal_angle_degrees':1},
        'normal_angles_diagnostic_only':True,'normal_validation_limit':'SuperBMD rigid/skinned normal re-export is not independently resolved; no new normal workflow is applied.','runtime_visual_validation':'pending'}
(ROOT/('reports/'+PREFIX+'-geometry-validation.json')).write_text(json.dumps(result,indent=2))

# Preview the actual decoded converted BMD, not the Blender source.
for obj in expected_objs:bpy.data.objects.remove(obj,do_unlink=True)
visible=set(json.loads((ROOT/('reports/'+PREFIX+'-fit.json')).read_text())['visible_slots'])
for i,obj in enumerate(actual):
    obj.hide_render=i not in visible
    for mat in obj.data.materials:
        if mat.use_nodes:
            nodes=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
            if nodes:mat.node_tree.nodes.active=nodes[0]
scene=bpy.context.scene;scene.world=bpy.data.worlds.new('ConvertedPreview');scene.world.color=(.06,.06,.06)
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE'
scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
scene.display.shading.background_type='WORLD'
scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
scene.render.resolution_x=1000;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
bpy.ops.object.camera_add(location=(230,-430,170))
camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=220
camera.rotation_euler=(Vector((0,0,88))-camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera=camera;scene.render.filepath=str(ROOT/('reports/'+PREFIX+'-converted-preview.png'))
bpy.ops.render.render(write_still=True)
assert passed,result
print('HW_INDEPENDENT_REIMPORT_VALIDATED')
