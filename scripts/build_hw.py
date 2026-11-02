"""Build and validate the first HW/TP asset-only prototype; originals remain read-only."""
from __future__ import annotations
import argparse
import copy
import shutil
import json
from io import BytesIO
from pathlib import Path
import struct
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import pipeline as p

OUT = p.ROOT / 'work/hw-prototype'
NS = {'c':'http://www.collada.org/2005/11/COLLADASchema'}
METAL_MATERIALS={'al_upbody_m','al_lowbody_m','al_armL_m','al_armR_m','al_arm_m'}
METAL_GAIN={'R':.60,'G':.68,'B':.78,'A':1.0}


def prepare():
    arc=p.RARC()
    arc.read(BytesIO((p.ROOT/'work/dump/files/res/Object/Kmdl.arc').read_bytes()))
    files=dict(p.archive_files(arc))
    for name in ('al_head','al_face','al_hands'):
        data=p.unpack(files['archive/bmwr/'+name+'.bmd'].data.getvalue())
        dest=p.ROOT/'work/original'/(name+'.bmd')
        if dest.exists() and dest.read_bytes()!=data:
            raise ValueError('Refusing to overwrite a different original: '+str(dest))
        if not dest.exists(): dest.write_bytes(data)


def fit():
    archive=p.ROOT/'work/source-candidates/hyrule-warriors.zip'
    assert p.sha(archive.read_bytes())=='944d2de7a6ba3dd124df04103cddcd5ec658b3f643a6ca411d9c603e8ef8015e'
    with ZipFile(archive) as package:
        for name in ('model.dae','000.png','002.png'):
            assert package.read('Young Link/Fierce Deity Link/'+name)==(p.ROOT/'work/source-candidates/hyrule-warriors'/name).read_bytes()
    prepare()
    p.run([p.BLENDER,'-b','--factory-startup','--python-exit-code','1','--python',
           p.ROOT/'scripts/fit_hw.py','--',p.ROOT],'hw-fit.log')


def restore_metal_detail(mat):
    """Diffuse + restrained source metal detail, then original TP lighting/tint stage."""
    original=copy.deepcopy(mat['TevStages'][0])
    diffuse=copy.deepcopy(original)
    diffuse.update(ColorInA='Zero',ColorInB='Zero',ColorInC='Zero',ColorInD='TexColor',
                   ColorScale='Scale_1')
    metal=copy.deepcopy(diffuse)
    metal.update(ColorInA='Zero',ColorInB='TexColor',ColorInC='Konst',ColorInD='ColorPrev',
                 AlphaInA='Zero',AlphaInB='Zero',AlphaInC='Zero',AlphaInD='AlphaPrev')
    lit=copy.deepcopy(original)
    lit.update(ColorInA='Zero',ColorInB='ColorPrev',ColorInC='RasColor',
               AlphaInA='Zero',AlphaInB='Zero',AlphaInC='Zero',AlphaInD='AlphaPrev')
    mat['TextureNames'][1]='hw_metal:0'
    mat['TevStages']=[diffuse,metal,lit]+[None]*13
    mat['TevOrders']=[{'TexCoord':'TexCoord0','TexMap':'TexMap0','ChannelId':'Color0A0'},
                      {'TexCoord':'TexCoord0','TexMap':'TexMap1','ChannelId':'Color0A0'},
                      {'TexCoord':'Null','TexMap':'Null','ChannelId':'Color0A0'}]+[None]*13
    mat['KonstColors'][1]=METAL_GAIN.copy()
    mat['ColorSels'][1]='KCSel_K1'
    # Each of the three stages needs its own swap selector (identity).
    mat['SwapModes'][1]=copy.deepcopy(mat['SwapModes'][0])
    mat['SwapModes'][2]=copy.deepcopy(mat['SwapModes'][0])


def presets():
    mats = json.loads((p.ROOT/'work/stock-dae/al_materials.json').read_text())
    for mat in mats:
        mat['TextureNames'] = ['hw_diffuse:0'] + ['']*7
        mat['CullMode'] = 'Back'  # Aurora rejects GX_CULL_ALL; retain tiny placeholder triangles.
        if mat['Name'] in METAL_MATERIALS: restore_metal_detail(mat)
    (OUT/'materials.json').write_text(json.dumps(mats,indent=2))
    header = json.loads((p.ROOT/'work/stock-dae/al_tex_headers.json').read_text())[0]
    header.update(Name='hw_diffuse',Format='CMPR',MipMap=0)
    metal_header=copy.deepcopy(header);metal_header['Name']='hw_metal'
    (OUT/'texture-headers.json').write_text(json.dumps([header,metal_header],indent=2))
    shutil.copy2(p.ROOT/'work/source-candidates/hyrule-warriors/002.png',OUT/'hw_metal.png')


