# Boot cleanup and equipment joint offset

On November 1, 2026, the user accepted the silver armor and requested small fitting fixes before face/finger/hat work. The user then chose moving the equipment attachment rather than reshaping the back. The generated back indentation was removed before packaging. The original back shape is preserved.

## Current boot refinement and animation test

The regular HW bundle is now v0.1.3. Rear-boot rounding includes the previously missed leather seam (x755-767). Local refinement increases 1,348 to 2,040 boot triangles and moves points by at most 0.986 units beyond the first cleanup. Original corner weights are retained; new UVs/weights interpolate linearly. Cuffs, soles, ground height, back, other seventeen body meshes and all thirty-five bones remain unchanged. The updated verifiers regenerate from the preserved unrounded baseline and match the current model. Earlier v0.1.2 measurements below describe the first pass.

The separate hand/face/cap test also includes these boots and the revised attachment. See [HW_ANIMATION.md](HW_ANIMATION.md); launch `test_progression_save.ps1 -Variant hw-animation`. The static HW test remains `-Variant hw`.

The remaining small rear-left edge has a shading-normal component: coincident UV-seam vertices retain separate normals. A targeted normal-average experiment fixed that seam in Blender but failed the relative BMD-decoding continuity check. It was reverted; no extra boot changes ship in animation v0.2.1. Evidence is in `work/reports/boot-touchup/decision.json` and `decoded-normal-proof.json`.

## Earlier first-pass test

The earlier v0.1.2 asset-only model is preserved under `work/hw-animation-baseline`; the current regular bundle is v0.1.3. Its metal materials/textures and complete original 35-joint rig are unchanged from the accepted v0.1.1 build. Only the rear leather boot folds change: 50 vertices move at most 1.2 game units, along the front/back axis. Gold cuffs, soles, toe shape, UVs, weights and topology are preserved. No triangle reversals or new collapsed triangles were found. No texture upscaling or new normal handling is applied.

`dist/tp-link-hw-attachment.dusk` v0.1.1 is a separate, optional native companion for Dusklight 2.0.3 on Windows x64. It offsets the animated equipment joint `pod` (index 5) by 5.5 units along its local +Y (out of the upper back) and 1.5 units along local +X (down in the neutral pose). Compared with v0.1.0, the equipment sits 1.5 units closer to the back and 1.5 units lower. The bind-pose axes in `reports/fit-review/inspection.json` confirm a world-rest change of approximately (0, -1.5, -1.5) in its Z-up inspection coordinates. The prior bundle is preserved in `work/hw-animation-baseline/tp-link-hw-attachment.dusk`. It does not modify a BMD joint, the character's shape, animation files, collision or reach. The hook runs after the human joint callback, only when the body uses our `hw_diffuse` texture and original 35-joint layout. Other outfits and wolf use their original placement.

TP's `setItemMatrix` uses this joint for the sheath, stowed sword and stowed shield. They therefore move together. Drawn sword and held shield use hand joints and retain their existing attachment behavior. Moving the joint also moves the stowed shield; check its distance from the back. The offset is applied to a freshly calculated animation matrix each time, so it does not accumulate. Disabling the companion restores normal placement on the next model calculation; restarting is the clearest comparison.

A static bone translation alone would be overwritten by the animation blend calculator. The native companion uses the official post-hook API instead of replacing hundreds of animations. The first milestone's asset-only baseline remains available independently.

Close Dusklight before relaunching:

```powershell
& 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity\scripts\test_progression_save.ps1' -Variant hw
```

This enables both current bundles and loads the Forest Temple practice save, slot 2. Add `-NoAttachment` to compare original equipment placement with the same model. `-OriginalColors` continues to select the old color bundle; it can be combined with `-NoAttachment`.

