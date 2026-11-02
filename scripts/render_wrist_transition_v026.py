"""Compare actual native body/hand wrist joins in normal and charged sword poses."""
import bpy,sys,json,struct,math,numpy as np,xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Matrix,Vector,Euler
ROOT=Path(sys.argv[sys.argv.index('--')+1]);sys.path.insert(0,str(ROOT/'scripts'))
from refine_hw_face import evaluate
OUT=ROOT/'reports/wrist-transition-v026';OUT.mkdir(exist_ok=True)
npz=np.load(ROOT/'work/wrist-transition-v026.npz');NS={'c':'http://www.collada.org/2005/11/COLLADASchema'}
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
for code,clip,frame in [('B','waits',0),('E','cuttpwfb',12)]:
 for full in (3.,4.,4.5):
  bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-feedback-v025-baseline/hw-tp.blend'));scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE');mats=pose(rig,clip,frame)
  for obj in scene.objects:
   if obj.type=='MESH':obj.hide_render='al_armL_m' not in obj.data.materials[0].name
  with bpy.data.libraries.load(str(ROOT/'work/hw-feedback-v025-baseline/al_hands.blend'),link=False) as (src,dst):dst.objects=src.objects
  hand=next(o for o in dst.objects if o and o.type=='MESH' and ('al_handL'+code+'_m') in o.data.materials[0].name);scene.collection.objects.link(hand);hand.parent=None;hand.modifiers.clear();hand.matrix_world=rig.matrix_world@mats['handL'];hand.hide_render=False
  points=npz[code+'_'+str(full)];assert len(points)==len(hand.data.vertices)
  for v,p in zip(hand.data.vertices,points):v.co=p
  hand.data.update()
  oldobjects=set(bpy.data.objects);bpy.ops.wm.collada_import(filepath=str(ROOT/'work/equipment-dae/al_swa/al_swa.dae'),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False);new=[o for o in bpy.data.objects if o not in oldobjects];er=next(o for o in new if o.type=='ARMATURE');erworld=er.matrix_world.copy()
  for obj in new:
   if obj.type=='MESH':
    w=obj.matrix_world.copy();obj.parent=None;obj.modifiers.clear();obj.matrix_world=rig.matrix_world@mats['weaponL']@erworld.inverted()@w
  for image in bpy.data.images:
   if image.source=='FILE':
    if 'metal' in image.name:image.filepath=str(ROOT/'work/source-candidates/hyrule-warriors/002.png')
    elif image.name.startswith(('000','hw_diffuse')):image.filepath=str(ROOT/'work/source-candidates/hyrule-warriors/000.png')
    try:image.reload()
    except RuntimeError:pass
  for obj in scene.objects:
   if obj.type=='MESH':
    for mat in obj.data.materials:
     if mat.use_nodes:
      im=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
      if im:mat.node_tree.nodes.active=im[0]
  scene.world=bpy.data.worlds.new('WristJoin');scene.world.color=(.045,.045,.045);scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE';scene.display.shading.show_cavity=True;scene.display.shading.show_shadows=True;scene.display.shading.background_type='WORLD';scene.view_settings.view_transform='Standard';scene.render.resolution_x=850;scene.render.resolution_y=800;scene.render.resolution_percentage=100
  bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=35;scene.camera=cam
  m=rig.matrix_world@mats['handL'];target=m@Vector((3.,0.,0.))
  for view,offset in [('front',Vector((18.,-30.,20.))),('back',Vector((-8.,30.,20.)))]:
   cam.location=target+m.to_3x3()@offset;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(OUT/(code+'-join-'+str(full)+'-'+view+'.png'));bpy.ops.render.render(write_still=True)
print('WRIST_JOIN_RENDERS_COMPLETE')
