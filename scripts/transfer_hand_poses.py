"""UV-guided, topology-validated TP hand cage correspondence.

pose_cage(...) returns {points, vertex_map, triangles, report}. points retains
input pose point objects, ordered by open vertex index. triangles is the same
mapping per open face. Unmatched pose subdivision vertices are omitted; changed
triangulation is accepted only when changed patches have identical boundaries.
No Blender dependency is needed by pose_cage itself.
"""
from collections import Counter,defaultdict
from math import sqrt


def _vertex_uvs(points,faces,uvs):
    values=[set() for _ in points]
    for face,tex in zip(faces,uvs):
        if len(face)!=3 or len(tex)!=3:raise ValueError('Triangulated meshes required')
        for vi,uv in zip(face,tex):values[vi].add(tuple(float(c) for c in uv))
    if any(len(v)!=1 for v in values):
        raise ValueError('Each imported vertex must have one UV; split UV seam vertices first')
    return [next(iter(v)) for v in values]


def _edges(faces):
    return {tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1])}


def _patch_boundary(faces):
    counts=Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
    if any(n>2 for n in counts.values()):raise ValueError('Nonmanifold changed patch')
    return {e for e,n in counts.items() if n==1}


def pose_cage(open_points,open_faces,open_uvs,pose_points,pose_faces,pose_uvs,
              *,max_uv_error=0.016,position_tolerance=1e-5,max_search=100000):
    """Return correspondence; reject unresolved geometric/topological ambiguity.

    Quantization anchors use mutual unique nearest UV within 1/2048 texcoord.
    Remaining seam/edited UV vertices are assigned injectively, maximizing the
    number of preserved cage edges. UV magnitude never breaks topology ties.
    Every equally optimal assignment must produce the same positions. Finally,
    all changed triangle patches must preserve their exact indexed boundary.
    max_uv_error is a measured TP source bound, not a nearest-surface fallback.
    """
    of=[tuple(f) for f in open_faces];pf=[tuple(f) for f in pose_faces]
    ou=_vertex_uvs(open_points,of,open_uvs);pu=_vertex_uvs(pose_points,pf,pose_uvs)
    dist=[[sum((a-b)**2 for a,b in zip(u,v)) for v in pu] for u in ou]
    near=[]
    for ds in dist:
        best=min(ds);near.append([j for j,d in enumerate(ds) if d<=best+1e-10])
    reverse=defaultdict(list)
    for i,ds in enumerate(near):
        for j in ds:reverse[j].append(i)
    mapping={i:ds[0] for i,ds in enumerate(near)
             if len(ds)==1 and len(reverse[ds[0]])==1 and dist[i][ds[0]]<=(1/2048)**2}
    used=set(mapping.values());pending=[i for i in range(len(ou)) if i not in mapping]
    domains={i:[j for j,d in enumerate(dist[i]) if j not in used and d<=max_uv_error**2+1e-10]
             for i in pending}
    if any(not ds for ds in domains.values()):raise ValueError('No bounded UV candidate for cage vertex')
    oe=_edges(of);pe=_edges(pf);neighbors=defaultdict(set)
    for a,b in oe:neighbors[a].add(b);neighbors[b].add(a)
    pending.sort(key=lambda i:(len(domains[i]),-len(neighbors[i]),i))
    best=-1;solutions=[];visits=0
    def search(k,score):
        nonlocal visits,best,solutions
        visits+=1
        if visits>max_search:raise ValueError('UV/topology search bound exceeded')
        if k==len(pending):
            if score>best:best=score;solutions=[dict(mapping)]
            elif score==best:solutions.append(dict(mapping))
            return
        i=pending[k]
        for j in domains[i]:
            if j in used:continue
            extra=sum(tuple(sorted((j,mapping[n]))) in pe for n in neighbors[i] if n in mapping)
            mapping[i]=j;used.add(j);search(k+1,score+extra);used.remove(j);del mapping[i]
    fixed_score=sum(tuple(sorted((mapping[a],mapping[b]))) in pe for a,b in oe if a in mapping and b in mapping)
    search(0,fixed_score)
    if not solutions:raise ValueError('No injective bounded UV mapping')
    chosen=solutions[0]
    def separation(a,b):return sqrt(sum((float(x)-float(y))**2 for x,y in zip(a,b)))
    ambiguity=max((separation(pose_points[chosen[i]],pose_points[s[i]])
                   for s in solutions for i in pending),default=0)
    if ambiguity>position_tolerance:
        raise ValueError('Equal topology assignments disagree geometrically: '+str(ambiguity))
    mapped_faces={tuple(sorted(chosen[i] for i in f)) for f in of}
    pose_face_set={tuple(sorted(f)) for f in pf}
    removed=mapped_faces-pose_face_set;added=pose_face_set-mapped_faces
    # Comparing whole patch boundaries also handles E's triangle subdivision.
    # Disjoint edits cannot cancel because boundaries use distinct vertex indices.
    if _patch_boundary(removed)!=_patch_boundary(added):
        raise ValueError('Changed triangulation does not preserve cage patch boundary')
    positions=[pose_points[chosen[i]] for i in range(len(ou))]
    error=max(sqrt(dist[i][chosen[i]]) for i in chosen)
    report={'open_vertices':len(ou),'pose_vertices':len(pu),'open_triangles':len(of),'pose_triangles':len(pf),
            'max_uv_error':error,'nearest_uv_ambiguous_vertices':sum(len(x)>1 for x in near),
            'mutual_quantization_anchors':len(ou)-len(pending),'topology_solved_vertices':len(pending),
            'topology_optimal_assignments':len(solutions),'equivalent_assignment_position_error':ambiguity,
            'open_edges':len(oe),'preserved_edges':best,'removed_cage_triangles':len(removed),
            'added_pose_triangles':len(added),'changed_patch_boundary_equal':True,
            'unused_pose_vertices':sorted(set(range(len(pu)))-set(chosen.values())),
            'search_visits':visits,
            'ambiguous_uv_cases':[{'open_vertex':i,'uv':ou[i],'nearest_pose_candidates':js,
                'candidate_position_separation':max(separation(pose_points[a],pose_points[b]) for a in js for b in js),
                'matched_pose_vertex':chosen[i]} for i,js in enumerate(near) if len(js)>1],
            'above_quantization_uv_cases':[{'open_vertex':i,'pose_vertex':chosen[i],
                'uv_error':sqrt(dist[i][chosen[i]])} for i in chosen if dist[i][chosen[i]]>(1/2048)**2]}
    def area_squared(t):
        a,b,c=t;u=[b[k]-a[k] for k in range(3)];v=[c[k]-a[k] for k in range(3)]
        cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        return sum(x*x for x in cross)
    report['collapsed_mapped_cage_triangles']=[i for i,f in enumerate(of) if area_squared([positions[v] for v in f])<1e-12]
    return {'points':positions,'vertex_map':[chosen[i] for i in range(len(ou))],
            'triangles':[tuple(positions[i] for i in f) for f in of],'report':report}


