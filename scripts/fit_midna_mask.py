"""Fit only HW Skull Kid's mask to the original one-joint Midna helmet."""
import bpy
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Matrix, Vector

ROOT = Path(sys.argv[sys.argv.index('--') + 1])
OUT = ROOT / 'work/midna-mask'
NS = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
bpy.ops.wm.read_factory_settings(use_empty=True)

def load(path):
    before = set(bpy.data.objects)
    bpy.ops.wm.collada_import(filepath=str(path), keep_bind_info=True,
        custom_normals=True, auto_connect=False, find_chains=False)
    return list(set(bpy.data.objects) - before)

helmet = load(OUT/'normal-mask/normal-mask.dae')
rig = next(o for o in helmet if o.type == 'ARMATURE')
slot = next(o for o in helmet if o.type == 'MESH')
source = load(OUT/'source/model.dae')
body = load(OUT/'body/body.dae')
body_rig = next(o for o in body if o.type == 'ARMATURE')

# Use the actual COLLADA bind frame, not Blender's display bone orientation.
xml = ET.parse(OUT/'body/body.dae').getroot()
for skin in xml.findall('.//c:skin', NS):
    nr = skin.find("c:joints/c:input[@semantic='JOINT']", NS).get('source')[1:]
    names = skin.find(f"c:source[@id='{nr}']/c:Name_array", NS).text.split()
    if 'head' not in names:
        continue
    mr = skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']", NS).get('source')[1:]
    vals = list(map(float, skin.find(f"c:source[@id='{mr}']/c:float_array", NS).text.split()))
    i = names.index('head') * 16
    head = body_rig.matrix_world @ Matrix([vals[i+j*4:i+j*4+4] for j in range(4)]).inverted()
    break
else:
    raise ValueError('Missing Midna head bind frame')

vertices, faces, uvs = [], [], []
# This source has a dedicated rigid mask bone. Select complete faces only;
# Skull Kid's body, hat, hands and fairies never enter the replacement.
for o in source:
    if o.type != 'MESH' or not o.vertex_groups.get('b_0046'):
        continue
    group = o.vertex_groups['b_0046'].index
    keep = {v.index for v in o.data.vertices
            if any(g.group == group and g.weight > .999 for g in v.groups)}
    mapping = {}
    for poly in o.data.polygons:
        if not all(i in keep for i in poly.vertices):
            continue
        face, uv = [], []
        for loop in poly.loop_indices:
            vi = o.data.loops[loop].vertex_index
            if vi not in mapping:
                mapping[vi] = len(vertices)
                vertices.append(o.matrix_world @ o.data.vertices[vi].co)
            face.append(mapping[vi])
            uv.append(tuple(o.data.uv_layers.active.data[loop].uv))
        faces.append(face)
        uvs.append(uv)
assert len(vertices) > 500 and len(faces) > 500

lo = Vector([min(v[i] for v in vertices) for i in range(3)])
hi = Vector([max(v[i] for v in vertices) for i in range(3)])
mask_width = 50
scale = mask_width / (hi.x-lo.x)
# Enlarge the face coverage without enlarging the gap or the eye bulges.
# Back edges now sit alongside her cheeks instead of floating ahead of them.
depth_scale = 36 / (hi.x-lo.x)
rear_y = -7.8
center_z = (hi.z+lo.z)/2
world_vertices = [Vector((v.x*scale, rear_y+(v.y-hi.y)*depth_scale,
                         69+(v.z-center_z)*scale)) for v in vertices]
to_local = slot.matrix_world.inverted() @ rig.matrix_world @ head.inverted()
mesh = bpy.data.meshes.new('Majora mask - rigid helmet replacement')
mesh.from_pydata([to_local@v for v in world_vertices], [], faces)
mesh.update()
layer = mesh.uv_layers.new(name='UVMap')
for poly, values in zip(mesh.polygons, uvs):
    for li, uv in zip(poly.loop_indices, values):
        layer.data[li].uv = uv
material = slot.data.materials[0]
mesh.materials.append(material)
slot.data = mesh
slot.vertex_groups.clear()
slot.vertex_groups.new(name='md_mask').add(list(range(len(mesh.vertices))), 1, 'REPLACE')
image = bpy.data.images.load(str(OUT/'majora_hw.png'), check_existing=True)
for node in material.node_tree.nodes:
    if node.type == 'TEX_IMAGE':
        node.image = image

bpy.ops.object.select_all(action='DESELECT')
for o in helmet:
    o.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.wm.collada_export(filepath=str(OUT/'mask-export.dae'), selected=True,
    export_global_forward_selection='Z', export_global_up_selection='-Y',
    apply_global_orientation=False, keep_bind_info=True, include_animations=False,
    include_all_actions=False, deform_bones_only=False, use_texture_copies=True,
    triangulate=True, sort_by_name=True)

# Preview in Midna's body bind pose. The export above contains only the helmet.
for o in source:
    bpy.data.objects.remove(o, do_unlink=True)
slot.matrix_world = head @ rig.matrix_world.inverted() @ slot.matrix_world
slot.modifiers.clear()
for o in bpy.context.scene.objects:
    o.select_set(False)
bpy.ops.object.camera_add(location=(105,-190,105))
camera=bpy.context.object
camera.rotation_euler=(Vector((0,0,57))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO';camera.data.ortho_scale=112
scene=bpy.context.scene;scene.camera=camera
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE'
scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
scene.world=bpy.data.worlds.new('Preview world');scene.world.color=(.06,.06,.06)
scene.render.resolution_x=900;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
scene.render.filepath=str(ROOT/'reports/midna-mask-preview.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'midna-mask-preview.blend'))
bpy.ops.render.render(write_still=True)
for name, position in [('front',(0,-190,72)), ('side',(190,0,72))]:
    camera.location = position
    camera.rotation_euler = (Vector((0,0,69))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale = 65
    scene.render.filepath = str(ROOT/f'reports/midna-mask-{name}.png')
    bpy.ops.render.render(write_still=True)
(OUT/'fit.json').write_text(json.dumps({'source_bone':'b_0046','vertices':len(vertices),
    'polygons':len(faces),'width':mask_width,'center_height':69,'scale':scale,
    'depth_scale':depth_scale,'rear_y':rear_y,
    'head_bind_matrix':[list(row) for row in head],
    'world_bounds':[[min(v[i] for v in world_vertices),max(v[i] for v in world_vertices)] for i in range(3)]},indent=2))
