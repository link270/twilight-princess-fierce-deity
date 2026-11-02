"""Build reversible native BTI sword icons for collection and item explanation menus."""
import json
import os
from io import BytesIO
from pathlib import Path

from PIL import Image

import pipeline as p
from wwlib.bti import BTIFile

OUT = p.ROOT / 'work/sword-icons'
ICON_NAMES = {'al_swa': 'tt_kokirinoken_s3_tc.bti', 'al_swm': 'ni_mastersword_48.bti'}


def build():
    OUT.mkdir(exist_ok=True)
    originals = {}
    archive_hashes = {}
    for archive_name, member_root in (('clctres', 'clctres'), ('itemicon', 'archive')):
        archive_path = OUT / 'dump/files/res/Layout' / (archive_name + '.arc')
        if not archive_path.exists():
            config = json.loads((Path(os.environ['APPDATA']) / 'TwilitRealm/Dusklight/config.json').read_text())
            p.run([Path.home() / 'Documents/Dolphin-x64/DolphinTool.exe', 'extract', '-i',
                   config['backend.isoPath'], '-s', 'res/Layout/' + archive_name + '.arc',
                   '-o', OUT / 'dump', '-q'], 'sword-icons-extract-' + archive_name + '.log')
        archive_hashes[archive_name] = p.sha(archive_path.read_bytes())
        arc = p.RARC()
        arc.read(BytesIO(archive_path.read_bytes()))
        files = dict(p.archive_files(arc))
        for name, filename in ICON_NAMES.items():
            member = member_root + '/timg/' + filename
            originals[(archive_name, name)] = p.unpack(files[member].data.getvalue())
    p.run([p.BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '--python',
           p.ROOT / 'scripts/render_sword_icons.py', '--', p.ROOT], 'sword-icons-render.log')
    entries, rows = {}, []
    for name, filename in ICON_NAMES.items():
        rendered = Image.open(OUT / (name + '-render.png')).convert('RGBA')
        image = rendered.resize((48, 48), Image.Resampling.LANCZOS)
        image.save(OUT / (name + '-icon.png'))
        for archive_name, member_root in (('clctres', 'clctres'), ('itemicon', 'archive')):
            original = originals[(archive_name, name)]
            texture = BTIFile(BytesIO(original))
            assert (texture.width, texture.height, texture.mipmap_count) == (48, 48, 1)
            original_format = texture.image_format
            texture.replace_image(image)
            texture.save_changes()
            data = texture.data.getvalue()
            decoded = BTIFile(BytesIO(data))
            assert decoded.image_format == original_format
            assert (decoded.width, decoded.height) == (48, 48)
            # Item explanation uses a fixed 0xC00 texture buffer.
            assert len(data) <= 0xC00
            alpha = decoded.render().getchannel('A')
            assert alpha.getextrema() == (0, 255)
            box = alpha.getbbox()
            assert box and box[0] > 0 and box[1] > 0 and box[2] < 48 and box[3] < 48
            assert data != original
            path = f'/res/Layout/{archive_name}/{member_root}/timg/{filename}'
            resource = f'res/icons/{archive_name}/{filename}'
            entries[resource] = data
            rows.append({'path': path, 'resource': resource, 'sha256': p.sha(data),
                         'original_sha256': p.sha(original), 'format': decoded.image_format.name,
                         'size': [48, 48], 'bytes': len(data), 'alpha_bounds': box})
            if archive_name == 'clctres':
                decoded.render().save(OUT / (name + '-decoded.png'))
        assert archive_hashes['clctres'] == p.sha((OUT / 'dump/files/res/Layout/clctres.arc').read_bytes())
        assert archive_hashes['itemicon'] == p.sha((OUT / 'dump/files/res/Layout/itemicon.arc').read_bytes())
    p.report('sword-icons-validation', {'passed': True, 'icons': rows, 'source_archives': archive_hashes,
                                       'runtime_visual_validation': 'pending'})
    return entries


if __name__ == '__main__':
    build()
