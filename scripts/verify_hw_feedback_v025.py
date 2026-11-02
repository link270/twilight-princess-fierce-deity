"""Verify feedback v0.2.5 against the user-played v0.2.4 assets."""
import bpy,json,sys,hashlib,struct
from pathlib import Path
from zipfile import ZipFile
from mathutils import Vector
R=Path(sys.argv[sys.argv.index('--')+1]);B=R/'work/hw-latest-feedback-baseline';W=R/'work/hw-animation'
sys.path.insert(0,str(R/'scripts'))

def snapshot(path):
 bpy.ops.wm.open_mainfile(filepath=str(path));out={}
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  out[o.data.materials[0].name]={'points':[tuple(v.co) for v in o.data.vertices],
   'world':[list(row) for row in o.matrix_world],'faces':[list(p.vertices) for p in o.data.polygons],
   'uvs':[[tuple(layer.data[li].uv) for li in range(len(layer.data))] for layer in o.data.uv_layers],
   'weights':[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices]}
 return out

def compare(before,after,slots):
 a,b=snapshot(before),snapshot(after);assert a.keys()==b.keys();changes={}
 for n,x in a.items():
  y=b[n]
  for k in ('world','faces','uvs','weights'):assert x[k]==y[k],(n,k)
  assert len(x['points'])==len(y['points'])
  delta=max(((Vector(p)-Vector(q)).length for p,q in zip(x['points'],y['points'])),default=0.)
  expected=any('al_hand'+s+'_m' in n for s in slots)
  assert (delta>0)==expected,(n,delta,expected)
  changes[n]={'max_position_change':delta,'changed':expected}
 return changes
body=compare(B/'hw-tp.blend',W/'hw-tp.blend',('LA','RA'))
hands=compare(B/'al_hands.blend',W/'al_hands/al_hands.blend',('LB','LC','LG','RG'))
assert snapshot(B/'al_face.blend')==snapshot(W/'al_face/al_face.blend')
a,b=snapshot(B/'al_head.blend'),snapshot(W/'al_head/al_head.blend');assert a.keys()==b.keys()
for n,x in a.items():
 y=b[n]
 for k in ('world','faces','uvs'):assert x[k]==y[k],(n,k)
 if 'al_hair_m' in n:
  assert x['points']==y['points'];assert len(y['weights'])==227
  for i in range(58,98):assert x['weights'][i]==y['weights'][i],('ear',i)

def chunks(data):
 result={};at=32
 for _ in range(struct.unpack_from('>I',data,12)[0]):
  name=data[at:at+4].decode('ascii');size=struct.unpack_from('>I',data,at+4)[0];result[name]=data[at:at+size];at+=size
 assert at==len(data);return result
with ZipFile(B/'tp-link-hw-animation.dusk') as z:old={n:z.read(n) for n in z.namelist() if n!='mod.json'}
with ZipFile(R/'dist/tp-link-hw-animation.dusk') as z:
 new={n:z.read(n) for n in z.namelist() if n!='mod.json'}
 assert json.loads(z.read('mod.json'))['version']=='0.2.5'
prefix='overlay/res/Object/Kmdl/archive/bmwr/'
assert old[prefix+'al_face.bmd']==new[prefix+'al_face.bmd']
for model in ('al','al_face','al_head','al_hands'):
 x,y=chunks(old[prefix+model+'.bmd']),chunks(new[prefix+model+'.bmd'])
 for section in ('INF1','JNT1','MAT3'):assert x[section]==y[section],(model,section)
 if model!='al_head':assert x['TEX1']==y['TEX1'],(model,'TEX1')
 # The head changes only its atlas name to opt into the cosmetic companion.
 if model=='al_head':
  tx,ty=x['TEX1'],y['TEX1']
  sx,sy=struct.unpack_from('>I',tx,16)[0],struct.unpack_from('>I',ty,16)[0]
  assert sx==sy and tx[8:sx]==ty[8:sy], 'Head atlas headers/compressed pixels changed'
  assert struct.unpack_from('>H',ty,sy)[0]==1
  nameoffset=struct.unpack_from('>H',ty,sy+6)[0]
  assert ty[sy+nameoffset:].split(b'\0')[0]==b'hw_frontback_hair_v1'

changed_clips=[]
for n,data in old.items():
 if not n.endswith('.bck'):continue
 if new[n]!=data:changed_clips.append(Path(n).stem)
assert changed_clips==['fat'],changed_clips
added=set(new)-set(old);assert {Path(n).stem for n in added}=={'fwaitbtoa'}
assert len(new)==42
from refine_hw_face import decode
before,after=decode(old['overlay/res/Object/AlAnm/archive/bcks/fat.bck']),decode(new['overlay/res/Object/AlAnm/archive/bcks/fat.bck'])
for j in range(5):
 for axis in range(3):
  for kind in range(3):
   if (j,axis,kind)!=(4,2,1):assert before['tracks'][j][axis][kind]==after['tracks'][j][axis][kind]
originals={'work/original/al.bmd':'291975862d1abaaab53c755f8818fe97bc7e461f0e9e3ca00db4d277af0749f7',
'work/dump/files/res/Object/Kmdl.arc':'3094eefd64c82944320e368746aa6ef9eed1f8b6955a8c6a4fcb1519df478c80',
'work/animation-source/files/res/Object/AlAnm.arc':'d26fce2c90948afe2a42bcf7129588fea872098aa8e7f2086ab43ee482162ed3',
'dist/tp-link-hw.dusk':'6f26700d66d6fb3cfc1477dde2763eef507b523b126a2917b01a8439c4f54b2e',
'dist/tp-link-hw-attachment.dusk':'9e0bdf65e187d989a85e4f0de259a88c7f6e7f2ebfe22276ebba8342feb124b0'}
for path,digest in originals.items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==digest,path
report={'passed':True,'baseline':str(B),'body':body,'hands':hands,'other_16_body_meshes_exact':True,
 'charged_LE_and_shared_RC_geometry_exact':True,'all_hand_UVs_topology_weights_exact':True,'face_BMD_byte_exact':True,
 'hair_rest_geometry_UVs_topology_exact':True,'ear_strands_exact':40,'cap_and_front_weights':'see cap-natural and hair-forwardback integrated gates',
 'all_model_INF1_JNT1_MAT3_exact':True,'non_head_TEX1_exact':True,'head_atlas_pixels_exact_tag_only':True,
 'existing_36_facial_overlays_exact':True,'FAT_only_mouth_Rz_changed':True,'added_facial_clips':sorted(added),
 'asset_overlays':42,'originals_static_bundle_and_attachment_exact':True,'runtime_visual_validation':'pending user gameplay'}
(R/'reports/hw-feedback-v025-scope.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('V025_FEEDBACK_SCOPE_PASSED')
