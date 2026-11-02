"""Fit the HW source to the retained TP rig; initial fixed-face/open-hand prototype."""
import bpy
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Matrix, Vector
from collections import defaultdict
from math import cos, sin, radians

ROOT = Path(sys.argv[sys.argv.index('--') + 1])
sys.path.insert(0,str(ROOT/'scripts'))
from round_hw_boots import round_boot_rear
from refine_hw_neck import refine_neck_bucket
from refine_hw_item_wrists import refine_item_wrist_bucket
from hw_parts import component as hw_component
from refine_hw_hands import make_articulated_hand_poser, finger_edge_metrics
from hand_geometry_metrics import direct_phalanx_geometry_metrics
ANIMATION = '--animation' in sys.argv
PREFIX = 'hw-animation' if ANIMATION else 'hw'
OUT = ROOT / ('work/hw-animation' if ANIMATION else 'work/hw-prototype')
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

def load(path):
    before = set(bpy.data.objects)
    bpy.ops.wm.collada_import(filepath=str(path), keep_bind_info=True,
                             custom_normals=True, auto_connect=False, find_chains=False)
    return [o for o in bpy.data.objects if o not in before]

tp_objects = load(ROOT / 'work/stock-dae/al.dae')
rig = next(o for o in tp_objects if o.type == 'ARMATURE')
slots = sorted((o for o in tp_objects if o.type == 'MESH'), key=lambda o: int(o.name.split('-')[1]))
hw_objects = load(ROOT / 'work/source-candidates/hyrule-warriors/model.dae')
hw_rig = next(o for o in hw_objects if o.type == 'ARMATURE')
source = [o for o in hw_objects if o.type == 'MESH']
assert len(slots) == 18 and len(rig.data.bones) == 35 and len(source) == 14

# Read the original skin bind frames; Blender display-bone orientations need not
# be the engine's hand-local frame. Keep raw animation seeds unnormalized.
hand_binds={}
if ANIMATION:
    ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
    xml=ET.parse(ROOT/'work/stock-dae/al.dae').getroot()
    for skin in xml.findall('.//c:skin',ns):
        nr=skin.find("c:joints/c:input[@semantic='JOINT']",ns).get('source')[1:]
        mr=skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']",ns).get('source')[1:]
        names=skin.find(f"c:source[@id='{nr}']/c:Name_array",ns).text.split()
        vals=list(map(float,skin.find(f"c:source[@id='{mr}']/c:float_array",ns).text.split()))
        for i,n in enumerate(names):
            if n in ('handL','handR'):
                inverse=Matrix([vals[i*16+j*4:i*16+j*4+4] for j in range(4)])
                hand_binds[n[-1]]=rig.matrix_world@inverse.inverted()
    assert set(hand_binds)=={'L','R'}

# Numeric source names are identified from parent chains and measured rest positions.
canonical = {
 'b_0000':'center', 'b_0001':'center', 'b_0002':'waist',
 'b_0003':'legL1', 'b_0004':'legR1', 'b_0005':'legL2', 'b_0006':'legR2',
 'b_0007':'footL', 'b_0008':'footR', 'b_0017':'toeL', 'b_0018':'toeR',
 'b_0009':'backbone1', 'b_000A':'backbone2', 'b_000B':'neck', 'b_000C':'head',
 'b_000D':'shoulderL', 'b_000E':'shoulderR', 'b_000F':'armL1', 'b_0010':'armR1',
 'b_0011':'armL2', 'b_0012':'armR2', 'b_0013':'handL', 'b_0014':'handR',
}
source_heads = {b.name: hw_rig.matrix_world @ b.head_local for b in hw_rig.data.bones}
target_heads = {b.name: rig.matrix_world @ b.head_local for b in rig.data.bones}
ancestors = {}
for b in hw_rig.data.bones:
    ancestor = b
    while ancestor.name not in canonical:
        ancestor = ancestor.parent
        assert ancestor is not None, b.name
    ancestors[b.name] = ancestor.name

# Fit each limb segment to its TP endpoints, retaining thickness separately.
segments = {'b_0003':'b_0005', 'b_0004':'b_0006', 'b_0005':'b_0007',
            'b_0006':'b_0008', 'b_0007':'b_0017', 'b_0008':'b_0018',
            'b_000D':'b_000F', 'b_000E':'b_0010', 'b_000F':'b_0011',
            'b_0010':'b_0012', 'b_0011':'b_0013', 'b_0012':'b_0014'}
