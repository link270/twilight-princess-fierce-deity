"""Build the selectable double helix sword companion; no existing bundles are modified."""
import copy
import json
import shutil
import struct
from io import BytesIO
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import pipeline as p
from sword_bmd import restore_layout, hidden_component

OUT = p.ROOT / 'work/swords'
TARGETS = {'al_swa': 'bmwr', 'al_swm': 'bmwe', 'al_poda': 'bmwr', 'al_podm': 'bmwe'}
MASTER_TINT = {'R': .90, 'G': 1.10, 'B': 1.14}
MASTER_GLOW = {'R': .12, 'G': .14, 'B': .16}


def master_finish(mat):
    """A restrained blue/green tint plus texture-shaped, light-independent emission."""
    lit = copy.deepcopy(mat['TevStages'][0])
    tint = copy.deepcopy(lit)
    tint.update(ColorInA='Zero', ColorInB='ColorPrev', ColorInC='Konst', ColorInD='Zero',
                ColorScale='Scale_2', AlphaInA='Zero', AlphaInB='Zero',
                AlphaInC='Zero', AlphaInD='AlphaPrev')
    glow = copy.deepcopy(tint)
    glow.update(ColorInB='TexColor', ColorInD='ColorPrev', ColorScale='Scale_1')
    mat['TevStages'] = [lit, tint, glow] + [None] * 13
    mat['TevOrders'][1] = {'TexCoord': 'Null', 'TexMap': 'Null', 'ChannelId': 'Color0A0'}
    mat['TevOrders'][2] = copy.deepcopy(mat['TevOrders'][0])
    mat['KonstColors'][1] = {**{c: v / 2 for c, v in MASTER_TINT.items()}, 'A': 1.}
    mat['KonstColors'][2] = {**MASTER_GLOW, 'A': 1.}
    mat['ColorSels'][1:3] = ['KCSel_K1', 'KCSel_K2']
    for index in (1, 2):
        mat['SwapModes'][index] = copy.deepcopy(mat['SwapModes'][0])


def prepare():
    source = p.ROOT / 'work/source-candidates/mm3d.zip'
    assert p.sha(source.read_bytes()) == '6be557d4ff729e01ac7db447737dd55fe2258601f9055351e52fdea924dcb5c6'
    with ZipFile(source) as archive:
        for name in ('Fierce Deity Link.dae', 'link_demon_swor.png'):
            assert archive.read(name) == (p.ROOT / 'work/source-candidates/mm3d' / name).read_bytes()
    # Use the previously extracted archive, which contains the original equipment.
    arc_path = p.ROOT / 'work/equipment-dump/files/res/Object/Alink.arc'
    arc = p.RARC()
    arc.read(BytesIO(arc_path.read_bytes()))
    files = dict(p.archive_files(arc))
    hashes = {'archive': p.sha(arc_path.read_bytes()), 'originals': {}}
    for name, folder in TARGETS.items():
        stock = OUT / 'stock' / name
        stock.mkdir(parents=True, exist_ok=True)
        data = p.unpack(files[f'archive/{folder}/{name}.bmd'].data.getvalue())
        original = stock / (name + '.bmd')
        if original.exists() and original.read_bytes() != data:
            raise ValueError('Refusing to replace a different original: ' + str(original))
        original.write_bytes(data)
        hashes['originals'][name] = p.sha(data)
        if name in ('al_swa', 'al_swm'):
            p.run([p.SUPERBMD, original, stock / (name + '.dae')], 'swords-stock-' + name + '.log')
            dest = OUT / name
            dest.mkdir(exist_ok=True)
            shutil.copy2(p.ROOT / 'work/source-candidates/mm3d/link_demon_swor.png', dest / 'fd_sword.png')
        else:
            # Retain addressed material/joint slots and remove only geometry commands.
            (OUT / (name + '.bmd')).write_bytes(hidden_component(data))
    (OUT / 'source-hashes.json').write_text(json.dumps(hashes, indent=2))


def convert():
    template = next(m for m in json.loads((p.ROOT / 'work/stock-dae/al_materials.json').read_text())
                    if m['Name'] == 'al_ear_m')
    for name in ('al_swa', 'al_swm'):
        stock = OUT / 'stock' / name
        dest = OUT / name
        materials = json.loads((stock / (name + '_materials.json')).read_text())
        for i, mat in enumerate(materials):
            materials[i] = copy.deepcopy(template)
            materials[i].update(Name=mat['Name'], CullMode='Back',
                                TextureNames=['fd_sword:0'] + [''] * 7)
            # The complete exposed sword occupies the native grip slot. Keep the
            # addressed (hidden) blade slot and the normal sword's finish unchanged.
            if name == 'al_swm' and mat['Name'] == 'al_SWgripM_m':
                master_finish(materials[i])
        header = json.loads((stock / (name + '_tex_headers.json')).read_text())[0]
        header.update(Name='fd_sword', Format='CMPR', MipMap=0)
        (dest / 'materials.json').write_text(json.dumps(materials, indent=2))
        (dest / 'texture-headers.json').write_text(json.dumps([header], indent=2))
        raw = dest / (name + '-raw.bmd')
        if raw.exists():
            raw.unlink()
        p.run([p.SUPERBMD, dest / (name + '.dae'), raw, '-m', dest / 'materials.json',
               '-x', dest / 'texture-headers.json', '-t', 'all', '--degeneratetri', '--onematpermesh'],
              'swords-convert-' + name + '.log')
        original = (stock / (name + '.bmd')).read_bytes()
        final = restore_layout(original, raw.read_bytes())
        (OUT / (name + '.bmd')).write_bytes(final)
        reimport = dest / 'reimport'
        reimport.mkdir(exist_ok=True)
        p.run([p.SUPERBMD, OUT / (name + '.bmd'), reimport / (name + '.dae')],
              'swords-reimport-' + name + '.log')


