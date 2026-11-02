"""Check v0.2.4 runtime fixes preserve the accepted body/face/cap and other hand poses."""
import bpy,json,sys,hashlib,struct
from pathlib import Path
from zipfile import ZipFile
from mathutils import Vector
R=Path(sys.argv[sys.argv.index('--')+1]);B=R/'work/hw-runtime-v023-baseline';W=R/'work/hw-animation'
def snapshot(path):
 bpy.ops.wm.open_mainfile(filepath=str(path));out={}
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  out[o.data.materials[0].name]={'points':[tuple(v.co) for v in o.data.vertices],
   'world':[list(row) for row in o.matrix_world],'faces':[list(p.vertices) for p in o.data.polygons],
   'uvs':[[tuple(layer.data[li].uv) for li in range(len(layer.data))] for layer in o.data.uv_layers],
   'weights':[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices]}
 return out
old=snapshot(B/'al_hands.blend');new=snapshot(W/'al_hands/al_hands.blend');assert old.keys()==new.keys();hands={}
for name,a in old.items():
 b=new[name]
 for k in ('world','faces','uvs','weights'):assert a[k]==b[k],(name,k)
 assert len(a['points'])==len(b['points'])
 delta=max(((Vector(p)-Vector(q)).length for p,q in zip(a['points'],b['points'])),default=0.)
 changed=any('al_handL'+code+'_m' in name for code in 'BE')
 assert (delta>0)==changed,(name,delta)
 hands[name]={'max_position_change':delta,'changed':changed}
a,b=snapshot(B/'al_head.blend'),snapshot(W/'al_head/al_head.blend');assert a.keys()==b.keys()
for n in a:
 for k in ('world','faces','uvs','points'):assert a[n][k]==b[n][k],(n,k)
 if 'al_cap_m' in n:assert a[n]==b[n],'Cap changed'
 if 'al_hair_m' in n:
  assert len(a[n]['weights'])==227
  for i in range(58,98):assert a[n]['weights'][i]==b[n]['weights'][i],('ear',i)
  for i in list(range(58))+list(range(98,227)):
   ws={n:w for n,w in b[n]['weights'][i].items() if w>1e-6};assert ws=={'head_root':1.0},(i,ws)
def chunks(data):
 out={};p=32
 for _ in range(struct.unpack_from('>I',data,12)[0]):
  n=data[p:p+4].decode('ascii');length=struct.unpack_from('>I',data,p+4)[0];out[n]=data[p:p+length];p+=length
 return out
with ZipFile(B/'tp-link-hw-animation.dusk') as z:before={n:z.read(n) for n in z.namelist() if n!='mod.json'}
with ZipFile(R/'dist/tp-link-hw-animation.dusk') as z:after={n:z.read(n) for n in z.namelist() if n!='mod.json'};assert json.loads(z.read('mod.json'))['version']=='0.2.4'
prefix='overlay/res/Object/Kmdl/archive/bmwr/'
for model in ('al','al_face'):assert before[prefix+model+'.bmd']==after[prefix+model+'.bmd'],model
for model in ('al_head','al_hands'):
 a,b=chunks(before[prefix+model+'.bmd']),chunks(after[prefix+model+'.bmd'])
 for k in ('INF1','JNT1','MAT3','TEX1'):assert a[k]==b[k],(model,k)
for name,data in before.items():
 if name.endswith('.bck'):assert after[name]==data,name
added=set(after)-set(before);assert {Path(n).stem for n in added}=={'fwaitatos','fwaitatod','frollfgood'}
assert len(after)==41
report={'passed':True,'baseline':str(B),'hands':hands,'only_LB_LE_changed':True,'body_and_face_BMD_byte_exact':True,
 'head_cap_semantics_exact':True,'hair_rest_geometry_UVs_topology_exact':True,'front_hair_vertices_pinned':187,'small_ear_strands_exact':40,
 'all_original_34_facial_overlays_exact':True,'added_facial_clips':sorted(added),'asset_overlays':41,
 'all_model_INF1_JNT1_MAT3_TEX1_exact':True,'runtime_visual_validation':'pending user gameplay'}
(R/'reports/hw-runtime-v024-scope.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('V024_RUNTIME_SCOPE_PASSED')
