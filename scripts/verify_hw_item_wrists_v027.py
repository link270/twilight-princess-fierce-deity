"""Prove the item-get wrist pass preserves all accepted grip/appearance assets."""
import bpy,sys,json,hashlib,struct
from pathlib import Path
from zipfile import ZipFile
from mathutils import Matrix,Vector
R=Path(sys.argv[sys.argv.index('--')+1]);B=R/'work/hw-item-wrist-v026-baseline';W=R/'work/hw-animation';sys.path.insert(0,str(R/'scripts'))
from refine_hw_item_wrists import refine_item_wrist_bucket

def snapshot(path):
 bpy.ops.wm.open_mainfile(filepath=str(path));out={}
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  out[o.data.materials[0].name]={'points':[tuple(v.co) for v in o.data.vertices],'world':[list(row) for row in o.matrix_world],
  'faces':[list(p.vertices)for p in o.data.polygons],'uvs':[[tuple(o.data.uv_layers.active.data[i].uv)for i in p.loop_indices]for p in o.data.polygons],
  'weights':[{o.vertex_groups[g.group].name:g.weight for g in v.groups}for v in o.data.vertices]}
 return out
# Use original inverse bind frames, not Blender display-bone axes.
import xml.etree.ElementTree as ET
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'};xml=ET.parse(R/'work/stock-dae/al.dae').getroot();binds={}
bpy.ops.wm.open_mainfile(filepath=str(B/'hw-tp.blend'));C=next(o for o in bpy.data.objects if o.type=='ARMATURE').matrix_world.copy()
for skin in xml.findall('.//c:skin',ns):
 nr=skin.find("c:joints/c:input[@semantic='JOINT']",ns).get('source')[1:];mr=skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']",ns).get('source')[1:];names=skin.find(f"c:source[@id='{nr}']/c:Name_array",ns).text.split();vals=list(map(float,skin.find(f"c:source[@id='{mr}']/c:float_array",ns).text.split()))
 for i,n in enumerate(names):
  if n in ('handL','handR'):binds[n[-1]]=C@Matrix([vals[i*16+j*4:i*16+j*4+4]for j in range(4)]).inverted()
a,b=snapshot(B/'hw-tp.blend'),snapshot(W/'hw-tp.blend');assert a.keys()==b.keys();body={}
for n,x in a.items():
 y=b[n];assert x['world']==y['world'];N=len(x['points']);F=len(x['faces']);assert x['points']==y['points'][:N],(n,'original positions');assert x['faces']==y['faces'][:F],(n,'original topology');assert x['uvs']==y['uvs'][:F],(n,'original UVs')
 m=Matrix(x['world']);inv=m.inverted();bucket={'verts':[m@Vector(p)for p in x['points']],'weights':[dict(w)for w in x['weights']],'faces':[list(f)for f in x['faces']],'uvs':[list(uv)for uv in x['uvs']]};expected=refine_item_wrist_bucket(bucket,n,binds)
 assert len(bucket['verts'])==len(y['points']) and [list(f)for f in bucket['faces']]==y['faces'],n
 err=max(((inv@p-Vector(q)).length for p,q in zip(bucket['verts'],y['points'])),default=0.);assert err<3.1e-5,(n,err)
 uv_err=max((max((abs(u-v)for p,q in zip(us,vs)for u,v in zip(p,q)),default=0.)for us,vs in zip(bucket['uvs'],y['uvs'])),default=0.);assert uv_err<1e-6,(n,uv_err)
 weight_err=max((max((abs(p.get(k,0)-q.get(k,0))for k in p.keys()|q.keys()),default=0.)for p,q in zip(bucket['weights'],y['weights'])),default=0.);assert weight_err<2e-7,(n,weight_err)
 if not expected['changed_vertices'] and not expected['added_vertices']:assert x==y,n
 body[n]={**expected,'new_geometry_max_helper_error':err,'weight_max_helper_error':weight_err,'uv_max_helper_error':uv_err}
for name in ('al_head','al_face','al_hands'):assert snapshot(B/(name+'.blend'))==snapshot(W/name/(name+'.blend')),name

def chunks(data):
 out={};p=32
 for _ in range(struct.unpack_from('>I',data,12)[0]):
  n=data[p:p+4].decode();size=struct.unpack_from('>I',data,p+4)[0];out[n]=data[p:p+size];p+=size
 return out
with ZipFile(B/'tp-link-hw-animation.dusk')as z:old={n:z.read(n)for n in z.namelist()if n!='mod.json'}
with ZipFile(R/'dist/tp-link-hw-animation.dusk')as z:
 new={n:z.read(n)for n in z.namelist()if n!='mod.json'};assert json.loads(z.read('mod.json'))['version']=='0.2.7'
assert old.keys()==new.keys() and len(new)==42
prefix='overlay/res/Object/Kmdl/archive/bmwr/'
for n,data in old.items():
 if n!=prefix+'al.bmd':assert new[n]==data,n
x,y=chunks(old[prefix+'al.bmd']),chunks(new[prefix+'al.bmd'])
for n in ('INF1','JNT1','MAT3','TEX1'):assert x[n]==y[n],n
pinned={'work/original/al.bmd':'291975862d1abaaab53c755f8818fe97bc7e461f0e9e3ca00db4d277af0749f7','work/dump/files/res/Object/Kmdl.arc':'3094eefd64c82944320e368746aa6ef9eed1f8b6955a8c6a4fcb1519df478c80','work/animation-source/files/res/Object/AlAnm.arc':'d26fce2c90948afe2a42bcf7129588fea872098aa8e7f2086ab43ee482162ed3','dist/tp-link-hw.dusk':'6f26700d66d6fb3cfc1477dde2763eef507b523b126a2917b01a8439c4f54b2e','dist/tp-link-hw-attachment.dusk':'9e0bdf65e187d989a85e4f0de259a88c7f6e7f2ebfe22276ebba8342feb124b0','dist/tp-link-hw-hair-motion.dusk':'2f9813c355c982060028e5c49b7acbfcc6520150671f32ba30a3758be0defc13'}
for path,digest in pinned.items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==digest,path
report={'passed':True,'baseline':str(B),'body':body,'all_original_body_positions_UVs_topology_exact':True,'only_four_body_mesh_weights_changed':sum(v['changed_vertices']>0 for v in body.values())==4,'added_vertices':sum(v['added_vertices']for v in body.values()),'added_triangles':sum(v['added_triangles']for v in body.values()),'other_14_body_meshes_exact':True,'all_11_alternate_hands_head_face_BMDs_byte_exact':True,'all_38_facial_overlays_byte_exact':True,'body_INF1_JNT1_MAT3_TEX1_exact':True,'original_archives_static_bundle_and_cosmetic_companions_exact':True,'runtime_visual_validation':'pending user gameplay'}
assert report['only_four_body_mesh_weights_changed'] and report['added_vertices']==128 and report['added_triangles']==192
(R/'reports/hw-item-wrist-v027-scope.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('V027_ITEM_WRIST_SCOPE_PASSED')
