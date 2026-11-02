"""Articulated HW source hands for TP's static hand-pose slots.

PRODUCTION: make_articulated_hand_poser reads the original XML joint hierarchy,
fits source rest axes to emitted raw joint heads, and applies hierarchical FK
with original HW skin weights and cuff-locked rigid runtime grip alignment.
No digit scale, RBF or radial warp is applied.
Thumb MCP/IP hinge: -original XML localZ for L, +localZ for R; palmar pad -localY.
Points use RAW TP EVP hand-local coordinates before component rig.matrix_world.

LEGACY EXPERIMENTS: normalize_open_hand, SmoothHandDeformer,
make_hand_deformer and refine_grip remain only for diagnostic reproducibility.
Their geometric narrowing/RBF/radial-curl approach was rejected for production.
finger_edge_metrics remains a general diagnostic, not physical scale proof.
"""
import numpy as np
from mathutils import Vector
from transfer_hand_poses import pose_cage


def _smoothstep(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)


def normalize_open_hand(point,side):
    """Modest transverse fit; wrist/cuff X<=1 remains exactly unchanged.

    Measured source spans (20.015,14.057,15.212), TP (23.633,8.940,13.761).
    Keep longitudinal size; bring breadth partway toward TP and thickness closer.
    Anatomical wrist origin is retained; no forearm/armor/global scale is used.
    """
    if side not in ('L','R'):raise ValueError('side must be L or R')
    q=Vector(point);t=float(_smoothstep(1.,8.,q.x))
    q.y += t*((.70-1.)*q.y + (-.55 if side=='L' else .55))
    q.z += t*((.92-1.)*q.z-.30)
    return q


class SmoothHandDeformer:
    def __init__(self,open_points,posed_points,*,kernel='cubic',regularization=1e-4,
                 gaussian_width=.22,wrist_axis=(1,0,0),wrist_origin=(0,0,0),
                 wrist_keep=1.,wrist_full=5.):
        source=np.asarray(open_points,dtype=float);target=np.asarray(posed_points,dtype=float)
        groups={}
        for i,p in enumerate(source):groups.setdefault(tuple(np.round(p,4)),[]).append(i)
        self.controls=np.asarray([np.mean(source[g],axis=0) for g in groups.values()])
        targets=np.asarray([np.mean(target[g],axis=0) for g in groups.values()])
        spread=max(float(np.max(np.linalg.norm(target[g]-np.mean(target[g],axis=0),axis=1))) for g in groups.values())
        if spread>.01:raise ValueError('Coincident open cage controls disagree in pose: '+str(spread))
        self.center=np.mean(self.controls,axis=0)
        self.scale=float(np.max(np.ptp(self.controls,axis=0)))
        self.x=(self.controls-self.center)/self.scale
        self.kernel=kernel;self.gaussian_width=gaussian_width
        self.wrist_axis=np.asarray(wrist_axis,dtype=float);self.wrist_axis/=np.linalg.norm(self.wrist_axis)
        self.wrist_origin=np.asarray(wrist_origin,dtype=float);self.wrist_keep=wrist_keep;self.wrist_full=wrist_full
        r=np.linalg.norm(self.x[:,None,:]-self.x[None,:,:],axis=2)
        k=self._phi(r);p=np.column_stack((np.ones(len(self.x)),self.x))
        system=np.block([[k+np.eye(len(k))*regularization,p],[p.T,np.zeros((4,4))]])
        rhs=np.vstack((targets-self.controls,np.zeros((4,3))))
        coefficients=np.linalg.solve(system,rhs)
        self.radial=coefficients[:len(k)];self.affine=coefficients[len(k):]
        fitted=self.map_points(self.controls)
        self.report={'kernel':kernel,'regularization':regularization,'gaussian_width':gaussian_width,
            'open_controls':len(source),'deduplicated_controls':len(self.controls),
            'max_merged_control_pose_spread':spread,
            'max_control_error_unlocked':float(np.max(np.linalg.norm(self.controls+k@self.radial+p@self.affine-targets,axis=1))),
            'max_control_error_with_wrist_lock':float(np.max(np.linalg.norm(fitted-targets,axis=1))),
            'wrist_lock':{'axis':list(wrist_axis),'origin':list(wrist_origin),'keep':wrist_keep,'full':wrist_full}}

    def _phi(self,r):
        if self.kernel=='cubic':return r**3
        if self.kernel=='gaussian':return np.exp(-(r/self.gaussian_width)**2)
        raise ValueError('Unknown hand RBF kernel')

    def map_points(self,points):
        q=np.asarray(points,dtype=float);x=(q-self.center)/self.scale
        radial=self._phi(np.linalg.norm(x[:,None,:]-self.x[None,:,:],axis=2))
        displacement=radial@self.radial+np.column_stack((np.ones(len(x)),x))@self.affine
        axial=(q-self.wrist_origin)@self.wrist_axis
        taper=_smoothstep(self.wrist_keep,self.wrist_full,axial)
        return q+displacement*taper[:,None]

    def __call__(self,point):return Vector(self.map_points([point])[0])


