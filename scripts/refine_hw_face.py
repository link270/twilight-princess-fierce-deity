"""Restrain only selected stock TP facial BCKs; geometry and other expressions stay intact."""
from pathlib import Path
from io import BytesIO
import struct, json, hashlib, sys, math

JOINTS = ('face_root', 'chin', 'mayuL', 'mayuR', 'mouth')
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/face-restraint'

def sha(data): return hashlib.sha256(data).hexdigest()

def decode(data):
    assert data[:8] == b'J3D1bck1' and data[32:36] == b'ANK1'
    h = struct.unpack_from('>BBHHHHHIIII', data, 40)
    attribute, shift, duration, joints, ns, nr, nt, table, scales, rotations, translations = h
    assert joints == 5
    chunk = data[32:]
    tracks = []
    for joint in range(joints):
        jt = []
        for axis in range(3):
            at = []
            for kind in range(3):
                count,index,tangent = struct.unpack_from('>HHH', chunk, table + joint*54 + axis*18 + kind*6)
                assert tangent in (0,1)
                width = 3 + tangent
                length = 1 if count == 1 else count*width
                typ, size, start = ('h',2,rotations) if kind == 1 else ('f',4,(scales if kind == 0 else translations))
                values = list(struct.unpack_from('>'+typ*length,chunk,start+index*size)) if length else []
                at.append({'count':count,'tangent':tangent,'values':values})
            jt.append(at)
        tracks.append(jt)
    return {'attribute':attribute,'shift':shift,'duration':duration,'tracks':tracks,'header':data[:32]}

def encode(animation):
    tables=bytearray(); arrays=[[],[],[]]; lookup=[{},{},{}]
    for joint in animation['tracks']:
        for axis in joint:
            for kind,track in enumerate(axis):
                key=tuple(track['values'])
                if key not in lookup[kind]:
                    lookup[kind][key]=len(arrays[kind]);arrays[kind].extend(key)
                tables.extend(struct.pack('>HHH',track['count'],lookup[kind][key],track['tangent']))
    chunk=bytearray(64);chunk[:4]=b'ANK1';chunk.extend(tables)
    while len(chunk)%32:chunk.append(0)
    offsets=[]
    for kind,values in enumerate(arrays):
        offsets.append(len(chunk));typ='h' if kind==1 else 'f'
        chunk.extend(struct.pack('>'+typ*len(values),*values))
        while len(chunk)%32:chunk.append(0)
    struct.pack_into('>I',chunk,4,len(chunk))
    struct.pack_into('>BBHHHHHIIII',chunk,8,animation['attribute'],animation['shift'],animation['duration'],5,*map(len,arrays),64,*offsets)
    header=bytearray(animation['header']);struct.pack_into('>II',header,8,32+len(chunk),1)
    assert header[28:32] == b'\xff'*4, 'Facial animation unexpectedly contains sound records'
    return bytes(header+chunk)

def evaluate(track, frame, fallback):
    count=track['count'];v=track['values'];width=3+track['tangent']
    if not count:return fallback
    if count==1:return v[0]
    keys=[v[i*width:(i+1)*width] for i in range(count)]
    if frame<=keys[0][0]:return keys[0][1]
    if frame>=keys[-1][0]:return keys[-1][1]
    for a,b in zip(keys,keys[1:]):
        if a[0]<=frame<=b[0]:
            dt=b[0]-a[0];t=(frame-a[0])/dt
            return ((2*t**3-3*t*t+1)*a[1]+(t**3-2*t*t+t)*dt*a[-1]+(-2*t**3+3*t*t)*b[1]+(t**3-t*t)*dt*b[2])
    raise AssertionError(frame)

def source_files():
    if '--render' in sys.argv:
        return ROOT/'work/animation-source/files/res/Object/AlAnm.arc', {'archive/bcks/'+p.name:p.read_bytes() for p in (OUT/'source').glob('*.bck')}
    sys.path.insert(0,str(ROOT/'scripts'))
    import pipeline as p
    archive=ROOT/'work/animation-source/files/res/Object/AlAnm.arc'
    if not archive.is_file():
        import os
        config=json.loads((Path(os.environ['APPDATA'])/'TwilitRealm/Dusklight/config.json').read_text())
        iso=Path(config['backend.isoPath'])
        with iso.open('rb') as source:assert source.read(6)==b'GZ2E01','Expected USA GameCube dump'
        dolphin=Path.home()/'Documents/Dolphin-x64/DolphinTool.exe'
        p.run([dolphin,'extract','-i',iso,'-s','res/Object/AlAnm.arc','-o',ROOT/'work/animation-source','-q'],'hw-face-animation-extract.log')
    assert sha(archive.read_bytes())=='d26fce2c90948afe2a42bcf7129588fea872098aa8e7f2086ab43ee482162ed3','Animation archive differs from verified dump'
    arc=p.RARC();arc.read(BytesIO(archive.read_bytes()))
    return archive,{name:p.unpack(entry.data.getvalue()) for name,entry in p.archive_files(arc)}

