"""Matched material previews using packed BMD images or supplied replacement PNGs."""
import bpy,sys,json,struct,math,xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Matrix,Vector,Euler
R=Path(sys.argv[sys.argv.index('--')+1]);sys.path.insert(0,str(R/'scripts'));from refine_hw_face import evaluate
B=R/'work/hw-texture-v027-baseline';args=sys.argv[sys.argv.index('--')+1:];O=R/(args[1]if len(args)>1 else'reports/texture-pass-1024');W=R/(args[2]if len(args)>2 else'work/texture-pass-1024');O.mkdir(exist_ok=True)
labels_config=json.loads((O/'comparison-labels.json').read_text())if (O/'comparison-labels.json').exists()else{'old':'OLD 1024 / v0.2.7','new':'NEW 1024 / v0.2.8'}
# Reuse the verified native body pose fixture without its old render loop.
s=R/'scripts/render_wrist_transition_v026.py';exec(s.read_text(encoding='utf-8').split("for code,clip,frame in")[0],globals())
bpy.ops.wm.open_mainfile(filepath=str(B/'hw-tp.blend'));scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE');mats=pose(rig,'waits',0);bodyC=rig.matrix_world.copy();geometry=[]
def capture(obj,part,attach=Matrix.Identity(4),evaluated=False):
 src=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())if evaluated else obj;mesh=src.to_mesh()if evaluated else obj.data;mesh.calc_loop_triangles()
 geometry.append({'name':obj.data.materials[0].name,'part':part,'points':[tuple(attach@src.matrix_world@v.co)for v in mesh.vertices],'faces':[tuple(t.vertices)for t in mesh.loop_triangles],'uvs':[[tuple(mesh.uv_layers.active.data[i].uv)for i in t.loops]for t in mesh.loop_triangles]})
 if evaluated:src.to_mesh_clear()
for obj in list(scene.objects):
 if obj.type=='MESH'and len(obj.data.polygons)>1 and not any(s in obj.data.materials[0].name for s in ('al_handLA_m','al_handRA_m')):capture(obj,'al',evaluated=True)
for part in ('al_head','al_face','al_hands'):
 with bpy.data.libraries.load(str(B/(part+'.blend')),link=False)as(src,dst):dst.objects=src.objects
 cr=next(o for o in dst.objects if o and o.type=='ARMATURE');inv=cr.matrix_world.inverted()
 for obj in dst.objects:
  if not obj or obj.type!='MESH'or len(obj.data.polygons)<=1:continue
  name=obj.data.materials[0].name
  if part=='al_hands':
   if 'al_handLG_m'in name:joint='handL'
   elif 'al_handRG_m'in name:joint='handR'
   else:continue
  else:joint='head'
  capture(obj,part,bodyC@mats[joint]@inv)
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene;cache={};tints=[];characters=[]
metal_names={'al_upbody_m','al_lowbody_m','al_armL_m','al_armR_m','al_arm_m','al_handLA_m','al_handRA_m'}
def image(part,name,side):
 key=(part,name,side)
 if key not in cache:
  cache[key]=bpy.data.images.load(str(O/(part+'-'+name+'-'+side+'.png')),check_existing=True);cache[key].colorspace_settings.name='Non-Color'
 return cache[key]