transforms = {}
for name, target in canonical.items():
    src = source_heads[name]
    dst = target_heads[target].copy()
    linear = Matrix.Identity(3) * .01
    if name in segments:
        child = segments[name]
        a = source_heads[child] - src
        b = target_heads[canonical[child]] - dst
        axis = a.normalized()
        # Scale along the bone to reach the exact next joint; preserve source breadth.
        axial = b.length / a.length
        stretch = Matrix.Identity(3) * .01
        for i in range(3):
            for j in range(3):
                stretch[i][j] += (axial - .01) * axis[i] * axis[j]
        linear = a.rotation_difference(b).to_matrix() @ stretch
    elif name in ('b_0013', 'b_0014'):
        forearm = 'b_0011' if name == 'b_0013' else 'b_0012'
        a = src - source_heads[forearm]
        b = dst - target_heads[canonical[forearm]]
        linear = a.rotation_difference(b).to_matrix() * .01
    elif name == 'b_0002':
        # TP's waist/backbone1 share a pivot; place the HW pelvis below that pivot.
        dst.z = 92
        linear[2][2] = 11 / source_heads['b_0009'].z
    elif name == 'b_0009':
        linear[2][2] = 21 / (source_heads['b_000A'].z - src.z)
    elif name == 'b_000A':
        linear[2][2] = (target_heads['neck'].z-dst.z) / (source_heads['b_000B'].z-src.z)
    transforms[name] = (src, dst, linear)

# Retain the source digit skeleton for articulated, baked hand-pose fitting.
# These coordinates precede the idle curl and any hand normalization.
if ANIMATION:
    source_hand_joints={}
    for bone in hw_rig.data.bones:
        anc=ancestors[bone.name]
        if anc not in ('b_0013','b_0014'):continue
        src,dst,linear=transforms[anc]
        head=dst+linear@(source_heads[bone.name]-src)
        basis=linear@hw_rig.matrix_world.to_3x3()@bone.matrix_local.to_3x3()
        for column in range(3):basis.col[column]=basis.col[column].normalized()
        rest=basis.to_4x4();rest.translation=head
        parent=bone.parent.name if bone.parent else None
        source_hand_joints[bone.name]={'parent':parent,'side':'L' if anc=='b_0013' else 'R',
            'head':list(head),'rest_matrix':[list(row) for row in rest]}
    (OUT/'hand-source-rig.json').write_text(json.dumps({'frame':'raw fitted TP body-world, before hand normalization or idle curl',
        'source':'work/source-candidates/hyrule-warriors/model.dae','rest_matrix_basis_note':'Blender display basis only; ArticulatedHandPoser reads original XML animation axes and uses fitted heads from this sidecar','joints':source_hand_joints},indent=2))

def smoothstep(a, b, value):
    t=max(0,min(1,(value-a)/(b-a)))
    return t*t*(3-2*t)


cleanup={'boot_vertices':0,'max_boot_shift':0,
         'source_meshes_with_custom_normals':0}

idle_quality={}
neck_quality={}
item_wrist_quality={}
hand_posers={}
if ANIMATION:
    hand_source=json.loads((OUT/'hand-source-rig.json').read_text())
    hand_posers={side:make_articulated_hand_poser(hand_source,side,'A',hand_binds[side].inverted(),
        ROOT/'work/source-candidates/hyrule-warriors/model.dae') for side in ('L','R')}