def hidden_component(data):
    """Replace component display-list commands with GX NOPs, retaining every slot."""
    chunks=p.sections(data)
    shape=bytearray(chunks['SHP1'])
    primitive,matrix=struct.unpack_from('>II',shape,0x20)
    assert 0 < primitive < matrix < len(shape)
    # These bounds come from SHP1's primitive-data and matrix-group tables.
    # Headers, packet sizes, joint matrix groups and all other BMD sections survive.
    shape[primitive:matrix]=bytes(matrix-primitive)
    chunks['SHP1']=bytes(shape)
    result=p.assemble(data,chunks)
    assert all(p.sections(result)[n]==v for n,v in p.sections(data).items() if n!='SHP1')
    return result


def convert(*, hide_components=True):
    presets()
    rawpath = OUT/'al-raw.bmd'
    # This SuperBMD build can return zero on JSON errors; never accept stale output.
    if rawpath.exists(): rawpath.unlink()
    p.run([p.SUPERBMD,OUT/'al-export.dae',rawpath,'-x',OUT/'texture-headers.json',
           '-m',OUT/'materials.json','-t','all','--degeneratetri','--onematpermesh'], 'hw-convert.log')
    if not rawpath.is_file(): raise RuntimeError('SuperBMD produced no model; inspect reports/hw-convert.log')
    original, raw = p.ORIGINAL.read_bytes(), rawpath.read_bytes()
    before, after = p.inspect(original), p.inspect(raw)
    for field in ('joint_names','joint_parents','shape_materials','shape_count'):
        if before[field] != after[field]:
            p.report('hw-rejected',{'mismatch':field,'original':before,'raw':after})
            raise ValueError('Unsafe original hierarchy graft: '+field)
    assert set(before['material_names']) == set(after['material_names'])
    chunks = p.sections(raw)
    mat = p.J3DFile(BytesIO(raw)).mat3
    table = struct.unpack_from('>I',chunks['MAT3'],0x10)[0]
    remaps = struct.unpack_from('>'+'H'*len(after['material_names']),chunks['MAT3'],table)
    order = [after['material_names'].index(n) for n in before['material_names']]
    mat.data.seek(table)
    mat.data.write(struct.pack('>'+'H'*len(order),*(remaps[i] for i in order)))
    mat.write_string_table(mat.string_table_offset,before['material_names'])
    chunks['MAT3'] = mat.data.getvalue()
    for name in ('INF1','JNT1'): chunks[name] = p.sections(original)[name]
    final = p.assemble(raw,chunks)
    (OUT/'al.bmd').write_bytes(final)
    parts = {}
    # Animation builds supply their own visible components.
    for name in (('al_head','al_face','al_hands') if hide_components else ()):
        original_part = p.ROOT/'work/original'/(name+'.bmd')
        assert original_part.is_file(), 'Extract original components first: '+str(original_part)
        hidden = hidden_component(original_part.read_bytes())
        (OUT/(name+'.bmd')).write_bytes(hidden)
        parts[name] = {'original_sha256':p.sha(original_part.read_bytes()),'sha256':p.sha(hidden),
                       'changed_sections':['SHP1'],'method':'GX NOP display lists, original slots retained'}
    p.report('hw-conversion',{'original':before,'raw':after,'final':p.inspect(final),
                            'copied_sections':['INF1','JNT1'],'components':parts,
                            'runtime_visual_validation':'pending'})


def dae(path):
    root = ET.parse(path).getroot()
    geometries = []
    for geo in root.findall('.//c:geometry',NS):
        mesh=geo.find('c:mesh',NS)
        ref=mesh.find("c:vertices/c:input[@semantic='POSITION']",NS).get('source')[1:]
        values=list(map(float,mesh.find(f"c:source[@id='{ref}']/c:float_array",NS).text.split()))
        geometries.append(list(zip(values[::3],values[1::3],values[2::3])))
    binds=[]
    for skin in root.findall('.//c:skin',NS):
        name_ref=skin.find("c:joints/c:input[@semantic='JOINT']",NS).get('source')[1:]
        matrix_ref=skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']",NS).get('source')[1:]
        names=skin.find(f"c:source[@id='{name_ref}']/c:Name_array",NS).text.split()
        values=list(map(float,skin.find(f"c:source[@id='{matrix_ref}']/c:float_array",NS).text.split()))
        binds.append({n:values[i*16:(i+1)*16] for i,n in enumerate(names)})
    return geometries,binds


