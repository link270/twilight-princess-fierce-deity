"""Keep the hidden lower HW neck inside its guard, preserving the jaw/face."""
from mathutils import Vector

def smooth(a,b,value):
    t=max(0.,min(1.,(value-a)/(b-a)));return t*t*(3-2*t)

def refine_neck_bucket(bucket):
    # Measured isolated sm_4 neck-skin atlas island; excludes the black guard,
    # face/ears, sleeves and all hand/boot islands. Coordinates are fitted body-world.
    uv_sets={}
    for face,uvs in zip(bucket['faces'],bucket['uvs']):
        for i,uv in zip(face,uvs):uv_sets.setdefault(i,[]).append(uv)
    changed=0;max_shift=0.;max_weight_change=0.;selected=[]
    for i,p in enumerate(bucket['verts']):
        uvs=uv_sets.get(i,[])
        if not (abs(p.x)<9 and 135<p.z<155 and uvs and all(0<=u%1<.10 and .15<v%1<.24 for u,v in uvs)):continue
        selected.append(i)
        cover=1-smooth(141.,150.,p.z)
        if cover<=0:continue
        # Radial tuck tapers to zero before the jaw. No downward displacement.
        axis=Vector((0.,1.,p.z));radial=p-axis
        factor=1-.25*cover
        q=axis+radial*factor;bucket['verts'][i]=q
        # The guard is head-driven. Its concealed skin lining must follow it
        # rather than the torso, or head nods pull flesh through the front band.
        ws=bucket['weights'][i];blend=1-smooth(147.,150.,p.z)
        updated={n:w*(1-blend) for n,w in ws.items()}
        updated['head']=updated.get('head',0)+blend
        max_weight_change=max(max_weight_change,max(abs(updated.get(n,0)-ws.get(n,0)) for n in updated.keys()|ws.keys()))
        bucket['weights'][i]=updated;changed+=1;max_shift=max(max_shift,(q-p).length)
    return {'selected_vertices':len(selected),'changed_vertices':changed,'max_position_shift':max_shift,'max_weight_change':max_weight_change,'upper_neck_fixed_from_z':150.,'atlas_island_uv':[0,.10,.15,.24]}
