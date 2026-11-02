# Hand, face and cap animation prototype

The current bundle is v0.2.11, the [2K resolution comparison](TEXTURE_2K.md) of the darker v0.2.10 materials and corrected hat/waist boundaries. Accepted models, joints, wrists, grip poses, facial BCKs and motion companions remain unchanged. Use `-OneKTextures` for v0.2.10, `-LighterTextures` for v0.2.9, `-PreviousTextures` for v0.2.8, or `-OriginalTextures` for v0.2.7. Offline checks and the 25-second startup test passed; interactive 2K appearance and performance review remain for the user.

## Run the prepared test

Close Dusklight, then run:

```powershell
& 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity\scripts\test_progression_save.ps1' -Variant hw-animation
```

This enables the animation model, equipment companion, cosmetic hair companion and read-only runtime audit, then loads slot 2, Forest Temple, in `work/test-hw-animation/profile`. It does not enable the static HW bundle in that profile. Autosave is disabled. `-NoAttachment` compares stock equipment placement. Normal saves, ISO and normal mod directory are untouched. `-OriginalColors` applies only to the regular HW test.

For the texture revision, compare palette and detail using [TEXTURE_PASS.md](TEXTURE_PASS.md). The unchanged v0.2.7 wrist work remains available for follow-up during item collection and transitions. Check the wrist from both sides for a compact dark glove joint, rather than a broad stretched fan or visible opening. Quickly compare idle and held items to the accepted v0.2.6 appearance; all alternate hand shapes and contact remain exact. Small grip contact intersections are intentional. The isolated startup test validates loading; expression, contact and clipping quality still need user gameplay review. The optional attachment is unchanged.

Remaining: item-get wrist correction passes model/native-pose checks but needs gameplay review. The restored cap can clip through the back and shield; natural reaction is preferred to the previous damped, elevated shape. Neck clipping is reduced rather than guaranteed eliminated in every animation. The accepted minor sword-wrist distortion is not a target of this pass.

## Item-get wrist correction in v0.2.7

Actual gameplay logs use fallback body A hands (`left=right=254`) during item presentation. This is separate from the static LB/LE sword grips. The native `getawait` wrist bend is about 110.6 degrees. A very narrow cuff strip from source sm_0 jumps from 5% to 60% hand influence; the adjoining sm_5 glove root jumps from 60% to 100%. This creates the stretched fan. Duplicated seam vertices share positions across the original surfaces, so simply making both surfaces rigid opens a gap.

The selected fix keeps the original surfaces rigid locally: the mixed cuff strip becomes forearm-driven and the mixed glove-root ring becomes hand-driven, only within hand-local X[-4,1]. A concealed sixteen-sided elliptical glove liner overlaps underneath the cuff and glove, with four rings at X[-5,-2,0,1], forearm/hand blend weights 0/.25/.75/1. Its off-center section follows the measured opening (Y center -0.1; Z center -0.9 left, +0.9 right; radii 3.3/2.6). It ends inside the fixed-through-X1 region shared by all accepted hand poses. Existing glove pixels supply its UVs; no texture file or shader changes.

This adds 64 vertices/96 triangles per wrist in the existing arm material slots. All original positions, UVs and triangles remain exact. Only four body meshes change skin weights; the other fourteen meshes are exact. All eleven alternate hand scenes/BMDs and both body A hand geometries remain exact. Original INF1/JNT1, material and texture chunks remain exact; source archives and the static/color bundles are untouched.

Independent checks cover 77 native animation/frame samples per wrist: every integer frame of `geta` and `getawait`, plus sampled idle, battle stance, charged movement and sword-swing poses. The original fan edges become rigid (ratio 1.0); the new liner's largest edge ratio is 1.953 and minimum triangle area 0.288 square game units. No non-finite positions, collapsed triangles or nonadjacent self-intersections were found. Both-side previews show a compact dark joint during presentation and concealment at rest. These fixtures do not guarantee zero clipping in every game animation.

Evidence: `reports/hw-item-wrist-v027-scope.json`, `hand-item-wrist-v027-integrated-validation.json`, `item-wrist-native-validation.json`, `item-wrist-liner-trial/diagnostic.json` and `hw-animation-runtime-check.json`. Reproduce the fixture with `scripts/diagnose_item_wrist_liner.py`; production fitting calls `refine_hw_item_wrists.py` automatically. The user-tested v0.2.6 bundle/scenes and old fitter are preserved in `work/hw-item-wrist-v026-baseline`.

