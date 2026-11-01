"""Local, asset-only TP baseline. Never writes to the ISO or emulator profile."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
HELPERS = ROOT / "vendor/tp-model-helpers"
SUPERBMD = ROOT / "vendor/superbmd-2.5.0/SuperBMD.exe"
BLENDER = ROOT / "vendor/blender-3.6.23-windows-x64/blender.exe"
ORIGINAL = ROOT / "work/original/al.bmd"
OVERLAY = "overlay/res/Object/Kmdl/archive/bmwr/al.bmd"
sys.path.insert(0, str(HELPERS / "wwrando"))
from wwlib.rarc import RARC
from wwlib.yaz0 import Yaz0
from wwlib.j3d import J3DFile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def report(name, data):
    folder = ROOT / "reports"
    folder.mkdir(exist_ok=True)
    (folder / (name + ".json")).write_text(json.dumps(data, indent=2), encoding="utf-8")


def run(args, log):
    args = list(map(str, args))
    print(subprocess.list2cmdline(args), flush=True)
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, errors="replace")
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / log).write_text(
        subprocess.list2cmdline(args) + "\n" + result.stdout + result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"Exit {result.returncode}; see reports/{log}")


def unpack(data):
    return Yaz0.decompress(BytesIO(data)).getvalue() if data[:4] == b"Yaz0" else data


def sections(data):
    if data[:8] != b"J3D2bmd3" or struct.unpack_from(">I", data, 8)[0] != len(data):
        raise ValueError("Invalid BMD header or length")
    count = struct.unpack_from(">I", data, 12)[0]
    result, offset = {}, 32
    for _ in range(count):
        name = data[offset:offset+4].decode("ascii")
        size = struct.unpack_from(">I", data, offset+4)[0]
        if size < 8 or offset + size > len(data) or name in result:
            raise ValueError("Invalid BMD section bounds")
        result[name] = data[offset:offset+size]
        offset += size
    if offset != len(data):
        raise ValueError("Unexpected BMD trailing data")
    return result


def assemble(header, chunks):
    output = bytearray(header[:32] + b"".join(chunks.values()))
    struct.pack_into(">II", output, 8, len(output), len(chunks))
    sections(output)
    return bytes(output)


def names(chunk, field):
    offset = struct.unpack_from(">I", chunk, field)[0]
    count = struct.unpack_from(">H", chunk, offset)[0]
    result = []
    for i in range(count):
        rel = struct.unpack_from(">H", chunk, offset+6+i*4)[0]
        start = offset + rel
        result.append(chunk[start:chunk.index(b"\0", start)].decode("shift_jis"))
    return result


def hierarchy(chunks):
    chunk = chunks["INF1"]
    offset = struct.unpack_from(">I", chunk, 0x14)[0]
    material_names = names(chunks["MAT3"], 0x14)
    joints, shapes, stack = {}, {}, []
    joint, material = None, None
    while offset + 4 <= len(chunk):
        kind, index = struct.unpack_from(">HH", chunk, offset)
        offset += 4
        if kind == 0:
            break
        if kind == 1:
            stack.append((joint, material))
        elif kind == 2:
            joint, material = stack.pop()
        elif kind == 0x10:
            joints[index] = joint
            joint = index
        elif kind == 0x11:
            material = index
        elif kind == 0x12:
            shapes[index] = material_names[material]
    return {"joint_parents": joints,
            "shape_materials": [shapes[i] for i in range(len(shapes))]}


def inspect(data):
    chunks = sections(data)
    model = J3DFile(BytesIO(data))
    return {
        "bytes": len(data), "sha256": sha(data),
        "sections": {k: {"bytes": len(v), "sha256": sha(v)} for k, v in chunks.items()},
        "joint_names": names(chunks["JNT1"], 0x14),
        "material_names": names(chunks["MAT3"], 0x14),
        "shape_count": struct.unpack_from(">H", chunks["SHP1"], 8)[0],
        "draw_matrix_count": struct.unpack_from(">H", chunks["DRW1"], 8)[0],
        **hierarchy(chunks),
        "textures": [{"name": n, "width": t.width, "height": t.height,
                      "format": t.image_format.name, "mips": t.mipmap_count}
                     for n, t in zip(model.tex1.texture_names, model.tex1.textures)],
    }


def archive_files(arc):
    def visit(node, prefix):
        for entry in node.files:
            if entry.name in (".", ".."):
                continue
            path = prefix + "/" + entry.name
            if entry.is_dir:
                yield from visit(entry.node, path)
            else:
                yield path, entry
    yield from visit(arc.nodes[0], arc.nodes[0].name)


def extract(args):
    if args.iso:
        iso = Path(args.iso)
    else:
        config = json.loads((Path(os.environ["APPDATA"]) / "TwilitRealm/Dusklight/config.json").read_text())
        iso = Path(config["backend.isoPath"])
    dolphin = Path(args.dolphin_tool)
    with iso.open("rb") as f:
        header = f.read(0x440)
    if header[:6] != b"GZ2E01":
        raise ValueError("This baseline was verified for USA GameCube GZ2E01 only")
    target = ROOT / "work/dump/files/res/Object/Kmdl.arc"
    if not target.exists():
        run([dolphin, "extract", "-i", iso, "-s", "res/Object/Kmdl.arc", "-o", ROOT / "work/dump", "-q"], "dolphin-extract.log")
    arc = RARC()
    arc.read(BytesIO(target.read_bytes()))
    listing = [{"path": p, "stored_bytes": len(e.data.getvalue()),
                "sha256": sha(e.data.getvalue())} for p, e in archive_files(arc)]
    files = dict(archive_files(arc))
    entry = files["archive/bmwr/al.bmd"]
    data = unpack(entry.data.getvalue())
    ORIGINAL.parent.mkdir(parents=True, exist_ok=True)
    if ORIGINAL.exists() and ORIGINAL.read_bytes() != data:
        raise ValueError("Refusing to overwrite a different original")
    ORIGINAL.write_bytes(data)
    # Record the full source hash, not just the extracted model.
    with iso.open("rb") as f:
        iso_sha = hashlib.file_digest(f, "sha256").hexdigest()
    report("source", {"iso_path": str(iso), "iso_bytes": iso.stat().st_size,
                      "iso_sha256": iso_sha, "game_id": header[:6].decode(),
                      "disc_number": header[6], "revision": header[7],
                      "archive_sha256": sha(target.read_bytes()), "archive_files": listing,
                      "model_path": "res/Object/Kmdl.arc/archive/bmwr/al.bmd",
                      "model": inspect(data)})
    print(json.dumps(inspect(data), indent=2))


def export(_):
    folder = ROOT / "work/stock-dae"
    folder.mkdir(parents=True, exist_ok=True)
    run([SUPERBMD, ORIGINAL, folder / "al.dae"], "superbmd-extract.log")
    if not (folder / "al.dae").is_file():
        raise RuntimeError("SuperBMD did not produce al.dae")


def blender(_):
    run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
         ROOT / "scripts/blender_roundtrip.py", "--", ROOT], "blender-roundtrip.log")
    if not (ROOT / "work/blender/al-export.dae").is_file():
        raise RuntimeError("Blender did not produce the exported DAE")


def convert(_):
    folder = ROOT / "work/blender"
    source = ROOT / "work/stock-dae"
    output = folder / "al-raw.bmd"
    run([SUPERBMD, folder / "al-export.dae", output,
         "-x", source / "al_tex_headers.json", "-m", source / "al_materials.json",
         "-t", "all", "--degeneratetri"], "superbmd-rebuild.log")
    original, raw = ORIGINAL.read_bytes(), output.read_bytes()
    before, after = inspect(original), inspect(raw)
    # The original hierarchy indexes shapes, materials and joints. Validate its references.
    for field in ("joint_names", "joint_parents", "shape_materials", "shape_count"):
        if before[field] != after[field]:
            report("roundtrip-rejected", {"mismatch": field, "before": before, "after": after})
            raise ValueError(f"Unsafe section graft: {field} changed")
    chunks, old = sections(raw), sections(original)
    if sorted(before["material_names"]) != sorted(after["material_names"]):
        raise ValueError("Material names changed; cannot preserve original hierarchy")
    # SuperBMD emits materials in mesh order. Restore the original material-index order
    # through MAT3's indirection table before copying the original INF1 hierarchy.
    mat = J3DFile(BytesIO(raw)).mat3
    table = struct.unpack_from(">I", chunks["MAT3"], 0x10)[0]
    remaps = struct.unpack_from(">" + "H" * len(after["material_names"]), chunks["MAT3"], table)
    order = [after["material_names"].index(n) for n in before["material_names"]]
    mat.data.seek(table)
    mat.data.write(struct.pack(">" + "H" * len(order), *(remaps[i] for i in order)))
    mat.write_string_table(mat.string_table_offset, before["material_names"])
    chunks["MAT3"] = mat.data.getvalue()
    if before["textures"] != after["textures"]:
        raise ValueError("Stock baseline texture slots changed")
    # This milestone roundtrips stock geometry. Retain original CMPR bytes to avoid
    # cumulative compression loss; custom textures belong to a later conversion step.
    for name in ("INF1", "JNT1", "TEX1"):
        chunks[name] = old[name]
    final = assemble(raw, chunks)
    (folder / "al.bmd").write_bytes(final)
    report("roundtrip", {"original": before, "raw": after, "final": inspect(final),
                         "copied_sections": ["INF1", "JNT1", "TEX1"],
                         "material_index_order_restored": True, "runtime_verified": False})


def marker(data):
    """Change only CMPR image data for al's green cloth, retaining original headers."""
    model = J3DFile(BytesIO(data))
    print("Textures:", model.tex1.texture_names)
    # Selected explicitly after inspecting the local stock model; no hash texture pack involved.
    texture_name = "al_upbody"
    if texture_name not in model.tex1.texture_names:
        raise ValueError("Set the inspected cloth texture name before building a marker")
    index = model.tex1.texture_names.index(texture_name)
    tex = model.tex1.textures[index]
    image = tex.render().convert("RGBA")
    pixels = image.load()
    changed = 0
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = pixels[x, y]
            if g > r * 1.08 and g > b * 1.08 and g > 25:
                pixels[x, y] = (min(255, int(g * 1.4)), int(g * .15), min(255, int(g * 1.3)), a)
                changed += 1
    if changed < 100:
        raise ValueError("Too few green cloth pixels; inspect texture selection")
    tex.replace_image(image)
    chunks = sections(data)
    chunk = bytearray(chunks["TEX1"])
    start = tex.header_offset + tex.image_data_offset
    encoded = tex.image_data.getvalue()
    # Require same format/dimensions/mips and byte length: safe in-place image patch.
    original_model = J3DFile(BytesIO(data))
    if len(encoded) != len(original_model.tex1.textures[index].image_data.getvalue()):
        raise ValueError("Texture byte count changed")
    chunk[start:start+len(encoded)] = encoded
    chunks["TEX1"] = bytes(chunk)
    result = assemble(data, chunks)
    for name, original in sections(data).items():
        if name != "TEX1" and sections(result)[name] != original:
            raise ValueError(f"Unexpected change to {name}")
    image.save(ROOT / "reports/marker-texture.png")
    report("marker", {"texture": texture_name, "changed_pixels": changed,
                      "changed_sections": ["TEX1"], "model": inspect(result)})
    return result


