"""Build a separate asset-only Midna Majora helmet prototype. ISO is read-only."""
import json
import os
import copy
import math
import xml.etree.ElementTree as ET
from io import BytesIO
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from PIL import Image
import pipeline as p
from midna_mask_hud import build_icon, OVERLAY as HUD_OVERLAY

OUT = p.ROOT/'work/midna-mask'
SOURCE_PAGE = 'https://models.spriters-resource.com/nintendo_switch/hyrulewarriorsdefinitiveedition/asset/308356/'
SPECS = [('Wmdl','archive/bmdr/md_mask.bmd','normal-mask'),
         ('Wmdl','archive/bmdv/md.bmd','body'),
         ('Midna','archive/bmde/s_md_mask.bmd','shadow-mask')]

def dae(path):
    """Read conversion evidence without depending on the separate Link builder."""
    ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
    root=ET.parse(path).getroot()
    geometries=[]
    for geo in root.findall('.//c:geometry',ns):
        mesh=geo.find('c:mesh',ns)
        ref=mesh.find("c:vertices/c:input[@semantic='POSITION']",ns).get('source')[1:]
        values=list(map(float,mesh.find(f"c:source[@id='{ref}']/c:float_array",ns).text.split()))
        geometries.append(list(zip(values[::3],values[1::3],values[2::3])))
    binds=[]
    for skin in root.findall('.//c:skin',ns):
        nr=skin.find("c:joints/c:input[@semantic='JOINT']",ns).get('source')[1:]
        mr=skin.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']",ns).get('source')[1:]
        names=skin.find(f"c:source[@id='{nr}']/c:Name_array",ns).text.split()
        values=list(map(float,skin.find(f"c:source[@id='{mr}']/c:float_array",ns).text.split()))
        binds.append({name:values[i*16:(i+1)*16] for i,name in enumerate(names)})
    return geometries,binds

def add_eye_glow(material, header):
    """Add a low-intensity, unlit eye texture after the original lighting stage."""
    source=Image.open(OUT/'majora_hw.png').convert('RGBA')
    assert source.size==(1024,1024)
    glow=Image.new('RGBA',source.size,(0,0,0,255))
    # Both modeled eyes share this circular island in the inspected HW atlas.
    for y in range(421,510):
        for x in range(816,905):
            distance=math.hypot(x-860,y-465)
            strength=max(0,min(1,(42-distance)/5))
            r,g,b,_=source.getpixel((x,y))
            glow.putpixel((x,y),(round(r*strength),round(g*strength),round(b*strength),255))
    glow.save(OUT/'majora_eyes.png')
    assert any(glow.getpixel((x,y))[:3]!=(0,0,0) for y in range(425,506) for x in range(820,901))
    stage=copy.deepcopy(material['TevStages'][0])
    stage.update(ColorInA='Zero',ColorInB='TexColor',ColorInC='Konst',ColorInD='ColorPrev',
        ColorScale='Scale_1',AlphaInA='Zero',AlphaInB='Zero',AlphaInC='Zero',AlphaInD='AlphaPrev',
        AlphaScale='Scale_1')
    material['TextureNames'][1]='majora_eyes:0'
    material['TevStages'][1]=stage
    material['TevOrders'][1]={'TexCoord':'TexCoord0','TexMap':'TexMap1','ChannelId':'Color0A0'}
    material['KonstColors'][1]={'R':.2,'G':.2,'B':.2,'A':1.0}
    material['ColorSels'][1]='KCSel_K1'
    material['SwapModes'][1]=copy.deepcopy(material['SwapModes'][0])
    eye_header=copy.deepcopy(header);eye_header['Name']='majora_eyes'
    return eye_header