The final 20-second isolated startup loaded v0.2.7 and all four models, verified 38 patched facial resources with 0 stock/unknown, and activated the unchanged companions. Item-get visual review in the game remains pending.

The separate [BOTW/TOTK style study](BOTW_TOTK_STYLE_STUDY.md) is a proposal only. No proposed palette, texture cleanup or resolution change is applied to v0.2.7.

## Gameplay review after v0.2.6

User reports the overall result and other item grips look good. Residual sword-wrist distortion is acceptable for now; preserve the accepted grip angles/contact and avoid further sword-grip tuning unless a new issue appears. The item-get screenshot in `reports/user-feedback-v026` confirms substantial wrist/forearm stretching with open palms. That remains the next targeted fix; earlier uniform skin-weight trials were rejected for worsening idle or forearm spikes.

Before treating the human Hero's Clothes model as broadly checked, review the other item hand states (slingshot/bow, boomerang, lantern/bottle), traversal extremes (climb, ledge hang, swimming and mounted poses), and a short dialogue/item scene for neck/collar and expression transitions. Test wolf-to-human return for reload/attachment regressions. These are coverage checks, not currently observed defects. Blinking and eye tracking remain explicitly unfinished; the original eye slots are placeholders. Full cutscene lip sync and other clothing conversions remain later work. Minor cap/back clipping and the shared shield/right-fist compromise remain accepted limitations.

## Motion and remaining work

| Part | Implementation | Limitations |
| --- | --- | --- |
| Hands | LB retains its corrected angle with improved palm contact and eased PIP/DIP curl. LB/LE preserve their accepted grip cores with wider wrist alignment transitions. A/G thumbs sit closer to the palms with less MCP/IP curl. LC and RC stay exact to v0.2.5. | RC is shared by the shield and the right unarmed fist, so it retains a compact grip shape rather than LC's completely closed fist. Special items, transitions and demo hands need later review. |
| Face | The accepted face BMD stays exact. Thirty-eight selected TP facial BCKs restrain mouth, chin and brow displacement about neutral; item joy and combat tension use separate gains. | Blinking/eye tracking unfinished. Four original eye shapes are placeholders with valid material/animation slots. Full cutscene expression/lip-sync quality needs testing. |
| Cap/hair | Full source cap weights restore native procedural motion with a two-unit resting bias. Front strips use 25% influence and a tagged cosmetic hook limits native X pitch to 10% / Â±900, removing lateral Z sway. Forty ear-strand vertices remain exact; hair rest geometry stays exact. | Tip movement is about 0.52 game units in the synthetic maximum probe. Cap/back/shield clipping is accepted. There is no collision solver. Idle hair may settle still. |
| Boots | Retains the accepted rounding: 1,348 to 2,040 triangles, at most 0.986 units of new displacement. | Accepted in gameplay and preserved exactly in this feedback revision. |
| Neck/wrist | Lower neck skin is tucked at most 1.97 units inside the head-driven guard; upper neck/jaw, UVs and topology stay fixed. Wrist weights are unchanged. | Neck needs gameplay review. Wrist weight-only fixes were rejected for worse shear/pinching; mesh fitting remains. |
| Equipment | Optional native companion v0.1.1 offsets animated pod local `(1.5,5.5,0)`, replacing `(0,7,0)`. | Sheath, stowed sword and stowed shield move together. Held equipment keeps hand attachments. |

The four overlays retain original INF1/JNT1 byte-for-byte. Body/head/face/hand rigs retain 35/10/5/3 joints and 18/2/5/11 shape slots. No HW source animations are imported, and no body animation, collision or gameplay reach changes. Selected TP facial animation curves are modified. Hero's Clothes only. The face keeps fourteen original texture slots before its added HW atlas, preserving the indices addressed by blink animations. Normal blink tracks target the placeholder eye materials.

Existing armor materials and body texture atlases are preserved. Two formerly empty body-hand materials and the alternate hands use the same silver-detail treatment as the prior combined forearm/hand material, so separating the hands preserves their metal appearance.

## Feedback corrections in v0.2.6