Check the back while idle, walking, turning, rolling, climbing, drawing and sheathing the sword, and holding/stowing the shield. Look for remaining clipping, a floating sheath/shield, or equipment snapping. The previous 7-unit shift cleared the six sampled upper-back rest-pose probes by at least 0.738 units. That clearance does not apply to the closer/lower v0.1.1 placement; slight clipping is acceptable for this requested fit. Handle visibility from the front, shield spacing and animation clearance still need a visual check. Rigid hat/hair and open fingers remain unfinished. This pass does not begin face or finger conversion.

## Rebuild

Rebuild the asset model with `scripts/build_hw.py fit`, `convert`, `validate`, then `build`. With the accepted local baseline present, also run portable Blender with `scripts/verify_hw_cleanup.py -- <project>` to verify the edit boundaries. `scripts/inspect_hw_fit.py` renders rest-pose previews with the equipment offset; `--baseline` renders the unmodified attachment. These inspection previews show the diffuse map alone and do not reproduce the current in-game metal shader.

Build the native companion:

```powershell
& 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity\scripts\build_attachment.ps1'
```

The script fetches the official SDK only when missing and verifies Dusklight commit `40457c6adb381928e4b5fef6ed459ed291edd5e2` and Aurora `3227d76c60e1e782ca576610bce61c9e7744d8be`. It uses CMake, Ninja, Clang-cl, installed Visual Studio x64 build tools/Windows SDK, and `Documents/Dusklight/sdk/windows-amd64.lib`. This machine used CMake 3.29.2 and the already installed `C:/Program Files/AMD/ROCm/6.4/bin/clang-cl.exe`; no new installer or system configuration was needed. Pass `-ClangCl <path>` or `-DusklightDir <path>` for other local installations. Sources are in `native/attachment/`; generated SDK, binaries, models and source textures remain ignored by Git.

The first MSVC cl release build discarded required SDK metadata records; Clang's supported used-record annotations preserve them. The initial missing lifecycle export was also corrected. The shipped companion contains all lifecycle exports and successfully installs its hook. Earlier failed startup logs are retained; only the final artifact/report represents the current build.

## Evidence and limits

- `reports/hw-fit-cleanup-validation.json`: exact back/body preservation outside boots, exact rig/UVs/weights/topology, no triangle reversals, sampled rest-pose clearance.
- `reports/hw-validation.json`: final BMD re-import, two synthetic poses, original bind data, retained silver materials/textures and component suppression pass. The new normal-angle output is diagnostic only: the untouched accepted baseline has the same unresolved re-export convention. No new custom-normal workflow is shipped.
- `reports/attachment-build.json`: pinned SDK/compiler, companion hash and offset.
- `reports/hw-attachment-runtime-check.json`: startup evidence for the prior v0.1.0 companion. That companion activated and its typed hook installed successfully. The interactive run also logged the offset being applied to the HW model. The v0.1.1 placement was built without interrupting the active user test and has no new runtime smoke check. Visual clearance and transition quality remain subject to the user test; hook execution alone is not an all-animation pass.

The isolated interactive test was opened for the user. Hidden-window startup tests can pause before actual model animation. All-animation clipping, draw/sheath transitions and outfit transitions still need a visual check. Original ISO, archive originals, ordinary save/profile and normal mod directory are untouched. `dist/tp-link-hw-before-fit.dusk` and `work/hw-fit-baseline/` preserve the accepted v0.1.1 model; `-NoAttachment` disables only the joint offset.

Primary references: [release-matched Link attachment and joint callback code](https://github.com/TwilitRealm/dusklight/blob/40457c6adb381928e4b5fef6ed459ed291edd5e2/src/d/actor/d_a_alink.cpp), [animation blend calculator](https://github.com/TwilitRealm/dusklight/blob/40457c6adb381928e4b5fef6ed459ed291edd5e2/src/m_Do/m_Do_ext.cpp), [official native mod/hook documentation](https://github.com/TwilitRealm/dusklight/blob/40457c6adb381928e4b5fef6ed459ed291edd5e2/docs/modding.md#hooking-game-functions).
