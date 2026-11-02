"""Patch only approved CMPR image blocks in the accepted v027 animation bundle."""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import copy,json,hashlib
from PIL import Image,ImageChops
import pipeline as p
R=p.ROOT;W=R/'work/texture-pass-1024';B=R/'work/hw-texture-v027-baseline';O=R/'reports/texture-pass-1024'
ATLAS={'hw_diffuse':'000.png','hw_frontback_hair_v1':'000.png','hw_metal':'002.png'}
def sha(d):return hashlib.sha256(d).hexdigest()
def offsets(mask):
 assert mask.size==(1024,1024);px=mask.load();out=[]
 for y in range(0,1024,4):
  for x in range(0,1024,4):
   if all(px[x+i,y+j]==255 for j in range(4)for i in range(4)):
    out.append(((y//8)*128+x//8)*32+((y%8)//4*2+(x%8)//4)*8)
 return out

def main(*,work=W,report_dir=O,version='0.2.8',output=None,description=None):
 W=Path(work);O=Path(report_dir)
 O.mkdir(exist_ok=True);(W/'models').mkdir(exist_ok=True)
 manifest=json.loads((W/'manifest.json').read_text());assert manifest['size']==[1024,1024]
 protected=Image.open(W/'protected-mask.png').convert('L');pm=Image.merge('RGB',(protected,protected,protected));encoded={};allowed={n:offsets(Image.open(W/(Path(n).stem+'-allowed-mask.png')).convert('L'))for n in ('000.png','002.png')}
 with ZipFile(B/'tp-link-hw-animation.dusk')as z:entries={n:z.read(n)for n in z.namelist()}
 assert sha((B/'tp-link-hw-animation.dusk').read_bytes())=='a0f9c7596c81ca7d10c798ada65dbb5d685e299d505447f1d977467f38b9bbeb'
 report={'passed':True,'version':version,'baseline_bundle_sha256':sha((B/'tp-link-hw-animation.dusk').read_bytes()),'size':[1024,1024],'tool':'built-in image_gen','models':{},'source_provenance':manifest,'changed_model_sections_only':['TEX1'],'all_facial_BCKs_byte_exact':True,'all_geometry_UVs_weights_joints_animations_materials_byte_exact':True}
 for modelname in ('al','al_head','al_face','al_hands'):
  path='overlay/res/Object/Kmdl/archive/bmwr/'+modelname+'.bmd';old=entries[path];model=p.J3DFile(BytesIO(old));chunks=p.sections(old);texchunk=bytearray(chunks['TEX1']);images={}
  for index,(name,tex)in enumerate(zip(model.tex1.texture_names,model.tex1.textures)):
   if name not in ATLAS:continue
   source=ATLAS[name];assert tex.width==tex.height==1024 and tex.image_format.name=='CMPR' and tex.mipmap_count==1
   old_bytes=tex.image_data.getvalue();assert len(old_bytes)==524288
   if source not in encoded:
    print('Encoding',source,flush=True);candidate=copy.deepcopy(tex);candidate.replace_image(Image.open(W/source).convert('RGBA'));encoded[source]=candidate.image_data.getvalue();assert len(encoded[source])==len(old_bytes)
   new_bytes=bytearray(old_bytes)
   for at in allowed[source]:new_bytes[at:at+8]=encoded[source][at:at+8]
   start=tex.header_offset+tex.image_data_offset;texchunk[start:start+len(new_bytes)]=new_bytes
   before=tex.render().convert('RGBA');before.save(O/(modelname+'-'+name+'-old.png'))
   assert len(new_bytes)==len(old_bytes)
   images[name]={'source':source,'original_encoded_sha256':sha(old_bytes),'candidate_encoded_sha256':sha(new_bytes),'approved_4x4_blocks':len(allowed[source]),'total_4x4_blocks':65536,'protected_blocks_preserved':True,'bytes':len(new_bytes)}
  chunks['TEX1']=bytes(texchunk);new=p.assemble(old,chunks);entries[path]=new;(W/'models'/(modelname+'.bmd')).write_bytes(new)
  for section,data in p.sections(old).items():
   if section!='TEX1':assert p.sections(new)[section]==data,(modelname,section)
  decoded=p.J3DFile(BytesIO(new));assert p.inspect(old)['textures']==p.inspect(new)['textures']
  for index,(name,texture)in enumerate(zip(decoded.tex1.texture_names,decoded.tex1.textures)):
   if name not in ATLAS:assert texture.image_data.getvalue()==model.tex1.textures[index].image_data.getvalue();continue
   before=model.tex1.textures[index].render().convert('RGB');after=texture.render().convert('RGB');after.save(O/(modelname+'-'+name+'-new.png'))
   assert ImageChops.multiply(ImageChops.difference(before,after),pm).getbbox() is None,(modelname,name,'protected decoded pixels changed')
   images[name]['protected_decoded_identity_skin_hair_exact']=True
  report['models'][modelname]={'baseline_sha256':sha(old),'sha256':sha(new),'bytes':len(new),'textures':images,'non_TEX1_sections_exact':True}
 mod=json.loads(entries['mod.json']);mod.update(version=version,description=description or '1024 material repaint: cooler clean silver, pale cloth, quieter navy/leather detail and localized wear. Accepted v027 geometry, UVs, wrists, hands, face identity and all animations preserved.');entries['mod.json']=json.dumps(mod,indent=2).encode()
 output=Path(output) if output else R/'dist/tp-link-hw-animation.dusk'
 with ZipFile(output,'w',ZIP_DEFLATED)as z:
  for name,data in entries.items():
   zi=ZipInfo(name,(2026,11,1,0,0,0));zi.compress_type=ZIP_DEFLATED;z.writestr(zi,data)
 with ZipFile(output)as z:assert z.testzip()is None and len(z.namelist())==43
 (R/'dist/tp-link-hw-animation-before-textures.dusk').write_bytes((B/'tp-link-hw-animation.dusk').read_bytes())
 report['bundle']={'path':str(output),'sha256':sha(output.read_bytes()),'bytes':output.stat().st_size};report['runtime_visual_validation']='pending';(O/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('TEXTURE_ONLY_BUNDLE_PASSED',report['bundle'],flush=True)
if __name__=='__main__':main()