The source finger articulation still blends through hand-local X1â€“3. Only the separate sword alignment rotation/translation now blends through X1â€“4 for normal LB and X1â€“4.5 for charged LE. This ends before the first rigid thumb shaft at X4.696. In each sword shape, all 996 source vertices at Xâ‰¥4.5 and 98 fixed cuff vertices remain bit-exact, preserving the actual grip rather than changing its angle. Native `waits` and `cuttpwfb` body/forearm/sword previews compare the join. The worst measured charged wrist-edge ratio falls from 3.088 to 2.238; normal falls from 2.191 to 2.097. P95 wrist ratios rise slightly, from 1.267 to 1.313 charged and 1.277 to 1.307 normal; the local tradeoff reduces the largest fan while all existing finger/core gates pass. This reduces the wrist issue rather than guaranteeing every animated join is perfect. The forearms, arm animation and item-get wrist weights remain unchanged.

The prior thumb adjustment's direction was wrong: palm-relative measurements show it increased spread. A/G use original thumb joint rotations `[40,-35,8,4,0]` / `[40,-35,12,6,0]` in the documented angle order. In G, median tip-to-palm surface gap drops from 6.81/6.27 to about 3.02 game units; transverse tip spread drops from about 7.1 to 1.34/1.36. All four fingers and non-thumb-influenced source vertices remain exact, and there are no measured deep thumb/palm intersections. Finger thickness and rigid phalanges are preserved.

FAT and FWAITBTOA change only mouth Y translation relative to v0.2.5, lifting the lip by up to 0.40 game units, driven by the original combat curve and fading through the native after-combat transition. Mouth Z rotation remains at the accepted 8% gain. Upper/lower teeth and jaw transforms stay exact, keeping the teeth clenched. This exposes a small tooth band without the earlier central lip peak. The other 36 facial overlays and neutral face model remain byte-exact. Jaw-opening-only trials were rejected because the upper lip still hid the actual upper teeth.

Evidence: `reports/wrist-transition-v026/diagnostic.json` and native-pose previews; `idle-thumbs-v026/final-validation.json`; `hand-feedback-v026-integrated-validation.json`; `face-tooth-band/final-validation.json`; `hw-feedback-v026-scope.json`; `hw-animation-runtime-check.json`. The user-played bundle/scenes/helper sources are preserved in `work/hw-feedback-v025-baseline`. Hair/head, face geometry, static bundle and both cosmetic companions remain exact to v0.2.5. The final 20-second isolated startup loaded v0.2.6 and all four models, verified 38 patched facial resources with 0 stock/unknown, and activated the unchanged hair/attachment companions. Neutral FA remains unchanged. Startup does not prove every attack, roll or wrist pose.

## Feedback corrections in v0.2.5

The new gameplay log identified `FWAITBTOA`, an unmodified 45-frame after-combat transition, in addition to active `FAT`. The mouth ring rotates its corners down while the chin-weighted lower-lip center stays fixed. This creates the central peak. Only mouth Z rotation in these two clips now retains 8% of the stock delta (previously 28% in FAT). Other channels keep their accepted gains. FAT's extra lower-lip peak relative to neutral drops about 83% in the measured frame. The other 36 existing facial replacements remain byte-exact; FA, FB and FSWA remain untouched. There are now four BMD overlays and 38 facial BCK overlays. See `reports/face-lip/selected-before-after.png` and `final-validation.json`.

The normal sword grip keeps its native corrected angle. A cuff-preserving palm translation brings it closer to the actual handle; three degrees less PIP and six degrees less DIP flex reduce deep finger intersections. Source phalanx lengths, thickness and rigid cores stay fixed. The LE charged grip is exact. A/G idle thumbs use an eight-degree CMC Z setting (later direction correction is described in v0.2.6), with three/two degrees more PIP/DIP curl. LC closes two degrees more. Tightening RC increased shield-bar penetration, so the shared shield/right-fist shape stays exact. This is a remaining asset-only compromise.

The cap returns to full original source weights and a two-unit rest bias instead of eight; clipping is accepted. The separate `tp-link-hw-hair-motion.dusk` companion changes only three front controls on the tagged HW head. It retains the native force/phase driver, damps world-X pitch and zeros world-Z sway. Roots and ear controls stay fixed/preserved as intended; cap controls are untouched by the hook. A texture-name marker gates the hook without changing atlas pixels. It changes cosmetic hair controls only. The model bundle remains asset-only; directional hair uses this separate native companion. This companion is included automatically by the animation launcher.

