"""Bounded latest-feedback hand variants, preserving accepted charged grip."""
import sys,json,numpy as np,bpy,importlib.util
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_grip_runtime.py').read_text(encoding='utf-8-sig').split("for code in 'BE':")[0],globals())
spec=importlib.util.spec_from_file_location('hand_refine_v024',ROOT/'work/hand-refine-v024-reference.py');basehelper=importlib.util.module_from_spec(spec);spec.loader.exec_module(basehelper)
profiles=['Balanced'];states=[(s,c) for s in 'LR' for c in 'AGC']+[('L','B'),('L','E')];artifacts={};report=[];source_options={};localpoints={s:np.array([tuple(Ci@q) for q in batch[s]['raw']]) for s in 'LR'}
def settings(side,code,profile):
 p=basehelper.make_articulated_hand_poser(joints,side,code,binds['hand'+side].inverted(),source);f={k:list(v) for k,v in p.report['finger_angles_degrees'].items()};t=list(p.report['thumb_angles_degrees']);shift=(0.,0.,0.)
 if profile=='v024' or (side,code)==('L','E'):return {},shift
 amount=1 if profile=='Soft' else 2
 if code in 'AG':
  for k,a in f.items():a[1]+=3 if amount==1 else 5;a[2]+=2 if amount==1 else 3
  t=([0.,-28.,12.,8.,0.] if code=='A' else [0.,-30.,18.,10.,0.]) if amount==1 else ([0.,-38.,14.,9.,0.] if code=='A' else [0.,-40.,20.,12.,0.])
 elif (side,code)==('L','B'):
  for k,a in f.items():a[1]-=3 if amount==1 else 6;a[2]-=6 if amount==1 else 10
  shift=(.25,0.,.35) if amount==1 else (.5,0.,.6)
 elif code=='C':
  for k,a in f.items():a[1]+=(2 if amount==1 else 4) if side=='L' else amount;a[2]+=(2 if amount==1 else 3) if side=='L' else amount
 return {'finger_angles':f,'thumb_angles':t},shift
previous_settings=settings
def settings(side,code,profile):
 opts,shift=previous_settings(side,code,'Soft')
 if (side,code)==('L','B'):
  p=basehelper.make_articulated_hand_poser(joints,side,code,binds['hand'+side].inverted(),source);f={k:list(v) for k,v in p.report['finger_angles_degrees'].items()}
  for a in f.values():a[0]+=10.;a[1]-=3.;a[2]-=10.
  opts={'finger_angles':f,'thumb_angles':p.report['thumb_angles_degrees']};shift=(.7,0.,.8)
 elif code in 'AG':opts['thumb_angles']=[4.,8.,15.,10.,0.] if code=='A' else [5.,8.,22.,15.,0.]
 elif (side,code)==('R','C'):return {},(0.,0.,0.)
 return opts,shift
for profile in profiles:
 for side,code in states:
  bb=batch[side];lp=localpoints[side];opts,shift=settings(side,code,profile);poser=basehelper.make_articulated_hand_poser(joints,side,code,binds['hand'+side].inverted(),source,**opts);q=np.array([tuple(poser(p,w)) for p,w in zip(lp,bb['source_weights'])]);factor=np.clip((lp[:,0]-1)/2,0,1);factor=factor*factor*(3-2*factor)
  if shift!=(0.,0.,0.):offset=poser.sword_alignment[1]@Vector(shift);q+=factor[:,None]*np.array(offset)
  out=np.array([tuple(C@Vector(p)) for p in q]);key=profile+'_'+side+code;artifacts[key]=out;source_options[key]={'options':opts,'canonical_palm_shift':shift};physical=direct_phalanx_geometry_metrics(bb['raw'],out,bb['source_weights'],hand_local_points=lp);edge=finger_edge_metrics(bb['raw'],out,bb['faces'],bb['source_weights']);assert physical['passed'],key
  report.append({'candidate':profile,'side':side,'code':code,'settings':source_options[key],'physical':physical,'edge':edge,'old_edge_gate_pass':edge['max_edge_stretch']<=(4.3 if side=='L' and code=='C' else 3.5) and edge['p95_edge_stretch']<=(1.55 if side=='L' and code=='C' else 1.4),'cuff_movement':float(np.linalg.norm(q-lp,axis=1)[lp[:,0]<=1].max(initial=0))})
  print(key,edge['max_edge_stretch'],edge['p95_edge_stretch'],flush=True)
