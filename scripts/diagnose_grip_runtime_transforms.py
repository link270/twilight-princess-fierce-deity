import sys,struct,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'));from refine_hw_face import source_files,evaluate
_,files=source_files();result={};out=ROOT/'work/grip-runtime';out.mkdir(exist_ok=True)
for name in ('waits','waitb','cuttp','cuttpwfb','cuttpwlr','cuttb','cutl','cutr','cuta','swaitha','switha','cutdt'):
 key='archive/bcks/'+name+'.bck'
 if key not in files:continue
 d=files[key];(out/(name+'.bck')).write_bytes(d);h=struct.unpack_from('>BBHHHHHIIII',d,40);attribute,shift,duration,joints,ns,nr,nt,table,scales,rots,trans=h;ch=d[32:];samples=[]
 for f in (0,6,min(12,duration),duration):
  v=[]
  for axis in range(3):
   av=[]
   for kind in range(3):
    count,index,tan=struct.unpack_from('>HHH',ch,table+10*54+axis*18+kind*6);length=1 if count==1 else count*(3+tan);typ,size,start=('h',2,rots) if kind==1 else ('f',4,scales if kind==0 else trans);track={'count':count,'tangent':tan,'values':list(struct.unpack_from('>'+typ*length,ch,start+index*size)) if length else []};value=evaluate(track,f,1 if kind==0 else 0);av.append(value*2**shift*180/32768 if kind==1 else value)
   v.append(av)
  samples.append({'frame':f,'scale':[a[0] for a in v],'rotation_degrees':[a[1] for a in v],'translation':[a[2] for a in v]})
 result[name]={'duration':duration,'joint10_weaponL':samples}
print(json.dumps(result,indent=2));(ROOT/'reports/grip-runtime-weapon-tracks.json').write_text(json.dumps(result,indent=2))
