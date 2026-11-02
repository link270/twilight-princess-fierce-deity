"""Render an appearance comparison only; no TP rigging, conversion or game changes."""
import bpy
import json
from pathlib import Path
import sys
from math import radians
from mathutils import Vector

root = Path(sys.argv[sys.argv.index('--') + 1])
output = root / 'reports/candidate-comparison'
output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
roots = []
metadata = []
variants = [
    ('mm3d', 'Fierce Deity Link.dae', 'MM3D', -1.5),
    ('hyrule-warriors', 'model.dae', 'HYRULE WARRIORS', 1.5),
]
for key, filename, title, center_x in variants:
    old_objects = set(bpy.data.objects)
    folder = root / 'work/source-candidates' / key
    bpy.ops.wm.collada_import(filepath=str(folder / filename), keep_bind_info=True,
                             custom_normals=True, auto_connect=False, find_chains=False)
    imported = [o for o in bpy.data.objects if o not in old_objects]
    meshes = [o for o in imported if o.type == 'MESH']
    hidden = []
    for o in meshes:
        # The MM3D rip also contains a sword, bottle and mutually exclusive hand poses.
        # Omit accessories and choose one matching pair of open hands for a clear preview.
        if key == 'mm3d' and o.name in {
            'nodes_34_', 'nodes_45_', 'nodes_50_', 'nodes_51_',
            'nodes_28_', 'nodes_31_', 'nodes_32_', 'nodes_40_', 'nodes_42_', 'nodes_43_'}:
            o.hide_render = True
            hidden.append(o.name)
    visible = [o for o in meshes if not o.hide_render]
    points = [o.matrix_world @ Vector(p) for o in visible for p in o.bound_box]
    low = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    high = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    scale = 2.0 / (high.z - low.z)
    anchor = bpy.data.objects.new(key + '-preview', None)
    scene.collection.objects.link(anchor)
    for o in imported:
        if o.parent not in imported:
            world = o.matrix_world.copy()
            o.parent = anchor
            o.matrix_world = world
    anchor.scale = (scale, scale, scale)
    anchor.location = (center_x - (high.x + low.x) / 2 * scale,
                       -(high.y + low.y) / 2 * scale, -low.z * scale)
    roots.append(anchor)
    for o in meshes:
        o.data.calc_loop_triangles()
    images = {n.image for o in visible for m in o.data.materials if m and m.use_nodes
              for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image}
    for o in visible:
        for m in o.data.materials:
            if m and m.use_nodes:
                textures = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
                if textures:
                    m.node_tree.nodes.active = textures[0]
    metadata.append({
        'variant': key, 'source_dae': str(folder / filename),
        'visible_meshes': len(visible), 'visible_triangles': sum(len(o.data.loop_triangles) for o in visible),
        'hidden_meshes': hidden,
        'source_bones': sum(len(o.data.bones) for o in imported if o.type == 'ARMATURE'),
        'textures': [{'name': i.name, 'width': i.size[0], 'height': i.size[1]} for i in sorted(images,key=lambda i:i.name)],
        'display_height': 2.0, 'tp_rigged': False,
    })
    bpy.ops.object.text_add(location=(center_x, -1, -.22), rotation=(radians(90), 0, 0))
    label = bpy.context.object
    label.data.body = title
    label.data.align_x = 'CENTER'
    label.data.size = .105

bpy.context.view_layer.update()
bpy.ops.object.camera_add(location=(0, -12, .95))
camera = bpy.context.object
camera.rotation_euler = (Vector((0, 0, .95))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 5.3
scene.camera = camera
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'TEXTURE'
scene.display.shading.show_shadows = True
scene.display.shading.show_cavity = True
scene.display.shading.cavity_type = 'BOTH'
scene.display.shading.background_type = 'WORLD'
scene.world = bpy.data.worlds.new('Comparison World')
scene.world.color = (.055, .055, .055)
scene.render.resolution_x = 1536
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'Medium High Contrast'
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1
bpy.ops.wm.save_as_mainfile(filepath=str(output/'source-comparison.blend'))
scene.render.filepath = str(output/'full-body.png')
bpy.ops.render.render(write_still=True)
# Bring the two portraits together without changing their relative scale.
roots[0].location.x += .5
roots[1].location.x -= .5
camera.location.z = 1.65
camera.data.ortho_scale = 3.2
scene.render.resolution_y = 600
scene.render.filepath = str(output/'face-armor.png')
bpy.ops.render.render(write_still=True)
(output/'inspection.json').write_text(json.dumps({'preview_only':True,'variants':metadata},indent=2))
print('COMPARISON_RENDER_COMPLETE')
