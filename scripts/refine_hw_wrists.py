"""Diagnose and narrowly refine HW forearm-to-wrist skinning without moving rest geometry."""
from pathlib import Path
import sys,json,struct,math
ROOT=Path(__file__).resolve().parents[1]

def _rejected_trial_wrist_weights(bucket, material, hand_binds):
 """REJECTED TRIAL: uniform mixed wrist-ring weights, diagnostics only.

 Call on fitted body buckets in body-world coordinates, before mesh creation.
 Apply to arm and A-hand buckets so duplicated seam vertices agree.
 """
 clean=material[material.index('al_'):] if 'al_' in material else material
 options={'al_armL_m':'L','al_armR_m':'R','al_handLA_m':'L','al_handRA_m':'R'}
 if clean not in options:return {'changed_vertices':0}
 side=options[clean];hand='hand'+side;arm='arm'+side+'2';inverse=hand_binds[side].inverted();changed=[]
 for i,(p,weights) in enumerate(zip(bucket['verts'],bucket['weights'])):
  active={n:w for n,w in weights.items() if w>1e-6}
  if set(active)!={hand,arm}:continue
  if not -1.0<=(inverse@p).x<=1.0:continue
  bucket['weights'][i]={hand:.60,arm:.40};changed.append(i)
 return {'changed_vertices':len(changed),'indices':changed,'hand_local_x':[-1,1],'pure_hand_and_arm_core_weights_unchanged':True}

