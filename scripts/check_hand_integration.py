from pathlib import Path
import sys,json,numpy as np,bpy
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
C=world.copy();actual_components=old_hands;checks=[]
for p in poses:
 side='L' if 'al_handL' in p['material'] else 'R';b=batch[side];c=cages[side]
 deform=make_hand_deformer(b['cp'],c['faces'],c['uvs'],p['points'],p['faces'],p['uvs'])
 expected=deform.map_points(b['normalized']);actual=np.array(actual_components[p['material']]['points'])
 error=float(np.max(np.linalg.norm(expected-actual,axis=1))) if expected.shape==actual.shape else None
 checks.append({'material':p['material'],'vertices':len(expected),'max_component_position_error':error,'passed':error is not None and error<1e-4})
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/hw-tp.blend'))
body={s:next(o for o in bpy.data.objects if o.type=='MESH' and 'al_hand'+s+'A_m' in o.data.materials[0].name) for s in 'LR'}
bodychecks=[]
for side,b in batch.items():
 o=body[side];actual=np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices]);to_body=binds['hand'+side]@C.inverted()
 expected=np.array([tuple(to_body@Vector(p)) for p in b['normalized']])
 error=float(np.max(np.linalg.norm(expected-actual,axis=1))) if expected.shape==actual.shape else None
 bodychecks.append({'side':side,'body_vertices':len(actual),'component_input_vertices':len(expected),'max_position_error':error,'passed':error is not None and error<1e-4})
r={'passed':all(x['passed'] for x in checks+bodychecks),'body_open_vs_normalized_component_input':bodychecks,'saved_component_vs_independent_helper':checks}
(ROOT/'reports/hand-refinement-integration-validation.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['passed']