def build(args):
    original = ORIGINAL.read_bytes()
    if args.variant == "stock":
        data, description = original, "Unchanged stock al.bmd control overlay; no visible change expected."
    elif args.variant == "marker":
        data, description = marker(original), "Stock Link with magenta cloth marker. Only embedded texture bytes change."
    else:
        data = (ROOT / "work/blender/al.bmd").read_bytes()
        validation = json.loads((ROOT / "reports/validation.json").read_text())
        if not validation["passed"] or validation["model_sha256"] != sha(data):
            raise ValueError("Run validate successfully on the current roundtrip BMD first")
        for section in ("INF1", "JNT1"):
            if sections(data)[section] != sections(original)[section]:
                raise ValueError(f"{section} differs from original")
        description = "Experimental stock Link Blender/SuperBMD roundtrip; in-game validation required."
    manifest = {"id": "local.mitch.tp_link_" + args.variant, "name": "TP Link Baseline - " + args.variant.title(),
                "version": "0.1.0", "author": "Mitch", "description": description}
    output = ROOT / "dist" / ("tp-link-" + args.variant + ".dusk")
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, "w", ZIP_DEFLATED) as bundle:
        for name, content in (("mod.json", json.dumps(manifest, indent=2).encode()), (OVERLAY, data)):
            info = ZipInfo(name, (2026, 11, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            bundle.writestr(info, content)
    with ZipFile(output) as bundle:
        assert bundle.testzip() is None
        assert set(bundle.namelist()) == {"mod.json", OVERLAY}
        assert bundle.read(OVERLAY) == data
        assert json.loads(bundle.read("mod.json"))["id"] == manifest["id"]
    report("bundle-" + args.variant, {"file": str(output), "sha256": sha(output.read_bytes()),
                                      "entries": ["mod.json", OVERLAY], "model": inspect(data),
                                      "runtime_verified": False})
    print(output)


def verify(_):
    source = json.loads((ROOT / "reports/source.json").read_text())
    original = ORIGINAL.read_bytes()
    if sha(original) != source["model"]["sha256"]:
        raise ValueError("Original model changed")
    archive = ROOT / "work/dump/files/res/Object/Kmdl.arc"
    if sha(archive.read_bytes()) != source["archive_sha256"]:
        raise ValueError("Original archive changed")
    with Path(source["iso_path"]).open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != source["iso_sha256"]:
            raise ValueError("Source ISO changed")
    print("Source ISO, extracted archive and model match recorded SHA-256 hashes.")


def validate(_):
    """Independent re-import check via SuperBMD, including bind matrices and geometry."""
    dest = ROOT / "work/reimport"
    dest.mkdir(exist_ok=True)
    run([SUPERBMD, ROOT / "work/blender/al.bmd", dest / "al.dae"], "superbmd-final-inspect.log")
    source = ROOT / "work/stock-dae"
    for filename in ("al_materials.json", "al_tex_headers.json"):
        if json.loads((source / filename).read_text()) != json.loads((dest / filename).read_text()):
            raise ValueError(f"Reimport changed {filename}")
    ns = {"c": "http://www.collada.org/2005/11/COLLADASchema"}

    def dae(folder):
        doc = ET.parse(folder / "al.dae").getroot()
        positions = []
        for geo in doc.findall(".//c:geometry", ns):
            mesh = geo.find("c:mesh", ns)
            ref = mesh.find("c:vertices/c:input[@semantic='POSITION']", ns).get("source")[1:]
            values = list(map(float, mesh.find(f"c:source[@id='{ref}']/c:float_array", ns).text.split()))
            positions.append(list(zip(values[::3], values[1::3], values[2::3])))
        binds = []
        for node in doc.findall(".//c:skin", ns):
            ref = node.find("c:joints/c:input[@semantic='INV_BIND_MATRIX']", ns).get("source")[1:]
            values = list(map(float, node.find(f"c:source[@id='{ref}']/c:float_array", ns).text.split()))
            ref = node.find("c:joints/c:input[@semantic='JOINT']", ns).get("source")[1:]
            joints = node.find(f"c:source[@id='{ref}']/c:Name_array", ns).text.split()
            binds.append({n: values[i*16:(i+1)*16] for i, n in enumerate(joints)})
        return positions, binds

    before, binds_before = dae(source)
    after, binds_after = dae(dest)
    if len(before) != len(after):
        raise ValueError("Geometry count changed")
    distance = 0.0
    for a, b in zip(before, after):
        for left, right in ((a, b), (b, a)):
            distance = max(distance, max(min(sum((x-y)**2 for x, y in zip(p, q)) ** .5
                                             for q in right) for p in left))
    if len(binds_before) != len(binds_after) or any(a.keys() != b.keys() for a, b in zip(binds_before, binds_after)):
        raise ValueError("Inverse bind matrix array size changed")
    bind_delta = max(abs(x-y) for a, b in zip(binds_before, binds_after)
                     for n in a for x, y in zip(a[n], b[n]))
    result = {"model_sha256": sha((ROOT / "work/blender/al.bmd").read_bytes()),
              "passed": distance <= .001 and bind_delta <= .001,
              "geometry_count": len(before), "max_position_distance": distance,
              "max_inverse_bind_matrix_delta": bind_delta,
              "materials_exact": True, "texture_headers_exact": True,
              "tolerance": .001, "runtime_visual_validation": "pending"}
    report("validation", result)
    if distance > .001 or bind_delta > .001:
        raise ValueError("Roundtrip changed geometry or inverse bind matrices beyond tolerance")
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("extract")
    p.add_argument("--iso")
    p.add_argument("--dolphin-tool", default=str(Path.home() / "Documents/Dolphin-x64/DolphinTool.exe"))
    for name in ("export", "blender", "convert", "verify", "validate"):
        commands.add_parser(name)
    p = commands.add_parser("build")
    p.add_argument("variant", choices=("stock", "marker", "roundtrip"))
    args = parser.parse_args()
    globals()[args.command](args)


if __name__ == "__main__":
    main()
