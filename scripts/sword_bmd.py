"""Preserve TP's runtime model slots while rebuilding sword and sheath assets."""
import struct
from io import BytesIO

import pipeline as p


def restore_layout(original, raw):
    before, after = p.inspect(original), p.inspect(raw)
    for field in ('joint_names', 'joint_parents', 'shape_materials', 'shape_count'):
        assert before[field] == after[field], (field, before[field], after[field])
    chunks = p.sections(raw)
    material = p.J3DFile(BytesIO(raw)).mat3
    table = struct.unpack_from('>I', chunks['MAT3'], 0x10)[0]
    remap = struct.unpack_from('>' + 'H' * len(after['material_names']), chunks['MAT3'], table)
    order = [after['material_names'].index(name) for name in before['material_names']]
    material.data.seek(table)
    material.data.write(struct.pack('>' + 'H' * len(order), *(remap[i] for i in order)))
    material.write_string_table(material.string_table_offset, before['material_names'])
    chunks['MAT3'] = material.data.getvalue()
    for name in ('INF1', 'JNT1'):
        chunks[name] = p.sections(original)[name]
    return p.assemble(raw, chunks)


def hidden_component(data):
    """NOP only primitive commands, retaining engine-addressed sheath slots."""
    chunks = p.sections(data)
    shape = bytearray(chunks['SHP1'])
    primitive, matrix = struct.unpack_from('>II', shape, 0x20)
    assert 0 < primitive < matrix < len(shape)
    shape[primitive:matrix] = bytes(matrix - primitive)
    chunks['SHP1'] = bytes(shape)
    result = p.assemble(data, chunks)
    assert all(p.sections(result)[name] == value for name, value in p.sections(data).items()
               if name != 'SHP1')
    return result
