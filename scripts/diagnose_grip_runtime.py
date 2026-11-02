"""Use native hand9/weapon10 BCK-relative transforms; actual SWA shaft contact."""
import sys,json,numpy as np,bpy,importlib.util
from pathlib import Path
from mathutils import Matrix,Vector,Euler
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
from hand_geometry_metrics import direct_phalanx_geometry_metrics
spec=importlib.util.spec_from_file_location('grip_runtime_v023',ROOT/'work/grip-runtime-v023-reference.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
joints=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text());C=world.copy();Ci=C.inverted();side='L';b=batch[side];p0=np.array([tuple(Ci@q) for q in b['raw']]);weights=b['source_weights'];source=ROOT/'work/source-candidates/hyrule-warriors/model.dae'
# Native original JNT1 rest and original BCK local SRT, not Blender bone axes.
pivot=Vector((9.664278984069824,2.1362740993499756,3.01863694190979))
def frame(z,x=-90.):return Matrix.Translation(pivot)@Euler(np.deg2rad([x,0.,z]),'XYZ').to_matrix().to_4x4()
rest=frame(89.9945068359375,-89.9945068359375);targets={'B':frame(69.993896484375),'E':frame(44.989013671875)}
# Extract SWA mesh in equipment-model coordinates, then apply actual weapon10.
er,em=load(ROOT/'work/equipment-dae/al_swa/al_swa.dae');o=em[0];o.data.calc_loop_triangles();ep=np.array([tuple(er.matrix_world.inverted()@o.matrix_world@v.co) for v in o.data.vertices]);ef=np.array([tuple(t.vertices) for t in o.data.loop_triangles]);hf=ef[[13,14,67,68,91,92,104,145]]
profiles={
 'Aligned':{},
 'Tight':{'finger_angles':{'index':[42,54,70],'middle':[42,64,70],'ring':[38,58,71],'little':[24,51,66]}},
 'Wrap':{'finger_angles':{'index':[40,55,73],'middle':[40,66,73],'ring':[36,60,74],'little':[23,54,68]}}
}
normal=np.zeros_like(p0)
for f in b['faces']:
 a,c,d=p0[f];n=np.cross(c-a,d-a)
 for i in f:normal[i]+=n
normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-12)
chains={'index':(0x1b,0x23,0x2d),'middle':(0x1d,0x25,0x2f),'ring':(0x27,0x31,0x35),'little':(0x29,0x33,0x37),'thumb':(0x19,0x21,0x2b)};factor=np.clip((p0[:,0]-1)/2,0,1);factor=factor*factor*(3-2*factor)
reports=[];artifacts={};localoutputs={}
for code in 'BE':
 equipment=np.array([tuple(targets[code]@Vector(p)) for p in ep]);sel=equipment[hf];center=np.mean(equipment[np.unique(hf)],axis=0);axis=np.array(targets[code].to_3x3()@Vector((1,0,0)));axis/=np.linalg.norm(axis);polys=[]
 for f in hf:
  f=f.copy();pp=equipment[f];n=np.cross(pp[1]-pp[0],pp[2]-pp[0]);rad=pp.mean(axis=0)-center;rad-=axis*(rad@axis)
  if n@rad<0:f=f[::-1]
  polys.append(f.tolist())
 tree=BVHTree.FromPolygons([Vector(p) for p in equipment],polys,all_triangles=True);axrange=sorted((equipment[np.unique(hf)]-center)@axis);align=targets[code]@rest.inverted();R=np.array(align.to_3x3())
 for profile,options in [('v023',{})]+list(profiles.items()):
  poser=old.make_articulated_hand_poser(joints,'L',code,binds['handL'].inverted(),source,**options);q=np.array([tuple(poser(p,w)) for p,w in zip(p0,weights)])
  if profile!='v023':
   aligned=np.array([tuple(align@Vector(p)) for p in q]);q+=factor[:,None]*(aligned-q)
  out=np.array([tuple(C@Vector(p)) for p in q]);key=profile+'_'+code;artifacts[key]=out;localoutputs[key]=q;physical=direct_phalanx_geometry_metrics(b['raw'],out,weights,hand_local_points=p0);edge=finger_edge_metrics(b['raw'],out,b['faces'],weights);assert physical['passed']
  digits={}
  for digit,chain in chains.items():
   samples=[];segments={}
   for segment,index in enumerate(chain):
    bone=f'b_{index:04X}';pad_axis=np.array(poser.frames[bone])[:3,1];ids=[i for i,w in enumerate(weights) if w.get(bone,0)>.95 and normal[i]@pad_axis<-.25];ss=[];near=0;facingnear=0
    for i in ids:
     hit,n,face,d=tree.find_nearest(Vector(q[i]));signed=float((Vector(q[i])-hit).dot(n));axial=float((q[i]-center)@axis);inside=axrange[0]<=axial<=axrange[-1];nn=np.array(poser.skin[bone].to_3x3())@normal[i]
     if profile!='v023':nn=R@nn
     facing=float(nn@np.array(n));ss.append((float(d),signed,inside,facing));near+=int(d<.45 and inside);facingnear+=int(d<.45 and inside and facing<0)
    segments[str(segment)]={'palmar_shaft_vertices':len(ids),'near_handle_vertices':near,'inward_facing_near_vertices':facingnear,'signed_distance_min':min((x[1] for x in ss),default=None),'unsigned_distance_median':float(np.median([x[0] for x in ss])) if ss else None}
    samples+=ss
   digits[digit]={'segments':segments,'palmar_shaft_vertices':len(samples),'near_handle_vertices':sum(x[0]<.45 and x[2] for x in samples),'inward_facing_near_vertices':sum(x[0]<.45 and x[2] and x[3]<0 for x in samples),'shaft_signed_min':min(x[1] for x in samples),'shaft_abs_median':float(np.median([x[0] for x in samples]))}
  reports.append({'profile':profile,'code':code,'native_weapon_rotation_degrees':[-90,0,69.993896484375 if code=='B' else 44.989013671875],'alignment_matrix':[list(r) for r in align] if profile!='v023' else None,'finger_options':options,'actual_handle_axis':axis.tolist(),'digits':digits,'physical':physical,'edge':edge,'cuff_max_movement':float(np.linalg.norm(q-p0,axis=1)[p0[:,0]<=1].max(initial=0))});print(key,'contact',[(k,v['near_handle_vertices'],round(v['shaft_abs_median'],2)) for k,v in digits.items()],'edge',edge['max_edge_stretch'],flush=True)