def material(part,name,side):
 mat=bpy.data.materials.new(side+'-'+part+'-'+name);mat.use_nodes=True;nodes=mat.node_tree.nodes;links=mat.node_tree.links;nodes.clear()
 def node(kind):return nodes.new(kind)
 base=node('ShaderNodeTexImage');base.image=image(part,'hw_frontback_hair_v1'if part=='al_head'else'hw_diffuse',side);base.interpolation='Linear';base.extension='REPEAT';color=base.outputs['Color'];clean=name[name.index('al_'):]
 if part=='al_hands'or(part=='al'and clean in metal_names):
  metal=node('ShaderNodeTexImage');metal.image=image(part,'hw_metal',side);metal.interpolation='Linear';metal.extension='REPEAT'
  gain=node('ShaderNodeVectorMath');gain.operation='MULTIPLY';gain.inputs[1].default_value=(.60,.68,.78);links.new(metal.outputs['Color'],gain.inputs[0]);add=node('ShaderNodeVectorMath');add.operation='ADD';links.new(color,add.inputs[0]);links.new(gain.outputs['Vector'],add.inputs[1]);clamp=node('ShaderNodeVectorMath');clamp.operation='MINIMUM';clamp.inputs[1].default_value=(1,1,1);links.new(add.outputs['Vector'],clamp.inputs[0]);color=clamp.outputs['Vector']
 geom=node('ShaderNodeNewGeometry');dot=node('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=Vector((.25,-.8,.55)).normalized();links.new(geom.outputs['Normal'],dot.inputs[0]);mx=node('ShaderNodeMath');mx.operation='MAXIMUM';mx.inputs[1].default_value=0;links.new(dot.outputs['Value'],mx.inputs[0]);ramp=node('ShaderNodeMath');ramp.operation='MULTIPLY_ADD';ramp.inputs[1].default_value=.65;ramp.inputs[2].default_value=.35;links.new(mx.outputs[0],ramp.inputs[0]);lit=node('ShaderNodeVectorMath');lit.operation='SCALE';links.new(color,lit.inputs[0]);links.new(ramp.outputs[0],lit.inputs['Scale']);tint=node('ShaderNodeVectorMath');tint.operation='MULTIPLY';tint.inputs[1].default_value=(1,1,1);links.new(lit.outputs['Vector'],tint.inputs[0]);tints.append(tint);gamma=node('ShaderNodeGamma');gamma.inputs['Gamma'].default_value=2.2;links.new(tint.outputs['Vector'],gamma.inputs['Color']);emit=node('ShaderNodeEmission');links.new(gamma.outputs['Color'],emit.inputs['Color']);out=node('ShaderNodeOutputMaterial');links.new(emit.outputs[0],out.inputs[0]);return mat
for side,offset in [('old',-85),('new',85)]:
 for data in geometry:
  mesh=bpy.data.meshes.new(side+data['name']);mesh.from_pydata(data['points'],[],data['faces']);uv=mesh.uv_layers.new(name='UVMap')
  for polygon,values in zip(mesh.polygons,data['uvs']):
   polygon.use_smooth=True
   for li,value in zip(polygon.loop_indices,values):uv.data[li].uv=value
  mesh.materials.append(material(data['part'],data['name'],side));obj=bpy.data.objects.new(mesh.name,mesh);scene.collection.objects.link(obj);obj.location.x=offset;characters.append(obj)
scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=64;scene.world=bpy.data.worlds.new('MatchedMaterialComparison');scene.world.color=(.035,.04,.05);scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.035,.04,.05,1);scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.view_settings.exposure=0;scene.view_settings.gamma=1
lm=bpy.data.materials.new('ComparisonLabels');lm.use_nodes=True;n=lm.node_tree.nodes;n.clear();e=n.new('ShaderNodeEmission');e.inputs[0].default_value=(.75,.8,.9,1);out=n.new('ShaderNodeOutputMaterial');lm.node_tree.links.new(e.outputs[0],out.inputs[0]);labels=[]
for x,title in [(-85,labels_config['old']),(85,labels_config['new'])]:
 bpy.ops.object.text_add(location=(x,-45,-13),rotation=(math.pi/2,0,0));label=bpy.context.object;label.data.body=title;label.data.align_x='CENTER';label.data.size=6;label.data.materials.append(lm);labels.append(label)
bpy.ops.object.camera_add(location=(0,-500,90));cam=bpy.context.object;cam.data.type='ORTHO';scene.camera=cam
renders=[('comparison-full-neutral',90,365,(1,1,1),0,1600,1100),('comparison-chest-neutral',135,280,(1,1,1),0,1600,850),('comparison-full-warm',90,365,(1.06,.87,.7),0,1600,1100),('comparison-back-neutral',90,365,(1,1,1),math.pi,1600,1100),('comparison-boots-neutral',27,260,(1,1,1),0,1600,650),('comparison-head-side-neutral',163,235,(1,1,1),1.57079632679,1600,600)]
for name,z,ortho,tint,rotation,width,height in renders:
 for obj in characters:obj.rotation_euler.z=rotation
 for node in tints:node.inputs[1].default_value=tint
 for label in labels:label.location.z=124 if 'head-side' in name else (-13 if z<100 else 61);label.hide_render=False
 cam.location=(0,-500,z);cam.rotation_euler=(Vector((0,0,z))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=ortho;scene.render.resolution_x=width;scene.render.resolution_y=height;scene.render.resolution_percentage=100;scene.render.filepath=str(O/(name+'.png'));bpy.ops.render.render(write_still=True)
 if name=='comparison-full-neutral':bpy.ops.wm.save_as_mainfile(filepath=str(W/'comparison.blend'))
(O/'preview-scope.json').write_text(json.dumps({'passed':True,'geometry':'identical accepted v027 source meshes; native waits0 fixture; two copied frozen characters','images':(json.loads((O/'preview-inputs.json').read_text())['images']if (O/'preview-inputs.json').exists()else'actual decoded old/new BMD CMPR atlases'),'shader':'same encoded diffuse+gain*metal clamp before identical normal-based preview light; matches existing project material preview convention','lighting_limit':'Controlled material comparison, not a live Dusklight screenshot or full native scene-light simulation','old_left_new_right':True,'labels':labels_config,'renders':[n[0]+'.png'for n in renders]},indent=2),encoding='utf-8');print('TEXTURE_COMPARISONS_RENDERED')
