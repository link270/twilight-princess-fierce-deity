"""Repackage the tracked runtime assets with Python's standard library only."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import argparse
import hashlib
import json
import struct

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
PACKAGES = ROOT / 'packages'
NATIVE_PATHS = {'lib/windows-amd64/mod.dll', 'lib/linux-x86_64/mod.so'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify_assets():
    manifest = json.loads((ASSETS / 'manifest.json').read_text(encoding='utf-8'))
    for name, digest in manifest['files'].items():
        if sha((ASSETS / name).read_bytes()) != digest:
            raise ValueError('Runtime asset changed without updating manifest: ' + name)
    actual = {p.relative_to(ASSETS).as_posix() for folder in ('fierce-deity', 'midna')
              for p in (ASSETS / folder).rglob('*') if p.is_file() and '/lib/' not in p.as_posix()}
    if actual != set(manifest['files']):
        raise ValueError('Unexpected or missing runtime asset files')
    options = json.loads((ASSETS / 'fierce-deity/options.json').read_text(encoding='utf-8'))
    assert len(options['swords']) == 9 and len(options['textures_2k']) == 2
    assert len({row['target'] for row in options['swords']}) == 9
    for resource in [row['resource'] for row in options['swords']] + options['textures_2k']:
        assert (ASSETS / 'fierce-deity' / resource).is_file(), resource
    return manifest, options


def prepare_native():
    _, options = verify_assets()
    out = ROOT / 'work/package-build'
    out.mkdir(parents=True, exist_ok=True)
    lines = ['// Generated from tracked assets/fierce-deity/options.json.', '#pragma once',
             'struct OptionalAsset { const char* target; const char* resource; };',
             'inline constexpr OptionalAsset kSwordAssets[] = {']
    lines += ['    {' + json.dumps(row['target']) + ', ' + json.dumps(row['resource']) + '},'
              for row in options['swords']]
    lines += ['};', 'inline constexpr const char* kTextureAssets[] = {']
    lines += ['    ' + json.dumps(path) + ',' for path in options['textures_2k']]
    lines += ['};', '']
    (out / 'optional-assets.hpp').write_bytes('\n'.join(lines).encode('utf-8'))


def validate_native(name, data):
    if name not in NATIVE_PATHS:
        raise ValueError('Unsupported native library path: ' + name)
    if name.endswith('.dll'):
        if len(data) < 64 or data[:2] != b'MZ':
            raise ValueError('Windows library must be a PE image')
        offset = struct.unpack_from('<I', data, 0x3c)[0]
        if len(data) < offset + 6 or data[offset:offset+4] != b'PE\0\0' or struct.unpack_from('<H', data, offset+4)[0] != 0x8664:
            raise ValueError('Windows library must target AMD64')
    elif (len(data) < 64 or data[:6] != b'\x7fELF\x02\x01' or
          struct.unpack_from('<HH', data, 16) != (3, 62)):
        raise ValueError('Linux library must be an ELF64 little-endian x86_64 shared object')


def update_native(bundle):
    with ZipFile(bundle) as z:
        names = [n for n in z.namelist() if n.startswith('lib/') and not n.endswith('/')]
        if not names or len(names) != len(set(names)):
            raise ValueError('Native bundle has no libraries or duplicate entries')
        if json.loads(z.read('mod.json'))['id'] != 'local.mitch.tp_link_hw_animation':
            raise ValueError('Native bundle belongs to a different mod')
        payloads = {name: z.read(name) for name in names}
        for name, data in payloads.items():
            validate_native(name, data)
        for name, data in payloads.items():
            target = ASSETS / 'fierce-deity' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            print('Updated tracked native runtime:', target.relative_to(ROOT))


def write_zip(path, entries):
    with ZipFile(path, 'w', ZIP_DEFLATED) as z:
        for name, data in sorted(entries.items()):
            assert not name.startswith('/') and '..' not in Path(name).parts
            info = ZipInfo(name, (2026, 11, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            z.writestr(info, data)
    with ZipFile(path) as z:
        assert z.testzip() is None and set(z.namelist()) == set(entries)
        for name, data in entries.items():
            assert z.read(name) == data, name


def build():
    manifest, options = verify_assets()
    PACKAGES.mkdir(exist_ok=True)
    character = {p.relative_to(ASSETS / 'fierce-deity').as_posix(): p.read_bytes()
                 for p in (ASSETS / 'fierce-deity').rglob('*') if p.is_file() and p.name != 'options.json'}
    libraries = [n for n in character if n.startswith('lib/')]
    if set(libraries) != NATIVE_PATHS:
        raise ValueError('Release requires both Windows AMD64 and Linux x86_64 native libraries')
    for name in libraries:
        validate_native(name, character[name])
    character['mod.json'] = (ROOT / 'native/fierce-deity/mod.json').read_bytes()
    metadata = json.loads(character['mod.json'])
    assert metadata['id'] == 'local.mitch.tp_link_hw_animation' and 'runtime' not in metadata
    assert sum(n.startswith('overlay/') for n in character) == 42
    assert not any(n.startswith('textures/') or n.endswith('.luau') for n in character)
    resources = {n for n in character if n.startswith('res/')}
    assert resources == {row['resource'] for row in options['swords']} | set(options['textures_2k'])
    midna = {p.relative_to(ASSETS / 'midna').as_posix(): p.read_bytes()
             for p in (ASSETS / 'midna').rglob('*') if p.is_file()}
    assert len(midna) == 4 and sum(n.startswith('overlay/') for n in midna) == 3
    assert not ({n for n in character if n.startswith('overlay/')} & set(midna))
    results = {}
    for name, entries in [('tp-fierce-deity.dusk', character), ('tp-midna-majora-mask.dusk', midna)]:
        target = PACKAGES / name
        write_zip(target, entries)
        results[name] = {'sha256': sha(target.read_bytes()), 'bytes': target.stat().st_size, 'entries': len(entries)}
    checksums = ''.join(row['sha256'] + '  ' + name + '\n' for name, row in results.items())
    (PACKAGES / 'SHA256SUMS.txt').write_bytes(checksums.encode('utf-8'))
    install = (ROOT / 'README.md').read_text(encoding='utf-8').split('## Development')[0]
    install = install.replace('(packages/', '(').rstrip() + '\n'
    (PACKAGES / 'INSTALL.md').write_bytes(install.encode('utf-8'))
    release = {name: (PACKAGES / name).read_bytes() for name in results}
    release.update({'INSTALL.md': install.encode('utf-8'), 'CREDITS.md': (ROOT / 'CREDITS.md').read_bytes(),
                    'SHA256SUMS.txt': checksums.encode('utf-8')})
    write_zip(PACKAGES / 'fierce-deity-and-midna.zip', release)
    report = {'passed': True, 'packages': results, 'source_versions': manifest['source_versions'],
              'all_asset_hashes_verified': True, 'character_overlays_preserved': 42,
              'sword_option_targets': options['swords'], 'texture_option_resources': options['textures_2k'],
              'midna_overlays_preserved': 3, 'native_runtime_sha256': {name: sha(character[name]) for name in sorted(libraries)},
              'no_external_runtime_dependency': True, 'packaging_dependencies': 'Python 3 standard library'}
    out = ROOT / 'reports'; out.mkdir(exist_ok=True)
    (out / 'release-packaging.json').write_bytes((json.dumps(report, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(results, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-native', action='store_true')
    parser.add_argument('--update-native', type=Path)
    args = parser.parse_args()
    if args.prepare_native:
        prepare_native()
    elif args.update_native:
        update_native(args.update_native)
    else:
        build()


if __name__ == '__main__':
    main()
