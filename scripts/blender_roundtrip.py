"""Run only with portable Blender 3.6; see pipeline.py blender."""
import bpy
import json
from pathlib import Path
import sys
from mathutils import Vector

root = Path(sys.argv[sys.argv.index("--") + 1])
output = root / "work/blender"
output.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# The bind matrices must survive COLLADA import and export.
bpy.ops.wm.collada_import(filepath=str(root / "work/stock-dae/al.dae"),
                         keep_bind_info=True, custom_normals=True,
                         auto_connect=False, find_chains=False)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
armatures = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
assert meshes and len(armatures) == 1, "Expected a skinned stock Link"

# Imported originals remain in their bind pose. Do not apply mesh/armature transforms.
inspection = {
    "blender_version": bpy.app.version_string,
    "meshes": [{"name": o.name, "vertices": len(o.data.vertices),
                "polygons": len(o.data.polygons),
                "materials": [m.name for m in o.data.materials],
                "vertex_groups": [g.name for g in o.vertex_groups]}
               for o in meshes],
    "armature": [{"name": o.name, "bones": [b.name for b in o.data.bones],
                  "parents": {b.name: b.parent.name if b.parent else None for b in o.data.bones}}
                 for o in armatures],
    "import": {"keep_bind_info": True, "custom_normals": True,
               "auto_connect": False, "find_chains": False},
    "export": {"keep_bind_info": True, "forward": "Z", "up": "-Y",
               "apply_global_orientation": False, "include_animations": False},
}
(root / "reports/blender-inspection.json").write_text(json.dumps(inspection, indent=2))

for obj in bpy.context.scene.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = armatures[0]
bpy.ops.wm.save_as_mainfile(filepath=str(output / "al.blend"))
bpy.ops.wm.collada_export(
    filepath=str(output / "al-export.dae"), selected=False,
    export_global_forward_selection="Z", export_global_up_selection="-Y",
    apply_global_orientation=False, keep_bind_info=True,
    include_animations=False, include_all_actions=False,
    deform_bones_only=False, use_texture_copies=True,
    triangulate=True, sort_by_name=True)

# A disposable preview scene: never export this camera or preview material setup.
points = [o.matrix_world @ Vector(corner) for o in meshes for corner in o.bound_box]
lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
center = (lo + hi) / 2
span = max(hi - lo)
bpy.ops.object.camera_add(location=center + Vector((span * 1.2, -span * 2.4, span * .4)))
camera = bpy.context.object
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = span * 1.22
bpy.context.scene.camera = camera
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "TEXTURE"
scene.display.shading.show_shadows = True
scene.display.shading.show_cavity = True
scene.display.shading.background_type = "WORLD"
scene.world.color = (.05, .05, .05)
scene.render.resolution_x = 800
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.filepath = str(root / "reports/link-stock-preview.png")
bpy.ops.render.render(write_still=True)
print("BLENDER_BASELINE_COMPLETE")
