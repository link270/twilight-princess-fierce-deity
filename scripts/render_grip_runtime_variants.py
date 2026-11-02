"""Identify equipped sword silhouettes; do not infer selection from preload logs."""
import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_grip_runtime.py').read_text(encoding='utf-8-sig').split("for code in 'BE':")[0],globals())
selected=np.load(ROOT/'work/grip-runtime-selected.npz');OUT=ROOT/'reports/grip-runtime-equipment-variants';OUT.mkdir(exist_ok=True)
for equipment in ('al_swa','al_swm','al_swb'):
 for code in 'BE':
  bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'))
  scene=bpy.context.scene;key='m'+('0' if code=='B' else '2')+'al_handL'+code+'_m'
  for obj in scene.objects:
   if obj.type!='MESH':continue
   obj.hide_render=('al_handL'+code+'_m') not in obj.data.materials[0].name
   if obj.hide_render:continue
   inv=obj.matrix_world.inverted()
   for v,p in zip(obj.data.vertices,selected[key]):v.co=inv@Vector(p)
   obj.data.update()
  oldobjects=set(bpy.data.objects);bpy.ops.wm.collada_import(filepath=str(ROOT/'work/equipment-dae'/equipment/(equipment+'.dae')),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False);new=[o for o in bpy.data.objects if o not in oldobjects];er=next(o for o in new if o.type=='ARMATURE');erworld=er.matrix_world.copy()
  for obj in new:
   if obj.type!='MESH':continue
   w=obj.matrix_world.copy();obj.parent=None;obj.modifiers.clear();obj.matrix_world=C@targets[code]@erworld.inverted()@w
   if equipment=='al_swb' and 'mesh-1' in obj.name:obj.hide_render=True
   for mat in obj.data.materials:
    if mat.use_nodes:
     images=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
     if images:mat.node_tree.nodes.active=images[0]
  scene.world=bpy.data.worlds.new('NativeSwordVariantWorld');scene.world.color=(.05,.05,.05);scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.background_type='WORLD';scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast';scene.render.resolution_x=1000;scene.render.resolution_y=900;scene.render.resolution_percentage=100;bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=38;scene.camera=camera
  for i,where in enumerate(((28,-35,24),(28,35,-20))):
   camera.location=where;camera.rotation_euler=(Vector((8,0,0))-camera.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(OUT/(equipment+'-'+code+'-'+str(i)+'.png'));bpy.ops.render.render(write_still=True)
report={'log':'reports/runtime-hw-animation/dusklight-20261101-202127.log','save_loaded':'Slot2 line290','all_swords_preloaded':{'al_swm':256,'al_swa':258,'al_swb':[812,1564]},'preload_does_not_prove_equipped_selection':True,'selection_source':'d_a_alink.cpp:setSelectEquipItem; d_a_player.h checkWoodSwordEquip; dComIfGs_getSelectEquipSword','selection':{'wood_stick':'al_swb','master_sword':'al_swm','normal_sword':'al_swa'},'preview':'reports/grip-runtime-equipment-variants; all three original sword models in actual normal and held-spin transforms, from two sides','numerical_contact_proof_scope':'al_swa actual shaft surfaces only; alternative variants are visual/provenance checks','equipped_type_status':'Awaiting selected-equipment byte from loaded slot2 or visual identification; log resource loads alone cannot identify the equipped sword'}
(ROOT/'reports/grip-runtime-equipment-provenance.json').write_text(json.dumps(report,indent=2));print('SWORD_VARIANT_PROVENANCE_COMPLETE')