def build():
    archive=OUT/'source/skull-kid-hw.zip'
    if not archive.is_file():
        raise FileNotFoundError(f'Download Skull Kid from {SOURCE_PAGE} to {archive}')
    if p.sha(archive.read_bytes())!='8c1c161ab032541b550e32994f08155b08f8e3afe4746c5cd27103f23f4a36d0':
        raise ValueError('Source archive differs from the inspected Skull Kid submission')
    with ZipFile(archive) as z:
        for name in ('model.dae','000.png'):
            (OUT/'source'/name).write_bytes(z.read('Skull Kid/'+name))
    Image.open(OUT/'source/000.png').save(OUT/'majora_hw.png')
    config=json.loads((p.Path(os.environ['APPDATA'])/'TwilitRealm/Dusklight/config.json').read_text())
    iso=p.Path(config['backend.isoPath'])
    with iso.open('rb') as f:
        if f.read(6)!=b'GZ2E01': raise ValueError('Prototype verified for USA GameCube GZ2E01 only')
    originals={}
    for arcname,member,label in SPECS:
        dump=OUT/f'dump/files/res/Object/{arcname}.arc'
        if not dump.exists():
            p.run([p.Path.home()/'Documents/Dolphin-x64/DolphinTool.exe','extract',
                   '-i',iso,'-s',f'res/Object/{arcname}.arc','-o',OUT/'dump','-q'],f'midna-extract-{arcname}.log')
        arc=p.RARC();arc.read(BytesIO(dump.read_bytes()))
        data=p.unpack(dict(p.archive_files(arc))[member].data.getvalue())
        folder=OUT/label;folder.mkdir(exist_ok=True)
        original=folder/f'{label}.bmd'
        if original.exists() and original.read_bytes()!=data: raise ValueError('Original mismatch: '+label)
        original.write_bytes(data);originals[label]=data
        p.run([p.SUPERBMD,original,folder/f'{label}.dae'],f'midna-{label}-export.log')
    p.run([p.BLENDER,'-b','--factory-startup','--python-exit-code','1','--python',
           p.ROOT/'scripts/fit_midna_mask.py','--',p.ROOT],'midna-fit.log')
    p.run([p.BLENDER,'-b','--factory-startup','--python-exit-code','1','--python',
           p.ROOT/'scripts/verify_midna_mask_fit.py','--',p.ROOT],'midna-mask-eye-coverage.log')
    mats=json.loads((OUT/'normal-mask/normal-mask_materials.json').read_text())
    mats[0]['TextureNames'][0]='majora_hw:0'
    headers=json.loads((OUT/'normal-mask/normal-mask_tex_headers.json').read_text())
    headers[0]['Name']='majora_hw'
    headers.append(add_eye_glow(mats[0],headers[0]))
    (OUT/'materials.json').write_text(json.dumps(mats,indent=2))
    (OUT/'headers.json').write_text(json.dumps(headers,indent=2))
    rawpath=OUT/'mask-raw.bmd'
    if rawpath.exists(): rawpath.unlink()
    p.run([p.SUPERBMD,OUT/'mask-export.dae',rawpath,'-x',OUT/'headers.json',
           '-m',OUT/'materials.json','-t','all','--degeneratetri','--onematpermesh'],'midna-convert.log')
    raw=rawpath.read_bytes();old=originals['normal-mask']
    for field in ('joint_names','joint_parents','shape_count','shape_materials','material_names'):
        assert p.inspect(raw)[field]==p.inspect(old)[field],field
    models={}
    geometry_errors={}
    for label in ('normal-mask','shadow-mask'):
        chunks=p.sections(raw);stock=p.sections(originals[label])
        for name in ('INF1','JNT1'): chunks[name]=stock[name]
        if label=='shadow-mask':
            # Preserve the stock shadow material and its BTK/BRK bindings exactly.
            for name in ('MAT3','TEX1'): chunks[name]=stock[name]
        data=p.assemble(raw,chunks);models[label]=data
        (OUT/f'{label}.bmd').write_bytes(data)
        dest=OUT/f'verify-{label}';dest.mkdir(exist_ok=True)
        p.run([p.SUPERBMD,OUT/f'{label}.bmd',dest/'mask.dae'],f'midna-verify-{label}.log')
        expected,binds=dae(OUT/'mask-export.dae');actual,actual_binds=dae(dest/'mask.dae')
        assert len(expected)==len(actual)==1
        # Bidirectional positional comparison tolerates converter vertex splitting.
        distance=lambda a,b: sum((x-y)**2 for x,y in zip(a,b))**.5
        error=max(max(min(distance(a,b) for b in target) for a in source)
                  for source,target in ((expected[0],actual[0]),(actual[0],expected[0])))
        assert error<.001,error
        geometry_errors[label]=error
        stock_binds=dae(OUT/f'{label}/{label}.dae')[1]
        assert len(actual_binds)==len(stock_binds)==1
        assert set(actual_binds[0])==set(stock_binds[0])=={'md_mask'}
        assert max(abs(a-b) for a,b in zip(actual_binds[0]['md_mask'],stock_binds[0]['md_mask']))<.001
        for name in ('INF1','JNT1'):
            assert p.sections(data)[name]==stock[name]
        if label=='shadow-mask':
            assert all(p.sections(data)[n]==stock[n] for n in ('MAT3','TEX1'))
        else:
            assert json.loads((dest/f'{label}_materials.json').read_text())==mats
            assert {t['name'] for t in p.inspect(data)['textures']}=={'majora_hw','majora_eyes'}
            # The added stage contributes only the eye map, independently of light.
            assert mats[0]['TevStages'][1]['ColorInC']=='Konst'
            assert mats[0]['TevStages'][1]['ColorInD']=='ColorPrev'
            model=p.J3DFile(BytesIO(data))
            emission=model.tex1.textures[model.tex1.texture_names.index('majora_eyes')].render().convert('RGB')
            bounds=emission.getbbox()
            assert bounds and bounds[0]>=812 and bounds[1]>=416 and bounds[2]<=908 and bounds[3]<=512
        print(label,'geometry error',error)
    manifest={'id':'local.mitch.tp_midna_majora_mask','name':"Midna's Majora Mask - Prototype",
        'version':'0.1.3','author':'Mitch',
        'description':"Midna wears HW Majora's Mask, with softly self-lit eyes and a matching HUD portrait. Cosmetic, asset-only. Special cutscene models remain stock."}
    entries={'mod.json':json.dumps(manifest,indent=2).encode()}
    for arc,member,label in SPECS:
        if label!='body': entries[f'overlay/res/Object/{arc}/{member}']=models[label]
    hud_dump=OUT/'dump/files/res/Layout/main2D.arc'
    if not hud_dump.exists():
        p.run([p.Path.home()/'Documents/Dolphin-x64/DolphinTool.exe','extract',
               '-i',iso,'-s','res/Layout/main2D.arc','-o',OUT/'dump','-q'],'midna-hud-extract.log')
    entries[HUD_OVERLAY],hud_report=build_icon()
    dest=p.ROOT/'dist/tp-midna-majora-mask.dusk';dest.parent.mkdir(exist_ok=True)
    with ZipFile(dest,'w',ZIP_DEFLATED) as z:
        for name,data in entries.items():
            info=ZipInfo(name,(2026,11,1,0,0,0));info.compress_type=ZIP_DEFLATED;z.writestr(info,data)
    with ZipFile(dest) as z:
        assert z.testzip() is None and set(z.namelist())==set(entries)
        assert all(z.read(n)==data for n,data in entries.items())
    p.report('midna-mask-validation',{'passed':True,'source_page':SOURCE_PAGE,
        'source_archive_sha256':p.sha(archive.read_bytes()),'bundle':str(dest),
        'bundle_sha256':p.sha(dest.read_bytes()),'entries':list(entries),
        'geometry_max_position_errors':geometry_errors,
        'hud':hud_report,'eye_emission':{'gain':.2,'texture':'majora_eyes','normal_model_only':True,
                                      'shadow_material_effects_preserved':True},
        'bind_pose_eye_coverage':json.loads((p.ROOT/'reports/midna-mask-eye-coverage.json').read_text()),
        'models':{n:p.inspect(d) for n,d in models.items()},
        'originals':{n:p.sha(d) for n,d in originals.items()},
        'runtime_visual_validation':'pending; special cutscene models not replaced'})
    print(dest)

if __name__=='__main__': build()