np.savez_compressed(ROOT/'work/hand-refine-balanced.npz',**artifacts);(ROOT/'reports/hand-refine-balanced.json').write_text(json.dumps(report,indent=2))
# Evaluate full shaft intersections and palm surfaces, not just fingertips.
contacts=[]
for side,code,equipment,weapon,faceids in [('L','B','al_swa','weaponL',[13,14,67,68,91,92,104,145]),('R','C','al_shb','weaponR',[98,99,100,137,138,141,142,197])]:
 er,meshes=load(ROOT/'work/equipment-dae'/equipment/(equipment+'.dae'));obj=meshes[0];obj.data.calc_loop_triangles();ep=np.array([tuple(er.matrix_world.inverted()@obj.matrix_world@v.co) for v in obj.data.vertices]);ef=np.array([tuple(t.vertices) for t in obj.data.loop_triangles]);hf=ef[faceids]
 if side=='L':attach=targets['B']
 else:
  vals=list(map(float,xml.find(".//c:node[@sid='weaponR']/c:matrix",NS).text.split()));attach=Matrix([vals[i*4:i*4+4] for i in range(4)])
 points=np.array([tuple(attach@Vector(p)) for p in ep]);center=points[np.unique(hf)].mean(axis=0);polys=[];axis=np.array(attach.to_3x3()@Vector((1,0,0))) if side=='L' else np.array([0,1,0])
 for face in hf:
  f=face.copy();pp=points[f];n=np.cross(pp[1]-pp[0],pp[2]-pp[0]);r=pp.mean(axis=0)-center;r-=axis*(r@axis)
  if n@r<0:f=f[::-1]
  polys.append(f.tolist())
 tree=BVHTree.FromPolygons([Vector(p) for p in points],polys,all_triangles=True);bb=batch[side];lp=localpoints[side];ws=bb['source_weights'];palm=[i for i,w in enumerate(ws) if lp[i,0]>3 and lp[i,0]<11 and sum(v for n,v in w.items() if n.startswith('b_') and 0x19<=int(n[2:],16)<=0x38)<.1]
 for profile in profiles:
  q=np.array([tuple(Ci@Vector(p)) for p in artifacts[profile+'_'+side+code]]);digits={}
  for kind,ids in {'index':(0x1b,0x23,0x2d),'middle':(0x1d,0x25,0x2f),'ring':(0x27,0x31,0x35),'little':(0x29,0x33,0x37)}.items():
   bones={f'b_{i+(side=="R"):04X}' for i in ids};ii=[i for i,w in enumerate(ws) if sum(w.get(n,0) for n in bones)>.95];d=[];signed=[]
   for i in ii:
    hit,n,face,dist=tree.find_nearest(Vector(q[i]));d.append(float(dist));signed.append(float((Vector(q[i])-hit).dot(n)))
   digits[kind]={'surface_vertices_near':sum(v<.45 for v in d),'deep_intersection_vertices':sum(v<-.6 for v in signed),'signed_min':min(signed),'unsigned_p25':float(np.percentile(d,25))}
  palm_dist=sorted(tree.find_nearest(Vector(q[i]))[3] for i in palm);contacts.append({'profile':profile,'side':side,'code':code,'digits':digits,'palm_closest_10_percent_mean':float(np.mean(palm_dist[:max(1,len(palm_dist)//10)])),'palm_vertices':len(palm)})
(ROOT/'reports/hand-refine-balanced-contacts.json').write_text(json.dumps(contacts,indent=2))
# Render both sides; A uses identical-topology B material to display body fallback.
for profile in profiles:
 for side,code in states:
  if code=='E':continue
  bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-animation/al_hands/al_hands.blend'));scene=bpy.context.scene;displaycode='B' if code=='A' else code
  for obj in scene.objects:
   if obj.type!='MESH':continue
   obj.hide_render=('al_hand'+side+displaycode+'_m') not in obj.data.materials[0].name
   if obj.hide_render:continue
   inv=obj.matrix_world.inverted()
   for v,p in zip(obj.data.vertices,artifacts[profile+'_'+side+code]):v.co=inv@Vector(p)
   obj.data.update()
  # First show empty hands for fist inspection; equipped view follows below.
  for equipped in ([False,True] if code=='C' and side=='R' else [True] if code=='B' else [False]):
   equipment='al_swa' if side=='L' else 'al_shb'
   if equipped:
    oldobjects=set(bpy.data.objects);bpy.ops.wm.collada_import(filepath=str(ROOT/'work/equipment-dae'/equipment/(equipment+'.dae')),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False);new=[o for o in bpy.data.objects if o not in oldobjects];er=next(o for o in new if o.type=='ARMATURE');erworld=er.matrix_world.copy()
    if side=='L':attach=targets['B']
    else:
     vals=list(map(float,xml.find(".//c:node[@sid='weaponR']/c:matrix",NS).text.split()));attach=Matrix([vals[i*4:i*4+4] for i in range(4)])
    for obj in new:
     if obj.type!='MESH':continue
     w=obj.matrix_world.copy();obj.parent=None;obj.modifiers.clear();obj.matrix_world=C@attach@erworld.inverted()@w
     for mat in obj.data.materials:
      if mat.use_nodes:
       images=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
       if images:mat.node_tree.nodes.active=images[0]
   scene.world=bpy.data.worlds.new('LatestHandFeedbackWorld');scene.world.color=(.05,.05,.05);scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.background_type='WORLD';scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast';scene.render.resolution_x=850;scene.render.resolution_y=800;scene.render.resolution_percentage=100;bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=38 if equipped else 29;scene.camera=camera;outdir=ROOT/('reports/hand-refine-'+profile);outdir.mkdir(exist_ok=True)
   views=((26,-40,27),(26,40,-27)) if side=='L' else ((26,40,-27),(26,-40,27))
   for i,where in enumerate(views):
    camera.location=where;camera.rotation_euler=(Vector((8,0,0))-camera.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(outdir/(side+code+('-held' if equipped else '-empty')+'-'+str(i)+'.png'));bpy.ops.render.render(write_still=True)
print('LATEST_HAND_FEEDBACK_CANDIDATES_COMPLETE')