def validate():
    dest=OUT/'reimport';dest.mkdir(exist_ok=True)
    p.run([p.SUPERBMD,OUT/'al.bmd',dest/'al.dae'],'hw-reimport.log')
    expected, binds = dae(OUT/'al-export.dae')
    actual, actual_binds = dae(dest/'al.dae')
    assert len(expected)==len(actual)==18
    # Blender KD trees perform the independent geometry/weight comparison efficiently.
    p.run([p.BLENDER,'-b','--factory-startup','--python-exit-code','1','--python',
           p.ROOT/'scripts/validate_hw.py','--',p.ROOT],'hw-validate-blender.log')
    geometry=json.loads((p.ROOT/'reports/hw-geometry-validation.json').read_text())
    assert geometry['passed'], geometry
    original_binds={n:matrix for bind in dae(p.ROOT/'work/stock-dae/al.dae')[1] for n,matrix in bind.items()}
    # Stock meshes do not weight the identity root; placeholders do.
    original_binds['center']=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]
    maximum=0
    for bind in actual_binds:
        for n,values in bind.items():
            assert n in original_binds,n
            maximum=max(maximum,max(abs(a-b) for a,b in zip(values,original_binds[n])))
    assert maximum <= .001, maximum
    original=p.sections(p.ORIGINAL.read_bytes());final=p.sections((OUT/'al.bmd').read_bytes())
    assert all(original[n]==final[n] for n in ('INF1','JNT1'))
    textures=p.inspect((OUT/'al.bmd').read_bytes())['textures']
    assert {t['name'] for t in textures}=={'hw_diffuse','hw_metal'} and len(textures)==2
    assert all(t['width']==1024 and t['height']==1024 and t['format']=='CMPR' for t in textures)
    mats=json.loads((dest/'al_materials.json').read_text())
    assert [m['Name'] for m in mats]==p.inspect(p.ORIGINAL.read_bytes())['material_names']
    assert all(m['CullMode'] in ('Back','Front','None') for m in mats), 'Aurora rejects Cull All'
    for mat in mats:
        if mat['Name'] in METAL_MATERIALS:
            assert mat['TextureNames'][:2]==['hw_diffuse:0','hw_metal:0']
            assert len([stage for stage in mat['TevStages'] if stage])==3
    components={}
    for name in ('al_head','al_face','al_hands'):
        data=(OUT/(name+'.bmd')).read_bytes()
        old=(p.ROOT/'work/original'/(name+'.bmd')).read_bytes()
        assert data==hidden_component(old)
        assert p.inspect(data)['material_names']==p.inspect(old)['material_names']
        components[name]={'draw_commands':'GX NOP only','original_sections_except_SHP1_exact':True}
    baseline=p.ROOT/'work/hw-fit-baseline/al.bmd'
    fitting_preservation=None
    if baseline.exists():
        previous=p.sections(baseline.read_bytes())
        preserved=['INF1','JNT1','MAT3','TEX1']
        assert all(previous[n]==final[n] for n in preserved), 'Fit cleanup altered preserved data'
        fitting_preservation={'exact_sections':preserved,'colors_and_rig_byte_identical':True,'weight_semantics_verified_by_blender':True}
    p.report('hw-validation',{'passed':True,'models':{n:p.sha((OUT/(n+'.bmd')).read_bytes())
             for n in ('al','al_head','al_face','al_hands')},'geometry':geometry,
             'max_inverse_bind_matrix_delta':maximum,'original_INF1_JNT1_exact':True,'hidden_components':components,
             'texture':textures,'fitting_preservation':fitting_preservation,'runtime_visual_validation':'pending'})


def build():
    validation=json.loads((p.ROOT/'reports/hw-validation.json').read_text())
    assert validation['passed']
    manifest={'id':'local.mitch.tp_link_hw','name':'Fierce Deity HW - Prototype', 'version':'0.1.3',
              'author':'Mitch','description':'HW Fierce Deity fitted to the original TP rig. Hero Clothes only. Fixed expression, rigid cap and open fingers. Silver armor and rounded rear boot folds. Original back shape; optional native equipment attachment companion. Facial/hand animation unfinished.'}
    entries={'mod.json':json.dumps(manifest,indent=2).encode()}
    for name,expected in validation['models'].items():
        data=(OUT/(name+'.bmd')).read_bytes();assert p.sha(data)==expected
        entries['overlay/res/Object/Kmdl/archive/bmwr/'+name+'.bmd']=data
    path=p.ROOT/'dist/tp-link-hw.dusk'
    with ZipFile(path,'w',ZIP_DEFLATED) as bundle:
        for name,data in entries.items():
            info=ZipInfo(name,(2026,11,1,0,0,0));info.compress_type=ZIP_DEFLATED
            bundle.writestr(info,data)
    with ZipFile(path) as bundle:
        assert bundle.testzip() is None and set(bundle.namelist())==set(entries)
        assert all(bundle.read(name)==data for name,data in entries.items())
    p.report('bundle-hw',{'file':str(path),'sha256':p.sha(path.read_bytes()),
                        'bytes':path.stat().st_size,'entries':list(entries),'runtime_visual_validation':'pending'})
    print(path)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step',choices=('prepare','fit','convert','validate','build'))
    globals()[parser.parse_args().step]()