Evidence: `reports/hw-feedback-v025-scope.json`, `hand-refine-validation.json`, `hand-refine-integrated-validation.json`, `cap-natural/validation.json`, `hair-forwardback/validation.json`, `face-lip/final-validation.json`, and `hw-animation-runtime-check.json`. The user-played v0.2.4 bundle and scenes are preserved in `work/hw-latest-feedback-baseline`. The final 20-second isolated startup test loaded all four models, registered 42 overlays and verified 38 patched facial resources with 0 stock/unknown. The tagged front-hair hook activated successfully; neutral FA remained exact. All 13 saved hand meshes pass the frozen-helper and rigid-core gates. Gameplay still needs review of the changing poses.

## Runtime corrections in v0.2.4

The previous grip fixture used `weaponL`'s rest matrix. Original body BCKs animate this child relative to `handL`: normal `waits/waitb` use about -20 degrees from rest; `cuttpwfb/cuttpwlr` held spin uses about -45 degrees. Upstream arm transforms do not remove that relative difference. LB and LE now align separately with those frames. LE also slides four game units toward the pommel along the actual handle. A quaternion wrist transition preserves the fixed cuff and rigid finger cores. In the native fixtures, all four finger shafts have 24â€“25 nearby contact samples, versus a missing little-finger contact normally and missing ring/little contacts in the old charged pose. No extra radial curl or thinning is used.

The former hair damping covered only sm8/9. Native callbacks still moved the sm10/11 forehead strips fully, up to 18.26 units forward in the probes; even the outer 10% retained finite sway. The four front strips now use head_root exclusively. The smaller sm12/13 ear strands and the complete cap remain exact. The delivered BMD re-import confirms zero front-control weights and unchanged rest surfaces.

Facial coverage adds FWAITATOS (draw/sheath priority), FWAITATOD (sword-attention transition) and FROLLFGOOD (successful roll). The original 34 moderated clips and neutral FA are byte-identical to v0.2.3. This is a coverage fix; judging the aggressive expression during gameplay remains necessary.

The test launcher now enables a separate **read-only runtime audit companion**, `tp-link-hw-runtime-probe.dusk`. It reads all 37 facial resources through the same indexed archive API used by the game and checks raw bytes. It also logs the active face buffer after native endian conversion, evaluated mouth/chin transforms after native frame selection, and hand/weapon state. It changes no player pose, animation or gameplay state. `-NoRuntimeAudit` disables it. The existing attachment companion is unchanged.

The final startup log verifies **37 patched, 0 stock, 0 unknown** facial replacements. It also confirms unchanged active FA and an actual equipped `al_swa` sword on slot 2. The normal live relative matrix matches the original BCK fixture. Startup does not play every roll, attack or charged pose; the active-state logs will identify the exact clip if the expression still looks wrong.

Evidence: `reports/hw-runtime-v024-scope.json`, `grip-runtime-integrated-validation.json`, `hair-runtime/localization.json`, `facial-runtime/consumer-audit-manifest.json` and the final log named in `hw-animation-runtime-check.json`. The v0.2.3 bundle/scenes are preserved in `work/hw-runtime-v023-baseline`.

## Feedback corrections in v0.2.3

The new bundle contains four model overlays plus 34 facial animation overlays in `AlAnm/archive/bcks`. It remains asset-only; the optional attachment is the same separate native companion.

- FGET/FGETWAIT now have subtle satisfaction rather than a broad toothy smile. Mouth displacement retains 22%, brows 48% and chin 40% relative to stock FA neutral. FAT/FJMPB and FCUT clips retain mouth 28%, brows 42%, chin 40%. Root tracks, key times, durations and loop attributes remain exact; every half-frame curve sample is checked after binary encoding. The largest result is 2,976 bytes, within the native 3,072-byte facial heap. FA and unrelated expressions are not overlaid. These clips are shared human facial resources, so the restrained selected expressions also affect other human outfits while enabled; some jumps share FJMPB and combat locomotion shares FAT.
- Charged sword preparation switches `mLeftHandIndex=100` to material index 2, LE. It previously used an open gesture. LE now matches the tighter LB cylindrical grip. Stock LE is also a closed grip shared by several items; boomerang, rod, whistle and horse gestures need later review. The shield RC grip is slightly tighter and rotated -4 degrees around its actual handle, with the cuff fixed. Pure finger-core geometry remains rigid; no radial thinning is used.
- Cap lift and coherent weight damping address cumulative native folding. All accepted hair positions/weights are exact; cap attachment geometry/weights and 55 first-section rest vertices stay fixed. Actual moved stock shield and native clamp/wind probes are included in the cap report. Small residual contacts are documented.
- Only the isolated neck-skin atlas island below fitted Z=150 changes. A small radial tuck and head-following concealed lining reduce flesh protruding through the guard. Jaw/face, armor guard, other sixteen body meshes and both body A hands stay exact. No wrist trial is adopted.

