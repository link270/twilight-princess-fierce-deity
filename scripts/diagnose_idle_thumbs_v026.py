"""Compare idle-only thumb adduction; fingers, grip helpers and cuff stay fixed."""
import sys,json,numpy as np,bpy,importlib.util,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(sys.argv[sys.argv.index('--')+1]);exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
from hand_geometry_metrics import direct_phalanx_geometry_metrics
spec=importlib.util.spec_from_file_location('idle_thumb_v025',ROOT/'work/hw-feedback-v025-baseline/refine_hw_hands.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
joints=json.loads((ROOT/'work/hw-animation/hand-source-rig.json').read_text());source=ROOT/'work/source-candidates/hyrule-warriors/model.dae';C=world.copy();Ci=C.inverted();OUT=ROOT/'reports/idle-thumbs-v026';OUT.mkdir(exist_ok=True)
profiles={'v025':{},'Relax1':{'A':[30.,-25.,8.,4.,0.],'G':[30.,-25.,12.,6.,0.]},'Relax2':{'A':[40.,-25.,8.,4.,0.],'G':[40.,-25.,12.,6.,0.]},'Relax3':{'A':[40.,-35.,8.,4.,0.],'G':[40.,-35.,12.,6.,0.]}}
artifacts={};reports=[]
for side in 'LR':
 bb=batch[side];lp=np.array([tuple(Ci@p) for p in bb['raw']]);ws=bb['source_weights'];chain=tuple(i+(side=='R') for i in (0x19,0x21,0x2b));thumbbones={f'b_{i:04X}' for i in chain};thumbweight=np.array([sum(w.get(n,0) for n in thumbbones) for w in ws]);shaft_ids=[i for i,w in enumerate(ws) if sum(w.get(f'b_{j:04X}',0) for j in chain[1:])>.95];tipids=[i for i,w in enumerate(ws) if w.get(f'b_{chain[-1]:04X}',0)>.95]
 palmfaces=[f for f in bb['faces'] if all(lp[i,0]>3 and sum(v for n,v in ws[i].items() if n.startswith('b_') and 0x19<=int(n[2:],16)<=0x38 and int(n[2:],16) not in (0x1f,0x20))<.1 for i in f)]
 nonthumbfaces=[f for f in bb['faces'] if all(thumbweight[i]<.1 for i in f)];palmi=sorted({i for f in palmfaces for i in f});palmcenter=lp[palmi].mean(axis=0);palmylo,palmyhi=np.min(lp[palmi,1]),np.max(lp[palmi,1])
 for code in 'AG':
  baselineposer=old.make_articulated_hand_poser(joints,side,code,binds['hand'+side].inverted(),source);baseline=np.array([tuple(baselineposer(p,w)) for p,w in zip(lp,ws)])
  for profile,angles in profiles.items():
   options={} if profile=='v025' else {'thumb_angles':angles[code]};poser=old.make_articulated_hand_poser(joints,side,code,binds['hand'+side].inverted(),source,**options);q=np.array([tuple(poser(p,w)) for p,w in zip(lp,ws)]);out=np.array([tuple(C@Vector(p)) for p in q]);key=profile+'_'+side+code;artifacts[key]=out
   palm=BVHTree.FromPolygons([Vector(p) for p in q],palmfaces,all_triangles=True);nonthumb=BVHTree.FromPolygons([Vector(p) for p in q],nonthumbfaces,all_triangles=True)
   def distances(ids,tree):
    ds=[];signed=[]
    for i in ids:
     hit,n,face,d=tree.find_nearest(Vector(q[i]));ds.append(float(d));signed.append(float((Vector(q[i])-hit).dot(n)))
    return np.array(ds),np.array(signed)
   td,ts=distances(tipids,palm);sd,ss=distances(shaft_ids,palm);nd,ns=distances(shaft_ids,nonthumb);tip=q[tipids].mean(axis=0);mcp=np.array(poser.skin[f'b_{chain[1]:04X}']@poser.frames[f'b_{chain[1]:04X}'].translation);mhit,mn,mface,md=palm.find_nearest(Vector(mcp));tipy=float(tip[1]);outside=max(float(palmylo-tipy),float(tipy-palmyhi),0.)
   physical=direct_phalanx_geometry_metrics(bb['raw'],out,ws,hand_local_points=lp);edge=finger_edge_metrics(bb['raw'],out,bb['faces'],ws);assert physical['passed'];assert edge['max_edge_stretch']<=3.5 and edge['p95_edge_stretch']<=1.4,(key,edge)
   untouched=float(np.linalg.norm(q-baseline,axis=1)[thumbweight==0].max(initial=0));assert untouched==0.,key;cuff=float(np.linalg.norm(q-lp,axis=1)[lp[:,0]<=1].max(initial=0));assert cuff==0.
   r={'profile':profile,'side':side,'code':code,'thumb_angles':poser.report['thumb_angles_degrees'],'finger_angles_unchanged':poser.report['finger_angles_degrees']==baselineposer.report['finger_angles_degrees'],'nonthumb_vertices_max_movement':untouched,'cuff_max_movement':cuff,'thumb_tip_center':tip.tolist(),'thumb_MCP_root_center':mcp.tolist(),'thumb_tip_to_palm_surface_median':float(np.median(td)),'thumb_tip_to_palm_surface_min':float(td.min()),'thumb_tip_palm_signed_min':float(ts.min()),'thumb_MCP_root_to_palm_surface':float(md),'thumb_tip_transverse_breadth_from_palm_center':abs(float(tip[1]-palmcenter[1])),'thumb_MCP_transverse_breadth_from_palm_center':abs(float(mcp[1]-palmcenter[1])),'thumb_tip_outside_palm_y_bounds':outside,'thumb_shaft_to_palm_median':float(np.median(sd)),'thumb_shaft_palm_penetrating_vertices_below_minus_point35':int(np.sum(ss<-.35)),'thumb_shaft_any_finger_or_palm_penetrating_vertices_below_minus_point35':int(np.sum(ns<-.35)),'thumb_shaft_non_thumb_signed_min':float(ns.min()),'physical':physical,'edge':edge};reports.append(r);print(key,'tipgap',r['thumb_tip_to_palm_surface_median'],'rootgap',md,'breadth',r['thumb_tip_transverse_breadth_from_palm_center'],'pen',r['thumb_shaft_any_finger_or_palm_penetrating_vertices_below_minus_point35'],flush=True)
np.savez_compressed(ROOT/'work/idle-thumbs-v026-candidates.npz',**artifacts);(OUT/'candidates.json').write_text(json.dumps({'baseline_helper_sha256':hashlib.sha256((ROOT/'work/hw-feedback-v025-baseline/refine_hw_hands.py').read_bytes()).hexdigest(),'profiles':profiles,'palm_definition':'Original root-weighted palm triangles, all vertices X>3 and less than10percent digit influence; excludes thumb and four finger shafts','breadth_frame':'Raw hand-local Y across palm; MCP means proximal thumb shaft root','candidates':reports},indent=2))
for profile in profiles:
 for side in 'LR':
  for code in 'AG':
   bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-feedback-v025-baseline/al_hands.blend'));scene=bpy.context.scene;display='B' if code=='A' else code
   for im in bpy.data.images:
    if im.source=='FILE':im.filepath=str(ROOT/'work/source-candidates/hyrule-warriors/000.png');im.reload()
   for obj in scene.objects:
    if obj.type!='MESH':continue
    obj.hide_render=('al_hand'+side+display+'_m') not in obj.data.materials[0].name
    if obj.hide_render:continue
    inv=obj.matrix_world.inverted()
    for v,p in zip(obj.data.vertices,artifacts[profile+'_'+side+code]):v.co=inv@Vector(p)
    obj.data.update()
   scene.world=bpy.data.worlds.new('IdleThumbComparisonWorld');scene.world.color=(.05,.05,.05);scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.background_type='WORLD';scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast';scene.render.resolution_x=850;scene.render.resolution_y=800;scene.render.resolution_percentage=100;bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=29;scene.camera=camera;outdir=OUT/profile;outdir.mkdir(exist_ok=True)
   views=((26,-40,27),(26,40,-27),(45,0,0)) if side=='L' else ((26,40,-27),(26,-40,27),(45,0,0))
   for i,where in enumerate(views):
    camera.location=where;camera.rotation_euler=(Vector((8,0,0))-camera.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(outdir/(side+code+'-'+str(i)+'.png'));bpy.ops.render.render(write_still=True)
print('IDLE_THUMB_V026_CANDIDATES_COMPLETE')
