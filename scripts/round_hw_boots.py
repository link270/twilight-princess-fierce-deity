"""Local, seam-aware Loop refinement for the rear HW boot leather.

Call round_boot_rear(obj) after the fitted mesh, UVs and groups are built.
Only this object is replaced; no modifier, material or armature is changed.
"""
from collections import defaultdict
import math
import bpy
from mathutils import Vector


def _ramp(a, b, v):
    t = max(0., min(1., (v-a)/(b-a)))
    return t*t*(3-2*t)


def round_boot_rear(obj, strength=1.0):
    """One local Loop level, linearly interpolated UVs and skin weights.

    Original corners outside rear leather stay exact. Conforming midpoint splits
    add samples in adjoining triangles without moving their surface. UV seams
    remain split, but coincident positions share the same rounding target.
    """
    mesh = obj.data
    assert len(mesh.uv_layers) == 1, 'Expected the fitted boot atlas UV layer'
    assert all(len(p.vertices) == 3 for p in mesh.polygons), 'Triangulate boot first'
    matrix = obj.matrix_world
    inverse = matrix.inverted()
    points = [matrix @ v.co for v in mesh.vertices]
    skin = [{g.group:g.weight for g in v.groups} for v in mesh.vertices]
    group_defs = [(g.name,g.lock_weight) for g in obj.vertex_groups]
    faces = [tuple(p.vertices) for p in mesh.polygons]
    uvdata = mesh.uv_layers.active.data
    uvs = [[uvdata[li].uv.copy() for li in p.loop_indices] for p in mesh.polygons]
    groups = {}; members = defaultdict(list); gid = []
    for i, p in enumerate(points):
        key = tuple(round(v, 4) for v in p)
        g = groups.setdefault(key, len(groups)); gid.append(g); members[g].append(i)
    gp = [points[ids[0]].copy() for ids in members.values()]
    leather = defaultdict(list)
    neighbors = defaultdict(set); opposite = defaultdict(set)
    for face, coords in zip(faces, uvs):
        for vi, uv in zip(face, coords):
            x, y = (uv.x % 1)*1024, (1-(uv.y % 1))*1024
            # Rear leather seam reaches x755; x770 clipped its serrated border.
            leather[vi].append(740 <= x <= 1024 and 375 <= y <= 650)
        a, b, c = [gid[i] for i in face]
        for i, j, k in ((a,b,c),(b,c,a),(c,a,b)):
            if i != j:
                neighbors[i].add(j); neighbors[j].add(i)
                opposite[tuple(sorted((i,j)))].add(k)
    eligible = [all(leather[i] and all(leather[i]) for i in members[g]) for g in range(len(gp))]
    def mask(p):
        return _ramp(5, 10, p.z)*(1-_ramp(27, 34, p.z))*_ramp(2, 7, p.y)
    amount = [mask(p) if eligible[g] else 0 for g, p in enumerate(gp)]
    target = [p.copy() for p in points]
    for g, p in enumerate(gp):
        ns = neighbors[g]; n = len(ns)
        # Crease the open/nonmanifold boundary as well as excluded cuff and sole.
        if not amount[g] or n < 3 or any(len(opposite[tuple(sorted((g,j)))]) != 2 for j in ns):
            continue
        beta = (5/8-(3/8+math.cos(2*math.pi/n)/4)**2)/n
        q = p + (sum((gp[j]-p for j in ns), Vector()) * beta)*(amount[g]*strength)
        for vi in members[g]: target[vi] = q.copy()
    marked = set()
    for face in faces:
        if any(amount[gid[i]] > 0 for i in face):
            marked.update(tuple(sorted((a,b))) for a,b in zip(face, face[1:]+face[:1]))
    midpoint = {}
    for a,b in sorted(marked):
        index = len(points); midpoint[(a,b)] = index
        p = (points[a]+points[b])/2; q = p.copy()
        ga, gb = gid[a], gid[b]; ops = opposite[tuple(sorted((ga,gb)))]
        if eligible[ga] and eligible[gb] and len(ops) == 2:
            q += ((gp[ga]+gp[gb])*3/8 + sum((gp[g] for g in ops), Vector())/8-p)*(strength*mask(p))
        points.append(p); target.append(q)
        skin.append({g:(skin[a].get(g,0)+skin[b].get(g,0))/2 for g in skin[a].keys() | skin[b].keys()})
    refined = []; refined_uv = []; parent = []; materials = []
    for fi, (face, coords) in enumerate(zip(faces, uvs)):
        a,b,c = face
        mids = [midpoint.get(tuple(sorted(edge))) for edge in ((a,b),(b,c),(c,a))]
        u = dict(zip(face, coords))
        for i, mid in enumerate(mids):
            if mid is not None: u[mid] = (coords[i]+coords[(i+1)%3])/2
        count = sum(m is not None for m in mids)
        if count == 0: parts = [face]
        elif count == 3:
            ab,bc,ca = mids
            parts = [(a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)]
        else:
            # Rotate to put the single split first, or the unsplit edge last.
            r = next(i for i,m in enumerate(mids) if (m is not None) == (count == 1))
            if count == 2: r = (r+1)%3
            a,b,c = face[r:]+face[:r]
            ab = midpoint.get(tuple(sorted((a,b))))
            if count == 1: parts = [(a,ab,c),(ab,b,c)]
            else:
                bc = midpoint[tuple(sorted((b,c)))]
                parts = [(b,bc,ab),(a,ab,c),(ab,bc,c)]
        for tri in parts:
            refined.append(tri); refined_uv.append([u[i] for i in tri]); parent.append(fi)
            materials.append(mesh.polygons[fi].material_index)
    deltas = [q-p for p,q in zip(points,target)]
    def quality(alpha):
        minimum = 1.; flips = 0
        for tri in refined:
            p = [points[i] for i in tri]; q = [points[i]+deltas[i]*alpha for i in tri]
            n = (p[1]-p[0]).cross(p[2]-p[0]); m = (q[1]-q[0]).cross(q[2]-q[0])
            if n.length < 1e-9: continue
            cosine = n.normalized().dot(m.normalized()) if m.length > 1e-9 else -1
            minimum = min(minimum, cosine)
            flips += int(cosine <= 0 or m.length < n.length*.05)
        return flips, minimum
    alpha = 1.
    while quality(alpha)[0] and alpha > .015625: alpha /= 2
    flips, cosine = quality(alpha)
    assert not flips, 'Boot rounding cannot preserve triangle orientation'
    final = [p+d*alpha for p,d in zip(points,deltas)]
    replacement = bpy.data.meshes.new(mesh.name+'-rounded')
    replacement.from_pydata([inverse @ p for p in final], [], refined)
    for material in mesh.materials: replacement.materials.append(material)
    layer = replacement.uv_layers.new(name=mesh.uv_layers.active.name)
    for poly, coords, material in zip(replacement.polygons,refined_uv,materials):
        poly.use_smooth = True; poly.material_index = material
        for li, uv in zip(poly.loop_indices,coords): layer.data[li].uv = uv
    obj.data = replacement
    # Rebuild names in the same order; assigning a fresh mesh clears groups.
    obj.vertex_groups.clear()
    for name, locked in group_defs:
        group = obj.vertex_groups.new(name=name); group.lock_weight = locked
    for vi, weights in enumerate(skin):
        for group, weight in weights.items():
            if weight: obj.vertex_groups[group].add([vi],weight,'REPLACE')
    replacement.update()
    moved = [i for i,d in enumerate(deltas) if d.length*alpha > 1e-6]
    report = {'input_vertices':len(mesh.vertices),'output_vertices':len(final),
        'input_triangles':len(faces),'output_triangles':len(refined),
        'moved_vertices':len(moved),'max_shift':max((d.length*alpha for d in deltas),default=0),
        'strength':strength,'orientation_safety_scale':alpha,'triangle_reversals':flips,
        'minimum_normal_cosine':cosine,'original_ground_z':min(p.z for p in points),
        'rounded_ground_z':min(p.z for p in final)}
    return report
