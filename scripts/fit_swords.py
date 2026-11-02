"""Fit the MM3D sword to each native TP rigid equipment rig, or verify its BMD reimport."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

ROOT = Path(sys.argv[sys.argv.index('--') + 1])
OUT = ROOT / 'work/swords'
NAMES = ('al_swa', 'al_swm')


def load(path):
    previous = set(bpy.data.objects)
    bpy.ops.wm.collada_import(filepath=str(path), keep_bind_info=True, custom_normals=True,
                             auto_connect=False, find_chains=False)
    objects = [o for o in bpy.data.objects if o not in previous]
    rig = next(o for o in objects if o.type == 'ARMATURE')
    return objects, rig, [o for o in objects if o.type == 'MESH']


def local_points(obj, rig):
    matrix = rig.matrix_world.inverted() @ obj.matrix_world
    return [matrix @ v.co for v in obj.data.vertices]


def bounds(points):
    return [[min(p[i] for p in points) for i in range(3)],
            [max(p[i] for p in points) for i in range(3)]]


def fit():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _, _, meshes = load(ROOT / 'work/source-candidates/mm3d/Fierce Deity Link.dae')
    source = next(o for o in meshes if any('link_demon_swor' in m.name for m in o.data.materials))
    assert source.name == 'nodes_34_'
    source.data.calc_loop_triangles()
    assert len(source.data.loop_triangles) == 131
    points = [source.matrix_world @ v.co for v in source.data.vertices]
    faces = [tuple(t.vertices) for t in source.data.loop_triangles]
    uvs = [[tuple(source.data.uv_layers.active.data[i].uv) for i in t.loops]
           for t in source.data.loop_triangles]
    # Opposite ends of the same straight grip edge define the source sword axis.
    # The four vertices at the guard end define its centered blade/handle junction.
    axis = (points[2] - points[0]).normalized()
    guard = sum((points[i] for i in (1, 2, 4, 8)), Vector()) / 4
    _, eigvec = np.linalg.eigh(np.cov(np.array([tuple(p) for p in points[12:]]).T))
    normal = Vector(eigvec[:, 0])
    normal = (normal - axis * normal.dot(axis)).normalized()
    width = axis.cross(normal).normalized()
    coordinates = [Vector(((p - guard).dot(axis), (p - guard).dot(normal),
                           (p - guard).dot(width))) for p in points]
    low, high = bounds(coordinates)
    report = {'source_triangles': 131, 'source_axis': list(axis), 'source_guard': list(guard),
              'source_bounds': [low, high], 'models': {}}
    for name in NAMES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _, rig, meshes = load(OUT / 'stock' / name / (name + '.dae'))
        grip = next(o for o in meshes if 'grip' in o.data.materials[0].name)
        blade = next(o for o in meshes if o != grip)
        old_points = [p for o in meshes for p in local_points(o, rig)]
        original_bounds = bounds(old_points)
        original_blade = bounds(local_points(blade, rig))
        blade_root, tip = original_blade[0][0], original_blade[1][0]
        blade_scale = (tip - blade_root) / high[0]
        grip_scale = (blade_root - original_bounds[0][0]) / -low[0]
        fitted = [Vector((blade_root + p.x * (blade_scale if p.x >= 0 else grip_scale),
                          p.y * blade_scale, p.z * blade_scale)) for p in coordinates]
        for obj in meshes:
            mat = obj.data.materials[0]
            mesh = bpy.data.meshes.new(obj.name + '-double-helix')
            inv = obj.matrix_world.inverted() @ rig.matrix_world
            if obj == grip:
                vertices, triangles, texture_uvs = fitted, faces, uvs
            else:
                # TP hides material 0 when stowed. Keep that addressed slot alive,
                # with a tiny triangle inside the solid handle. All visible geometry
                # occupies the always-visible grip slot: the naked blade stays on the back.
                vertices = [Vector((-8, 0, 0)), Vector((-8.001, 0, 0)), Vector((-8, .001, 0))]
                triangles, texture_uvs = [(0, 1, 2)], [[(0, 0)] * 3]
            mesh.from_pydata([inv @ p for p in vertices], [], triangles)
            mesh.materials.append(mat)
            uv = mesh.uv_layers.new(name='UVMap')
            for poly, values in zip(mesh.polygons, texture_uvs):
                for i, value in zip(poly.loop_indices, values):
                    uv.data[i].uv = value
            mesh.update()
            obj.data = mesh
            obj.vertex_groups.clear()
            group = obj.vertex_groups.new(name=rig.data.bones[0].name)
            group.add(list(range(len(mesh.vertices))), 1., 'REPLACE')
            mat.use_nodes = True
            nodes = mat.node_tree.nodes
            nodes.clear()
            tex = nodes.new('ShaderNodeTexImage')
            tex.image = bpy.data.images.load(str(OUT / name / 'fd_sword.png'), check_existing=True)
            shader = nodes.new('ShaderNodeBsdfPrincipled')
            output = nodes.new('ShaderNodeOutputMaterial')
            mat.node_tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
            mat.node_tree.links.new(shader.outputs[0], output.inputs[0])
            nodes.active = tex
        dest = OUT / name
        bpy.context.view_layer.objects.active = rig
        bpy.ops.wm.save_as_mainfile(filepath=str(dest / (name + '.blend')))
        bpy.ops.wm.collada_export(filepath=str(dest / (name + '.dae')), selected=False,
                                 export_global_forward_selection='Z', export_global_up_selection='-Y',
                                 apply_global_orientation=False, keep_bind_info=True,
                                 include_animations=False, include_all_actions=False,
                                 deform_bones_only=False, use_texture_copies=True,
                                 triangulate=True, sort_by_name=True)
        report['models'][name] = {'original_bounds': original_bounds,
                                 'original_blade_bounds': original_blade, 'fitted_bounds': bounds(fitted),
                                 'blade_root': blade_root, 'tip': tip, 'blade_scale': blade_scale,
                                 'grip_scale': grip_scale, 'visible_triangles': len(faces),
                                 'visible_material': grip.data.materials[0].name,
                                 'hidden_material': blade.data.materials[0].name}
    (ROOT / 'reports/swords-fit.json').write_text(json.dumps(report, indent=2))


def compare(a, b, arig, brig):
    ap, bp = local_points(a, arig), local_points(b, brig)
    tree = KDTree(len(bp))
    for i, p in enumerate(bp):
        tree.insert(p, i)
    tree.balance()
    position = max(tree.find(p)[2] for p in ap)
    uv_error = 0.
    b_uv = {}
    for loop in b.data.loops:
        b_uv.setdefault(loop.vertex_index, []).append(b.data.uv_layers.active.data[loop.index].uv)
    for loop in a.data.loops:
        matches = tree.find_range(ap[loop.vertex_index], .002)
        assert matches, (a.name, loop.vertex_index)
        uv = a.data.uv_layers.active.data[loop.index].uv
        uv_error = max(uv_error, min((uv - value).length for _, i, _ in matches for value in b_uv[i]))
    assert position < .002 and uv_error < .006, (position, uv_error)
    return {'max_position_delta': position, 'max_uv_delta': uv_error}


def render(name, objects, rig, meshes):
    scene = bpy.context.scene
    for obj in list(scene.objects):
        if obj not in objects:
            bpy.data.objects.remove(obj, do_unlink=True)
    # Workbench previews use the independently decoded BMD texture and geometry.
    for obj in meshes:
        for mat in obj.data.materials:
            nodes = mat.node_tree.nodes
            nodes.active = next(n for n in nodes if n.type == 'TEX_IMAGE' and n.image)
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'TEXTURE'
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.background_type = 'WORLD'
    scene.world = bpy.data.worlds.new('Sword preview')
    scene.world.color = (.055, .055, .055)
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'Medium High Contrast'
    scene.render.resolution_x, scene.render.resolution_y = 1400, 500
    scene.render.resolution_percentage = 100
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 155
    center = rig.matrix_world @ Vector((48, 0, 0))
    camera.location = rig.matrix_world @ Vector((48, -180, 45))
    camera.rotation_euler = (center - camera.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = camera
    scene.render.filepath = str(ROOT / 'reports' / ('sword-' + name + '.png'))
    bpy.ops.render.render(write_still=True)


def validate():
    result = {'passed': False, 'models': {}}
    for name in NAMES:
        bpy.ops.wm.open_mainfile(filepath=str(OUT / name / (name + '.blend')))
        expected = list(bpy.context.scene.objects)
        erig = next(o for o in expected if o.type == 'ARMATURE')
        emesh = sorted((o for o in expected if o.type == 'MESH'), key=lambda o: o.name)
        objects, rig, meshes = load(OUT / name / 'reimport' / (name + '.dae'))
        meshes.sort(key=lambda o: o.name)
        assert [b.name for b in rig.data.bones] == [b.name for b in erig.data.bones]
        assert len(meshes) == len(emesh) == 2
        rows = []
        for a, b in zip(emesh, meshes):
            a.data.calc_loop_triangles()
            b.data.calc_loop_triangles()
            triangles = len(b.data.loop_triangles)
            assert triangles == len(a.data.loop_triangles)
            for v in b.data.vertices:
                weights = {b.vertex_groups[g.group].name: g.weight for g in v.groups if g.weight > .00001}
                assert weights == {rig.data.bones[0].name: 1.}, weights
            rows.append({'triangles': triangles, 'expected_to_actual': compare(a, b, erig, rig),
                         'actual_to_expected': compare(b, a, rig, erig)})
        assert sorted(row['triangles'] for row in rows) == [1, 131]
        actual_bounds = bounds([p for o in meshes for p in local_points(o, rig)])
        fitted = json.loads((ROOT / 'reports/swords-fit.json').read_text())['models'][name]
        assert abs(actual_bounds[1][0] - fitted['tip']) < .002
        assert abs(actual_bounds[0][0] - fitted['original_bounds'][0][0]) < .002
        result['models'][name] = {'meshes': rows, 'bounds': actual_bounds,
                                 'native_tip_delta': abs(actual_bounds[1][0] - fitted['tip'])}
        render(name, objects, rig, meshes)
    result['passed'] = True
    (ROOT / 'reports/swords-geometry-validation.json').write_text(json.dumps(result, indent=2))
    print('SWORD_GEOMETRY_VALIDATED')


if '--validate' in sys.argv:
    validate()
else:
    fit()
