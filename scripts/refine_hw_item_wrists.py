"""Keep the wrist cuff rigid and conceal its articulated joint with a glove liner."""
from math import cos,sin,pi
from mathutils import Vector

def refine_item_wrist_bucket(bucket,material,hand_binds):
 clean=material[material.index('al_'):] if 'al_' in material else material
 sides={'al_armL_m':'L','al_armR_m':'R','al_handLA_m':'L','al_handRA_m':'R'}
 if clean not in sides:return {'changed_vertices':0,'added_vertices':0,'added_triangles':0}
 side=sides[clean];hand='hand'+side;arm='arm'+side+'2';bind=hand_binds[side];inverse=bind.inverted();changed=[]
 for i,(point,weights) in enumerate(zip(bucket['verts'],bucket['weights'])):
  active={n:w for n,w in weights.items() if w>1e-6}
  if set(active)!={hand,arm} or not -4.<=(inverse@point).x<=1.:continue
  bucket['weights'][i]={(hand if 'hand' in clean else arm):1.};changed.append(i)
 added_vertices=0;added_faces=0
 if clean.startswith('al_arm'):
  start=len(bucket['verts']);sides_count=16;rings=[(-5.,0.),(-2.,.25),(0.,.75),(1.,1.)]
  # End at X1, inside the fixed cuff region shared by every hand pose.
  # Measured off-center inner cuff; mirror the local Z offset for the right.
  center_z=-.9 if side=='L' else .9
  for x,hand_weight in rings:
   for j in range(sides_count):
    theta=2*pi*j/sides_count;point=Vector((x,-.1+3.3*cos(theta),center_z+2.6*sin(theta)))
    bucket['verts'].append(bind@point);bucket['weights'].append({n:w for n,w in ((arm,1-hand_weight),(hand,hand_weight)) if w>0})
  for k in range(len(rings)-1):
   for j in range(sides_count):
    nxt=(j+1)%sides_count;a=start+k*sides_count+j;b=start+k*sides_count+nxt;c=start+(k+1)*sides_count+nxt;d=start+(k+1)*sides_count+j
    # Sample an existing dark glove patch; no texture image is changed.
    def uv(r,t):return (.827+.02*t,.89+.025*r/(len(rings)-1))
    u0,u1=j/sides_count,(j+1)/sides_count
    bucket['faces'].extend(((a,b,c),(a,c,d)));bucket['uvs'].extend(((uv(k,u0),uv(k,u1),uv(k+1,u1)),(uv(k,u0),uv(k+1,u1),uv(k+1,u0))))
  added_vertices=len(bucket['verts'])-start;added_faces=2*sides_count*(len(rings)-1)
 return {'changed_vertices':len(changed),'indices':changed,'added_vertices':added_vertices,'added_triangles':added_faces,'original_positions_UVs_topology_preserved':True,'scope':'Mixed cuff strip to forearm, mixed glove root to hand; concealed elliptical glove liner in existing arm material','side':side}
