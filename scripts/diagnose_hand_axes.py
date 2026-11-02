import sys,json,bpy
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
joints=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text())['joints'];report={}
for side in 'LR':
 offset=0 if side=='L' else 1;names=[f'b_{i+offset:04X}' for i in (0x1b,0x1d,0x25,0x27,0x29)]
 local={n:binds['hand'+side].inverted()@Vector(joints[n]['head']) for n in names}
 component={n:world@p for n,p in local.items()}
 index,middle,midchild=[local[names[i]] for i in (0,1,2)]
 forward=(midchild-middle).normalized();spread=(index-middle).normalized();normal=forward.cross(spread).normalized()
 report[side]={'frame_A':'TP EVP hand-local BEFORE component rig.matrix_world',
 'frame_A_joint_heads':{n:list(p) for n,p in local.items()},'frame_A_forward_middle_phalanx':list(forward),'frame_A_spread_middle_to_index':list(spread),'frame_A_cross_product_normal':list(normal),
 'frame_B':'Component Blender WORLD AFTER rig.matrix_world (the old hand-finger-landmarks raw_mean frame)',
 'frame_B_joint_heads':{n:list(p) for n,p in component.items()},'frame_A_to_B_matrix':[list(r) for r in world]}
(ROOT/'reports/hand-anatomical-axes.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
