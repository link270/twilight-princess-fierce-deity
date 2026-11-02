import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
from refine_hw_hands import make_articulated_hand_poser
from hand_geometry_metrics import direct_phalanx_geometry_metrics
joints=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text());ci=world.inverted();b=batch['R'];angles={'index':[60,90,65],'middle':[65,95,65],'ring':[65,95,65],'little':[65,95,70]};thumb=[5,-30,45,30,15];poser=make_articulated_hand_poser(joints,'R','C',binds['handR'].inverted(),ROOT/'work/source-candidates/hyrule-warriors/model.dae',finger_angles=angles,thumb_angles=thumb);local=[ci@q for q in b['raw']];out=np.array([tuple(world@poser(q,w)) for q,w in zip(local,b['source_weights'])]);physical=direct_phalanx_geometry_metrics(b['raw'],out,b['source_weights'],hand_local_points=local);assert physical['passed'];(ROOT/'reports/shared-C-fist-shield-proof.json').write_text(json.dumps({'angles':angles,'thumb':thumb,'physical':physical,'edge':finger_edge_metrics(b['raw'],out,b['faces'],b['source_weights'])},indent=2))
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'))
for o in bpy.data.objects:
 if o.type!='MESH' or 'al_handRC_m' not in o.data.materials[0].name:continue
 inv=o.matrix_world.inverted()
 for v,q in zip(o.data.vertices,out):v.co=inv@Vector(q)
 o.data.update()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'work/hand-SharedFist.blend'))
text=(ROOT/'scripts/render_hand_contacts.py').read_text().replace("ROOT/'work/hw-animation/al_hands/al_hands.blend'","ROOT/'work/hand-SharedFist.blend'").replace("'reports/hand-contacts'","'reports/hand-contacts-SharedFist'").replace("[('L','B','al_swa','weaponL'),('R','C','al_shb','weaponR')]","[('R','C','al_shb','weaponR')]")
exec(compile(text,'shared-fist-shield-render','exec'),globals())