def make_hand_deformer(open_points,open_faces,open_uvs,pose_points,pose_faces,pose_uvs,**options):
    """Solve UV/topology cage correspondence, then a smooth 3D displacement field."""
    match=pose_cage(open_points,open_faces,open_uvs,pose_points,pose_faces,pose_uvs)
    deformer=SmoothHandDeformer(open_points,match['points'],**options)
    deformer.report['correspondence']=match['report']
    return deformer



def finger_edge_metrics(reference_points,posed_points,faces,source_weights=None,*,finger_vertices=None,min_edge_length=.05):
    """Measure actual hand deformation, independently of BMD roundtrip fidelity.

    Supply original HW source_weights in output-vertex order, or explicit
    finger_vertices. HW finger joints are 0x19..0x38 (0x38 is RIGHT little finger).
    Reference points must be the original, unnormalized fitted open hand in the
    same frame as posed points. Coincident seam edges under .05 are excluded.
    """
    a=np.asarray(reference_points,dtype=float);b=np.asarray(posed_points,dtype=float)
    if a.shape!=b.shape or a.ndim!=2 or a.shape[1]!=3:raise ValueError('Point arrays must agree as Nx3')
    if finger_vertices is None:
        if source_weights is None:raise ValueError('Original source weights or finger vertex indices required')
        if len(source_weights)!=len(a):raise ValueError('Source weights must match output vertex order')
        finger_vertices={i for i,weights in enumerate(source_weights) if any(
            name.startswith('b_') and 0x19<=int(name[2:],16)<=0x38 and weight>.001 for name,weight in weights.items())}
    else:finger_vertices=set(finger_vertices)
    edges={tuple(sorted((i,j))) for f in faces for i,j in zip(f,tuple(f[1:])+tuple(f[:1]))
           if i in finger_vertices and j in finger_vertices}
    ratios=[]
    for i,j in edges:
        length=float(np.linalg.norm(a[i]-a[j]))
        if length>=min_edge_length:ratios.append(float(np.linalg.norm(b[i]-b[j])/length))
    if not ratios:raise ValueError('No measurable source finger edges')
    if not np.all(np.isfinite(ratios)):raise ValueError('Non-finite finger deformation')
    return {'finger_vertices':len(finger_vertices),'measured_edges':len(ratios),'min_reference_edge_length':min_edge_length,
            'max_edge_stretch':max(ratios),'p95_edge_stretch':float(np.percentile(ratios,95)),
            'p05_edge_stretch':float(np.percentile(ratios,5)),'min_edge_stretch':min(ratios),
            'edges_over_2x':sum(value>2 for value in ratios)}


def normalization_spec():
    """Stable measured hand-local dimensional references for source provenance."""
    return {'frame':'TP hand-local before component rig.matrix_world; +X wrist to fingers',
            'stock_spans':[23.6331,8.94001,13.76138],'hw_spans':[20.01465,14.05664,15.21195],
            'full_fit_scale':[1.,.70,.92],'full_fit_translation_L':[0.,-.55,-.30],
            'full_fit_translation_R':[0.,.55,-.30],'wrist_taper_x':[1.,8.],
            'unchanged_region':'X <= 1; helper affects only vertices explicitly passed by fitter'}


