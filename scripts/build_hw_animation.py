"""Build the isolated TP component-animation prototype, preserving accepted bundles."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import argparse,copy,json,shutil,struct
import pipeline as p
import build_hw as body
OUT=p.ROOT/'work/hw-animation'
COMPONENTS=('al_head','al_face','al_hands')
HANDS_ONLY=False
HEAD_ONLY=False
RETAIN_FACE=False
RETAIN_BODY=False

def prepare():
 body.prepare()
 p.run([__import__('sys').executable,p.ROOT/'scripts/refine_hw_face.py'],'hw-face-restraint-build.log')
 for n in COMPONENTS:
  dest=p.ROOT/'work/component-stock'/n;dest.mkdir(parents=True,exist_ok=True)
  if not (dest/(n+'.dae')).is_file():
   p.run([p.SUPERBMD,p.ROOT/'work/original'/(n+'.bmd'),dest/(n+'.dae')],'hw-animation-stock-'+n+'.log')

def fit():
 prepare()
 source=p.ROOT/'work/source-candidates/hyrule-warriors.zip'
 assert p.sha(source.read_bytes())=='944d2de7a6ba3dd124df04103cddcd5ec658b3f643a6ca411d9c603e8ef8015e'
 with ZipFile(source) as z:
  for n in ('model.dae','000.png','002.png'):
   assert z.read('Young Link/Fierce Deity Link/'+n)==(p.ROOT/'work/source-candidates/hyrule-warriors'/n).read_bytes()
 if RETAIN_BODY:
  for name in ('al.bmd','hw-tp.blend','animation-seed.json','hand-source-rig.json'):assert (OUT/name).is_file(),'Retained body inputs missing: '+name
 else:
  p.run([p.BLENDER,'-b','--factory-startup','--python-exit-code','1','--python',p.ROOT/'scripts/fit_hw.py','--',p.ROOT,'--animation'],'hw-animation-fit.log')
 p.run([__import__('sys').executable,p.ROOT/'scripts/diagnose_hand_classification.py',p.ROOT],'hw-animation-classification.log')
 p.run([p.BLENDER,'-b','--factory-startup','--python-exit-code','1','--python',p.ROOT/'scripts/fit_hw_components.py','--',p.ROOT]+(['--hands-only'] if HANDS_ONLY else [])+(['--retain-face'] if RETAIN_FACE else [])+(['--head-only'] if HEAD_ONLY else []),'hw-animation-components-fit.log')

def restore_layout(original,raw):
 before,after=p.inspect(original),p.inspect(raw)
 for field in ('joint_names','joint_parents','shape_materials','shape_count'):
  assert before[field]==after[field],(field,before[field],after[field])
 chunks=p.sections(raw)
 mat=p.J3DFile(BytesIO(raw)).mat3
 table=struct.unpack_from('>I',chunks['MAT3'],0x10)[0]
 remap=struct.unpack_from('>'+'H'*len(after['material_names']),chunks['MAT3'],table)
 order=[after['material_names'].index(n) for n in before['material_names']]
 mat.data.seek(table);mat.data.write(struct.pack('>'+'H'*len(order),*(remap[i] for i in order)))
 mat.write_string_table(mat.string_table_offset,before['material_names'])
 chunks['MAT3']=mat.data.getvalue()
 for n in ('INF1','JNT1'):chunks[n]=p.sections(original)[n]
 return p.assemble(raw,chunks)

def convert():
 body.OUT=OUT
 body.METAL_MATERIALS=body.METAL_MATERIALS|{'al_handLA_m','al_handRA_m'}
 original_report=p.report
 p.report=lambda name,data:original_report('animation-'+name,data)
 try:
  if not RETAIN_BODY:body.convert(hide_components=False)
 finally:p.report=original_report
 # Convert the three component rigs without changing engine joint/material slots.
 template=json.loads((p.ROOT/'work/stock-dae/al_materials.json').read_text())
 diffuse=next(m for m in template if m['Name']=='al_ear_m')
 header=copy.deepcopy(json.loads((p.ROOT/'work/stock-dae/al_tex_headers.json').read_text())[0])
 header.update(Name='hw_diffuse',Format='CMPR',MipMap=0)
 reports={}
 for n in COMPONENTS:
  if (HANDS_ONLY and n!='al_hands') or (HEAD_ONLY and n!='al_head') or (RETAIN_FACE and n=='al_face'):
   assert (OUT/(n+'.bmd')).is_file(),'Run a full build before --hands-only: '+n
   reports[n]=p.inspect((OUT/(n+'.bmd')).read_bytes())
   continue
  dest=OUT/n;stock=p.ROOT/'work/component-stock'/n
  assert (dest/(n+'.dae')).is_file(),n+' fit missing'
  mats=json.loads((stock/(n+'_materials.json')).read_text())
  headers=[]
  if n=='al_face':
   # Retain the 14 stock texture slots addressed by blinking animations; the
   # four eye shapes are placeholders in this first facial-bone prototype.
   headers=json.loads((stock/(n+'_tex_headers.json')).read_text())
   for png in stock.glob('*.png'):shutil.copy2(png,dest/png.name)
  for i,mat in enumerate(mats):
   if n=='al_face' and mat['Name']!='al_face_m':continue
   name=mat['Name'];mats[i]=copy.deepcopy(diffuse);mats[i]['Name']=name
   mats[i]['TextureNames']=['hw_diffuse:0']+['']*7;mats[i]['CullMode']='Back'
   if n=='al_hands':body.restore_metal_detail(mats[i])
  if n=='al_head':
   # The native cosmetic companion recognizes only this named head atlas.
   for mat in mats:mat['TextureNames']=['hw_frontback_hair_v1:0']+['']*7
   head_header=copy.deepcopy(header);head_header['Name']='hw_frontback_hair_v1'
   headers.append(head_header)
  else:headers.append(copy.deepcopy(header))
  if n=='al_hands':
   metal_header=copy.deepcopy(header);metal_header['Name']='hw_metal';headers.append(metal_header)
   shutil.copy2(p.ROOT/'work/source-candidates/hyrule-warriors/002.png',dest/'hw_metal.png')
  (dest/'materials.json').write_text(json.dumps(mats,indent=2))
  (dest/'texture-headers.json').write_text(json.dumps(headers,indent=2))
  shutil.copy2(p.ROOT/'work/source-candidates/hyrule-warriors/000.png',dest/('hw_frontback_hair_v1.png' if n=='al_head' else 'hw_diffuse.png'))
  rawpath=dest/(n+'-raw.bmd')
  if rawpath.exists():rawpath.unlink()
  p.run([p.SUPERBMD,dest/(n+'.dae'),rawpath,'-x',dest/'texture-headers.json','-m',dest/'materials.json','-t','all','--degeneratetri','--onematpermesh'],'hw-animation-'+n+'-convert.log')
  assert rawpath.is_file(),'SuperBMD produced no fresh output: '+n
  old=(p.ROOT/'work/original'/(n+'.bmd')).read_bytes()
  final=restore_layout(old,rawpath.read_bytes());(OUT/(n+'.bmd')).write_bytes(final)
  info=p.inspect(final)
  if n=='al_face':
   stock_names=[t['name'] for t in p.inspect(old)['textures']]
   assert [t['name'] for t in info['textures']][:len(stock_names)]==stock_names,'Face texture animation indices shifted'
  dest_re=dest/'reimport';dest_re.mkdir(exist_ok=True)
  p.run([p.SUPERBMD,OUT/(n+'.bmd'),dest_re/(n+'.dae')],'hw-animation-'+n+'-reimport.log')
  reports[n]=info
 p.report('hw-animation-conversion',reports)
 dest=OUT/'reimport';dest.mkdir(exist_ok=True)
 if not RETAIN_BODY:p.run([p.SUPERBMD,OUT/'al.bmd',dest/'al.dae'],'hw-animation-body-reimport.log')

def validate():
 p.run([p.BLENDER,'-b','--factory-startup','--python-exit-code','1','--python',p.ROOT/'scripts/validate_hw.py','--',p.ROOT,'--animation'],'hw-animation-body-validation.log')
 p.run([p.BLENDER,'-b','--factory-startup','--python-exit-code','1','--python',p.ROOT/'scripts/validate_hw_components.py','--',p.ROOT],'hw-animation-component-validation.log')
 geometry=json.loads((p.ROOT/'reports/hw-animation-geometry-validation.json').read_text())
 components=json.loads((p.ROOT/'reports/hw-animation-components-validation.json').read_text())
 assert geometry['passed'] and components['passed']
 classification=json.loads((p.ROOT/'reports/hand-failure-classification.json').read_text())
 hands=json.loads((p.ROOT/'reports/hw-hand-refinement-fit.json').read_text())
 assert classification['candidate_pass'] and hands['passed'] and len(hands['poses'])==11
 idle=json.loads((p.ROOT/'reports/hw-animation-fit.json').read_text())['idle_hand_refinement']
 assert set(idle)=={'L','R'}
 for item in idle.values():
  assert item['max_fixed_region_shift']<1e-5 and item['collapsed_triangles']==0
  assert item['finger_edges']['max_edge_stretch']<=3.5 and item['finger_edges']['p95_edge_stretch']<=1.4
  assert item['phalanx_geometry']['passed']
  assert not item['articulation']['bone_scales_applied'] and not item['articulation']['digit_cross_section_scale_applied']
 for material,pose in hands['poses'].items():
  limits={'max_edge_stretch':4.3,'p95_edge_stretch':1.55} if 'al_handLC_m' in material else {'max_edge_stretch':3.5,'p95_edge_stretch':1.4}
  assert pose['finger_edge_limits']==limits
  assert all(pose['finger_edges'][k]<=v for k,v in limits.items())
  assert pose['phalanx_geometry']['passed']
  assert pose['max_wrist_shift']<1e-5
  articulation=pose['articulation']
  assert articulation['max_joint_chain_length_error']<.001 and articulation['max_skin_rotation_orthogonality_error']<.001
  assert articulation['max_skin_rotation_determinant_error']<.001
  assert not articulation['bone_scales_applied'] and not articulation['digit_cross_section_scale_applied']
 models={}
 for n in ('al',)+COMPONENTS:
  data=(OUT/(n+'.bmd')).read_bytes();original=(p.ROOT/'work/original'/(n+'.bmd')).read_bytes()
  for chunk in ('INF1','JNT1'):assert p.sections(data)[chunk]==p.sections(original)[chunk]
  models[n]=p.sha(data)
 # Existing armor color/material settings survive the body split exactly.
 baseline=p.sections((p.ROOT/'work/hw-prototype/al.bmd').read_bytes())
 actual=p.sections((OUT/'al.bmd').read_bytes())
 assert baseline['TEX1']==actual['TEX1'],'Body textures changed'
 old_mats=json.loads((p.ROOT/'work/hw-prototype/reimport/al_materials.json').read_text())
 new_mats=json.loads((OUT/'reimport/al_materials.json').read_text())
 changed=[]
 for a,b in zip(old_mats,new_mats):
  assert a['Name']==b['Name']
  if a!=b:changed.append(a['Name'])
 assert set(changed)=={'al_handLA_m','al_handRA_m'},changed
 for mat in new_mats:
  if mat['Name'] in changed:
   assert mat['TextureNames'][:2]==['hw_diffuse:0','hw_metal:0']
   assert all(abs(mat['KonstColors'][1][c]-body.METAL_GAIN[c])<=1/255+1e-6 for c in ('R','G','B','A'))
 p.report('hw-animation-validation',{'passed':True,'models':models,'geometry':geometry,'components':components,'hand_quality':hands,'idle_hand_refinement':idle,'classification':{'hand_triangles_in_face':classification['candidate_hand_triangles_routed_to_face']},'original_INF1_JNT1_exact':True,'accepted_body_TEX1_exact':True,'changed_body_materials_only':changed,'existing_armor_materials_exact':True,'runtime_visual_validation':'pending'})

def build():
 validation=json.loads((p.ROOT/'reports/hw-animation-validation.json').read_text());assert validation['passed']
 manifest={'id':'local.mitch.tp_link_hw_animation','name':'Fierce Deity HW - Animation Test','version':'0.2.7','author':'Mitch','description':'Item-get wrist correction: rigid cuff and glove-root skinning with a concealed glove liner. Accepted grips, expressions, colors, textures, hair, cap and gameplay preserved; Hero Clothes model.'}
 entries={'mod.json':json.dumps(manifest,indent=2).encode()}
 for n,sha in validation['models'].items():
  data=(OUT/(n+'.bmd')).read_bytes();assert p.sha(data)==sha
  entries['overlay/res/Object/Kmdl/archive/bmwr/'+n+'.bmd']=data
 face=json.loads((p.ROOT/'reports/face-restraint-fit.json').read_text());assert face['passed'] and face['selected_animation_count']==38
 for item in face['overlays']:
  n=item['overlay_path'];assert n.startswith('overlay/res/Object/AlAnm/archive/bcks/') and n not in entries
  data=(p.ROOT/'work/face-restraint/overlays'/n).read_bytes();assert p.sha(data)==item['sha256'] and len(data)<=0xC00
  entries[n]=data
 path=p.ROOT/'dist/tp-link-hw-animation.dusk'
 with ZipFile(path,'w',ZIP_DEFLATED) as z:
  for n,data in entries.items():
   info=ZipInfo(n,(2026,11,1,0,0,0));info.compress_type=ZIP_DEFLATED;z.writestr(info,data)
 with ZipFile(path) as z:assert z.testzip() is None and set(z.namelist())==set(entries)
 p.report('bundle-hw-animation',{'path':str(path),'sha256':p.sha(path.read_bytes()),'entries':list(entries),'runtime_visual_validation':'pending'})
 print(path)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('step',choices=('prepare','fit','convert','validate','build'))
 parser.add_argument('--hands-only',action='store_true',help='Fit/convert body hands and al_hands while retaining existing head/face assets.')
 parser.add_argument('--retain-face',action='store_true',help='Reuse existing face scene/BMD while rebuilding body, hands and cap; expressions are separate BCK overlays.')
 parser.add_argument('--retain-body',action='store_true',help='Reuse accepted body scene/BMD and raw source sidecars for component-only changes.')
 parser.add_argument('--head-only',action='store_true',help='Fit/convert only head; retain body, face and hand assets.')
 args=parser.parse_args();HEAD_ONLY=args.head_only;HANDS_ONLY=args.hands_only;RETAIN_FACE=args.retain_face or HEAD_ONLY;RETAIN_BODY=args.retain_body or HEAD_ONLY
 globals()[args.step]()
