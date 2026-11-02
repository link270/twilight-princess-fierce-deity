"""Compare the decoded color materials in a controlled Blender preview."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
from math import radians
ROOT=Path(sys.argv[sys.argv.index('--')+1]);OUT=ROOT/'work/hw-prototype'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'hw-tp.blend'))
scene=bpy.context.scene
meshes=sorted((o for o in scene.objects if o.type=='MESH'),key=lambda o:int(o.name.split('-')[1]))
visible=set(json.loads((ROOT/'reports/hw-fit.json').read_text())['visible_slots'])
mats=json.loads((OUT/'reimport/al_materials.json').read_text())
mat_lookup={m['Name']:m for m in mats}
diffuse=bpy.data.images.load(str(OUT/'reimport/hw_diffuse.png'),check_existing=False)
metal=bpy.data.images.load(str(OUT/'reimport/hw_metal.png'),check_existing=False)
# TEV combines encoded byte values; do the same arithmetic before display conversion.
diffuse.colorspace_settings.name='Non-Color';metal.colorspace_settings.name='Non-Color'


def preview_material(name,corrected):
    material=bpy.data.materials.new(name+('-new' if corrected else '-old'))
    material.use_nodes=True
    nodes=material.node_tree.nodes;links=material.node_tree.links;nodes.clear()
    def node(kind):return nodes.new(kind)
    base=node('ShaderNodeTexImage');base.image=diffuse;base.interpolation='Linear'
    color=base.outputs['Color']
    info=mat_lookup[name]
    if corrected and info['TextureNames'][1]:
        spec=node('ShaderNodeTexImage');spec.image=metal;spec.interpolation='Linear'
        gain=info['KonstColors'][1]
        scaled=node('ShaderNodeVectorMath');scaled.operation='MULTIPLY'
        scaled.inputs[1].default_value=(gain['R'],gain['G'],gain['B'])
        links.new(spec.outputs['Color'],scaled.inputs[0])
        added=node('ShaderNodeVectorMath');added.operation='ADD'
        links.new(color,added.inputs[0]);links.new(scaled.outputs['Vector'],added.inputs[1])
        # Clamp as the TEV intermediate stage does.
        limited=node('ShaderNodeVectorMath');limited.operation='MINIMUM';limited.inputs[1].default_value=(1,1,1)
        links.new(added.outputs['Vector'],limited.inputs[0]);color=limited.outputs['Vector']
    # A reproducible neutral diffuse light, with enough fill to reveal the palette.
    geom=node('ShaderNodeNewGeometry')
    dot=node('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=Vector((.25,-.8,.55)).normalized()
    links.new(geom.outputs['Normal'],dot.inputs[0])
    maximum=node('ShaderNodeMath');maximum.operation='MAXIMUM';maximum.inputs[1].default_value=0
    links.new(dot.outputs['Value'],maximum.inputs[0])
    ramp=node('ShaderNodeMath');ramp.operation='MULTIPLY_ADD';ramp.inputs[1].default_value=.65;ramp.inputs[2].default_value=.35
    links.new(maximum.outputs[0],ramp.inputs[0])
    lighting=node('ShaderNodeVectorMath');lighting.operation='SCALE'
    links.new(color,lighting.inputs[0]);links.new(ramp.outputs[0],lighting.inputs['Scale'])
    gamma=node('ShaderNodeGamma');gamma.inputs['Gamma'].default_value=2.2
    links.new(lighting.outputs['Vector'],gamma.inputs['Color'])
    emit=node('ShaderNodeEmission');emit.inputs['Strength'].default_value=1
    links.new(gamma.outputs['Color'],emit.inputs['Color'])
    output=node('ShaderNodeOutputMaterial');links.new(emit.outputs[0],output.inputs[0])
    return material

originals=list(meshes)
for index,obj in enumerate(originals):
    obj.hide_render=index not in visible
    name=obj.data.materials[0].name;name=name[name.index('al_'):]
    original_world=obj.matrix_world.copy()
    old=obj.copy();old.data=obj.data.copy();old.name='before-'+obj.name
    scene.collection.objects.link(old)
    old.parent=None;old.matrix_world=original_world.copy();old.location.x-=105
    old.modifiers.clear();old.data.materials.clear();old.data.materials.append(preview_material(name,False))
    obj.parent=None;obj.matrix_world=original_world.copy();obj.location.x+=105
    obj.modifiers.clear();obj.data.materials.clear();obj.data.materials.append(preview_material(name,True))

scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=64
scene.world=bpy.data.worlds.new('ColorComparisonWorld');scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.04,.045,.055,1)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=1
scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.view_settings.exposure=0;scene.view_settings.gamma=1
scene.render.resolution_x=1600;scene.render.resolution_y=1050;scene.render.resolution_percentage=100
bpy.ops.object.camera_add(location=(0,-500,88))
camera=bpy.context.object;camera.rotation_euler=(radians(90),0,0);camera.data.type='ORTHO';camera.data.ortho_scale=420;scene.camera=camera
label_material=bpy.data.materials.new('Label');label_material.diffuse_color=(1,1,1,1);label_material.use_nodes=True
ln=label_material.node_tree.nodes;ln.clear();e=ln.new('ShaderNodeEmission');e.inputs[0].default_value=(.85,.9,1,1);o=ln.new('ShaderNodeOutputMaterial');label_material.node_tree.links.new(e.outputs[0],o.inputs[0])
for x,title in [(-105,'ORIGINAL DIFFUSE'),(105,'SILVER MATERIAL')]:
    bpy.ops.object.text_add(location=(x,-30,-12),rotation=(radians(90),0,0))
    label=bpy.context.object;label.data.body=title;label.data.align_x='CENTER';label.data.size=7;label.data.materials.append(label_material)
scene.render.filepath=str(ROOT/'reports/hw-colors-before-after.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'color-comparison.blend'))
bpy.ops.render.render(write_still=True)
# Closer comparison of the chest using the same material and lighting setup.
camera.location.z=139;camera.data.ortho_scale=340
scene.render.resolution_x=1600;scene.render.resolution_y=600
scene.render.filepath=str(ROOT/'reports/hw-colors-chest.png')
bpy.ops.render.render(write_still=True)
print('HW_COLOR_COMPARISON_RENDERED')
