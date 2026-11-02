"""Prove v0.2.3 scope against the user-tested v0.2.2 model bundle/scenes."""
import bpy,sys,json,struct,hashlib
from pathlib import Path
from zipfile import ZipFile
from mathutils import Vector,Matrix
R=Path(sys.argv[sys.argv.index('--')+1]);sys.path.insert(0,str(R/'scripts'))
from refine_hw_neck import refine_neck_bucket
B=R/'work/hw-feedback-v022-baseline';W=R/'work/hw-animation'

def snapshot(path):
 bpy.ops.wm.open_mainfile(filepath=str(path));data={}
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  data[o.data.materials[0].name]={'points':[tuple(v.co) for v in o.data.vertices],'world':[list(row) for row in o.matrix_world],
  'faces':[list(p.vertices) for p in o.data.polygons],'uvs':[[tuple(o.data.uv_layers.active.data[li].uv) for li in p.loop_indices] for p in o.data.polygons],
  'weights':[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices]}
 return data

def mesh_fields(a,b):
 assert set(a)==set(b)
 for field in ('world','faces','uvs'):assert a[field]==b[field],field
 assert len(a['points'])==len(b['points'])

a,b=snapshot(B/'hw-tp.blend'),snapshot(W/'hw-tp.blend');assert a.keys()==b.keys() and len(a)==18
body={}
for key,old in a.items():
 new=b[key];mesh_fields(old,new);mat=Matrix(old['world']);inv=mat.inverted()
 bucket={'verts':[mat@Vector(p) for p in old['points']],'weights':[dict(w) for w in old['weights']],'faces':old['faces'],'uvs':old['uvs']}
 expected=refine_neck_bucket(bucket)
 error=max(((inv@p-Vector(q)).length for p,q in zip(bucket['verts'],new['points'])),default=0.)
 assert error<2e-5,(key,error)
 for left,right in zip(bucket['weights'],new['weights']):
  assert max((abs(left.get(n,0)-right.get(n,0)) for n in left.keys()|right.keys()),default=0)<2e-7,(key,'neck weights')
 shift=max(((Vector(p)-Vector(q)).length for p,q in zip(old['points'],new['points'])),default=0.)
 if not expected['changed_vertices']:assert old==new,key
 body[key]={**expected,'actual_max_position_change':shift,'expected_helper_max_error':error}
assert sum(row['changed_vertices']>0 for row in body.values())==2

a,b=snapshot(B/'al_hands.blend'),snapshot(W/'al_hands/al_hands.blend');assert a.keys()==b.keys() and len(a)==11
hands={}
for key,old in a.items():
 new=b[key];mesh_fields(old,new);assert old['weights']==new['weights'],key
 delta=max(((Vector(p)-Vector(q)).length for p,q in zip(old['points'],new['points'])),default=0.)
 allowed=any('al_hand'+slot+'_m' in key for slot in ('LB','LE','RC'))
 assert (delta>0)==allowed,(key,delta)
 hands[key]={'max_position_change':delta,'changed':allowed}

a,b=snapshot(B/'al_head.blend'),snapshot(W/'al_head/al_head.blend');assert a.keys()==b.keys()
for key in a:
 mesh_fields(a[key],b[key])
 if 'al_hair_m' in key:assert a[key]==b[key],'Accepted hair changed'

assert snapshot(B/'al_face.blend')==snapshot(W/'al_face/al_face.blend'),'Neutral face scene changed'

def sections(data):
 out={};offset=32
 for _ in range(struct.unpack_from('>I',data,12)[0]):
  name=data[offset:offset+4].decode('ascii');size=struct.unpack_from('>I',data,offset+4)[0];out[name]=data[offset:offset+size];offset+=size
 assert offset==len(data);return out
prefix='overlay/res/Object/Kmdl/archive/bmwr/'
with ZipFile(B/'tp-link-hw-animation.dusk') as z:old={n:z.read(prefix+n+'.bmd') for n in ('al','al_head','al_face','al_hands')}
with ZipFile(R/'dist/tp-link-hw-animation.dusk') as z:
 new={n:z.read(prefix+n+'.bmd') for n in old};assert len(z.namelist())==39
 face=json.loads((R/'reports/face-restraint-fit.json').read_text());assert face['passed']
 for row in face['overlays']:assert hashlib.sha256(z.read(row['overlay_path'])).hexdigest()==row['sha256']
assert old['al_face']==new['al_face'],'Face neutral model changed'
for n in old:
 x,y=sections(old[n]),sections(new[n])
 for section in ('INF1','JNT1','MAT3','TEX1'):assert x[section]==y[section],(n,section)
originals={'work/original/al.bmd':'291975862d1abaaab53c755f8818fe97bc7e461f0e9e3ca00db4d277af0749f7',
'work/dump/files/res/Object/Kmdl.arc':'3094eefd64c82944320e368746aa6ef9eed1f8b6955a8c6a4fcb1519df478c80',
'work/animation-source/files/res/Object/AlAnm.arc':'d26fce2c90948afe2a42bcf7129588fea872098aa8e7f2086ab43ee482162ed3',
'dist/tp-link-hw.dusk':'6f26700d66d6fb3cfc1477dde2763eef507b523b126a2917b01a8439c4f54b2e',
'dist/tp-link-hw-attachment.dusk':'9e0bdf65e187d989a85e4f0de259a88c7f6e7f2ebfe22276ebba8342feb124b0'}
for path,digest in originals.items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==digest,path
result={'passed':True,'body_neck_only':body,'hand_slots':hands,'all_other_16_body_meshes_exact':True,'body_A_and_wrist_weights_exact':True,
'accepted_hair_exact':True,'face_BMD_byte_exact':True,'all_model_INF1_JNT1_MAT3_TEX1_exact':True,
'facial_animation_overlays':34,'model_overlays':4,'total_bundle_entries_including_manifest':39,
'originals_static_bundle_and_attachment_unchanged':True,'runtime_visual_validation':'pending'}
(R/'reports/hw-feedback-v023-scope.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('V023_FEEDBACK_SCOPE_PASSED')