def soften_boot_rear(bucket):
    # Merge only the smoothing calculation across coincident UV vertices.
    # Preserve topology, UVs, weights, cuffs, soles, toe shape and ground height.
    groups={};keys=[];points=[];members=defaultdict(list)
    for i,p in enumerate(bucket['verts']):
        key=tuple(round(v,4) for v in p)
        if key not in groups: groups[key]=len(points);points.append(p.copy())
        g=groups[key];keys.append(g);members[g].append(i)
    neighbors=defaultdict(set)
    for face in bucket['faces']:
        for a,b in zip(face,face[1:]+face[:1]):
            ga,gb=keys[a],keys[b]
            if ga!=gb: neighbors[ga].add(gb);neighbors[gb].add(ga)
    # Atlas island for boot leather; exclude the thin folded gold cuff, whose
    # overlapping layers must stay together. Keep shared boundary rings fixed.
    leather=defaultdict(list)
    for face,uvs in zip(bucket['faces'],bucket['uvs']):
        for vi,uv in zip(face,uvs):
            x,y=(uv[0]%1)*1024,(1-(uv[1]%1))*1024
            leather[vi].append(770<=x<=1024 and 375<=y<=650)
    eligible=[all(leather[i] and all(leather[i]) for i in members[g]) for g in range(len(points))]
    original=[p.copy() for p in points]
    weights=[smoothstep(5,12,p.z)*(1-smoothstep(25,31,p.z))*smoothstep(2,7,p.y) if eligible[g] else 0 for g,p in enumerate(points)]
    for iteration in range(3):
        values=[p.y for p in points]
        for g,p in enumerate(points):
            if weights[g] and neighbors[g]:
                mean=sum(values[n] for n in neighbors[g])/len(neighbors[g])
                proposed=values[g]+(mean-values[g])*.5*weights[g]
                p.y=original[g].y+max(-1.2,min(1.2,proposed-original[g].y))
    for g,ids in members.items():
        delta=abs(points[g].y-original[g].y)
        if delta>.00001:
            cleanup['boot_vertices']+=1;cleanup['max_boot_shift']=max(cleanup['max_boot_shift'],delta)
            for i in ids:
                bucket['verts'][i]=points[g].copy()


# Keep the stock 18 shape/material slots. Runtime code hides specific numbered slots.
slot_by_material = {o.data.materials[0].name[o.data.materials[0].name.index('al_'):]: i for i,o in enumerate(slots)}
import shutil
shutil.copy2(ROOT/'work/source-candidates/hyrule-warriors/000.png', OUT/'hw_diffuse.png')
image = bpy.data.images.load(str(OUT/'hw_diffuse.png'), check_existing=False)
for o in slots:
    mat = o.data.materials[0]
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    tex = nodes.new('ShaderNodeTexImage'); tex.image = image
    shader = nodes.new('ShaderNodeBsdfPrincipled')
    output = nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    mat.node_tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    nodes.active = tex

buckets = {i: {'verts':[], 'weights':[], 'faces':[], 'uvs':[], 'lookup':{}, 'idle_reference':[], 'idle_source_weights':[]} for i in range(18)}
fit_info = []
animation_seed = []
for obj in source:
    fitted, weights = [], []
    cleanup['source_meshes_with_custom_normals']+=int(obj.data.has_custom_normals)
    for v in obj.data.vertices:
        p = obj.matrix_world @ v.co
        mapped = {}
        q = Vector((0,0,0)); total = 0
        for group in v.groups:
            if group.weight <= 0: continue
            name = obj.vertex_groups[group.group].name
            anc = ancestors[name]
            src, dst, linear = transforms[anc]
            q += (dst + linear @ (p-src)) * group.weight
            target = canonical[anc]
            mapped[target] = mapped.get(target,0) + group.weight
            total += group.weight
        assert total > .99, (obj.name, v.index, total)
        q /= total
        mapped = {n:w/total for n,w in mapped.items() if w/total >= .001}
        norm = sum(mapped.values())
        mapped = {n:w/norm for n,w in mapped.items()}
        fitted.append(q); weights.append(mapped)
    obj.data.calc_loop_triangles()
    uv = obj.data.uv_layers.active
    if ANIMATION:
        animation_seed.append({'mesh':obj.name,'positions':[list(q) for q in fitted],
          'weights':[{obj.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>.00001} for v in obj.data.vertices],
          'body_weights':weights,'faces':[list(t.vertices) for t in obj.data.loop_triangles],
          'uvs':[[list(uv.data[li].uv) for li in t.loops] for t in obj.data.loop_triangles]})
    for tri in obj.data.loop_triangles:
        centers = sum((fitted[v] for v in tri.vertices), Vector()) / 3
        sums = {}
        for vi in tri.vertices:
            for n,w in weights[vi].items(): sums[n] = sums.get(n,0)+w
        dominant = max(sums, key=sums.get)
        if dominant in ('head','neck'):
            material = 'al_ear_m'
        elif dominant in ('handL','armL2'):
            material = 'al_armL_m'
        elif dominant in ('handR','armR2'):
            material = 'al_armR_m'
        elif dominant in ('armL1','armR1','shoulderL','shoulderR'):
            material = 'al_arm_m'
        elif dominant in ('footL','footR','toeL','toeR') or (dominant in ('legL2','legR2') and centers.z < 43):
            material = 'al_boots_m'
        elif dominant.startswith('leg'):
            material = 'al_pants_m'
        elif centers.z < 105:
            material = 'al_lowbody_m'
        else:
            material = 'al_upbody_m'
        if ANIMATION:
            if hw_component(obj.name,tri.vertices,animation_seed[-1]['weights']) is not None:continue
            if dominant=='handL':material='al_handLA_m'
            elif dominant=='handR':material='al_handRA_m'
        bucket = buckets[slot_by_material[material]]
        face = []
        for vi in tri.vertices:
            key = (obj.name,vi)
            if key not in bucket['lookup']:
                bucket['lookup'][key] = len(bucket['verts'])
                point=fitted[vi]
                if ANIMATION and material in ('al_handLA_m','al_handRA_m'):
                    side='L' if material=='al_handLA_m' else 'R'
                    bind=hand_binds[side]
                    local=bind.inverted()@point
                    original_weights=animation_seed[-1]['weights'][vi]
                    bucket['idle_reference'].append(point.copy())
                    bucket['idle_source_weights'].append(original_weights)
                    if local.x>1:point=bind@hand_posers[side](local,original_weights)
                bucket['verts'].append(point); bucket['weights'].append(weights[vi])
            face.append(bucket['lookup'][key])
        bucket['faces'].append(face)
        bucket['uvs'].append([tuple(uv.data[li].uv) for li in tri.loops])
    fit_info.append({'mesh':obj.name,'source_triangles':len(obj.data.loop_triangles)})

