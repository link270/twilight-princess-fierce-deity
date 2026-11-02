"""Verify a hand-only revision against the preserved v0.2.1 Blender/bundle baseline."""
import bpy, hashlib, json, struct, sys
from pathlib import Path
from zipfile import ZipFile
from mathutils import Vector
ROOT=Path(sys.argv[sys.argv.index('--')+1])
BASE=ROOT/'work/hw-hand-grips-v021-baseline'

def snapshot(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    result={}
    for obj in bpy.data.objects:
        if obj.type!='MESH': continue
        key=obj.data.materials[0].name
        assert key not in result,key
        result[key]={
            'points':[tuple(v.co) for v in obj.data.vertices],
            'world':tuple(tuple(row) for row in obj.matrix_world),
            'faces':[tuple(p.vertices) for p in obj.data.polygons],
            'uvs':[[tuple(loop.uv) for loop in layer.data] for layer in obj.data.uv_layers],
            'weights':[{obj.vertex_groups[g.group].name:g.weight for g in v.groups} for v in obj.data.vertices],
            'smooth':[p.use_smooth for p in obj.data.polygons],
        }
    return result

def compare(before,after,allowed):
    assert before.keys()==after.keys()
    report={}
    for key,old in before.items():
        new=after[key]
        for field in ('world','faces','uvs','weights','smooth'):
            assert old[field]==new[field],(key,field)
        assert len(old['points'])==len(new['points']),key
        shift=max(((Vector(a)-Vector(b)).length for a,b in zip(old['points'],new['points'])),default=0.)
        if key not in allowed: assert shift==0,(key,shift)
        else: assert shift>0,(key,'expected pose change missing')
        report[key]={'changed':shift>0,'max_position_change':shift,'vertices':len(old['points'])}
    return report

old_body=snapshot(BASE/'hw-tp.blend');new_body=snapshot(ROOT/'work/hw-animation/hw-tp.blend')
body_allowed={key for key in old_body if any('al_hand'+side+'A_m' in key for side in ('L','R'))}
assert len(body_allowed)==2
body=compare(old_body,new_body,body_allowed)
# Imported component material names carry their original numeric prefixes.
old=snapshot(BASE/'al_hands.blend');new=snapshot(ROOT/'work/hw-animation/al_hands/al_hands.blend')
allowed={key for key in old if any('al_hand'+slot+'_m' in key for slot in ('LB','LC','LG','RC','RG'))}
hands=compare(old,new,allowed)

def sections(data):
    count=struct.unpack_from('>I',data,12)[0]; offset=32; result={}
    for _ in range(count):
        name=data[offset:offset+4].decode('ascii'); size=struct.unpack_from('>I',data,offset+4)[0]
        result[name]=data[offset:offset+size]; offset+=size
    assert offset==len(data)
    return result

prefix='overlay/res/Object/Kmdl/archive/bmwr/'
with ZipFile(BASE/'tp-link-hw-animation.dusk') as z: before={n:z.read(prefix+n+'.bmd') for n in ('al','al_head','al_face','al_hands')}
with ZipFile(ROOT/'dist/tp-link-hw-animation.dusk') as z: after={n:z.read(prefix+n+'.bmd') for n in before}
for n in ('al_head','al_face'): assert before[n]==after[n],n
chunks={}
for n in ('al','al_hands'):
    a,b=sections(before[n]),sections(after[n])
    for field in ('INF1','JNT1','MAT3','TEX1'): assert a[field]==b[field],(n,field)
    chunks[n]={field:True for field in ('INF1','JNT1','MAT3','TEX1')}
originals={
    'work/original/al.bmd':'291975862d1abaaab53c755f8818fe97bc7e461f0e9e3ca00db4d277af0749f7',
    'work/dump/files/res/Object/Kmdl.arc':'3094eefd64c82944320e368746aa6ef9eed1f8b6955a8c6a4fcb1519df478c80',
}
for path,digest in originals.items(): assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,path
report={
    'passed':True,'baseline':str(BASE),'body_meshes':body,'alternate_hand_meshes':hands,
    'body_changes_only_A_hands':True,'other_16_body_meshes_exact_including_boots':True,
    'unchanged_gestures_exact':True,'all_UVs_topology_target_weights_exact':True,
    'head_and_face_BMDs_byte_exact':True,'body_and_hand_preserved_chunks':chunks,
    'original_model_and_archive_hashes_unchanged':True,
    'native_attachment_sha256':hashlib.sha256((ROOT/'dist/tp-link-hw-attachment.dusk').read_bytes()).hexdigest(),
}
assert report['native_attachment_sha256']=='9e0bdf65e187d989a85e4f0de259a88c7f6e7f2ebfe22276ebba8342feb124b0'
(ROOT/'reports/hw-hand-grips-scope.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('HAND_ONLY_SCOPE_PASSED: body2 and alternate5 changed; other body/gestures, textures/materials, head/face and originals preserved')