def main():
 import bpy
 from mathutils import Matrix,Vector,Euler
 import xml.etree.ElementTree as ET
 sys.path.insert(0,str(ROOT/'scripts'))
 from refine_hw_face import evaluate
 out=ROOT/'reports/wrist-restraint';out.mkdir(exist_ok=True)
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/hw-feedback-v022-baseline/hw-tp.blend'))
 scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE');objects=[o for o in scene.objects if o.type=='MESH'];ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
 layout=json.loads((ROOT/'work/body-clearance/body-layout.json').read_text());names=layout['joint_names'];parents={str(i):(names.index(rig.data.bones[n].parent.name) if rig.data.bones[n].parent else None) for i,n in enumerate(names)};rest={}
 bmd=(ROOT/'work/original/al.bmd').read_bytes();offset=32
 while bmd[offset:offset+4]!=b'JNT1':offset+=struct.unpack_from('>I',bmd,offset+4)[0]
 ch=bmd[offset:];table=struct.unpack_from('>I',ch,12)[0]
 for i,n in enumerate(names):
  s=struct.unpack_from('>3f',ch,table+i*64+4);r=struct.unpack_from('>3h',ch,table+i*64+16);t=struct.unpack_from('>3f',ch,table+i*64+24)
  m=Matrix.Translation(Vector(t))@Euler([v*math.pi/32768 for v in r],'XYZ').to_matrix().to_4x4()@Matrix.Diagonal(Vector((*s,1)));par=parents[str(i)];rest[n]=m if par is None else rest[names[par]]@m
 xml=ET.parse(ROOT/'work/stock-dae/al.dae').getroot()
 for skin in xml.findall('.//c:skin',ns):
  nr=skin.find("c:joints/c:input[@semantic='JOINT']",ns).get('source')[1:];mr=skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']",ns).get('source')[1:]
  bn=skin.find(f"c:source[@id='{nr}']/c:Name_array",ns).text.split();v=list(map(float,skin.find(f"c:source[@id='{mr}']/c:float_array",ns).text.split()))
  for i,n in enumerate(bn):rest[n]=Matrix([v[i*16+j*4:i*16+j*4+4] for j in range(4)]).inverted()
 print('EVP_HEAD_ERROR',max((rest[n].translation-rig.data.bones[n].head_local).length for n in names))
 for n in ('center','handL','handR','armL2','neck'):print('REST_DETAIL',n,list(rest[n].translation),list(rig.data.bones[n].head_local),list(rig.matrix_world@rig.data.bones[n].head_local))
 print('RIG',list(rig.matrix_world))
 def load_animation(name):
  d=(ROOT/'work/body-clearance'/(name+'.bck')).read_bytes();h=struct.unpack_from('>BBHHHHHIIII',d,40);attribute,shift,duration,joints,ns,nr,nt,table,scales,rots,trans=h;assert joints==len(names);ch=d[32:];tracks=[]
  for j in range(joints):
   jt=[]
   for a in range(3):
    at=[]
    for k in range(3):
     count,index,tan=struct.unpack_from('>HHH',ch,table+j*54+a*18+k*6);typ,size,start=('h',2,rots) if k==1 else ('f',4,scales if k==0 else trans);length=1 if count==1 else count*(3+tan)
     at.append({'count':count,'tangent':tan,'values':list(struct.unpack_from('>'+typ*length,ch,start+index*size)) if length else []})
    jt.append(at)
   tracks.append(jt)
  return shift,duration,tracks
 def pose(name,frame):
  shift,duration,tracks=load_animation(name);mats={}
  for j,n in enumerate(names):
   s=[evaluate(tracks[j][a][0],frame,1) for a in range(3)];r=[int(evaluate(tracks[j][a][1],frame,0))*2**shift*math.pi/32768 for a in range(3)];t=[evaluate(tracks[j][a][2],frame,0) for a in range(3)]
   m=Matrix.Translation(Vector(t))@Euler(r,'XYZ').to_matrix().to_4x4()@Matrix.Diagonal(Vector((*s,1)));par=parents[str(j)];mats[n]=m if par is None else mats[names[par]]@m
  desired={n:mats[n]@rest[n].inverted()@rig.data.bones[n].matrix_local for n in names}
  for n in names:
   b=rig.data.bones[n];p=b.parent;rig.pose.bones[n].matrix_basis=b.matrix_local.inverted()@(p.matrix_local@desired[p.name].inverted() if p else Matrix.Identity(4))@desired[n]
  bpy.context.view_layer.update()
 def weights(o,i):return {o.vertex_groups[g.group].name:g.weight for g in o.data.vertices[i].groups if g.weight>1e-6}
 def metrics():
  result=[]
  for o in objects:
   mat=o.data.materials[0].name
   if not any(n in mat for n in ('al_armL_m','al_armR_m','al_handLA_m','al_handRA_m')):continue
   side='L' if ('armL' in mat or 'handL' in mat) else 'R';inv=rest['hand'+side].inverted()@rig.matrix_world.inverted();before=[o.matrix_world@v.co for v in o.data.vertices];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());after=[ev.matrix_world@v.co for v in ev.data.vertices];local=[inv@p for p in before]
   edges={tuple(sorted((a,b))) for p in o.data.polygons for a,b in zip(list(p.vertices),list(p.vertices)[1:]+list(p.vertices)[:1])};rows=[]
   for a,b in edges:
    if not all(-12<local[i].x<5 for i in (a,b)):continue
    length=(before[a]-before[b]).length
    if length<.1:continue
    ratio=(after[a]-after[b]).length/length
    rows.append({'ratio':ratio,'vertices':[a,b],'local':[list(local[i]) for i in (a,b)],'weights':[weights(o,i) for i in (a,b)]})
   rows.sort(key=lambda r:-r['ratio']);result.append({'object':o.name,'material':mat,'local_x_range':[min(v.x for v in local),max(v.x for v in local)],'vertex_count':len(local),'edges':len(rows),'worst':rows[:12]})
  return result
 scene.world=bpy.data.worlds.new('WristDiagnosticWorld');scene.world.color=(.05,.05,.05);scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.background_type='WORLD';scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast';scene.render.resolution_x=950;scene.render.resolution_y=900;scene.render.resolution_percentage=100
 visible=set(json.loads((ROOT/'reports/hw-animation-fit.json').read_text())['visible_slots'])
 for o in objects:o.hide_render=int(o.name.split('-')[1]) not in visible
 for im in bpy.data.images:
  if im.source=='FILE':
   if 'metal' in im.name:im.filepath=str(ROOT/'work/source-candidates/hyrule-warriors/002.png')
   elif im.name.startswith(('000','hw_diffuse')):im.filepath=str(ROOT/'work/source-candidates/hyrule-warriors/000.png')
   im.reload()
 bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';scene.camera=camera
 def render(label,side='L'):
  wrist=rig.matrix_world@rig.pose.bones['hand'+side].head;target=wrist+Vector((0,0,-1));camera.location=target+Vector((22,-40,24));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=28;scene.render.filepath=str(out/(label+'.png'));bpy.ops.render.render(write_still=True)
 report={'rest_basis':'original COLLADA EVP inverse-bind matrices','evp_head_error':max((rest[n].translation-rig.data.bones[n].head_local).length for n in names),'poses':[]}
 originals={o.name:[weights(o,i) for i in range(len(o.data.vertices))] for o in objects}
 hand_binds={side:rig.matrix_world@rest['hand'+side] for side in ('L','R')}
 changes={}
 for name,frame in [('getawait',10),('geta',10),('waits',0)]:
  for o in objects:
   for i,ws in enumerate(originals[o.name]):
    for group in o.vertex_groups:group.remove([i])
    for n,w in ws.items():o.vertex_groups[n].add([i],w,'REPLACE')
  pose(name,frame);report['poses'].append({'name':name,'frame':frame,'version':'before','meshes':metrics()});render(name+'-'+str(frame)+'-before')
  for o in objects:
   bucket={'verts':[o.matrix_world@v.co for v in o.data.vertices],'weights':[dict(w) for w in originals[o.name]]}
   change=_rejected_trial_wrist_weights(bucket,o.data.materials[0].name,hand_binds)
   if change['changed_vertices']:
    changes[o.name]=change
    for i in change['indices']:
     for group in o.vertex_groups:group.remove([i])
     for n,w in bucket['weights'][i].items():o.vertex_groups[n].add([i],w,'REPLACE')
  bpy.context.view_layer.update()
  report['poses'].append({'name':name,'frame':frame,'version':'after','meshes':metrics()});render(name+'-'+str(frame)+'-after')
 report['changes']=changes
 weighted_names={o.vertex_groups[g.group].name for o in objects if any(n in o.data.materials[0].name for n in ('al_armL_m','al_armR_m','al_handLA_m','al_handRA_m')) for v in o.data.vertices for g in v.groups if g.weight>1e-6}
 report['evp_wrist_weighted_joint_head_error']=max((rest[n].translation-rig.data.bones[n].head_local).length for n in weighted_names)
 report['blender_artificial_root_center_note']='Blender center head is origin; original JNT center head is at Y103. Only weighted inverse-bind joints are used for wrist-local measurements.'
 report['parents_source']='Blender bone parent graph; naive pipeline INF1 parent map rejected'
 report['production_patch_adopted']=False
 report['rejected_trials']=[{'trial':'mixed wrist ring full hand','arm_max_edge_stretch_getawait':[4.203,5.502],'hand_max_edge_stretch_getawait':[2.888,1.0],'rejection':'Worse forearm spike despite rigid hand.'},{'trial':'mixed wrist ring uniform hand0.6 arm0.4','arm_max_edge_stretch_getawait':[4.203,3.464],'hand_max_edge_stretch_getawait':[2.888,2.888],'left_arm_idle_max_edge_stretch':[1.198,1.342],'rejection':'Still stretches hand transition, introduces visible cuff pinch and worsens idle.'}]
 report['rest_geometry_topology_uvs_and_pure_hand_forearm_core_weights_preserved']=True
 report['recommendation']='No production wrist change. Preserve accepted assets until a source-region-aware articulation fix can show a clear improvement without cuff or seam regressions.'
 (out/'diagnostic.json').write_text(json.dumps(report,indent=2));print('WRIST_DIAGNOSTIC_COMPLETE')

if __name__=='__main__':main()