if __name__=='__main__':
    import bpy,json,sys
    from pathlib import Path
    root=Path(sys.argv[sys.argv.index('--')+1])
    def load(path):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.collada_import(filepath=str(path),keep_bind_info=True,custom_normals=True,auto_connect=False,find_chains=False)
        result=[]
        for o in bpy.data.objects:
            if o.type!='MESH':continue
            o.data.calc_loop_triangles()
            result.append({'name':o.name,'material':o.data.materials[0].name,
                'points':[tuple(o.matrix_world@v.co) for v in o.data.vertices],
                'faces':[tuple(t.vertices) for t in o.data.loop_triangles],
                'uvs':[[tuple(o.data.uv_layers.active.data[li].uv) for li in t.loops] for t in o.data.loop_triangles]})
        return result
    body=load(root/'work/stock-dae/al.dae')
    cages={s:next(m for m in body if 'al_hand'+s+'A_m' in m['material']) for s in 'LR'}
    poses=load(root/'work/component-stock/al_hands/al_hands.dae');reports=[]
    for p in poses:
        c=cages['L' if 'al_handL' in p['material'] else 'R']
        try:
            match=pose_cage(c['points'],c['faces'],c['uvs'],p['points'],p['faces'],p['uvs'])
            report=dict(match['report']);report['vertex_map']=match['vertex_map'];report['pass']=True
            # Vertex indices, face order and corner order must not provide hidden anchors.
            import random
            rng=random.Random(271828);order=list(range(len(p['points'])));rng.shuffle(order)
            inverse={old:new for new,old in enumerate(order)}
            shuffled_faces=[];shuffled_uvs=[];face_order=list(range(len(p['faces'])));rng.shuffle(face_order)
            for fi in face_order:
                shift=rng.randrange(3);corners=[(j+shift)%3 for j in range(3)]
                shuffled_faces.append(tuple(inverse[p['faces'][fi][j]] for j in corners))
                shuffled_uvs.append([p['uvs'][fi][j] for j in corners])
            rematch=pose_cage(c['points'],c['faces'],c['uvs'],[p['points'][i] for i in order],shuffled_faces,shuffled_uvs)
            report['reordered_input_same_positions']=all(a==b for a,b in zip(match['points'],rematch['points']))
            if not report['reordered_input_same_positions']:raise ValueError('Correspondence depends on input indexing')
            try:
                pose_cage(c['points'],c['faces'],c['uvs'],p['points'],p['faces'][1:],p['uvs'][1:])
            except ValueError:report['missing_triangle_rejected']=True
            else:raise ValueError('Missing pose triangle was not rejected')
        except ValueError as error:report={'pass':False,'error':str(error)}
        report['material']=p['material'];reports.append(report)
    out=root/'reports/hand-cage-correspondence.json';out.write_text(json.dumps({'blender':bpy.app.version_string,'poses':reports,'pass':all(r['pass'] for r in reports)},indent=2))
    print(json.dumps(reports,indent=2));print('HAND_CAGE_PASS',all(r['pass'] for r in reports))