`reports/hw-feedback-v023-scope.json` checks the actual generated assets against `work/hw-feedback-v022-baseline`: exact neutral face BMD, accepted hair, unrelated body and hand shapes, all UVs/topology, all model INF1/JNT1/MAT3/TEX1 chunks, original archives, static bundle and attachment. `reports/wrist-restraint/diagnostic.json` records the rejected wrist trials. `reports/face-restraint-review-contact.png` compares actual stock animation frames before/after.

## Hand corrections in v0.2.2

The pinned runtime source and the original mesh silhouettes establish the actual slots:

| Situation | Original slot | Current shape |
| --- | --- | --- |
| Normal idle, walk and run | LG/RG (indices 4/10) | Relaxed curved fingers; this was the too-open pose in the screenshots. |
| Some attention/strafe animations | Body LA/RA (0xFE fallback) | Mild relaxed curl. |
| Near-enemy combat-ready WAIT_B | LC/RC (1/6) | Closed left fist; compact shared right fist/shield grip. |
| Sword/shield held | LB/RC (0/6 overrides) | Tighter finger contact and thumb opposition, allowing slight grip overlap. |

Earlier work called the body A meshes idle hands, but normal standing actually selects G. Closing only A therefore missed the screenshots' main idle problem. Internal report keys `idle_hand_refinement` and `idle-LA/RA` are retained for compatibility and refer to the body fallback A meshes.

This pass changes only the two body A meshes and five alternate slots: LB, LC, LG, RC and RG. Finger thickness and phalanx dimensions are preserved using source joint rotations; no radial narrowing or scale correction is applied. Full-fist LC requires a larger mixed-weight crease-edge limit (4.3 maximum, 1.55 P95) than the other poses (3.5/1.4); its rigid finger cores pass the same strict distance, cross-section and rigid-fit checks. Cuffs remain fixed.

The right C slot cannot have separate unarmed and shield shapes using assets alone. A fully closed right fist intersected the shield bar too deeply, so the selected shared pose favors a firm shield grip and a rounded empty hand. No gameplay hook was added for this distinction. That hand-only revision preserved face, hair, boots and attachment placement; v0.2.3 cap changes are described above.

`verify_hand_grips_scope.py` proves unchanged non-hand body geometry, UVs, topology and weights, all six untouched alternate gestures, exact head/face BMDs and exact body/hand INF1, JNT1, MAT3 and TEX1 chunks. It also checks original dump/model hashes and the attachment bundle. The partial-build path now disables the static body's hidden-component output before retaining existing animated components.

## Screenshot corrections in v0.2.1

The floating yellow fragment was 122 triangles from the right little finger, accidentally routed to the face by a source bone-ID boundary. `b_0038` is a finger joint; facial controls begin at `b_0039`. The production classifier now enforces that boundary, and a regression check rejects any hand-influenced face triangles.

All retained facial corners, UVs and weights match the user-tested v0.2.0 face at the recorded precision. Face INF1, JNT1, MAT3 and TEX1 are byte-identical; the only removal is those misplaced finger triangles. The face's jaw/brow setup is otherwise preserved.

The cap change fixes 21 attachment vertices and the entire first section. Synthetic folds, including the native clamp plus oscillation probe, keep the tail bias outward. This cannot guarantee zero clipping in every pose. Outer hair motion is damped only on the two source strips that visibly stretched; the 98 vertices in smaller inner strips remain unchanged. No equipment offset change is included in this revision.

## Rebuild

The project reuses Python, Blender 3.6.23, SuperBMD 2.5.0 and the existing pinned source assets. No new installer is needed. `--retain-face` requires the existing accepted face scene/BMD/re-import. `--retain-body` keeps the accepted body BMD, scene and raw component sidecars. Omit both for an initial full build. `--hands-only` remains available for isolated hand work; `--head-only` retains body, face and hands for a head-only revision. Rebuilding this revision requires the body A hands, so the command below does not retain the body.

