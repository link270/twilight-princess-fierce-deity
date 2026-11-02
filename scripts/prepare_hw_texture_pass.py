"""Integrate generated repaint art through source UV/identity protection masks."""
from pathlib import Path
import json,hashlib,math
from PIL import Image,ImageDraw,ImageChops,ImageFilter,ImageStat
from hw_parts import component
R=Path(__file__).resolve().parents[1];W=R/'work/texture-pass-1024';S=R/'work/source-candidates/hyrule-warriors';N=1024

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def coverage(image):return int(ImageStat.Stat(image).sum[0]/255)
def polygon(draw,uvs):
 points=[(u*N-.5,(1-v)*N-.5)for u,v in uvs];xs=[p[0]for p in points];ys=[p[1]for p in points]
 for dx in range(math.ceil(-max(xs)/N),math.floor((N-min(xs))/N)+1):
  for dy in range(math.ceil(-max(ys)/N),math.floor((N-min(ys))/N)+1):draw.polygon([(x+dx*N,y+dy*N)for x,y in points],fill=255)

def main():
 W.mkdir(exist_ok=True);allowed=Image.new('L',(N,N));protected=Image.new('L',(N,N));ad,pd=ImageDraw.Draw(allowed),ImageDraw.Draw(protected)
 seed=json.loads((R/'work/hw-animation/animation-seed.json').read_text())
 for mesh in seed:
  for face,uvs in zip(mesh['faces'],mesh['uvs']):
   part=component(mesh['mesh'],face,mesh['weights'])
   polygon(ad if part is None or (part=='head' and mesh['mesh']=='sm_7')else pd,uvs)
 # Preserve the complete identity/hair blocks even where triangle coverage has gutters.
 for box in [(0,0,392,257),(0,207,512,391),(384,0,513,255),(177,518,239,584),(633,738,702,805),(317,631,371,699),(414,634,464,695),(0,779,116,889),(760,0,1023,133)]:pd.rectangle(box,fill=255)
 source=Image.open(S/'000.png').convert('RGB');pix=source.load();skin=Image.new('L',(N,N));sp=skin.load()
 for y in range(145):
  for x in range(760,N):
   r,g,b=pix[x,y]
   if r>70 and r>g*1.13 and r>b*1.25:sp[x,y]=255
 protected=ImageChops.lighter(protected,skin.filter(ImageFilter.MaxFilter(7)))
 # Conservatively lock high-contrast construction lines from the originals.
 analysis=Image.open(S/'002.png').convert('L').filter(ImageFilter.GaussianBlur(1.1))
 edge=ImageChops.lighter(ImageChops.difference(ImageChops.offset(analysis,1,0),ImageChops.offset(analysis,-1,0)),ImageChops.difference(ImageChops.offset(analysis,0,1),ImageChops.offset(analysis,0,-1)))
 edge=edge.point(lambda v:255 if v>62 else 0).filter(ImageFilter.MaxFilter(3))
 protected=ImageChops.lighter(protected,edge)
 allowed=ImageChops.subtract(allowed.filter(ImageFilter.MinFilter(5)),protected.filter(ImageFilter.MaxFilter(3)))
 allowed=allowed.point(lambda v:255 if v==255 else 0);allowed.save(W/'allowed-mask.png');protected.save(W/'protected-mask.png')
 report={'size':[N,N],'tool':'built-in image_gen','purpose':'UV-safe integration of generated material repaint; no geometry/shader changes','allowed_texels':coverage(allowed),'protected_texels':coverage(protected),'source_files':{},'derivatives':{}}
 for name,gen,strength in [('000.png','generated-diffuse.png',.85),('002.png','generated-metal.png',.85)]:
  old=Image.open(S/name).convert('RGB');new=Image.open(W/gen).convert('RGB');original_size=new.size;new=new.resize((N,N),Image.Resampling.LANCZOS)
  local=allowed.copy()
  if name=='000.png':
   # Integrate only the requested navy correction from the second art pass;
   # all other generated repaint regions remain the selected first candidate.
   refinement=Image.open(W/'generated-diffuse-navy-refinement.png').convert('RGB').resize((N,N),Image.Resampling.LANCZOS)
   navy=Image.new('L',(N,N));np=navy.load();sp=old.load()
   for y in range(N):
    for x in range(N):
     rr,gg,bb=sp[x,y]
     if 15<bb<125 and bb>rr*1.3 and bb>gg*1.08 and rr<70:np[x,y]=255
   navy=ImageChops.multiply(navy,allowed);new=Image.composite(refinement,new,navy);navy.save(W/'navy-refinement-mask.png')
   report['navy_refinement']={'input':'generated-diffuse-navy-refinement.png','sha256':sha(W/'generated-diffuse-navy-refinement.png'),'mask_texels':coverage(navy),'other_generated_regions_from_first_candidate':True}

  if name=='002.png':
   # The repaint of the additive map is limited to its existing metal/color contribution.
   metal=Image.new('L',(N,N));mp=metal.load();op=old.load()
   for y in range(N):
    for x in range(N):
     rr,gg,bb=op[x,y]
     if max(rr,gg,bb)>40 and not (gg>rr*1.35 and bb>rr*1.25):mp[x,y]=255
   local=ImageChops.multiply(local,metal)
  local.save(W/(Path(name).stem+'-allowed-mask.png'));alpha=local.point(lambda v:round(v*strength));result=Image.composite(new,old,alpha).convert('RGBA');result.save(W/name)
  # Protected raw texels remain exact; encoded block protection is checked separately.
  diff=ImageChops.difference(result.convert('RGB'),old);protected_diff=ImageChops.multiply(diff,Image.merge('RGB',(protected,protected,protected)));assert protected_diff.getbbox() is None
  report['source_files'][name]={'sha256':sha(S/name),'bytes':(S/name).stat().st_size}
  report['derivatives'][name]={'sha256':sha(W/name),'generated_input':gen,'generated_sha256':sha(W/gen),'generated_size':original_size,'resampled_size':[N,N],'art_blend_strength':strength,'allowed_texels':coverage(local),'protected_raw_texels_exact':True}
 (W/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('TEXTURE_DERIVATIVES_PREPARED',json.dumps(report))
if __name__=='__main__':main()
