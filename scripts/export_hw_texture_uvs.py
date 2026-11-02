import bpy,sys,json
from pathlib import Path
R=Path(sys.argv[sys.argv.index('--')+1]);B=R/'work/hw-texture-v027-baseline';out=[]
metal={'al_upbody_m','al_lowbody_m','al_armL_m','al_armR_m','al_arm_m','al_handLA_m','al_handRA_m'}
for part,file in [('al','hw-tp.blend'),('al_head','al_head.blend'),('al_hands','al_hands.blend')]:
 bpy.ops.wm.open_mainfile(filepath=str(B/file))
 for o in bpy.context.scene.objects:
  if o.type!='MESH' or len(o.data.polygons)<2:continue
  name=o.data.materials[0].name;name=name[name.index('al_'):];o.data.calc_loop_triangles()
  out.append({'part':part,'material':name,'metal':part=='al_hands' or name in metal,'uvs':[[list(o.data.uv_layers.active.data[i].uv)for i in t.loops]for t in o.data.loop_triangles]})
(R/'work/texture-pass-botw-1024/surface-uvs.json').write_text(json.dumps(out),encoding='utf-8')
print('UV_MATERIALS_EXPORTED',len(out))