visible = []
mesh_reports = []
for index, obj in enumerate(slots):
    bucket = buckets[index]
    if ANIMATION:
        neck=refine_neck_bucket(bucket)
        if neck['selected_vertices']:neck_quality[str(index)]=neck
        wrist=refine_item_wrist_bucket(bucket,slots[index].data.materials[0].name,hand_binds)
        if wrist['changed_vertices'] or wrist['added_vertices']:item_wrist_quality[str(index)]=wrist
    if index==slot_by_material['al_boots_m']: soften_boot_rear(bucket)
    material = obj.data.materials[0]
    if ANIMATION and bucket['idle_reference']:
        before=bucket['idle_reference'];after=bucket['verts'];side='L' if index==slot_by_material['al_handLA_m'] else 'R'
        edges={tuple(sorted((a,b))) for face in bucket['faces'] for a,b in zip(face,face[1:]+face[:1])}
        ratios=[(after[a]-after[b]).length/(before[a]-before[b]).length for a,b in edges if (before[a]-before[b]).length>=.05]
        turned_normals=0;collapsed=0
        for a,b,c in bucket['faces']:
            first=(before[b]-before[a]).cross(before[c]-before[a])
            final=(after[b]-after[a]).cross(after[c]-after[a])
            if first.length>1e-8:
                # Articulation can legitimately turn a face more than 90 degrees;
                # global rest-normal direction is not a winding/flip test.
                if first.dot(final)<=0:turned_normals+=1
                if final.length<=max(1e-10,first.length*1e-5):collapsed+=1
        inverse=hand_binds[side].inverted()
        fixed=[i for i,p in enumerate(before) if (inverse@p).x<=1]
        wrist_shift=max(((after[i]-before[i]).length for i in fixed),default=0.)
        finger_metrics=finger_edge_metrics(before,after,bucket['faces'],bucket['idle_source_weights'])
        shape_metrics=direct_phalanx_geometry_metrics(before,after,bucket['idle_source_weights'],hand_local_points=[inverse@p for p in before])
        assert shape_metrics['passed'],(side,shape_metrics)
        idle_quality[side]={'articulation':hand_posers[side].report,'fixed_through_hand_local_x':1,'fixed_vertices':len(fixed),
            'max_fixed_region_shift':wrist_shift,'max_vertex_shift':max((a-b).length for a,b in zip(before,after)),
            'max_extra_edge_stretch':max(ratios),'finger_edges':finger_metrics,'phalanx_geometry':shape_metrics,'collapsed_triangles':collapsed,
            'rest_normal_directions_over_90_degrees_diagnostic':turned_normals}
        assert wrist_shift<1e-5 and collapsed==0,idle_quality[side]
        assert finger_metrics['max_edge_stretch']<=3.5 and finger_metrics['p95_edge_stretch']<=1.4,idle_quality[side]
    populated = bool(bucket['faces'])
    if not populated:
        # Valid 0.01-unit placeholder triangles retain required engine slots (below visible scale).
        bucket.update(verts=[Vector((0,0,0)),Vector((.01,0,0)),Vector((0,.01,0))],
                      weights=[{'center':1}]*3, faces=[(0,1,2)], uvs=[[(0,0)]*3])
    else: visible.append(index)
    mesh = bpy.data.meshes.new(obj.name+'-hw')
    inv = obj.matrix_world.inverted()
    mesh.from_pydata([inv @ p for p in bucket['verts']], [], bucket['faces'])
    mesh.materials.append(material)
    layer = mesh.uv_layers.new(name='UVMap')
    for poly, coords in zip(mesh.polygons,bucket['uvs']):
        poly.use_smooth = True
        for li, val in zip(poly.loop_indices,coords): layer.data[li].uv = val
    obj.data = mesh
    obj.vertex_groups.clear()
    groups = {b.name:obj.vertex_groups.new(name=b.name) for b in rig.data.bones}
    for vi, ws in enumerate(bucket['weights']):
        for n,w in ws.items(): groups[n].add([vi],w,'REPLACE')
    mesh.update()
    if index==slot_by_material['al_boots_m']:cleanup['boot_rounding']=round_boot_rear(obj)
    mesh_reports.append({'index':index,'name':obj.name,'material':material.name,
                         'triangles':len(obj.data.polygons),'visible':populated})

