"""Asset-only 2048 texture replacements for the frozen v0.2.10 character."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from io import BytesIO
import json,hashlib,shutil
from PIL import Image,ImageStat,ImageChops
import xxhash
import pipeline as p
R=p.ROOT;W=R/'work/texture-pass-2048';O=R/'reports/texture-pass-2048'
BASE_SHA='a7d11d50e20df9984f96af2e3d89c8d18ca28ce28be94ba440ffa6ba678a6831'
NAMES={'hw_diffuse','hw_frontback_hair_v1','hw_metal'}
def sha(d):return hashlib.sha256(d).hexdigest()
def upscale_repeat(im):
 # Lanczos samples periodic neighbours, preserving the atlas Repeat convention.
 tile=Image.new('RGBA',(3072,3072))
 for y in range(3):
  for x in range(3):tile.paste(im,(x*1024,y*1024))
 return tile.resize((6144,6144),Image.Resampling.LANCZOS).crop((2048,2048,4096,4096))
def main():
 W.mkdir(exist_ok=True);O.mkdir(exist_ok=True);(W/'textures').mkdir(exist_ok=True)
 baseline=R/'dist/tp-link-hw-animation-dark-textures.dusk';data=baseline.read_bytes();assert sha(data)==BASE_SHA
 frozen=W/'v0210-baseline.dusk'
 if not frozen.exists():frozen.write_bytes(data)
 assert sha(frozen.read_bytes())==BASE_SHA
 with ZipFile(BytesIO(data))as z:entries={n:z.read(n)for n in z.namelist()}
 original=dict(entries);textures={};uses=[]
 for path,modelbytes in list(entries.items()):
  if not path.endswith('.bmd'):continue
  part=Path(path).stem;model=p.J3DFile(BytesIO(modelbytes))
  for name,t in zip(model.tex1.texture_names,model.tex1.textures):
   if name not in NAMES:continue
   assert (t.width,t.height,t.image_format.value,t.mipmap_count)==(1024,1024,14,1)
   source=t.image_data.getvalue();assert len(source)==524288;key=xxhash.xxh64(source,seed=0).hexdigest()
   filename=f'tex1_1024x1024_{key}_14.png';old=t.render().convert('RGBA')
   if key not in textures:
    new=upscale_repeat(old);assert new.size==(2048,2048) and new.getextrema()[3]==(255,255)
    out=W/'textures'/filename;new.save(out);encoded=out.read_bytes();entries['textures/'+filename]=encoded
    reduced=new.resize((1024,1024),Image.Resampling.BOX);delta=ImageChops.difference(old.convert('RGB'),reduced.convert('RGB'));stats=ImageStat.Stat(delta)
    textures[key]={'file':'textures/'+filename,'source_size':[1024,1024],'replacement_size':[2048,2048],'source_gx_format':14,'source_xxh64':key,'source_encoded_sha256':sha(source),'png_sha256':sha(encoded),'png_bytes':len(encoded),'source_rgba_sha256':sha(old.tobytes()),'downsample_mean_absolute_rgb_error':stats.mean,'downsample_max_channel_error':max(v[1]for v in delta.getextrema()),'rgba8_base_gpu_bytes':2048*2048*4}
   else:new=Image.open(W/'textures'/filename).convert('RGBA')
   old.save(O/(part+'-'+name+'-old.png'));new.save(O/(part+'-'+name+'-new.png'));uses.append({'model':part,'texture':name,'source_hash':key})
 assert len(textures)==2 and len(uses)==6
 mod=json.loads(entries['mod.json']);mod.update(version='0.2.11',description='2K resolution comparison of v0.2.10 darker clean materials. Exact original model/animation overlays plus two hash-specific 2048 PNG replacements. Lanczos upscale of existing art; palette and cap/waist fixes retained.');entries['mod.json']=json.dumps(mod,indent=2).encode()
 output=R/'dist/tp-link-hw-animation-2k.dusk'
 with ZipFile(output,'w',ZIP_DEFLATED)as z:
  for name,payload in entries.items():
   zi=ZipInfo(name,(2026,11,1,0,0,0));zi.compress_type=ZIP_DEFLATED;z.writestr(zi,payload)
 with ZipFile(output)as z:
  assert len(z.namelist())==45 and z.testzip()is None
  for name,payload in original.items():
   if name!='mod.json':assert z.read(name)==payload,name
 (R/'dist/tp-link-hw-animation-1k.dusk').write_bytes(data)
 # The canonical filename is changed only in dist, never a live test profile.
 shutil.copy2(output,R/'dist/tp-link-hw-animation.dusk')
 report={'passed':True,'version':'0.2.11','baseline_version':'0.2.10','baseline_sha256':BASE_SHA,'method':'Pillow Lanczos 2x resize with periodic sampling of actual v0210 decoded embedded textures; no repaint or sharpening','art_limit':'Upscale preserves existing painted information; no newly authored 2K detail or neural detail synthesis','all_42_asset_overlays_byte_exact':True,'all_38_facial_BCKs_byte_exact':True,'all_four_BMDs_byte_exact':True,'texture_replacements':textures,'texture_uses':uses,'unique_png_textures':2,'rgba8_base_storage_bytes_total':sum(t['rgba8_base_gpu_bytes']for t in textures.values()),'runtime_memory_limit':'Raw base-image storage estimate only; not measured process/GPU residency or frame rate','source_key_width_is_1024_but_png_width_is_2048':True,'wildcards_used':False,'mipmaps':1,'source_wrap':'Repeat; periodic resize','dependencies':{'Pillow':'12.0.0','xxhash':'3.6.0'},'bundle':{'path':str(output),'sha256':sha(output.read_bytes()),'bytes':output.stat().st_size},'baseline_bundle_bytes':len(data),'runtime_startup':'pending','runtime_2048_upload_visual_acceptance':'pending user in-game comparison'}
 (W/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8');(O/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8');(O/'comparison-labels.json').write_text(json.dumps({'old':'1024 / v0.2.10','new':'2048 / v0.2.11'}),encoding='utf-8')
 (O/'preview-inputs.json').write_text(json.dumps({'images':'Left: actual decoded 1024 BMD atlases. Right: actual 2048 PNG replacement files from the 2K bundle; model BMDs unchanged.','resolution_only':True}),encoding='utf-8')
 print('TWO_K_ASSET_BUNDLE_PASSED',report['bundle'],flush=True)
if __name__=='__main__':main()