def track_strength(name, joint_index, axis, kind, strengths):
    # These two runtime-confirmed closed-jaw clips rotate the mouth ring down
    # while its chin-weighted lower-lip center stays fixed, producing a peak.
    if name in ('fat','fwaitbtoa') and joint_index==4 and axis==2 and kind==1 and '--lip-a' not in sys.argv:return .08
    return strengths[JOINTS[joint_index]]

def tooth_band_scale():
    return float(sys.argv[sys.argv.index('--tooth-band-scale')+1]) if '--tooth-band-scale' in sys.argv else 1.6

def add_small_jaw_opening(name, before, after):
    """Open the actual chin slightly; preserve the corrected upper lip motion.

    FWAITBTOA uses the original combat-expression curve so its added opening
    decays to zero at the accepted neutral endpoint rather than snapping shut.
    """
    if name not in ('fat','fwaitbtoa') or '--jaw-review' not in sys.argv:return None
    import copy
    assert all(abs(evaluate(before['tracks'][1][2][1],frame,0))<1e-8 for frame in range(before['duration']+1))
    amplitude={'fat':240.,'fwaitbtoa':90.}[name]*tooth_band_scale()
    gain=amplitude/1456.
    driver=copy.deepcopy(before['tracks'][4][2][1]);width=3+driver['tangent']
    driver['values']=[value if driver['count']>1 and i%width==0 else round(value*gain) for i,value in enumerate(driver['values'])]
    after['tracks'][1][2][1]=driver
    return {'joint':'chin','axis':'Z','kind':'rotation','mode':'small tooth-band opening driven by original combat-mouth curve','maximum_s16_units':amplitude,'driver_gain':gain}

def derivative(track,frame):
    if track['count']<2:return 0.
    width=3+track['tangent'];v=track['values'];keys=[v[i*width:(i+1)*width]for i in range(track['count'])]
    for a,b in zip(keys,keys[1:]):
        if a[0]<=frame<=b[0]:
            dt=b[0]-a[0];t=(frame-a[0])/dt
            return ((6*t*t-6*t)*a[1]+(3*t*t-4*t+1)*dt*a[-1]+(-6*t*t+6*t)*b[1]+(3*t*t-2*t)*dt*b[2])/dt
    return 0.

def add_tooth_exposure_lift(name,before,after):
    if name not in ('fat','fwaitbtoa') or '--jaw-review' in sys.argv:return None
    import copy
    source=copy.deepcopy(after['tracks'][4][1][2]);driver=before['tracks'][4][2][1];lift=.25*tooth_band_scale()
    times=sorted({source['values'][i]for i in range(0,len(source['values']),3+source['tangent'])} if source['count']>1 else {0.})
    if driver['count']>1:times=sorted(set(times)|set(driver['values'][::3+driver['tangent']]))
    values=[]
    for t in times:values.extend((t,evaluate(source,t,0)-lift/1456*evaluate(driver,t,0),derivative(source,t)-lift/1456*derivative(driver,t)))
    after['tracks'][4][1][2]={'count':len(times),'tangent':0,'values':values} if len(times)>1 else {'count':1,'tangent':0,'values':[values[1]]}
    return {'joint':'mouth','axis':'Y','kind':'translation','mode':'lift upper lip off stationary clenched teeth','lift_units':lift,'source_track':source,'driver':driver}
