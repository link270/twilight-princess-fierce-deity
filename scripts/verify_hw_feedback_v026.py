"""Prove v0.2.6 hand/lip feedback stays within its requested asset scope."""
import bpy,json,sys,hashlib,struct
from pathlib import Path
from zipfile import ZipFile
from mathutils import Vector
R=Path(sys.argv[sys.argv.index('--')+1]);B=R/'work/hw-feedback-v025-baseline';W=R/'work/hw-animation';sys.path.insert(0,str(R/'scripts'))

def snapshot(path):
 bpy.ops.wm.open_mainfile(filepath=str(path));out={}
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  out[o.data.materials[0].name]={'points':[tuple(v.co) for v in o.data.vertices],'world':[list(row) for row in o.matrix_world],
  'faces':[list(p.vertices) for p in o.data.polygons],'uvs':[[tuple(l.data[i].uv) for i in range(len(l.data))] for l in o.data.uv_layers],
  'weights':[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices]}
 return out

def compare(before,after,slots):
 a,b=snapshot(before),snapshot(after);assert a.keys()==b.keys();changes={}
 for n,x in a.items():
  y=b[n]
  for k in ('world','faces','uvs','weights'):assert x[k]==y[k],(n,k)
  assert len(x['points'])==len(y['points'])
  delta=max(((Vector(p)-Vector(q)).length for p,q in zip(x['points'],y['points'])),default=0.)
  allowed=any('al_hand'+s+'_m' in n for s in slots);assert (delta>0)==allowed,(n,delta,allowed)
  changes[n]={'max_position_change':delta,'changed':allowed}
 return changes
body=compare(B/'hw-tp.blend',W/'hw-tp.blend',('LA','RA'))
hands=compare(B/'al_hands.blend',W/'al_hands/al_hands.blend',('LB','LE','LG','RG'))
for n in ('al_head','al_face'):assert snapshot(B/(n+'.blend'))==snapshot(W/n/(n+'.blend')),n

def chunks(data):
 result={};at=32
 for _ in range(struct.unpack_from('>I',data,12)[0]):
  name=data[at:at+4].decode('ascii');size=struct.unpack_from('>I',data,at+4)[0];result[name]=data[at:at+size];at+=size
 assert at==len(data);return result
with ZipFile(B/'tp-link-hw-animation.dusk') as z:old={n:z.read(n) for n in z.namelist() if n!='mod.json'}
with ZipFile(R/'dist/tp-link-hw-animation.dusk') as z:
 new={n:z.read(n) for n in z.namelist() if n!='mod.json'};assert json.loads(z.read('mod.json'))['version']=='0.2.6'
assert old.keys()==new.keys() and len(new)==42
prefix='overlay/res/Object/Kmdl/archive/bmwr/'
for model in ('al','al_face','al_head','al_hands'):
 x,y=chunks(old[prefix+model+'.bmd']),chunks(new[prefix+model+'.bmd'])
 for section in ('INF1','JNT1','MAT3','TEX1'):assert x[section]==y[section],(model,section)
for model in ('al_head','al_face'):assert old[prefix+model+'.bmd']==new[prefix+model+'.bmd'],model
from refine_hw_face import decode
changed=[]
for n,data in old.items():
 if not n.endswith('.bck'):continue
 if data==new[n]:continue
 clip=Path(n).stem;changed.append(clip);a,b=decode(data),decode(new[n]);assert a['duration']==b['duration'] and a['attribute']==b['attribute'] and a['shift']==b['shift']
 for j in range(5):
  for axis in range(3):
   for kind in range(3):
    if (j,axis,kind)!=(4,1,2):assert a['tracks'][j][axis][kind]==b['tracks'][j][axis][kind],(clip,j,axis,kind)
assert set(changed)=={'fat','fwaitbtoa'},changed
originals={'work/original/al.bmd':'291975862d1abaaab53c755f8818fe97bc7e461f0e9e3ca00db4d277af0749f7','work/dump/files/res/Object/Kmdl.arc':'3094eefd64c82944320e368746aa6ef9eed1f8b6955a8c6a4fcb1519df478c80','work/animation-source/files/res/Object/AlAnm.arc':'d26fce2c90948afe2a42bcf7129588fea872098aa8e7f2086ab43ee482162ed3','dist/tp-link-hw.dusk':'6f26700d66d6fb3cfc1477dde2763eef507b523b126a2917b01a8439c4f54b2e','dist/tp-link-hw-attachment.dusk':'9e0bdf65e187d989a85e4f0de259a88c7f6e7f2ebfe22276ebba8342feb124b0','dist/tp-link-hw-hair-motion.dusk':'2f9813c355c982060028e5c49b7acbfcc6520150671f32ba30a3758be0defc13'}
for path,digest in originals.items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==digest,path
report={'passed':True,'baseline':str(B),'body':body,'hands':hands,'other_16_body_meshes_exact':True,'head_face_BMDs_byte_exact':True,
 'all_model_INF1_JNT1_MAT3_TEX1_exact':True,'all_mesh_UVs_topology_weights_exact':True,'both_C_fists_and_shield_exact':True,
 'existing_36_facial_overlays_exact':True,'only_mouth_Y_translation_changed_in_FAT_FWAITBTOA':True,'mouth_Rz_even_lip_rotation_exact':True,'jaw_and_teeth_transforms_exact':True,
 'asset_overlays':42,'originals_static_and_native_cosmetic_bundles_exact':True,'runtime_visual_validation':'pending user gameplay'}
(R/'reports/hw-feedback-v026-scope.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('V026_FEEDBACK_SCOPE_PASSED')
