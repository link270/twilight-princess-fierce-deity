"""Shared native BCK body pose fixture for matched material previews."""
import bpy,sys,json,struct,math,xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Matrix,Vector,Euler
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from refine_hw_face import evaluate
NS={'c':'http://www.collada.org/2005/11/COLLADASchema'}
xml=ET.parse(ROOT/'work/stock-dae/al.dae').getroot();rest={}
for skin in xml.findall('.//c:skin',NS):
 nr=skin.find("c:joints/c:input[@semantic='JOINT']",NS).get('source')[1:];mr=skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']",NS).get('source')[1:];bn=skin.find(f"c:source[@id='{nr}']/c:Name_array",NS).text.split();v=list(map(float,skin.find(f"c:source[@id='{mr}']/c:float_array",NS).text.split()))
 for i,n in enumerate(bn):rest[n]=Matrix([v[i*16+j*4:i*16+j*4+4] for j in range(4)]).inverted()
layout=json.loads((ROOT/'work/body-clearance/body-layout.json').read_text());names=layout['joint_names']
def pose(rig,name,frame):
 for n in names:
  if n not in rest:rest[n]=rig.data.bones[n].matrix_local.copy() # unweighted dummy controls only
 d=(ROOT/'work/grip-runtime'/(name+'.bck')).read_bytes();h=struct.unpack_from('>BBHHHHHIIII',d,40);attribute,shift,duration,count,ns,nr,nt,table,scales,rots,trans=h;assert count==len(names);ch=d[32:];mats={}
 for j,n in enumerate(names):
  values=[[],[],[]]
  for axis in range(3):
   for kind in range(3):
    c,index,tan=struct.unpack_from('>HHH',ch,table+j*54+axis*18+kind*6);typ,size,start=('h',2,rots) if kind==1 else ('f',4,scales if kind==0 else trans);length=1 if c==1 else c*(3+tan);track={'count':c,'tangent':tan,'values':list(struct.unpack_from('>'+typ*length,ch,start+index*size)) if length else []};value=evaluate(track,frame,1 if kind==0 else 0);values[kind].append(int(value)*2**shift*math.pi/32768 if kind==1 else value)
  m=Matrix.Translation(Vector(values[2]))@Euler(values[1],'XYZ').to_matrix().to_4x4()@Matrix.Diagonal(Vector((*values[0],1)));parent=rig.data.bones[n].parent;mats[n]=m if parent is None else mats[parent.name]@m
 desired={n:mats[n]@rest[n].inverted()@rig.data.bones[n].matrix_local for n in names}
 for n in names:
  bone=rig.data.bones[n];p=bone.parent;rig.pose.bones[n].matrix_basis=bone.matrix_local.inverted()@(p.matrix_local@desired[p.name].inverted() if p else Matrix.Identity(4))@desired[n]
 bpy.context.view_layer.update();return mats