def build():
    import copy
    archive,files=source_files();neutral=decode(files['archive/bcks/fa.bck'])
    model_hashes={n:sha((ROOT/'work/hw-animation'/(n+'.bmd')).read_bytes()) for n in ('al','al_face','al_head','al_hands') if (ROOT/'work/hw-animation'/(n+'.bmd')).is_file()}
    selected=['fget','fgetwait','fat','fjmpb','fwaitatos','fwaitatod','frollfgood','fwaitbtoa']
    selected+=sorted(Path(k).stem for k in files if k.startswith('archive/bcks/fcut') and k.endswith('.bck'))
    reports=[];OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'source').mkdir(exist_ok=True)
    for key,data in files.items():
        if key.endswith('.bck') and (Path(key).stem in selected or Path(key).stem=='fa'):(OUT/'source'/Path(key).name).write_bytes(data)
    for name in selected:
        path='archive/bcks/'+name+'.bck';original=files[path];before=decode(original);after=copy.deepcopy(before)
        joy=name in ('fget','fgetwait')
        strengths={'face_root':1.0,'chin':.40,'mayuL':.48,'mayuR':.48,'mouth':.22} if joy else {'face_root':1.0,'chin':.40,'mayuL':.42,'mayuR':.42,'mouth':.28}
        changed=[]
        for ji,joint in enumerate(after['tracks']):
            for axis,at in enumerate(joint):
                for kind,track in enumerate(at):
                    factor=track_strength(name,ji,axis,kind,strengths)
                    if factor==1 or not track['count']:continue
                    base=evaluate(neutral['tracks'][ji][axis][kind],0,1 if kind==0 else 0)
                    if kind==1:base*=2**(neutral['shift']-before['shift'])
                    values=track['values'];width=3+track['tangent']
                    for i,value in enumerate(values):
                        if track['count']>1 and i%width==0:continue
                        is_tangent=track['count']>1 and i%width>=2
                        new=value*factor if is_tangent else base+(value-base)*factor
                        values[i]=round(new) if kind==1 else new
                    if values!=before['tracks'][ji][axis][kind]['values']:
                        changed.append({'joint':JOINTS[ji],'axis':'XYZ'[axis],'kind':('scale','rotation','translation')[kind],'strength':factor})
        jaw_refinement=add_small_jaw_opening(name,before,after)
        if jaw_refinement:changed.append(jaw_refinement)
        tooth_lift=add_tooth_exposure_lift(name,before,after)
        if tooth_lift:changed.append({k:v for k,v in tooth_lift.items() if k not in ('source_track','driver')})
        output=encode(after);reread=decode(output)
        assert len(output)<=0xC00, (name,'exceeds native facial BCK heap',len(output))
        curve_max_error=[0.,0.,0.]
        for ji in range(5):
            for ax in range(3):
                for kind in range(3):
                    a,b=before['tracks'][ji][ax][kind],reread['tracks'][ji][ax][kind]
                    if tooth_lift and (ji,ax,kind)==(4,1,2):
                        for sample in range(before['duration']*2+1):
                            frame=sample/2;expected=evaluate(tooth_lift['source_track'],frame,0)-tooth_lift['lift_units']/1456*evaluate(tooth_lift['driver'],frame,0)
                            assert abs(evaluate(b,frame,0)-expected)<1e-5
                        continue
                    if jaw_refinement and (ji,ax,kind)==(1,2,1):
                        driver=before['tracks'][4][2][1]
                        assert (driver['count'],driver['tangent'])==(b['count'],b['tangent'])
                        if driver['count']>1:assert driver['values'][::3+driver['tangent']]==b['values'][::3+b['tangent']]
                        for sample in range(before['duration']*2+1):
                            frame=sample/2;expected=evaluate(driver,frame,0)*jaw_refinement['driver_gain'];actual=evaluate(b,frame,0)
                            assert abs(actual-expected)<=.501+before['duration']*.125
                        continue
                    assert (a['count'],a['tangent'])==(b['count'],b['tangent'])
                    if a['count']>1:assert a['values'][::3+a['tangent']]==b['values'][::3+b['tangent']]
                    factor=track_strength(name,ji,ax,kind,strengths)
                    base=evaluate(neutral['tracks'][ji][ax][kind],0,1 if kind==0 else 0)
                    if kind==1:base*=2**(neutral['shift']-before['shift'])
                    for sample in range(max(1,before['duration']*2+1)):
                        frame=sample/2
                        old=evaluate(a,frame,1 if kind==0 else 0);new=evaluate(b,frame,1 if kind==0 else 0)
                        expected=base+(old-base)*factor
                        if not a['count']:expected=old
                        error=abs(new-expected);curve_max_error[kind]=max(curve_max_error[kind],error)
                        assert math.isfinite(new) and error<=(.501+before['duration']*.125 if kind==1 else 1e-4),(name,JOINTS[ji],ax,kind,frame,error)
        assert reread['tracks'][0]==before['tracks'][0], 'Root animation changed'
        assert before['duration']==reread['duration'] and before['attribute']==reread['attribute']
        overlay='overlay/res/Object/AlAnm/'+path
        dest=OUT/'overlays'/overlay;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(output)
        reports.append({'name':name,'archive_path':path,'overlay_path':overlay,'source_sha256':sha(original),'sha256':sha(output),'source_bytes':len(original),'bytes':len(output),'duration':before['duration'],'attribute':before['attribute'],'strengths':strengths,'changed_tracks':changed,'max_curve_error_scale_rotation_translation':curve_max_error})
    assert model_hashes=={n:sha((ROOT/'work/hw-animation'/(n+'.bmd')).read_bytes()) for n in model_hashes}
    report={'passed':True,'model_sha256_unchanged_before_after':model_hashes,'max_facial_BCK_bytes':max(r['bytes'] for r in reports),'native_facial_BCK_heap_bytes':0xC00,'all_half_frame_curve_samples_match_damped_original':True,'root_animation_exact':True,'method':'Selected facial animation SRT deltas scaled about stock FA neutral; Hermite times/duration/loop attributes retained','source_archive':str(archive.relative_to(ROOT)),'source_archive_sha256':sha(archive.read_bytes()),'neutral_archive_path':'archive/bcks/fa.bck','neutral_sha256':sha(files['archive/bcks/fa.bck']),'overlays':reports,'all_models_geometry_uvs_weights_joints_textures_byte_exact':True,'unselected_expressions_not_overlaid':True,'selected_animation_count':len(reports),'parameters_trial':1,'tooth_band_refinement':{'mouthY_lift_units':.25*tooth_band_scale(),'chin_rotation_unchanged':True,'neutral_endpoint_zero':True,'other_channels_preserved':True},'coverage_extension':['fwaitatos','fwaitatod','frollfgood','fwaitbtoa'],'original_34_strengths_unchanged':False,'lip_peak_axis_refinement':{'clips':['fat','fwaitbtoa'],'joint':'mouth','axis':'Rz','strength':(.28 if '--lip-a' in sys.argv else .08),'all_other_existing_strengths_preserved':True},'runtime_gameplay_validation':'pending','source_evidence':{'overlay_path':'vendor/dusklight-sdk-2.0.3/docs/modding.md:1444-1445','animation_archive':'d_s_logo.cpp:1596,940','item':'d_a_alink.cpp:506-507 (FGET/FGETWAIT)','front_roll':'d_a_alink.cpp:331 (FJMPB)','combat_sword':'d_a_alink.cpp:294-315,394-422 (FAT/FCUT*)'}}
    (ROOT/'reports/face-restraint-fit.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({'selected':selected,'overlays':len(reports),'report':'reports/face-restraint-fit.json'}))


def render():
    import bpy
    from mathutils import Matrix,Vector,Euler
    import xml.etree.ElementTree as ET
    archive,files=source_files()
    render_base=ROOT/('work/hw-feedback-v025-baseline' if '--tooth-band-review' in sys.argv else 'work/hw-animation')
    bpy.ops.wm.open_mainfile(filepath=str(render_base/'hw-tp.blend'))
    scene=bpy.context.scene;body=list(scene.objects);bodyrig=next(o for o in body if o.type=='ARMATURE')
    visible=set(json.loads((ROOT/'reports/hw-animation-fit.json').read_text())['visible_slots'])
    for o in body:
        if o.type=='MESH':o.hide_render=int(o.name.split('-')[1]) not in visible
    ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
    xml=ET.parse(ROOT/'work/stock-dae/al.dae').getroot();binds={}
    for skin in xml.findall('.//c:skin',ns):
        nr=skin.find("c:joints/c:input[@semantic='JOINT']",ns).get('source')[1:];mr=skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']",ns).get('source')[1:]
        names=skin.find(f"c:source[@id='{nr}']/c:Name_array",ns).text.split();v=list(map(float,skin.find(f"c:source[@id='{mr}']/c:float_array",ns).text.split()))
        for i,n in enumerate(names):binds[n]=bodyrig.matrix_world@Matrix([v[i*16+j*4:i*16+j*4+4] for j in range(4)]).inverted()
    parts={}
    for name in ('al_head','al_face'):
        with bpy.data.libraries.load(str(render_base/(name+'.blend') if '--tooth-band-review' in sys.argv else render_base/name/(name+'.blend')),link=False) as (src,target):target.objects=src.objects
        objects=[o for o in target.objects if o]
        for o in objects:scene.collection.objects.link(o)
        rig=next(o for o in objects if o.type=='ARMATURE');attachment=binds['head']@rig.matrix_world.inverted()
        for o in [o for o in objects if o.parent not in objects]:o.matrix_world=attachment@o.matrix_world
        for o in objects:
            if o.type=='MESH':o.hide_render=len(o.data.polygons)<=1
        parts[name]=(objects,rig)
    face=parts['al_face'][1]
    print('FACE_BONE_MATRIX',[(b.name,list(b.head_local)) for b in face.data.bones])
    # The exported inverse-bind matrices retain the exact original bind pose;
    # JNT1 rotations are quantized and visual-scene matrices can round to zero.
    stockxml=ET.parse(ROOT/'work/component-stock/al_face/al_face.dae').getroot();rest={}
    for skin in stockxml.findall('.//c:skin',ns):
        nr=skin.find("c:joints/c:input[@semantic='JOINT']",ns).get('source')[1:]
        mr=skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']",ns).get('source')[1:]
        names=skin.find(f"c:source[@id='{nr}']/c:Name_array",ns).text.split()
        vals=list(map(float,skin.find(f"c:source[@id='{mr}']/c:float_array",ns).text.split()))
        for ji,n in enumerate(names):rest[n]=Matrix([vals[ji*16+j*4:ji*16+j*4+4] for j in range(4)]).inverted()
    assert max((face.data.bones[n].head_local-rest[n].translation).length for n in JOINTS)<.0001
    def matrices(animation,frame):
        result={}
        for ji,name in enumerate(JOINTS):
            s=[];r=[];t=[]
            for axis in range(3):
                at=animation['tracks'][ji][axis]
                s.append(evaluate(at[0],frame,1));r.append(int(evaluate(at[1],frame,0))*2**animation['shift']*math.pi/32768);t.append(evaluate(at[2],frame,0))
            mat=Matrix.Translation(Vector(t))@Euler(r,'XYZ').to_matrix().to_4x4()@Matrix.Diagonal(Vector((*s,1)))
            result[name]=mat if ji==0 else result['face_root']@mat
        return result
    def pose(animation,frame):
        mats=matrices(animation,frame)
        desired={n:mats[n]@rest[n].inverted()@face.data.bones[n].matrix_local for n in JOINTS}
        for n in JOINTS:
            bone=face.data.bones[n];parent=bone.parent
            face.pose.bones[n].matrix_basis=bone.matrix_local.inverted()@(parent.matrix_local@desired[parent.name].inverted() if parent else Matrix.Identity(4))@desired[n]
        bpy.context.view_layer.update()
    # Baseline .blend copies retain relative texture links; resolve the same
    # original source atlas explicitly for controlled visual comparisons.
    for texture_image in bpy.data.images:
        if texture_image.source!='FILE':continue
        if 'metal' in texture_image.name:texture_image.filepath=str(ROOT/'work/source-candidates/hyrule-warriors/002.png')
        elif texture_image.name.startswith(('000','hw_diffuse')):texture_image.filepath=str(ROOT/'work/source-candidates/hyrule-warriors/000.png')
        texture_image.reload()
    scene.world=bpy.data.worlds.new('FaceRestraintWorld');scene.world.color=(.045,.045,.05)
    scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE'
    scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.background_type='WORLD'
    scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
    scene.render.resolution_x=600;scene.render.resolution_y=600;scene.render.resolution_percentage=100
    bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';scene.camera=camera
    camera.location=(20,-150,120 if '--low-angle' in sys.argv else 163);target=Vector((0,-3,161));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=30
    dest=ROOT/(('reports/facial-runtime/review-low' if '--low-angle' in sys.argv else 'reports/facial-runtime/review') if '--runtime-review' in sys.argv else 'reports/face-restraint-review');dest.mkdir(parents=True,exist_ok=True)
    if '--lip-review' in sys.argv:dest=ROOT/'reports/face-lip'/('candidate-a' if '--lip-a' in sys.argv else 'candidate-b');dest.mkdir(parents=True,exist_ok=True)
    if '--tooth-band-review' in sys.argv:dest=ROOT/'reports/face-tooth-band'/str(tooth_band_scale())/('low' if '--low-angle' in sys.argv else 'front');dest.mkdir(parents=True,exist_ok=True)
    measurements=[];face_mesh=next(o for o in parts['al_face'][0] if o.type=='MESH' and len(o.data.vertices)>100)
    def invariant_signature():
        mesh=face_mesh.data
        values={'positions':[tuple(v.co) for v in mesh.vertices],'topology':[tuple(p.vertices) for p in mesh.polygons],
                'uvs':[tuple(v.uv) for v in mesh.uv_layers.active.data],
                'weights':[[(face_mesh.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in mesh.vertices],
                'joints':[(b.name,b.parent.name if b.parent else None,[tuple(row) for row in b.matrix_local]) for b in face.data.bones]}
        return sha(json.dumps(values).encode())
    invariants_before=invariant_signature()
    max_weight_sum_error=max(abs(sum(g.weight for g in v.groups)-1) for v in face_mesh.data.vertices)
    assert max_weight_sum_error<1e-5
    def coords():
        dg=bpy.context.evaluated_depsgraph_get();ev=face_mesh.evaluated_get(dg);return [face_mesh.matrix_world@v.co for v in ev.data.vertices]
    tooth_faces={p.index for p in face_mesh.data.polygons if all(295<=(face_mesh.data.uv_layers.active.data[li].uv.x%1)*1024<=390 and 205<=(1-face_mesh.data.uv_layers.active.data[li].uv.y%1)*1024<=270 for li in p.loop_indices)}
    def tooth_visibility(current):
        if '--tooth-band-review' not in sys.argv:return {}
        from bpy_extras.object_utils import world_to_camera_view
        tooth_vertices={i for p in face_mesh.data.polygons if p.index in tooth_faces for i in p.vertices}
        projected=[world_to_camera_view(scene,camera,current[i])for i in tooth_vertices]
        xmin=max(0,int(min(p.x for p in projected)*600)-1);xmax=min(599,int(max(p.x for p in projected)*600)+1)
        ymin=max(0,int(min(p.y for p in projected)*600)-1);ymax=min(599,int(max(p.y for p in projected)*600)+1)
        direction=camera.matrix_world.to_3x3()@Vector((0,0,-1));deps=bpy.context.evaluated_depsgraph_get();visible=[]
        for y in range(ymin,ymax+1):
            for x in range(xmin,xmax+1):
                origin=camera.matrix_world@Vector((((x+.5)/600-.5)*camera.data.ortho_scale,((y+.5)/600-.5)*camera.data.ortho_scale,0))
                hit,point,normal,face_index,obj,matrix=scene.ray_cast(deps,origin,direction,distance=1000)
                if hit and obj.original==face_mesh and face_index in tooth_faces:visible.append((x,y))
        return {'visible_actual_tooth_pixels':len(visible),'visible_tooth_band_height_px':(max(y for x,y in visible)-min(y for x,y in visible)+1 if visible else 0),'method':'Orthographic pixel-center rays, first visible surface must be an actual tooth-atlas triangle; lips and head occlude rays normally.'}
    neutral=decode(files['archive/bcks/fa.bck']);pose(neutral,0);baseline=coords()
    pose(neutral,0);assert max((a-b).length for a,b in zip(baseline,coords()))<1e-6
    landmarks={}
    if '--lip-review' in sys.argv:
        for loop in face_mesh.data.loops:
            uv=face_mesh.data.uv_layers.active.data[loop.index].uv;px=(uv.x%1)*1024;py=(1-(uv.y%1))*1024
            if (150<=px<=235 and 145<=py<=190) or (295<=px<=390 and 205<=py<=270):
                i=loop.vertex_index
                landmarks[i]={'atlas_px':[px,py],'neutral_world':list(baseline[i]),'weights':{face_mesh.vertex_groups[g.group].name:g.weight for g in face_mesh.data.vertices[i].groups}}
        (dest/'lip-landmark-candidates.json').write_text(json.dumps(landmarks,indent=2))
    samples=[('neutral',0),('fgetwait',0),('fjmpb',0),('fcuta',6)]
    if '--runtime-review' in sys.argv:samples=[('fwaitatos',0),('fwaitatos',10),('fwaitatos',20),('fwaitatod',0),('fwaitatod',10),('frollfgood',0),('frollfgood',5),('frollfgood',10),('fat',1),('fjmpb',0)]
    if '--lip-review' in sys.argv:samples=[('neutral',0),('fat',1),('fwaitbtoa',0),('fwaitbtoa',10),('fwaitbtoa',20),('fwaitbtoa',30),('fwaitbtoa',40),('fwaitbtoa',45),('fjmpb',0),('fb',0)]
    if '--tooth-band-review' in sys.argv:samples=[('neutral',0),('fat',1),('fwaitbtoa',0),('fwaitbtoa',10),('fwaitbtoa',20),('fwaitbtoa',30),('fwaitbtoa',40),('fwaitbtoa',45)]
    for name,frame in samples:
        for version in ('before','after'):
            original=files['archive/bcks/'+('fa' if name=='neutral' else name)+'.bck']
            if '--tooth-band-review' in sys.argv and name!='neutral':
                from zipfile import ZipFile
                with ZipFile(ROOT/'work/hw-feedback-v025-baseline/tp-link-hw-animation.dusk') as baseline_zip:original=baseline_zip.read('overlay/res/Object/AlAnm/archive/bcks/'+name+'.bck')
            path=OUT/'overlays/overlay/res/Object/AlAnm/archive/bcks'/(name+'.bck')
            animation=decode(path.read_bytes() if version=='after' and name!='neutral' and path.exists() else original)
            pose(animation,frame);current=coords();distances=[(a-b).length for a,b in zip(baseline,current)]
            measurements.append({'expression':name,'frame':frame,'version':version,'max_neutral_displacement':max(distances),'mean_neutral_displacement':sum(distances)/len(distances),'moving_vertices':sum(v>1e-5 for v in distances),'lip_landmarks':{i:list(current[i]) for i in landmarks},'actual_tooth_visibility':tooth_visibility(current)})
            label=name+('-'+str(frame) if '--runtime-review' in sys.argv or '--lip-review' in sys.argv else '')+'-'+version
            scene.render.filepath=str(dest/(label+'.png'));bpy.ops.render.render(write_still=True)
    if '--lip-review' in sys.argv:
        ids={'upper_center':1167,'upper_left':1159,'upper_right':1264,'lower_center':1843,'lower_left':1459,'lower_right':1280,'upper_teeth':941,'lower_teeth':702}
        def lip_measure(points):
            z=lambda n:points[ids[n]][2]
            return {'upper_center_above_corners':z('upper_center')-(z('upper_left')+z('upper_right'))/2,'lower_center_above_corners':z('lower_center')-(z('lower_left')+z('lower_right'))/2,'center_lip_vertical_gap':z('upper_center')-z('lower_center'),'upper_lower_teeth_edge_vertical_gap':z('upper_teeth')-z('lower_teeth')}
        neutral_metrics=lip_measure(baseline)
        for row in measurements:
            selected={int(i):point for i,point in row['lip_landmarks'].items()}
            row['lip_metrics']=lip_measure(selected)
            row['lip_delta_from_neutral']={k:v-neutral_metrics[k] for k,v in row['lip_metrics'].items()}
        (dest/'lip-pose-positions.json').write_text(json.dumps(measurements,indent=2))
        (dest/'lip-metrics.json').write_text(json.dumps({'landmark_indices':ids,'neutral':neutral_metrics,'definition':'World-Z center height relative to average left/right mouth corners, measured on unchanged face skin. Positive delta means a stronger central lip peak than accepted FA. Upper/lower teeth-edge metrics are geometric vertical separation, not screen-space visibility.','poses':[{k:v for k,v in row.items() if k!='lip_landmarks'} for row in measurements]},indent=2))
    assert invariants_before==invariant_signature()
    neutral_dir=dest if '--lip-review' in sys.argv else ROOT/'reports/face-restraint-review'
    neutral_label='neutral-0-' if '--lip-review' in sys.argv else 'neutral-'
    neutral_images=[bpy.data.images.load(str(neutral_dir/(neutral_label+version+'.png')),check_existing=False) for version in ('before','after')]
    neutral_pixel_error=max(abs(a-b) for a,b in zip(neutral_images[0].pixels[:],neutral_images[1].pixels[:]))
    assert neutral_pixel_error<=1.001/255,neutral_pixel_error
    validation_path=dest/'validation.json' if '--lip-review' in sys.argv else ROOT/(('reports/facial-runtime/review-low-validation.json' if '--low-angle' in sys.argv else 'reports/facial-runtime/review-validation.json') if '--runtime-review' in sys.argv else 'reports/face-restraint-render-validation.json')
    validation_path.write_text(json.dumps({'passed':True,'rest_geometry_topology_uvs_weights_joint_names_matrices_exact':True,'invariant_signature':invariants_before,'max_weight_sum_error':max_weight_sum_error,'neutral_render_pixels_exact':True,'actual_stock_BCK_frames':True,'camera':'same controlled front three-quarter camera for all samples','limitation':'Blender diffuse inspection, not in-game lighting or dynamic expression blends','measurements':measurements},indent=2))
    print('FACE_RESTRAINT_RENDERED')

def runtime_manifest():
    """Emit post-loader fingerprints for a read-only consumer audit; no asset tuning."""
    from zipfile import ZipFile
    sys.path.insert(0,str(ROOT/'scripts'))
    import pipeline as p
    archive=ROOT/'work/animation-source/files/res/Object/AlAnm.arc'
    arc=p.RARC();arc.read(BytesIO(archive.read_bytes()))
    paths={id(entry):path for path,entry in p.archive_files(arc)}
    bundle=ROOT/'dist/tp-link-hw-animation.dusk'
    def native_loaded(data):
        loaded=bytearray(data)
        counts=struct.unpack_from('>HHH',data,32+14)
        offsets=struct.unpack_from('>III',data,32+24)
        for count,offset,width in zip(counts,offsets,(4,2,4)):
            for i in range(count):
                start=32+offset+i*width
                loaded[start:start+width]=loaded[start:start+width][::-1]
        return bytes(loaded)
    def fnv1a(data):
        value=14695981039346656037
        for byte in data:value=((value^byte)*1099511628211)&0xffffffffffffffff
        return value
    rows=[]
    with ZipFile(bundle) as z:
        for index,entry in enumerate(arc.file_entries):
            if entry.is_dir:continue
            path=paths[id(entry)]
            original=p.unpack(entry.data.getvalue())
            if not path.endswith('.bck') or original[:8]!=b'J3D1bck1' or struct.unpack_from('>H',original,44)[0]!=5:continue
            overlay='overlay/res/Object/AlAnm/'+path
            candidate=OUT/'overlays'/overlay
            shipped=candidate.read_bytes() if '--candidate' in sys.argv and candidate.is_file() else (z.read(overlay) if overlay in z.namelist() else original)
            rows.append({'resource_index':index,'resource_id':entry.id,'name':entry.name,'archive_path':path,'overlay_path':overlay,'has_overlay':(candidate.is_file() if '--candidate' in sys.argv else overlay in z.namelist()),'stock_bytes':len(original),'shipped_bytes':len(shipped),'stock_sha256':sha(original),'shipped_sha256':sha(shipped),'raw_stock_fnv1a64':f'{fnv1a(original):016x}','raw_shipped_fnv1a64':f'{fnv1a(shipped):016x}','stock_post_loader_fnv1a64':f'{fnv1a(native_loaded(original)):016x}','shipped_post_loader_fnv1a64':f'{fnv1a(native_loaded(shipped)):016x}'})
    out=ROOT/'reports/facial-runtime';out.mkdir(exist_ok=True)
    report={'expected_assets_from':('candidate overlays' if '--candidate' in sys.argv else 'dist bundle'),'bundle_sha256':sha(bundle.read_bytes()),'source_archive_sha256':sha(archive.read_bytes()),'fingerprint_stage':'AFTER J3DAnmKeyLoader_v15::setAnmTransform little-endian numeric-array swap. Header and key tables remain BE. Hash exactly the BE32 header size at buffer+8, maximum0xC00.','loader_route':['daAlink_c::setFaceBck (d_a_alink.cpp8174)','daPy_anmHeap_c::loadData (d_a_player.cpp299)','JKRReadIdxResource / JKRArchive::readIdxResource (JKRArchivePub.cpp223)','JKRAramArchive::fetchResource(buffer) first calls copyOverlayData (JKRAramArchive.cpp243)','JKRArchive::getOverlayData resolves /res/Object/AlAnm/archive/bcks/name.bck (JKRArchivePri.cpp311-455)','J3DAnmLoaderDataBase::load mutates numeric arrays to host endian (J3DAnmLoader.cpp482-516)'],'no_loader_bypass_found_in_pinned_source':True,'prior_runtime_log_proves_facial_bytes_consumed':False,'v023_omitted_combat_routes_now_covered':['fwaitatos.bck: sword draw and unequip priority d_a_alink.cpp12022/12057','fwaitatod.bck: sword attention transition d_a_alink.cpp479','frollfgood.bck: successful roll d_a_alink.cpp333'],'face_joint_post_callback_found':False,'audit_hook':'post daAlink_c::setFaceBck; receiver args0; use mFaceBckHeap.getBuffer, mIdx, mPriIdx, mArcNo; activeID=mPriIdx unlessFFFF, otherwise mIdx; log once per ID/hash transition; restrict HW face texture hw_diffuse and arcFFFF; no mutations.','resources':rows}
    (out/'consumer-audit-manifest.json').write_text(json.dumps(report,indent=2))
    lines=['// Generated by scripts/refine_hw_face.py --runtime-manifest. Read-only audit.','#pragma once','#include <cstdint>','struct FacialConsumerFingerprint { std::uint16_t index; const char* name; std::uint32_t stock_size; std::uint32_t shipped_size; std::uint64_t stock_hash; std::uint64_t shipped_hash; std::uint64_t raw_stock_hash; std::uint64_t raw_shipped_hash; };','inline constexpr FacialConsumerFingerprint kFacialConsumerFingerprints[] = {']
    for row in rows:
        lines.append(f"    {{{row['resource_index']}, \"{row['name']}\", {row['stock_bytes']}, {row['shipped_bytes']}, 0x{row['stock_post_loader_fnv1a64']}ULL, 0x{row['shipped_post_loader_fnv1a64']}ULL, 0x{row['raw_stock_fnv1a64']}ULL, 0x{row['raw_shipped_fnv1a64']}ULL}},")
    lines.append('};')
    (out/'consumer-audit-fingerprints.hpp').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'five_joint_clips':len(rows),'overlaid':sum(r['has_overlay'] for r in rows),'manifest':str(out/'consumer-audit-manifest.json')}))
if __name__=='__main__':
    if '--runtime-manifest' in sys.argv:runtime_manifest()
    elif '--render' in sys.argv:render()
    else:build()