def refine_grip(posed_point,raw_reference_point,side,code):
    """Close B/C static grips around TP's original equipment frame.

    BOTH points use TP EVP hand-local coordinates BEFORE rig.matrix_world.
    Call after normalize_open_hand and RBF; raw_reference_point remains the
    unnormalized source position. Continuous X/Z curl avoids source weight seams.
    X<=4 receives no extra correction; Y (digit spread) remains unchanged.
    Other pose codes return the existing continuous transfer unchanged.
    """
    if side not in ('L','R'):raise ValueError('side must be L or R')
    q=Vector(posed_point)
    if code not in ('B','C'):return q
    t=float(_smoothstep(4.,20.,float(raw_reference_point[0])))
    if t==0.:return q
    cx,cz=(9.66428,3.01864) if side=='L' else (10.3439,-3.24927)
    angle=np.deg2rad(85.)*t*(1. if side=='L' else -1.)
    cs,sn=float(np.cos(angle)),float(np.sin(angle));scale=1.-.75*t
    x,z=q.x-cx,q.z-cz
    q.x=cx+(cs*x-sn*z)*scale
    q.z=cz+(sn*x+cs*z)*scale
    return q


def grip_spec():
    return {'frame':'TP EVP hand-local before component rig.matrix_world',
            'pose_codes':['B','C'],'curl_plane':'X/Z; Y digit-spread unchanged',
            'curl_degrees':85.,'radial_pull':.75,'raw_reference_x_taper':[4.,20.],
            'left_grip_center_xz':[9.66428,3.01864],'right_grip_center_xz':[10.3439,-3.24927],
            'center_source':'Pinned TP weaponL/weaponR joint translations',
            'unchanged_region':'raw reference X <= 4; all non-B/C poses',
            'limits':'Static grip correction; source rig, weapon transforms and runtime state selection retained'}


