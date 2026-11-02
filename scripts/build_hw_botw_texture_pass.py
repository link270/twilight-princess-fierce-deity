"""Integrate an authored composite palette, then split it across existing TEV maps."""
from pathlib import Path
import json,hashlib,shutil
from PIL import Image,ImageChops,ImageStat
from build_hw_texture_pass import main as build
R=Path(__file__).resolve().parents[1];W=R/'work/texture-pass-botw-1024';S=R/'work/source-candidates/hyrule-warriors';O=R/'reports/texture-pass-botw-1024';P=R/'work/texture-pass-1024'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 O.mkdir(exist_ok=True)
 allowed=Image.open(P/'allowed-mask.png').convert('L');protected=Image.open(P/'protected-mask.png').convert('L');metal=Image.open(W/'metal-use-mask.png').convert('L');nonmetal=Image.open(W/'diffuse-only-mask.png').convert('L')
 for name,im in [('allowed-mask',allowed),('protected-mask',protected),('000-allowed-mask',allowed),('002-allowed-mask',allowed)]:im.save(W/(name+'.png'))
 d=Image.open(S/'000.png').convert('RGB');m=Image.open(S/'002.png').convert('RGB');raw=Image.open(W/'generated-composite.png').convert('RGB');target=raw.resize((1024,1024),Image.Resampling.LANCZOS)
 nd=d.copy();nm=m.copy();dp=d.load();mp=m.load();tp=target.load();ap=allowed.load();met=metal.load();non=nonmetal.load();od=nd.load();om=nm.load();gains=(.60,.68,.78);errors=[]
 # Generated target is the final encoded composite. Preserve source contribution
 # ratios where possible; for shared diffuse-only UVs, put the target into D.
 # This is shader inversion, not a procedural color grade or repaint.
 for y in range(1024):
  for x in range(1024):
   if ap[x,y]!=255:continue
   tv=tp[x,y]
   if not met[x,y] or non[x,y]:od[x,y]=tv;om[x,y]=(0,0,0)
   else:
    dv=[];mv=[]
    for dd,mm,tt,g in zip(dp[x,y],mp[x,y],tv,gains):
     total=dd+g*mm;fraction=dd/total if total else 1.;new_m=max(0,min(255,round(tt*(1-fraction)/g)));new_d=max(0,min(255,round(tt-g*new_m)));dv.append(new_d);mv.append(new_m)
    od[x,y]=tuple(dv);om[x,y]=tuple(mv)
   actual=tuple(min(255,dd+g*mm)for dd,g,mm in zip(od[x,y],gains,om[x,y])) if met[x,y]else od[x,y]
   errors.append(max(abs(aa-tt)for aa,tt in zip(actual,tv)))
 nd.convert('RGBA').save(W/'000.png');nm.convert('RGBA').save(W/'002.png')
 pm=Image.merge('RGB',(protected,protected,protected));assert ImageChops.multiply(ImageChops.difference(nd,d),pm).getbbox()is None;assert ImageChops.multiply(ImageChops.difference(nm,m),pm).getbbox()is None;assert max(errors)<=.51
 manifest={'size':[1024,1024],'tool':'built-in image_gen','purpose':'BOTW palette correction with TP painted materials; preserve accepted geometry and protected identity','generated_input':{'path':'generated-composite.png','sha256':sha(W/'generated-composite.png'),'returned_size':raw.size},'shader_inversion':{'gains':gains,'method':'target composite split by old diffuse/additive ratio, capped at byte range; diffuse-only/shared UVs use target D and zero M','max_uncompressed_composite_error_bytes':max(errors)},'source_files':{n:{'sha256':sha(S/n)}for n in ['000.png','002.png']},'derivatives':{n:{'sha256':sha(W/n),'protected_raw_texels_exact':True,'allowed_texels':round(ImageStat.Stat(allowed).sum[0]/255)}for n in ['000.png','002.png']}}
 (W/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
 # Keep v028 frozen, and do not touch an active test profile.
 previous=R/'dist/tp-link-hw-animation-before-botw-textures.dusk'
 if not previous.exists():
  assert sha(R/'dist/tp-link-hw-animation.dusk')=='cd55d119fcdad48e4b2899018f8e761ce6fe4d9734371ca925fc759e4b4b7c6f';shutil.copy2(R/'dist/tp-link-hw-animation.dusk',previous)
 assert sha(previous)=='cd55d119fcdad48e4b2899018f8e761ce6fe4d9734371ca925fc759e4b4b7c6f'
 build(work=W,report_dir=O,version='0.2.9',output=R/'dist/tp-link-hw-animation-botw-textures.dusk',description='BOTW-inspired palette with TP painted materials: pale ice-blue cloth, calm gray armor, muted old gold, taupe leather, blue-charcoal fabric and localized wear. Texture-only revision; accepted v027 geometry and all animation data preserved.')
 # The requested comparison is against the prior delivered v028 cleanup.
 for f in (R/'reports/texture-pass-1024').glob('*-new.png'):shutil.copy2(f,O/(f.name[:-8]+'-old.png'))
 (O/'comparison-labels.json').write_text(json.dumps({'old':'PREVIOUS / v0.2.8','new':'BOTW PALETTE / v0.2.9'}),encoding='utf-8')
 shutil.copy2(R/'dist/tp-link-hw-animation-botw-textures.dusk',R/'dist/tp-link-hw-animation.dusk')
 report_path=O/'validation.json';report=json.loads(report_path.read_text());report['candidate_bundle']=dict(report['bundle']);report['bundle']['path']=str(R/'dist/tp-link-hw-animation.dusk');report['comparison_left']='v0.2.8';report['comparison_right']='v0.2.9';report['runtime_startup_validation']='pending; close active game and use launcher for review';report_path.write_text(json.dumps(report,indent=2),encoding='utf-8')
 print('BOTW_PALETTE_CANDIDATE_PASSED',manifest['shader_inversion'])
if __name__=='__main__':main()
