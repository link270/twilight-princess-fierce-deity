"""Source part classification shared by body split and component fitting."""
def component(mesh,face,weights):
    if mesh in ('sm_2','sm_3'):return 'face'
    if mesh=='sm_7':return 'head'
    if mesh in ('sm_8','sm_9','sm_10','sm_11','sm_12','sm_13'):return 'head'
    names={n for vi in face for n,w in weights[vi].items() if w>.001}
    indices={int(n[2:],16) for n in names if n.startswith('b_')}
    # b_0038 is the distal right little finger; facial controls start at b_0039.
    if any(0x39<=i<=0x62 for i in indices):return 'face'
    if any(0x73<=i<=0x82 for i in indices):return 'head'
    return None
