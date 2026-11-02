"""Rename named English sword references without changing message IDs or flow data."""
import json
import os
import re
import struct
from io import BytesIO
from pathlib import Path

import pipeline as p

OUT = p.ROOT / 'work/sword-text'
NAMES = ((rb'\bOrdon\s+sword\b', b'Helix Sword'),
         (rb'\bMaster\s+Sword\b', b'Master Helix Sword'))
TARGET = '/res/Msgus/bmgres/bmgres/zel_00.bmg'
RESOURCE = 'res/text/zel_00.bmg'


def sections(data):
    assert data[:8] == b'MESGbmg1'
    result = {}
    offset = 32
    count = struct.unpack_from('>I', data, 12)[0]
    for index in range(count):
        tag = data[offset:offset + 4]
        size = struct.unpack_from('>I', data, offset + 4)[0]
        assert size >= 8 and tag not in result
        # Shipped TP BMGs have stale file-length fields and may omit up to 31
        # bytes of padding from the final FLI1 section. Preserve those bytes as-is.
        assert offset + size <= len(data) or (index == count - 1 and offset + size - len(data) < 32)
        result[tag] = data[offset:offset + size]
        offset += size
    assert 0 <= offset - len(data) < 32 and b'INF1' in result and b'DAT1' in result
    return result


def messages(chunks):
    inf, dat = chunks[b'INF1'], chunks[b'DAT1']
    count, stride = struct.unpack_from('>HH', inf, 8)
    assert stride == 20, 'Expected TP Western message records, not the inherited WW layout'
    result = []
    for index in range(count):
        record = inf[16 + index * stride:16 + (index + 1) * stride]
        assert len(record) == stride
        start = 8 + struct.unpack_from('>I', record)[0]
        end = start
        while end < len(dat) and dat[end] != 0:
            if dat[end] == 0x1A:
                size = dat[end + 1]
                assert size >= 2 and end + size <= len(dat)
                end += size
            else:
                end += 1
        assert end < len(dat)
        result.append((record, dat[start:end]))
    return result


def parts(raw):
    """Keep embedded zero bytes and whitespace inside control commands opaque."""
    offset = 0
    while offset < len(raw):
        if raw[offset] == 0x1A:
            end = offset + raw[offset + 1]
            yield True, raw[offset:end]
        else:
            end = raw.find(b'\x1a', offset)
            if end < 0:
                end = len(raw)
            yield False, raw[offset:end]
        offset = end


def rename(raw):
    result = []
    for control, value in parts(raw):
        if not control:
            for pattern, replacement in NAMES:
                value = re.sub(pattern, replacement, value, flags=re.I)
        result.append(value)
    text = b''.join(result)
    # Four affected sentences need new line breaks for the six extra letters.
    # Preserve words, punctuation and the exact control-code sequence.
    for verb in (b'shines', b'glows'):
        old = (b'The Master Helix Sword infused with light.\nIn the Twilight Realm, it '
               + verb + b' with\ngolden light. Use ')
        new = (b'The Master Helix Sword infused\nwith light. In the Twilight Realm,\nit '
               + verb + b' with golden light.\nUse ')
        text = text.replace(old, new)
    text = text.replace(b'is deep within\nFaron Woods, in the ',
                        b'is deep\nwithin Faron Woods, in the\n')
    text = text.replace(b'The Master Helix Sword is a sacred blade\nthat evil can never touch.',
                        b'The Master Helix Sword is a sacred\nblade that evil can never touch.')
    return text


def plain(raw):
    return b''.join(value for control, value in parts(raw) if not control)


def patch(data):
    old = sections(data)
    inf, dat = bytearray(old[b'INF1']), bytearray(old[b'DAT1'])
    changed = []
    before = messages(old)
    for index, (record, text) in enumerate(before):
        replacement = rename(text)
        if replacement == text:
            continue
        assert [v for c, v in parts(text) if c] == [v for c, v in parts(replacement) if c]
        expected = plain(text)
        for pattern, name in NAMES:
            expected = re.sub(pattern, name, expected, flags=re.I)
        assert b' '.join(plain(replacement).split()) == b' '.join(expected.split())
        # Append new strings; all existing string offsets/data remain valid.
        struct.pack_into('>I', inf, 16 + index * 20, len(dat) - 8)
        dat.extend(replacement + b'\0')
        changed.append({'index': index, 'message_id': struct.unpack_from('>I', old[b'MID1'], 16 + index * 4)[0],
                        'before': plain(text).decode('cp1252'), 'after': plain(replacement).decode('cp1252')})
    if not changed:
        assert not any(re.search(pattern, plain(text), re.I)
                       for _, text in before for pattern, _ in NAMES), 'Named reference crosses control codes'
        return data, []
    dat.extend(bytes((-len(dat)) % 32))
    struct.pack_into('>I', dat, 4, len(dat))
    updated = dict(old)
    updated[b'INF1'], updated[b'DAT1'] = bytes(inf), bytes(dat)
    header = bytearray(data[:32])
    struct.pack_into('>I', header, 8, 32 + sum(map(len, updated.values())))
    final = bytes(header) + b''.join(updated.values())
    after = messages(sections(final))
    assert len(before) == len(after)
    affected = {row['index'] for row in changed}
    for index, ((a_record, a), (b_record, b)) in enumerate(zip(before, after)):
        assert a_record[4:] == b_record[4:], 'Message metadata changed'
        if index not in affected:
            assert a_record == b_record and a == b
        assert not any(re.search(pattern, plain(b), re.I) for pattern, _ in NAMES)
    assert all(value == sections(final)[tag] for tag, value in old.items() if tag not in (b'INF1', b'DAT1'))
    return final, changed


def build():
    dump = OUT / 'dump'
    if not (dump / 'files/res/Msgus').exists():
        config = json.loads((Path(os.environ['APPDATA']) / 'TwilitRealm/Dusklight/config.json').read_text())
        p.run([Path.home() / 'Documents/Dolphin-x64/DolphinTool.exe', 'extract', '-i', config['backend.isoPath'],
               '-s', 'res/Msgus', '-o', dump, '-q'], 'sword-text-extract.log')
    entries, rows, hashes = {}, [], {}
    for path in sorted((dump / 'files/res/Msgus').glob('*.arc')):
        hashes[path.name] = p.sha(path.read_bytes())
        arc = p.RARC()
        arc.read(BytesIO(path.read_bytes()))
        for member, file in p.archive_files(arc):
            if not member.endswith('.bmg'):
                continue
            data = p.unpack(file.data.getvalue())
            if data[16] != 1:
                # The auxiliary unit-name table is UTF-16, not Western dialogue.
                continue
            final, changes = patch(data)
            if changes:
                assert path.name == 'bmgres.arc' and member == 'bmgres/zel_00.bmg'
                entries[RESOURCE] = final
                rows.extend(changes)
    assert set(entries) == {RESOURCE} and len(rows) == 11
    (OUT / 'zel_00.bmg').write_bytes(entries[RESOURCE])
    p.report('sword-text-validation', {'passed': True, 'locale': 'English (USA)', 'archive_count': len(hashes),
                                     'source_archives': hashes, 'overlay_path': TARGET, 'resource': RESOURCE,
                                     'bytes': len(entries[RESOURCE]), 'sha256': p.sha(entries[RESOURCE]),
                                     'changed_messages': rows, 'unchanged_flow_and_message_metadata': True,
                                     'control_codes_preserved': True, 'runtime_visual_validation': 'pending'})
    return entries


if __name__ == '__main__':
    build()
