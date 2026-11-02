"""Geometry/weight refinement for HW pieces on the unchanged TP head rig."""
from math import cos, sin, radians
from mathutils import Vector


def _smooth(a,b,value):
    t=max(0.,min(1.,(value-a)/(b-a)))
    return t*t*(3-2*t)


def refine_head(rig,cap,hair,outer_hair_indices,cap_outward=2.0,outer_motion=0.25,cap_lift_degrees=60.,cap_motion=1.0):
    """Keep the cap attachment/rest first section fixed and retain natural motion.

    outer_hair_indices must be recorded when appending source sm_8/sm_9/sm_10/sm_11.
    The four source front strips sm_8/sm_9/sm_10/sm_11 retain
    outer_motion of hairL1/hairL2/hairR, with removed influence on head_root.
    The default .25 combines with the matching native cosmetic companion,
    which removes front lateral rotation and scales/clamps native front pitch.
    This weight gain alone does not restrict motion direction.
    Source sm_12/sm_13 ear strands
    retain their original weights, geometry, and native motion.

    cap_outward is a small game-unit rest bias, directed outward/upward by
    cap_lift_degrees. It eases between cap2 and cap3, then holds through the tip.
    Native head-frame -Y points up in the fitted body. Cap attachment vertices
    and all rest positions through cap2 are unchanged. The default cap_motion
    of 1.0 leaves every original cap weight intact, restoring the full native
    procedural reaction. Optional lower gains transfer removed influence to
    head_root. The user accepts clipping in favor of natural cap movement.
    Native bones, joints, topology and UVs stay intact.
    """
    assert 0<=cap_outward<=10 and 0<=outer_motion<=1 and 0<=cap_lift_degrees<=90 and 0<=cap_motion<=1
    outer_hair_indices=set(outer_hair_indices)
    assert outer_hair_indices and min(outer_hair_indices)>=0
    assert max(outer_hair_indices)<len(hair.data.vertices)
    to_arm=rig.matrix_world.inverted()@cap.matrix_world
    from_arm=to_arm.inverted()
    start=rig.data.bones['z_cap1'].head_local
    axis=(rig.data.bones['z_cap4'].head_local-start).normalized()
    up=Vector((0,-1,0));up=(up-axis*up.dot(axis)).normalized()
    bias_axis=axis*cos(radians(cap_lift_degrees))+up*sin(radians(cap_lift_degrees))
    anchor=(rig.data.bones['z_cap2'].head_local-start).dot(axis)
    full_bias=(rig.data.bones['z_cap3'].head_local-start).dot(axis)
    points=[to_arm@v.co for v in cap.data.vertices]
    assert max((p-start).dot(axis) for p in points)>full_bias>anchor
    cap_root=cap.vertex_groups.get('head_root')
    assert cap_root is not None
    moved=0;maximum=0;fixed_roots=0;fixed_section=0;cap_changed=0
    for v,p in zip(cap.data.vertices,points):
        root=sum(g.weight for g in v.groups if g.group==cap_root.index)
        projection=(p-start).dot(axis)
        # Source attachment vertices and the complete first rest section stay put.
        weight=0 if root>1e-5 else _smooth(anchor,full_bias,projection)
        delta=bias_axis*(cap_outward*weight)
        if delta.length>1e-6:
            v.co=from_arm@(p+delta);moved+=1;maximum=max(maximum,delta.length)
        if projection<=anchor:fixed_section+=1
        if root>1e-5:
            fixed_roots+=1
            continue
        influence=[(cap.vertex_groups[g.group],g.weight) for g in v.groups
                   if cap.vertex_groups[g.group].name in {'z_cap1','z_cap2','z_cap3','z_cap4'}]
        removed=sum(w*(1-cap_motion) for group,w in influence)
        if removed<=1e-8:continue
        for group,w in influence:
            if cap_motion:group.add([v.index],w*cap_motion,'REPLACE')
            else:group.remove([v.index])
        cap_root.add([v.index],root+removed,'REPLACE');cap_changed+=1
    controls={'hairL1','hairL2','hairR'}
    root_group=hair.vertex_groups.get('head_root')
    assert root_group is not None
    changed=0;pinned_roots=0
    for vi in sorted(outer_hair_indices):
        vertex=hair.data.vertices[vi]
        influence=[(hair.vertex_groups[g.group],g.weight) for g in vertex.groups
                   if hair.vertex_groups[g.group].name in controls]
        removed=sum(w*(1-outer_motion) for group,w in influence)
        if removed<=1e-8:pinned_roots+=1;continue
        root=sum(g.weight for g in vertex.groups if g.group==root_group.index)
        for group,w in influence:
            if outer_motion:group.add([vi],w*outer_motion,'REPLACE')
            else:group.remove([vi])
        root_group.add([vi],root+removed,'REPLACE');changed+=1
    cap.data.update();hair.data.update()
    return {'cap_outward':cap_outward,'cap_moved_vertices':moved,
            'cap_max_rest_shift':maximum,'cap_source_attachment_vertices_fixed':fixed_roots,
            'cap_outward_armature_axis':list(axis),'cap_bias_armature_axis':list(bias_axis),
            'cap_lift_degrees':cap_lift_degrees,'cap_fixed_section_end':anchor,
            'cap_full_bias_section':full_bias,'cap_first_section_rest_vertices_fixed':fixed_section,
            'cap_motion':cap_motion,'cap_reweighted_vertices':cap_changed,
            'cap_attachment_weights_exact':True,
            'outer_motion':outer_motion,'outer_source_vertices':len(outer_hair_indices),
            'outer_reweighted_vertices':changed,'outer_source_root_vertices_fixed':pinned_roots,
            'front_motion':outer_motion,'front_source_vertices':len(outer_hair_indices),
            'scope':'sm_8/sm_9/sm_10/sm_11 source control gain for matching native forward/back companion; sm_12/sm_13 ear motion unchanged; full original cap weights with small rest bias; original joints and UVs unchanged'}
