"""Check bind-pose eye occlusion from front through both profiles."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from math import radians,sin,cos
root=Path(sys.argv[sys.argv.index('--')+1]);bpy.ops.wm.open_mainfile(filepath=str(root/'work/midna-mask/midna-mask-preview.blend'))
mask=bpy.data.objects['mesh-0']
body=[o for o in bpy.data.objects if o.type=='MESH' and o!=mask]
def tree(objects):
 vs=[];fs=[]
 for o in objects:
  off=len(vs);vs.extend([o.matrix_world@v.co for v in o.data.vertices]);fs.extend([[off+i for i in p.vertices] for p in o.data.polygons])
 return BVHTree.FromPolygons(vs,fs)
bt=tree(body);mt=tree([mask]);result={}
for angle in [-90,-60,-30,0,30,60,90]:
 d=Vector((sin(radians(angle)),-cos(radians(angle)),0));visible=0;uncovered=0
 for o in body:
  if not any('eye' in m.name for m in o.data.materials):continue
  for poly in o.data.polygons:
   pt=o.matrix_world@poly.center
   # Test only surfaces visible without the mask (the face hides rear eye surfaces).
   if bt.ray_cast(pt+d*.001,d,500)[0] is not None:continue
   visible+=1
   if mt.ray_cast(pt+d*.001,d,500)[0] is None:uncovered+=1
 result[angle]={'visible_eye_face_samples_without_mask':visible,'uncovered':uncovered}
print('EYE_COVERAGE',json.dumps(result))
(root/'reports/midna-mask-eye-coverage.json').write_text(json.dumps(result,indent=2))
assert all(v['visible_eye_face_samples_without_mask']>0 and v['uncovered']==0 for v in result.values()), result