class ArticulatedHandPoser:
    """Original HW hierarchical joint rotations and original-source LBS only.

    Input/output points: RAW TP EVP hand-local, before component rig.matrix_world.
    Geometry receives no RBF, radial pull, transverse normalization or bone scale.
    Original XML joint bases are fitted to emitted joint heads; Blender display
    bone bases are deliberately not used as source animation axes.
    """
    def __init__(self,sidecar,side,code,hand_from_body,source_dae,*,finger_angles=None,thumb_angles=None):
        import xml.etree.ElementTree as ET
        from mathutils import Matrix,Euler,Quaternion
        self.side=side;self.code=code
        if side not in ('L','R'):raise ValueError('side must be L or R')
        joints={n:j for n,j in sidecar['joints'].items() if j['side']==side}
        ns='{http://www.collada.org/2005/11/COLLADASchema}';xml=ET.parse(str(source_dae)).getroot();original={}
        def walk(node,parent):
            matrix=node.find(ns+'matrix');local=Matrix.Identity(4)
            if matrix is not None:
                values=list(map(float,matrix.text.split()));local=Matrix([values[i*4:i*4+4] for i in range(4)])
            world=parent@local;name=node.get('sid') or node.get('name') or node.get('id')
            if name in joints:original[name]=world.copy()
            for child in node.findall(ns+'node'):walk(child,world)
        for scene in xml.findall('.//'+ns+'visual_scene'):
            for node in scene.findall(ns+'node'):walk(node,Matrix.Identity(4))
        if set(original)!=set(joints):raise ValueError('Original XML hand joint coverage differs from sidecar')
        names=sorted(joints);x=np.array([list(original[n].translation)+[1.] for n in names]);y=np.array([joints[n]['head'] for n in names])
        coefficients,residuals,rank,singular=np.linalg.lstsq(x,y,rcond=None)
        if rank!=4:raise ValueError('Source hand head alignment is rank deficient')
        alignment_error=float(np.max(np.linalg.norm(x@coefficients-y,axis=1)))
        if alignment_error>.005:raise ValueError('Source hand head alignment error '+str(alignment_error))
        affine=Matrix.Identity(4)
        for i in range(3):
            for j in range(4):affine[i][j]=float(coefficients[j,i])
        self.frames={};self.parents={n:joints[n]['parent'] for n in names}
        for n in names:
            frame=hand_from_body@affine@original[n]
            rotation=frame.to_3x3()
            for column in range(3):rotation.col[column]=rotation.col[column].normalized()
            rest=rotation.to_4x4();rest.translation=hand_from_body@Vector(joints[n]['head']);self.frames[n]=rest
        # Each list is MCP/PIP/DIP flexion. Metacarpal b001F/b0020 stays fixed.
        defaults={
          'A':([8.,10.,6.],[10.,-5.,5.,4.]),
          'B':([25.,60.,40.],[30.,-40.,30.,5.]),
          'C':([30.,70.,45.],[30.,-40.,30.,5.]),
          'D':([40.,75.,40.],[20.,-15.,20.,15.]),
          'E':([12.,20.,10.],[15.,-10.,12.,8.]),
          'F':([20.,35.,25.],[18.,-15.,18.,12.]),
          'G':([2.,5.,2.],[5.,-4.,4.,2.]),
        }
        base,thumb=defaults.get(code,defaults['A'])
        if finger_angles is None:
            if code=='A':
                finger_angles={'index':[8.,28.,17.],'middle':[10.,31.,20.],
                    'ring':[12.,33.,22.],'little':[15.,36.,24.]}
            elif code=='G':
                finger_angles={'index':[12.,33.,22.],'middle':[15.,33.,24.],
                    'ring':[18.,41.,27.],'little':[20.,43.,30.]}
            elif side=='L' and code=='C':
                # WAIT_B uses C: independent stock-inspired empty combat fist.
                finger_angles={'index':[60.,92.,67.],'middle':[65.,97.,67.],
                    'ring':[65.,97.,67.],'little':[65.,97.,72.]}
            elif side=='L' and code=='B':
                # Normal grip: ease distal overcurl as the whole palm approaches
                # the actual hilt. Accepted charged LE remains independent.
                finger_angles={'index':[40.,47.,60.],'middle':[40.,57.,60.],
                    'ring':[36.,51.,61.],'little':[22.,44.,57.]}
            elif side=='L' and code in ('B','E'):
                # LE (index 2) is the stock charged-spin / cylindrical item grip.
                # 0x64 hand states resolve to LE after charge frame 6.
                finger_angles={'index':[40.,50.,66.],'middle':[40.,60.,66.],
                    'ring':[36.,54.,67.],'little':[22.,47.,63.]}
            elif side=='R' and code=='C':
                # C is shared by shield and empty combat-ready right hand.
                finger_angles={'index':[22.,80.,45.],'middle':[21.,85.,42.],
                    'ring':[22.,61.,73.],'little':[22.,52.,66.]}
            elif code in ('B','C'):
                # Preserve the existing other B/C gestures.
                finger_angles=({'index':[40.,35.,45.],'middle':[40.,40.,45.],
                    'ring':[40.,30.,40.],'little':[12.5,37.5,57.5]} if side=='L' else
                    {'index':[35.,30.,35.],'middle':[40.,35.,40.],
                    'ring':[35.,25.,35.],'little':[37.5,7.5,73.]})
            else:finger_angles={finger:list(base) for finger in ('index','middle','ring','little')}
        if code=='D' and finger_angles is not None:finger_angles={**finger_angles,'index':[0.,0.,0.]}
        if thumb_angles is None:
            if code=='A':thumb_angles=[40.,-35.,8.,4.,0.]
            elif code=='G':thumb_angles=[40.,-35.,12.,6.,0.]
            elif side=='L' and code=='C':thumb_angles=[5.,-30.,45.,30.,15.]
            elif side=='L' and code in ('B','E'):thumb_angles=[12.,-15.,27.,32.,18.]
            elif side=='R' and code=='C':thumb_angles=[5.,-24.,23.,67.,36.]
            else:thumb_angles=([5.,-35.,28.5,28.,15.] if side=='L' else [5.,-27.5,20.,39.,33.]) if code in ('B','C') else list(thumb)+[0.]
        else:thumb_angles=list(thumb_angles)
        if len(thumb_angles)==4:thumb_angles.append(0.)
        if len(thumb_angles)!=5:raise ValueError('Thumb needs baseY/baseZ/MCPflex/IPflex/baseXroll angles')
        chains={'index':(0x1b,0x23,0x2d),'middle':(0x1d,0x25,0x2f),'ring':(0x27,0x31,0x35),'little':(0x29,0x33,0x37)}
        thumb_chain=(0x19,0x21,0x2b)
        if side=='R':chains={k:tuple(i+1 for i in v) for k,v in chains.items()};thumb_chain=tuple(i+1 for i in thumb_chain)
        self.rotations={};sign=1. if side=='L' else -1.
        for finger,chain in chains.items():
            for index,angle in zip(chain,finger_angles[finger]):self.rotations[f'b_{index:04X}']=Matrix.Rotation(np.deg2rad(-sign*angle),4,'Z')
        # Atlas: nail +XMLlocalY, palmar pad -XMLlocalY; shaft +/-X.
        # MCP/IP flex therefore uses -localZ L / +localZ R, not pad-normal Y.
        for index,angle in zip(thumb_chain[1:],thumb_angles[2:4]):
            self.rotations[f'b_{index:04X}']=Matrix.Rotation(np.deg2rad(-sign*angle),4,'Z')
        root=f'b_{thumb_chain[0]:04X}'
        self.rotations[root]=(Matrix.Rotation(np.deg2rad(sign*thumb_angles[1]),4,'Z')@
            Matrix.Rotation(np.deg2rad(sign*thumb_angles[0]),4,'Y')@
            Matrix.Rotation(np.deg2rad(thumb_angles[4]),4,'X'))
        # Rotate the shield hand four degrees around the actual handle axis.
        # Apply this rigid orientation before the unchanged cuff blend; pure
        # digit shafts retain all three dimensions. No radial/scale fit is used.
        self.hand_alignment=Matrix.Identity(4)
        self.sword_alignment=None
        self.normal_grip_offset=None
        if side=='L' and code in ('B','E'):
            # Human hand model follows body joint9; sword follows animated
            # child weaponL joint10. Rest weaponL Z=89.9945 is NOT its runtime
            # normal Z=69.9939 or held-spin Z=44.9890 orientation.
            pivot=Vector((9.664278984069824,2.1362740993499756,3.01863694190979))
            rest_rotation=Euler(np.deg2rad([-89.9945068359375,0.,89.9945068359375]),'XYZ').to_matrix()
            target_z=69.993896484375 if code=='B' else 44.989013671875
            target_rotation=Euler(np.deg2rad([-90.,0.,target_z]),'XYZ').to_matrix()
            rotation=(target_rotation@rest_rotation.inverted()).to_quaternion()
            shaft_axis=target_rotation@Vector((1.,0.,0.))
            # Slide only along the real charged hilt, reducing wrist displacement
            # while keeping every finger on the same unchanged shaft surface.
            slide=0. if code=='B' else -4.
            self.sword_alignment=(pivot,rotation,Quaternion((1.,0.,0.,0.)),shaft_axis,slide)
            if code=='B':self.normal_grip_offset=rotation@Vector((.65,0.,.75))
        if side=='R' and code=='C':
            pivot=Vector((9.22968,0.,-2.34080))
            self.hand_alignment=(Matrix.Translation(pivot)@
                Matrix.Rotation(np.deg2rad(-4.),4,'Y')@Matrix.Translation(-pivot))
        self.skin={}
        def skin(n):
            if n in self.skin:return self.skin[n]
            parent=self.parents[n];inherited=skin(parent) if parent in self.frames else Matrix.Identity(4)
            w=self.frames[n];r=self.rotations.get(n,Matrix.Identity(4));self.skin[n]=inherited@w@r@w.inverted()
            return self.skin[n]
        for n in names:skin(n)
        chain_error=0.;orthogonality_error=0.;determinant_error=0.
        for n,m in self.skin.items():
            r=np.array(m.to_3x3());orthogonality_error=max(orthogonality_error,float(np.max(np.abs(r.T@r-np.eye(3)))))
            determinant_error=max(determinant_error,abs(float(np.linalg.det(r))-1.))
            parent=self.parents[n]
            if parent in self.frames:
                rest=(self.frames[n].translation-self.frames[parent].translation).length
                posed=(m@self.frames[n].translation-self.skin[parent]@self.frames[parent].translation).length
                chain_error=max(chain_error,abs(posed-rest))
        self.report={'method':'Original source hierarchical FK plus original vertex-weight LBS','side':side,'pose_code':code,
            'frame':'RAW TP EVP hand-local BEFORE component rig.matrix_world','source_joint_count':len(names),
            'original_xml_head_fit_max_error':alignment_error,'finger_angles_degrees':finger_angles,'thumb_angles_degrees':list(thumb_angles),
            'thumb_angle_order':['CMC localY','CMC localZ','MCP palmar flex -localZ L/+localZ R','IP palmar flex -localZ L/+localZ R','CMC localX axial roll'],
            'thumb_pad_source_axis':'-original XML localY (texture-atlas verified; nail +localY)',
            'max_joint_chain_length_error':chain_error,'max_skin_rotation_orthogonality_error':orthogonality_error,
            'max_skin_rotation_determinant_error':determinant_error,'bone_scales_applied':False,'digit_cross_section_scale_applied':False,
            'cuff_root_weight_cleanup_x':[1.,3.],'geometry_normalization_applied':False,
            'rigid_hand_alignment':({'axis':'hand-local +Y through actual shield handle','degrees':-4.,
                'pivot':[9.22968,0.,-2.34080],'cuff_blend_x':[1.,3.]} if side=='R' and code=='C' else None)}
        self.report['runtime_pose_reference']={
            'A':'Stock A relaxed body-hand fallback for selected attention animations',
            'G':'Stock G curved relaxed normal idle/walk/run (indices 4/10)',
            'C':('Stock LC compact empty combat fist (WAIT_B index 1)' if side=='L' else
                 'Shared RC rounded combat fist / shield grip (index 6)'),
            'B':('Held sword LB override (index 0)' if side=='L' else 'Preserved RB gesture'),
            'E':('Charged spin / cylindrical item grip LE (index 2); shared boomerang, rod and whistle' if side=='L' else 'Preserved RE gesture')
        }.get(code,'Preserved gesture')
        if self.sword_alignment is not None:
            self.report['runtime_weapon_alignment']={
                'hand_joint':9,'weapon_joint':10,'native_weapon_rest_rotation_degrees':[-89.9945068359375,0.,89.9945068359375],
                'native_weapon_target_rotation_degrees':[-90.,0.,target_z],
                'native_animation_reference':('waits/waitb' if code=='B' else 'cuttpwfb/cuttpwlr'),
                'pivot':list(pivot),'shaft_axis':list(shaft_axis),'axial_slide':slide,
                'cuff_rotation_interpolation':'Quaternion slerp, X<=1 fixed; normal full X4 / charged full X4.5',
                'alignment_cuff_full_x':4. if code=='B' else 4.5,
                'source_FK_cuff_full_x':3.,
                'wrist_transition_evidence':'reports/wrist-transition-v026/diagnostic.json',
                'evidence':'reports/grip-runtime-weapon-tracks.json; reports/grip-runtime-validation.json'}
            if code=='B':
                self.report['runtime_weapon_alignment']['canonical_palm_offset']=[.65,0.,.75]
                self.report['runtime_weapon_alignment']['palm_offset_scope']='Whole normal hand only, cuff X<=1 fixed; charged LE exact'
        if (side,code) in (('L','B'),('L','E'),('R','C')):
            contact_reference={
              'L':{'equipment':'al_swa','handle_center_xz':[9.66462,2.64310],
                   'source_handle_faces':[13,14,67,68,91,92,104,145],
                   'digit_pad_signed_gap_mean':{'index':-.049585,'middle':.047221,'ring':-.023854,'little':-.028925,'thumb':.187053},
                   'digit_near_pad_vertex_counts':{'index':16,'middle':17,'ring':20,'little':17,'thumb':9},
                   'thumb_contact':'Thumb wraps across index; direct handle contact is secondary'},
              'R':{'equipment':'al_shb','handle_center_xz':[9.22968,-2.34080],
                   'source_handle_faces':[98,99,100,137,138,141,142,197],
                   'digit_pad_signed_gap_mean':{'index':-.035607,'middle':.099639,'ring':.042578,'little':-.007475,'thumb':-.098766},
                   'digit_near_pad_vertex_counts':{'index':13,'middle':17,'ring':17,'little':19,'thumb':11}}}
            self.report['default_grip_contact_reference']={**contact_reference[side],
                'scope':'TightC sword / ShieldAngleMinus source-FK fixture; closest 75 percent of atlas-identified distal palmar pad vertices',
                'near_pad_distance':.45,'reference_poses':'Stock posed hand silhouette and actual held equipment surfaces',
                'negative_signed_distance':'User-authorized clipping into grip, chiefly inner joint surface; digit shafts retain dimensions',
                'evidence':'reports/grip-states-validation.json; reports/grip-states-TightC; reports/grip-states-ShieldAngleMinus'}
            if side=='L':
                # Supersedes the earlier rest-weapon fixture's tip-only numbers.
                self.report['default_grip_contact_reference']={
                    'equipment':'al_swa','frame':'Native animated weapon10 relative to hand9',
                    'scope':'All atlas-identified palmar vertices on pure proximal/middle/distal shafts',
                    'near_handle_distance':.45,'within_actual_handle_axial_span':True,
                    'digit_near_handle_vertices':{'index':25,'middle':24,'ring':24,'little':25,'thumb':9},
                    'thumb_contact':'Opposing thumb crosses index; direct shaft contact is secondary',
                    'negative_signed_distance':'Minor source-thickness grip intersections retained; extra curls rejected for worse clipping',
                    'evidence':'reports/grip-runtime-alignment-final.json; reports/grip-runtime-validation.json; reports/grip-runtime-AlignedSlide'}
                if code=='B':
                    self.report['default_grip_contact_reference']={
                        'equipment':'al_swa','frame':'Native normal weapon10 Z69.993896 relative to hand9',
                        'scope':'Actual hilt surface versus all original pure finger-shaft vertices and root-weighted palm patch',
                        'near_surface_distance':.45,'deep_intersection_distance':-.6,
                        'finger_surface_near_counts':{'index':22,'middle':6,'ring':12,'little':28},
                        'deep_intersection_vertices':0,'worst_signed_shaft_distance':-.207480,
                        'palm_closest_patch_mean_distance':.883781,
                        'baseline_v024':{'deep_intersection_vertices':18,'worst_signed_shaft_distance':-1.147756,'palm_closest_patch_mean_distance':1.866780},
                        'evidence':'reports/hand-refine-selected-contacts.json; reports/hand-refine-validation.json; reports/hand-refine-Selected'}

    def __call__(self,raw_handlocal_point,source_weights):
        p=Vector(raw_handlocal_point);out=Vector();total=0.
        for name,weight in source_weights.items():
            if weight<=0:continue
            out+=(self.skin[name]@p if name in self.skin else p)*weight;total+=weight
        if total<=0:raise ValueError('No original source skin weights')
        out/=total
        # Reassign cuff influence smoothly to the unchanged hand root. This is
        # confined to attachment/web vertices, before source digit shafts.
        factor=float(_smoothstep(1.,3.,p.x))
        posed=p+(out-p)*factor
        if self.sword_alignment is not None:
            if factor==0.:return p
            pivot,rotation,identity,shaft_axis,slide=self.sword_alignment
            # Spread alignment through the wrist web, ending before the first
            # rigid thumb shaft at X4.696. Source FK and all grip cores retain
            # their original pose; the fixed cuff still ends at X1.
            align_factor=float(_smoothstep(1.,4. if self.report['pose_code']=='B' else 4.5,p.x))
            result=pivot+identity.slerp(rotation,align_factor)@(posed-pivot)+shaft_axis*(slide*align_factor)
            if self.normal_grip_offset is not None:result+=self.normal_grip_offset*align_factor
            return result
        return posed+(self.hand_alignment@posed-posed)*factor


def make_articulated_hand_poser(sidecar,side,code,hand_from_body,source_dae,**options):
    """Accept parsed whole hand-source-rig.json; return source-weight FK callable."""
    return ArticulatedHandPoser(sidecar,side,code,hand_from_body,source_dae,**options)