np.savez_compressed(ROOT/'work/grip-runtime-candidates.npz',**artifacts);(ROOT/'reports/grip-runtime-candidates.json').write_text(json.dumps(reports,indent=2,default=lambda v:v.item()))
# Controlled two-sided actual-equipment views for current, stock and candidates.
for profile in ['v023','Stock']+list(profiles):
 for code in 'BE':
  if profile=='Stock':
   bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.collada_import(filepath=str(ROOT/'work/component-stock/al_hands/al_hands.dae'),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False)
  else:
   bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'))
   for obj in bpy.data.objects:
    if obj.type!='MESH' or ('al_handL'+code+'_m') not in obj.data.materials[0].name:continue
    inv=obj.matrix_world.inverted()
    for v,p in zip(obj.data.vertices,artifacts[profile+'_'+code]):v.co=inv@Vector(p)
    obj.data.update()
  scene=bpy.context.scene
  for obj in scene.objects:
   if obj.type=='MESH':obj.hide_render=('al_handL'+code+'_m') not in obj.data.materials[0].name
  rig=next(o for o in scene.objects if o.type=='ARMATURE');oldobjects=set(bpy.data.objects);bpy.ops.wm.collada_import(filepath=str(ROOT/'work/equipment-dae/al_swa/al_swa.dae'),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False);new=[o for o in bpy.data.objects if o not in oldobjects];er=next(o for o in new if o.type=='ARMATURE');erworld=er.matrix_world.copy()
  for obj in new:
   if obj.type!='MESH':continue
   w=obj.matrix_world.copy();obj.parent=None;obj.modifiers.clear();obj.matrix_world=C@targets[code]@erworld.inverted()@w
   for mat in obj.data.materials:
    if mat.use_nodes:
     images=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
     if images:mat.node_tree.nodes.active=images[0]
  scene.world=bpy.data.worlds.new('NativeGripWorld');scene.world.color=(.05,.05,.05);scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.background_type='WORLD';scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast';scene.render.resolution_x=1000;scene.render.resolution_y=900;scene.render.resolution_percentage=100;bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=38;scene.camera=camera;outdir=ROOT/('reports/grip-runtime-'+profile);outdir.mkdir(exist_ok=True)
  for i,where in enumerate(((28,-35,24),(28,35,-20))):
   camera.location=where;camera.rotation_euler=(Vector((8,0,0))-camera.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(outdir/(code+'-'+str(i)+'.png'));bpy.ops.render.render(write_still=True)
print('NATIVE_GRIP_CANDIDATES_COMPLETE')