def validate():
    p.run([p.BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '--python',
           p.ROOT / 'scripts/fit_swords.py', '--', p.ROOT, '--validate'], 'swords-validate.log')
    geometry = json.loads((p.ROOT / 'reports/swords-geometry-validation.json').read_text())
    assert geometry['passed']
    master_mats = json.loads((OUT / 'al_swm/reimport/al_swm_materials.json').read_text())
    master = next(m for m in master_mats if m['Name'] == 'al_SWgripM_m')
    assert sum(s is not None for s in master['TevStages']) == 3
    assert master['TevStages'][2]['ColorInD'] == 'ColorPrev'
    assert master['TevStages'][2]['ColorInB'] == 'TexColor'
    assert master['ColorSels'][1:3] == ['KCSel_K1', 'KCSel_K2']
    for channel in MASTER_TINT:
        assert abs(master['KonstColors'][1][channel] * 2 - MASTER_TINT[channel]) <= 2 / 255
        assert abs(master['KonstColors'][2][channel] - MASTER_GLOW[channel]) <= 1 / 255
    models = {}
    for name in TARGETS:
        original = (OUT / 'stock' / name / (name + '.bmd')).read_bytes()
        data = (OUT / (name + '.bmd')).read_bytes()
        before, after = p.sections(original), p.sections(data)
        assert before['INF1'] == after['INF1'] and before['JNT1'] == after['JNT1']
        if name.startswith('al_pod'):
            assert all(v == after[k] for k, v in before.items() if k != 'SHP1')
            start, end = struct.unpack_from('>II', after['SHP1'], 0x20)
            assert not any(after['SHP1'][start:end]), 'Scabbard has drawing commands'
        else:
            info = p.inspect(data)
            assert info['shape_count'] == 2 and len(info['joint_names']) == 1
            assert info['material_names'] == p.inspect(original)['material_names']
            assert info['textures'][0]['name'] == 'fd_sword'
        models[name] = p.sha(data)
    hashes = json.loads((OUT / 'source-hashes.json').read_text())
    assert hashes['archive'] == p.sha((p.ROOT / 'work/equipment-dump/files/res/Object/Alink.arc').read_bytes())
    for name, expected in hashes['originals'].items():
        assert p.sha((OUT / 'stock' / name / (name + '.bmd')).read_bytes()) == expected
    p.report('swords-validation', {'passed': True, 'models': models, 'geometry': geometry,
                                 'master_finish': {'tint': MASTER_TINT, 'emission': MASTER_GLOW,
                                                   'decoded_material_verified': True},
                                 'original_equipment_archive_preserved': True,
                                 'runtime_visual_validation': 'pending'})


def build():
    from build_sword_icons import build as build_icons
    from build_sword_texts import build as build_texts

    validation = json.loads((p.ROOT / 'reports/swords-validation.json').read_text())
    assert validation['passed']
    manifest = {'id': 'local.mitch.tp_fd_swords', 'name': 'Fierce Deity - Sword Option',
                'version': '0.1.3', 'author': 'Mitch', 'runtime': 'dev.twilitrealm.luau@1.0',
                'description': 'Helix Sword and Master Helix Sword, with matching menu icons and English names, without scabbards. Master Helix Sword has stronger colors and a faint glow. Restart the game to apply.'}
    entries = {'mod.json': json.dumps(manifest, indent=2).encode(),
               'res/main.luau': (p.ROOT / 'scripts/sword_option/main.luau').read_bytes()}
    for name, expected in validation['models'].items():
        data = (OUT / (name + '.bmd')).read_bytes()
        assert p.sha(data) == expected
        entries['res/' + name + '.bmd'] = data
    entries.update(build_icons())
    entries.update(build_texts())
    path = p.ROOT / 'dist/tp-fd-swords.dusk'
    with ZipFile(path, 'w', ZIP_DEFLATED) as z:
        for name, data in entries.items():
            info = ZipInfo(name, (2026, 11, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            z.writestr(info, data)
    with ZipFile(path) as z:
        assert z.testzip() is None and set(z.namelist()) == set(entries)
    p.report('bundle-swords', {'path': str(path), 'sha256': p.sha(path.read_bytes()), 'entries': list(entries)})
    print(path)


if __name__ == '__main__':
    prepare()
    p.run([p.BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '--python',
           p.ROOT / 'scripts/fit_swords.py', '--', p.ROOT], 'swords-fit.log')
    convert()
    validate()
    build()
