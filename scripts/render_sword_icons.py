"""Render menu icons from the decoded sword meshes; preserve native icon framing."""
import sys
from math import radians
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(sys.argv[sys.argv.index('--') + 1])
OUT = ROOT / 'work/sword-icons'

for name in ('al_swa', 'al_swm'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.collada_import(filepath=str(ROOT / 'work/swords' / name / 'reimport' / (name + '.dae')),
                             keep_bind_info=True, custom_normals=True, auto_connect=False, find_chains=False)
    scene = bpy.context.scene
    rig = next(o for o in scene.objects if o.type == 'ARMATURE')
    mesh = next(o for o in scene.objects if o.type == 'MESH' and 'grip' in o.data.materials[0].name)
    for obj in scene.objects:
        if obj.type == 'MESH' and obj != mesh:
            obj.hide_render = True
    mat = mesh.data.materials[0]
    image = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = image
    tint = nodes.new('ShaderNodeMixRGB')
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1.
    # Use the same relative finish as the actual Master Sword material. Icon
    # illumination is fixed so both variants remain readable at 48 pixels.
    tint.inputs[2].default_value = (1.02, 1.24, 1.30, 1) if name == 'al_swm' else (1, 1, 1, 1)
    shader = nodes.new('ShaderNodeEmission')
    shader.inputs['Strength'].default_value = 2.2
    output = nodes.new('ShaderNodeOutputMaterial')
    links.new(tex.outputs['Color'], tint.inputs[1])
    links.new(tint.outputs[0], shader.inputs['Color'])
    links.new(shader.outputs[0], output.inputs[0])
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 64
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.resolution_x = scene.render.resolution_y = 384
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'Medium High Contrast'
    points = [rig.matrix_world.inverted() @ mesh.matrix_world @ v.co for v in mesh.data.vertices]
    lo, hi = min(p.x for p in points), max(p.x for p in points)
    center = rig.matrix_world @ Vector(((lo + hi) / 2, 0, 0))
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = (hi - lo) * 1.08
    camera.location = rig.matrix_world @ Vector(((lo + hi) / 2, -200, 0))
    camera.rotation_euler = (center - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.rotation_euler.rotate_axis('Z', radians(120))
    scene.camera = camera
    scene.render.use_freestyle = True
    scene.render.line_thickness = 1
    line = scene.view_layers[0].freestyle_settings.linesets[0]
    line.select_crease = False
    if line.linestyle is None:
        line.linestyle = bpy.data.linestyles.new('Sword icon outline')
    line.linestyle.color = (.025, .02, .015)
    line.linestyle.thickness = 2.5
    scene.render.filepath = str(OUT / (name + '-render.png'))
    bpy.ops.render.render(write_still=True)
