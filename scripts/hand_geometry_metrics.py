"""Measure posed finger shape directly against original source mesh vertices.

No armature matrices or poser reports are trusted: unit-weight phalanx cores
must remain rigid in their generated geometry. Joint/web LBS blends and the
explicit wrist transition are outside this core-shape check.
"""
from collections import defaultdict
import numpy as np


def direct_phalanx_geometry_metrics(reference_points, posed_points, source_weights,
        *, hand_local_points=None, cuff_x_min=3., pure_weight=.999,
        min_groups=12, min_vertices_per_group=6, min_pair_distance=.05,
        max_distance_ratio_error=.001, max_principal_scale_error=.001,
        max_rigid_residual=.0001):
    """Return a JSON-safe measured report, including ``passed``.

    Reference/posed points must share one coordinate frame and output-vertex
    order. Source weights are the original HW b_* weights, before TP remapping.
    Pass reference positions in EVP hand-local as ``hand_local_points`` when
    the measured points use body/component world coordinates. If omitted,
    reference_points itself is assumed hand-local for the X>3 wrist exclusion.

    Test every measurable pair in each original pure-weight digit group, fit a
    proper rigid transform with Kabsch, and measure the three singular values
    of the directly fitted affine map. This detects radial thinning, nonuniform
    scale, and wavy shaft deformation even when joint matrices claim rigidity.
    """
    rest=np.asarray(reference_points,dtype=float)
    posed=np.asarray(posed_points,dtype=float)
    local=rest if hand_local_points is None else np.asarray(hand_local_points,dtype=float)
    if rest.ndim!=2 or rest.shape[1]!=3 or posed.shape!=rest.shape or local.shape!=rest.shape:
        raise ValueError('Reference, posed and hand-local points must agree as Nx3')
    if len(source_weights)!=len(rest):
        raise ValueError('Original source weights must match output-vertex order')
    if not np.all(np.isfinite(rest)) or not np.all(np.isfinite(posed)) or not np.all(np.isfinite(local)):
        raise ValueError('Non-finite finger geometry')
    groups=defaultdict(list)
    for i,weights in enumerate(source_weights):
        if local[i,0]<=cuff_x_min:continue
        positive={name:float(weight) for name,weight in weights.items() if weight>0}
        total=sum(positive.values())
        if total<=0:continue
        name,weight=max(positive.items(),key=lambda item:item[1])
        if not name.startswith('b_'):continue
        try:joint=int(name[2:],16)
        except ValueError:continue
        # b001F/b0020 are the shared ring/little metacarpal, not digit shafts.
        if not 0x19<=joint<=0x38 or joint in (0x1f,0x20):continue
        if weight/total>=pure_weight:groups[name].append(i)
    measured=[];skipped=[]
    for name,indices in sorted(groups.items()):
        a=rest[indices];b=posed[indices]
        unique=len(np.unique(np.round(a,6),axis=0))
        if unique<min_vertices_per_group:
            skipped.append({'bone':name,'unique_vertices':unique,'reason':'insufficient original core vertices'})
            continue
        ac=a-a.mean(axis=0);bc=b-b.mean(axis=0)
        affine,_,rank,_=np.linalg.lstsq(ac,bc,rcond=None)
        if rank<3:
            skipped.append({'bone':name,'unique_vertices':unique,'reason':'core does not span three dimensions'})
            continue
        u,_,vt=np.linalg.svd(ac.T@bc)
        correction=np.eye(3);correction[-1,-1]=1. if np.linalg.det(u@vt)>=0 else -1.
        rigid=u@correction@vt
        residual=np.linalg.norm(ac@rigid-bc,axis=1)
        da=np.linalg.norm(a[:,None,:]-a[None,:,:],axis=2)
        db=np.linalg.norm(b[:,None,:]-b[None,:,:],axis=2)
        mask=da>=min_pair_distance
        if not np.any(mask):
            skipped.append({'bone':name,'unique_vertices':unique,'reason':'no measurable original core distances'})
            continue
        ratios=db[mask]/da[mask]
        scales=np.linalg.svd(affine,compute_uv=False)
        distance_error=float(np.max(np.abs(ratios-1.)))
        scale_error=float(np.max(np.abs(scales-1.)))
        rigid_error=float(np.max(residual))
        passed=(distance_error<=max_distance_ratio_error and
                scale_error<=max_principal_scale_error and rigid_error<=max_rigid_residual)
        measured.append({'bone':name,'vertices':len(indices),'unique_vertices':unique,
            'distance_ratio_min':float(np.min(ratios)),'distance_ratio_max':float(np.max(ratios)),
            'max_distance_ratio_error':distance_error,'affine_principal_scales':scales.tolist(),
            'max_principal_scale_error':scale_error,'max_rigid_fit_residual':rigid_error,'passed':bool(passed)})
    coverage=len(measured)>=min_groups
    return {'passed':bool(coverage and all(group['passed'] for group in measured)),
        'method':'Direct original pure-phalanx mesh distances, rigid fit and principal scales',
        'measured_groups':len(measured),'measured_vertices':sum(group['vertices'] for group in measured),
        'minimum_required_groups':min_groups,'coverage_passed':coverage,'pure_source_weight_threshold':pure_weight,
        'excluded_hand_local_x_le':cuff_x_min,
        'max_distance_ratio_error':max((group['max_distance_ratio_error'] for group in measured),default=None),
        'max_principal_scale_error':max((group['max_principal_scale_error'] for group in measured),default=None),
        'max_rigid_fit_residual':max((group['max_rigid_fit_residual'] for group in measured),default=None),
        'tolerance':{'distance_ratio_error':max_distance_ratio_error,
            'principal_scale_error':max_principal_scale_error,'rigid_fit_residual':max_rigid_residual},
        'groups':measured,'skipped_groups':skipped,
        'scope':'Rigid digit shaft shape only; mixed-weight joints/webs, contact and shading require separate checks'}
