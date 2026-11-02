"""Verify the user's accepted face remains intact after removing stray hand faces."""
import bpy,json,sys
from pathlib import Path
from collections import Counter
ROOT=Path(sys.argv[sys.argv.index('--')+1]);sys.path.insert(0,str(ROOT/'scripts'))
import struct

def sections(data):
 result={};offset=0x20
 for _ in range(struct.unpack_from('>I',data,0x0C)[0]):
  name=data[offset:offset+4].decode('ascii');size=struct.unpack_from('>I',data,offset+4)[0]
  result[name]=data[offset:offset+size];offset+=size
 return result

def snapshot(path):
 bpy.ops.wm.open_mainfile(filepath=str(path))
 result={}
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  uv=o.data.uv_layers.active
  def corner(li):
   v=o.data.vertices[o.data.loops[li].vertex_index]
   pos=o.matrix_world@v.co
   weights=tuple(sorted((o.vertex_groups[g.group].name,round(g.weight,6)) for g in v.groups))
   return (tuple(round(x,4) for x in pos),tuple(round(x,6) for x in uv.data[li].uv),weights)
  result[o.data.materials[0].name]=Counter(tuple(sorted(corner(li) for li in poly.loop_indices)) for poly in o.data.polygons)
 return result

baseline=ROOT/'work/hw-animation-v020/hw-animation'
a=snapshot(baseline/'al_face/al_face.blend')
b=snapshot(ROOT/'work/hw-animation/al_face/al_face.blend')
assert a.keys()==b.keys()
removed=0
for n in a:
 assert not (b[n]-a[n]),'Face corners/UVs/weights unexpectedly changed: '+n
 removed+=sum((a[n]-b[n]).values())
assert removed==122,removed
old=(baseline/'al_face.bmd').read_bytes();new=(ROOT/'work/hw-animation/al_face.bmd').read_bytes()
unchanged=[]
for chunk in ('INF1','JNT1','MAT3','TEX1'):
 assert sections(old)[chunk]==sections(new)[chunk],chunk
 unchanged.append(chunk)
result={'passed':True,'baseline':'work/hw-animation-v020','removed_triangles':removed,
 'all_retained_face_corner_positions_UVs_weights_exact_at_quantization':True,
 'position_decimal_places':4,'UV_and_weight_decimal_places':6,'unchanged_face_chunks':unchanged,
 'scope':'122 wrongly routed right little-finger triangles removed; all retained facial geometry, weights, UVs and materials preserved'}
(ROOT/'reports/hw-feedback-face-validation.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