if ANIMATION:
    (OUT/'animation-seed.json').write_text(json.dumps(animation_seed))
for obj in hw_objects: bpy.data.objects.remove(obj,do_unlink=True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.select_all(action='SELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'hw-tp.blend'))
bpy.ops.wm.collada_export(filepath=str(OUT/'al-export.dae'), selected=False,
    export_global_forward_selection='Z', export_global_up_selection='-Y',
    apply_global_orientation=False, keep_bind_info=True, include_animations=False,
    include_all_actions=False, deform_bones_only=False, use_texture_copies=True,
    triangulate=True, sort_by_name=True)
(ROOT/('reports/'+PREFIX+'-fit.json')).write_text(json.dumps({
    'idle_hand_refinement':idle_quality,
    'neck_guard_refinement':neck_quality,
    'item_wrist_refinement':item_wrist_quality,
    'hand_geometry_method':'source finger joints and source skin weights' if ANIMATION else 'rigid hands',
    'cleanup':cleanup, 'source_bones':len(ancestors), 'retained_tp_bones':len(rig.data.bones),
    'canonical_mapping':canonical, 'resolved_mapping':{n:canonical[a] for n,a in ancestors.items()},
    'source_meshes':fit_info, 'slots':mesh_reports, 'visible_slots':visible,
    'limitations':(['Component animation prototype; facial blink and demo overrides unfinished','Other outfits unchanged'] if ANIMATION else ['Fixed facial expression','Rigid hair/cap','Fixed open fingers','Other outfits unchanged']),
    'runtime_visual_validation':'pending'},indent=2))

# Disposable visual checks; saved export contains no camera or preview posing.
scene = bpy.context.scene
scene.world = bpy.data.worlds.new('PreviewWorld');scene.world.color=(.06,.06,.06)
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE'
scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
scene.display.shading.background_type='WORLD'
scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
scene.render.resolution_x=1000;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
for i,o in enumerate(slots): o.hide_render = i not in visible
bpy.ops.object.camera_add(location=(230,-430,170))
camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=220
camera.rotation_euler=(Vector((0,0,88))-camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera=camera;scene.render.filepath=str(ROOT/('reports/'+PREFIX+'-fit-rest.png'))
bpy.ops.render.render(write_still=True)
# Synthetic bending checks only, not TP game-animation verification.
from math import radians
for name, axis, degrees in [('armL1',1,-65),('armR1',1,65),('armL2',2,45),
                            ('legL1',0,25),('legL2',0,-40),('head',1,20)]:
    bone=rig.pose.bones[name];bone.rotation_mode='XYZ';bone.rotation_euler[axis]=radians(degrees)
scene.render.filepath=str(ROOT/('reports/'+PREFIX+'-fit-bend.png'))
bpy.ops.render.render(write_still=True)
print('HW_PROTOTYPE_FIT_COMPLETE')