```powershell
$project = 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity'
foreach ($step in @('fit','convert','validate','build')) {
    & "$project\.venv\Scripts\python.exe" "$project\scripts\build_hw_animation.py" $step --retain-face
    if ($LASTEXITCODE -ne 0) { throw "Animation step failed: $step" }
}
& "$project\scripts\build_attachment.ps1"
& "$project\scripts\build_runtime_probe.ps1"
& "$project\scripts\build_hair_motion.ps1"
# Only needed to initialize/reset the isolated practice card, with Dusklight closed:
& "$project\.venv\Scripts\python.exe" "$project\scripts\install_test_save.py" --variant hw-animation
```

`fit_hw.py --animation` writes to `work/hw-animation`, separate from the normal fit. Component originals are exported automatically when missing. `refine_hw_face.py` extracts `AlAnm.arc` from the configured USA GameCube dump with the existing DolphinTool if needed, verifies its pinned archive hash and builds the selected facial BCK overlays. Originals remain untouched. Source ZIP and extracted DAE/textures are checked against the pinned checksum/content. `hw_parts.py` routes facial details and mixed-mesh facial influences consistently. `fit_hw_components.py` uses the original head/hand bind frames. The final facial mapping uses source anatomical controls; nearest-surface wrapping onto TP's smaller face caused nose pinching and was replaced.

`fit_hw.py --animation` emits raw source positions/weights plus `hand-source-rig.json`. The sidecar records fitted joint heads before any hand posing. Its Blender display-bone bases are not the original animation axes: the measured thumb difference is about 66 degrees. `ArticulatedHandPoser` therefore reads the original hierarchical COLLADA node matrices and fits their heads to the sidecar, retaining the original source joint bases.

Both body fallback A meshes and all eleven alternate shapes use original source-joint forward kinematics and original source skin weights. The resulting posed geometry is baked onto TP's retained hand joints; no finger joints or animations are added to the engine rig. Finger flex and thumb opposition/flex are separate. Bone lengths and bone scales are preserved. Cuff vertices through hand-local X=1 remain fixed, with a short transition to the unchanged hand root.

The earlier nearest-triangle transfer tore neighboring finger vertices. A smoother surface transfer removed those spikes, but its extra radial grip correction made the fingers too thin and wavy; the user rejected that candidate. Both the surface-transfer path and radial correction have been removed from the production fitters. Their helpers/reports remain for experiment history, not as the current build procedure. The prior whole-hand transverse normalization and point-based idle curl are also retired.

Grip targets are measured from the actual held-equipment faces. The weapon-joint origin is not the grip center; the shield bar is particularly offset. Thumb surface orientation must follow the atlas-confirmed palmar side, not just fingertip proximity. The source thumb's palmar surface is -local Y, with the shaft along +/-X, so distal palmar flex is around local Z. CMC opposition/saddle motion and axial roll are separate.

The preceding v0.2.1 sword-only thumb adjustment is recorded in `reports/hw-sword-thumb-tweak-validation.json` and preserved with its bundle in `work/hw-hand-grips-v021-baseline`. Current v0.2.2 equipped poses close all four fingers further and bring the sword thumb around to the index. The selected candidate is recorded in `reports/hand-022-isolation-validation.json`; `reports/hand-contacts` renders the actual generated production meshes against unmodified equipment. These previews use diffuse-only inspection shading, not the game's metal shader.

Direct geometry checks compare actual pure-weight phalanx vertices against their raw fitted source positions, checking distances and cross sections independently of the pose matrices. Joint-chain lengths, rigid rotation matrices, wrist preservation and whole-hand edge distortion are checked separately. BMD re-import then verifies that positions, weights and UVs survive conversion. `transfer_hand_poses.py` and its stock UV/topology cage correspondence remain available as reference diagnostics; they no longer deform the production hand meshes.

## Evidence and rollback

Independent BMD re-import checks positions both ways, weights, UVs, bone layouts, triangle counts and synthetic deformations. Visible face/cap vertices must actually move. Reports:

