import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
from refine_hw_hands import make_articulated_hand_poser
joints=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text());Ci=world.inverted();tested=np.load(ROOT/'work/hand-fk-surface-contact-optimization.npz');out={}
for side in 'LR':
 b=batch[side];poser=make_articulated_hand_poser(joints,side,'B' if side=='L' else 'C',binds['hand'+side].inverted(),ROOT/'work/source-candidates/hyrule-warriors/model.dae')
 base=np.array([tuple(poser(Ci@q,w)) for q,w in zip(b['raw'],b['source_weights'])]);q=tested[side+'_thumb']+tested[side+'_little']-base
 out[side]=np.array([tuple(world@Vector(p)) for p in q])
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hand-fk-default.blend'))
for o in bpy.data.objects:
 if o.type!='MESH':continue
 mat=o.data.materials[0].name
 if not any('al_hand'+s+c+'_m' in mat for s in 'LR' for c in 'BC'):continue
 side='L' if 'al_handL' in mat else 'R';inv=o.matrix_world.inverted()
 for v,q in zip(o.data.vertices,out[side]):v.co=inv@Vector(q)
 o.data.update()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'work/hand-fk-contact-U.blend'))
text=(ROOT/'scripts/render_hand_contacts.py').read_text().replace("ROOT/'work/hw-animation/al_hands/al_hands.blend'","ROOT/'work/hand-fk-contact-U.blend'").replace("'reports/hand-contacts'","'reports/hand-contacts-fk-U'")
exec(compile(text,'contact-render','exec'),globals())
