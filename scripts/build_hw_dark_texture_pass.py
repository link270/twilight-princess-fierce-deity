"""Integrate an authored composite palette, then split it across existing TEV maps."""
from pathlib import Path
import json,hashlib,shutil
from collections import deque
from PIL import Image,ImageChops,ImageStat,ImageFilter,ImageDraw
from build_hw_texture_pass import main as build
from prepare_hw_texture_pass import polygon
R=Path(__file__).resolve().parents[1];W=R/'work/texture-pass-dark-1024';S=R/'work/source-candidates/hyrule-warriors';O=R/'reports/texture-pass-dark-1024';P=R/'work/texture-pass-1024'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 O.mkdir(exist_ok=True)
 allowed=Image.open(P/'allowed-mask.png').convert('L');protected=Image.open(P/'protected-mask.png').convert('L');metal=Image.open(W/'metal-use-mask.png').convert('L');nonmetal=Image.open(W/'diffuse-only-mask.png').convert('L')
 # Include the static 284-triangle front band stored in body al_ear_m as
 # well as the 536-triangle animated cap in al_head. Both sample this cloth.
 cap=Image.new('L',(1024,1024));cap_draw=ImageDraw.Draw(cap);band_triangles=0
 for surface in json.loads((R/'work/texture-pass-botw-1024/surface-uvs.json').read_text()):
  for tri in surface['uvs']:
   iscap=surface['part']=='al_head' and surface['material']=='al_cap_m'
   if surface['part']=='al' and surface['material']=='al_ear_m' and all(.50<(u%1)<.84 and ((-v)%1)<.34 for u,v in tri):iscap=True;band_triangles+=1
   if iscap:polygon(cap_draw,tri)
 assert band_triangles==284;cap.save(W/'cap-and-band-coverage.png')
 # The waist/crotch plates and tunic share al_lowbody_m. Include their
 # complete UV boundary too; an eroded old-color strip is visible against new cloth.
 lowbody=Image.new('L',(1024,1024));ld=ImageDraw.Draw(lowbody)
 for surface in json.loads((R/'work/texture-pass-botw-1024/surface-uvs.json').read_text()):
  if surface['part']=='al' and surface['material']=='al_lowbody_m':
   for tri in surface['uvs']:polygon(ld,tri)
 # Limit the expanded boundary rule to the two waist-plate atlas islands
 # and skirt panels; do not relax protected boundaries on the shared abdomen.
 waist_roi=Image.new('L',(1024,1024));wr=ImageDraw.Draw(waist_roi)
 for box in [(0,380,512,590),(0,840,740,990)]:wr.rectangle(box,fill=255)
 lowbody=ImageChops.multiply(lowbody,waist_roi)
 lowbody.save(W/'lowbody-coverage.png')
 region=ImageChops.lighter(cap,lowbody)
 pad=ImageChops.lighter(cap.filter(ImageFilter.MaxFilter(17)),lowbody.filter(ImageFilter.MaxFilter(9)))
 # The previous eroded mask left old-color 4x4 blocks across the cap's rim.
 # Permit the entire cap plus eight texels of gutter, preserving identity islands.
 protected=ImageChops.subtract(protected,pad)
 identity=Image.new('L',(1024,1024));ids=ImageDraw.Draw(identity)
 for box in [(0,0,392,257),(0,207,512,391),(384,0,513,255),(177,518,239,584),(633,738,702,805),(317,631,371,699),(414,634,464,695),(0,779,116,889),(760,0,1023,133)]:ids.rectangle(box,fill=255)
 protected=ImageChops.lighter(protected,identity.filter(ImageFilter.MaxFilter(3)))
 allowed=ImageChops.subtract(ImageChops.lighter(allowed,pad),protected)
 for name,im in [('allowed-mask',allowed),('protected-mask',protected),('000-allowed-mask',allowed),('002-allowed-mask',allowed)]:im.save(W/(name+'.png'))
 d=Image.open(S/'000.png').convert('RGB');m=Image.open(S/'002.png').convert('RGB');raw=Image.open(W/'generated-composite.png').convert('RGB');art=raw.resize((1024,1024),Image.Resampling.LANCZOS)
 base=Image.open(R/'work/texture-pass-botw-1024/generated-composite.png').convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS)
 # Select restrained amounts of the generated edit. The lighter cleaner art
 # remains beneath it; cloth receives less of the darker detail candidate.
 target=Image.blend(base,art,.65);cloth=cap.copy();cd=ImageDraw.Draw(cloth)
 for box in [(0,440,110,779),(0,845,739,985)]:cd.rectangle(box,fill=255)
 target=Image.composite(Image.blend(base,art,.40),target,cloth)
 # UV-safe edge dilation: duplicate nearest interior cap texels across the
 # eroded rim and gutter. Never invent paint or change geometry/UV coordinates.
 interior=cap.filter(ImageFilter.MinFilter(5));ip=interior.load();pp=pad.load();tp=target.load();queue=deque();nearest={}
 for y in range(1024):
  for x in range(1024):
   if ip[x,y]:nearest[(x,y)]=(x,y);queue.append((x,y))
 while queue:
  x,y=queue.popleft()
  for xx,yy in [(x-1,y),(x+1,y),(x,y-1),(x,y+1),(x-1,y-1),(x+1,y+1),(x-1,y+1),(x+1,y-1)]:
   if 0<=xx<1024 and 0<=yy<1024 and pp[xx,yy] and (xx,yy)not in nearest:nearest[(xx,yy)]=nearest[(x,y)];queue.append((xx,yy))
 for (x,y),(xx,yy)in nearest.items():
  if not ip[x,y]:tp[x,y]=tp[xx,yy]
 target.save(W/'selected-composite.png')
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
 manifest={'size':[1024,1024],'tool':'built-in image_gen','purpose':'Darker clean materials and restrained armor/boot detail; cap UV edge padding; geometry unchanged','selected_art_blends':{'cloth':.40,'other_editable_materials':.65},'cap_padding_texels':8,'cap_edge_interior_erosion_texels':2,'cap_includes_body_front_band_triangles':284,'waist_tunic_boundary_padding_texels':4,'generated_input':{'path':'generated-composite.png','sha256':sha(W/'generated-composite.png'),'returned_size':raw.size},'shader_inversion':{'gains':gains,'method':'target composite split by old diffuse/additive ratio, capped at byte range; diffuse-only/shared UVs use target D and zero M','max_uncompressed_composite_error_bytes':max(errors)},'source_files':{n:{'sha256':sha(S/n)}for n in ['000.png','002.png']},'derivatives':{n:{'sha256':sha(W/n),'protected_raw_texels_exact':True,'allowed_texels':round(ImageStat.Stat(allowed).sum[0]/255)}for n in ['000.png','002.png']}}
 (W/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')

 assert sha(R/'dist/tp-link-hw-animation-before-dark-textures.dusk')=='f7c2554fd7e8db308df28e7f2c21767d7c35511b07cf11ad795640fc9e4df83f'
 build(work=W,report_dir=O,version='0.2.10',output=R/'dist/tp-link-hw-animation-dark-textures.dusk',description='Darker palette with cleaner TP painted surfaces, restrained extra armor and boot detail, and UV-padded cap edge. Accepted v027 geometry and all animation data preserved.')
 # Compare against the lighter v029 textures.
 for f in (R/'reports/texture-pass-botw-1024').glob('*-new.png'):shutil.copy2(f,O/(f.name[:-8]+'-old.png'))
 (O/'comparison-labels.json').write_text(json.dumps({'old':'LIGHTER / v0.2.9','new':'DARKER DETAIL / v0.2.10'}),encoding='utf-8')
 report_path=O/'validation.json';report=json.loads(report_path.read_text());report['candidate_bundle']=dict(report['bundle']);report['bundle']['path']=str(R/'dist/tp-link-hw-animation.dusk');report['comparison_left']='v0.2.9';report['comparison_right']='v0.2.10';report['runtime_startup_validation']='pending; close active game and use launcher for review';report_path.write_text(json.dumps(report,indent=2),encoding='utf-8')
 shutil.copy2(R/'dist/tp-link-hw-animation-dark-textures.dusk',R/'dist/tp-link-hw-animation.dusk')
 print('DARK_DETAIL_CANDIDATE_PASSED',manifest['shader_inversion'])
if __name__=='__main__':main()