- `reports/hw-animation-validation.json`, `hw-animation-geometry-validation.json`, `hw-animation-components-validation.json`.
- `reports/hw-hand-refinement-fit.json`: actual generated grip/gesture meshes, source articulation, direct phalanx geometry checks and fixed wrists; `hw-animation-fit.json` includes the two body fallback A hands.
- `reports/hw-item-wrist-v027-scope.json`: current item-get correction scope proof against played v0.2.6.
- `reports/item-wrist-native-validation.json`, `hand-item-wrist-v027-integrated-validation.json`: native wrist probes and all thirteen preserved hand geometries.
- `reports/hand-feedback-v026-integrated-validation.json`: all 13 actual saved hands and preserved grip/cuff vertices.
- `reports/idle-thumbs-v026/final-validation.json`, `wrist-transition-v026/diagnostic.json`: current thumb and wrist checks.
- `reports/cap-natural/validation.json`, `hair-forwardback/validation.json`: selected cap/front-hair behavior and integrated checks.
- `reports/face-lip/final-validation.json`: targeted lip correction, actual clip coverage and preserved other expressions.
- `reports/grip-states-validation.json`: LB/LE/RC changes, rigid phalanges and ten unchanged hand shapes.
- `reports/face-restraint-fit.json`, `face-restraint-render-validation.json`: encoded curves, native heap bounds and preserved neutral face.
- `reports/cap-clearance/candidates.json`: current integrated cap/native-fold/shield clearance proof.
- `reports/hw-hand-grips-scope.json`: final hand-only preservation proof against v0.2.1.
- `reports/hand-022-isolation-validation.json`: exact approved grip candidate, preserved gestures and all thirteen physical hand checks.
- `reports/hand-fk-default-validation.json`: v0.2.2 source-joint diagnostics; current grips use `grip-states-validation.json`; `hand_geometry_metrics.py` also runs on the actual production fit buckets.
- `reports/hand-contacts`: current sword/shield previews against unmodified equipment. These are geometry previews, not runtime contact tests. Older `hand-grip-validation.json` describes the withdrawn radial-curl experiment.
- `reports/hand-failure-classification.json`, `hw-feedback-face-validation.json`: misplaced finger regression and preservation of the accepted facial setup.
- `reports/head-refinement/final-integrated-validation.json`: actual generated cap/hair geometry, fixed roots, unchanged inner strands and synthetic fold probes.
- `reports/hand-cage-correspondence.json`: uniqueness, topology changes, source quantization and shuffled-input proof.
- `reports/boot-rounding/validation.json`, `hw-fit-cleanup-validation.json`: regenerated current model, fixed cuffs/soles/ground, seams, weight/UV interpolation and unchanged body/back/rig.
- `reports/hw-animation-runtime-check.json`: final hashes and startup evidence. Startup alone does not prove interactive animation quality.

Normal-angle comparison remains diagnostic because the accepted unmodified baseline has the same unresolved SuperBMD re-export convention. No new normal workflow or texture upscaling is included. `render_hw_animation.py` produces rest/deformed face and cap plus hand previews under `reports/hw-animation-review`. These use the diffuse texture alone, without the in-game silver shader.

The user-tested v0.2.2 bundle and all four Blender scenes are preserved under `work/hw-feedback-v022-baseline`. The preceding v0.2.1 bundle, body/hands Blender scenes and reports are preserved under `work/hw-hand-grips-v021-baseline`. The rejected thin-finger experiment is archived under `work/hw-animation-v021-curl-rejected` and must not be installed. The user-tested animation v0.2.0 bundle, generated models and validation evidence are preserved under `work/hw-animation-v020`. The earlier v0.1.2 body, v0.1.0 attachment and unrounded Blender scene are preserved under `work/hw-animation-baseline`. The accepted v0.1.1 color bundle remains `dist/tp-link-hw-before-fit.dusk`. The model bundle remains asset-only; the equipment offset, directional front hair and read-only runtime audit are separate native companions. Source assets, dumps, generated bundles, SDKs and reports remain ignored by Git.

Primary sources: [release-matched Link motion/hand selection](https://github.com/TwilitRealm/dusklight/blob/40457c6adb381928e4b5fef6ed459ed291edd5e2/src/d/actor/d_a_alink.cpp), [component creation and slot access](https://github.com/TwilitRealm/dusklight/blob/40457c6adb381928e4b5fef6ed459ed291edd5e2/src/d/actor/d_a_alink_wolf.inc), [official overlay/hook documentation](https://github.com/TwilitRealm/dusklight/blob/40457c6adb381928e4b5fef6ed459ed291edd5e2/docs/modding.md).
