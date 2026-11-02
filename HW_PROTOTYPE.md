# Hyrule Warriors Fierce Deity prototype

The user selected the Hyrule Warriors: Definitive Edition appearance on November 1, 2026. The first asset-only prototype is `dist/tp-link-hw.dusk`. Its independent re-import, bone-weight, UV and synthetic bending checks pass. Version 0.1.2 preserves the accepted silver colors and original back shape while softening rear boot folds. An optional native equipment attachment companion moves the sheath joint; see [HW_FITTING.md](HW_FITTING.md). Version 0.1.1 restored the source's silver metal detail; see [HW_COLORS.md](HW_COLORS.md) for before/after references and A/B testing. A 20-second D3D12 startup check passed: the mod activated, four overlays registered, slot 2 loaded and all four replacement BMDs were read. The process remained running until the test stopped it, with no FATAL/ERROR log entries. Evidence: `reports/hw-runtime-check.json` and `reports/runtime-hw/dusklight-20261101-163935.log`. The user accepted the initial fitting and silver colors. The latest boot and attachment changes require a new interactive check.

The separate component animation prototype is documented in [HW_ANIMATION.md](HW_ANIMATION.md). The static prototype remains available for comparison.

## Launch the prepared test

Close Dusklight, then run:

```powershell
& 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity\scripts\test_progression_save.ps1' -Variant hw
```

This **loads the HW mod**, enables it in its separate profile, and loads slot 2 (human Link in Hero's Clothes, Forest Temple). The default invocation without `-Variant hw` still loads the accepted stock roundtrip. The HW body bundle and optional equipment attachment companion are copied to `work/test-hw/mods/`; add `-NoAttachment` to disable the companion. Other profiles and normal saves are separate. Autosave is disabled. Test logs are under `reports/runtime-hw/`.

Check idle and turning first, then walk/run, roll, sword swings, targeting, climbing and a room transition. Look for stretched joints, holes at the neck/shoulders/waist, wrong equipment placement, missing boots or unexpected original character parts. First-person item aiming should hide the replacement head. Compare with `-Variant roundtrip` if anything looks wrong. Removing/disabling the HW bundle restores the original assets after restart.

The prototype intentionally has a fixed facial expression, rigid hair/cap and fixed open fingers. Test limb and equipment motion with those limitations in mind. TP's normal weapons remain; the double-helix sword is not included. Wolf Link, Ordon clothes, other armors and special cutscene/demo face or hand overrides are outside this prototype. Some cutscenes may show original demo parts. The HW source fits TP's existing dimensions, rather than enlarging gameplay reach or collision.

## What is built

The ZIP contains `mod.json` and exactly four overlays under `overlay/res/Object/Kmdl/archive/bmwr/`:

| File | Treatment |
| --- | --- |
| `al.bmd` | HW geometry, texture and mapped weights, on TP's original 35-joint rig and 18 body shape/material slots |
| `al_head.bmd` | Original attachment/animation structure retained; original geometry draw commands replaced with GX NOPs |
| `al_face.bmd` | Same suppression of original face geometry; face material and animation slots remain valid |
| `al_hands.bmd` | Same suppression of original alternate hands; HW hands currently move rigidly with the body's hand bones |

The complete HW head and hands are temporarily embedded in the body. The head uses the original ear material's slot, which TP hides in first-person views. Hands use forearm slots so hand-pose switching cannot remove them. This is an initial compatibility test, not the final assembly for facial, finger or cap animation.

HW's 131 source bones are mapped to TP bones using measured rest positions and parent chains. Limb segments are fitted to TP joint endpoints. Facial and finger descendants collapse to their appropriate head/hand parent. No source animations are copied. The body keeps **byte-identical original INF1 and JNT1**, including joint order, rest transforms, hierarchy and the required runtime material/shape associations. MAT3's material index order is restored before grafting INF1. The new TEX1 is retained; the baseline converter's stock-texture graft is not used.

The prototype keeps 15,609 visible source triangles plus ten tiny 0.01-unit placeholder triangles for otherwise empty engine slots. Its current body is 1,512,928 bytes; the original body is 140,448 bytes. The comparison differs because the replacement body also contains the head, hair and hands. Two 1024x1024 CMPR atlases are embedded: the original diffuse and the source metal-detail map, added in the color correction. The normal map is not used. Texture resolution has not been increased. This preserves detail for the first test; optimization follows if gameplay testing shows a need.

## Reproduce

The prepared local source is `work/source-candidates/hyrule-warriors/`, extracted from the [Young Link collection uploaded by Struggleton!](https://models.spriters-resource.com/nintendo_switch/hyrulewarriorsdefinitiveedition/asset/308355/), specifically `Young Link/Fierce Deity Link/`. Original archive: `work/source-candidates/hyrule-warriors.zip`, SHA-256 `944d2de7a6ba3dd124df04103cddcd5ec658b3f643a6ca411d9c603e8ef8015e`. The fit command verifies the archive and exact DAE/diffuse bytes against it. Source assets and generated bundles remain local and ignored by Git.

```powershell
$project = 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity'
$python = "$project\.venv\Scripts\python.exe"
foreach ($step in @('fit','convert','validate','build')) {
    & $python "$project\scripts\build_hw.py" $step
    if ($LASTEXITCODE -ne 0) { throw "HW step failed: $step" }
}
# Only needed to create/reset this isolated practice save; backs up differing saves:
& $python "$project\scripts\install_test_save.py" --variant hw
```

The fit step extracts the required component originals from the existing Kmdl archive without overwriting differing files, uses portable Blender 3.6.23 and saves `work/hw-prototype/hw-tp.blend`. `fit_hw.py` produces the DAE; `build_hw.py` applies the TP material settings and invokes SuperBMD; `validate_hw.py` checks the final BMD re-import against the saved Blender scene. The saved scene is the coordinate reference: re-importing Blender's intermediate exported DAE applies its orientation metadata again and gives a misleading comparison. The conversion convention is the one already proven by the stock baseline.

Validation compares geometry both ways, vertex weights, UV coordinates, original inverse bind matrices and two synthetic bending poses. Maximum observed position error is about 0.000557 game units; posed error about 0.000589; weight error about 0.00000012; UV error about 0.00275. Original bind matrices differ by at most 0.000002. These prove conversion fidelity, not quality of the initial fitting or TP animation behavior. The rendered converted preview is `reports/hw-converted-preview.png`.

A bundle is built only after successful validation for the exact four current BMD hashes. Reports: `hw-fit.json`, `hw-conversion.json`, `hw-validation.json` and `bundle-hw.json` under `reports/`. Original ISO/archive/body hashes were rechecked after construction.

## Dusklight compatibility finding

Do **not** use `CullMode: All` to hide parts. SuperBMD accepts GX_CULL_ALL, but the Aurora build used by Dusklight 2.0.3 aborts with `unsupported cull mode 3`. The rejected first prototype also inserted nine invalid GX configurations in the shared pipeline cache, causing the next launch to abort before mod activation. Those nine rows were identified using the exact Aurora revision's PipelineConfig layout, backed up and removed; all other cache rows were preserved and SQLite integrity passed. The backup is `work/cache-backups/pipeline-cache-before-hw-cull-repair.db`; details are in `reports/hw-cache-repair.json`. Do not restore that invalid cache while using this Aurora build.

The corrected bundle suppresses component geometry with GX NOP display lists and uses supported cull modes. The three suppressed component models retain every section except their SHP1 primitive command bytes. Their vertices, joints, matrices, materials and textures remain unchanged. This avoids unsupported GPU state while preserving the slots accessed by game code.

The launcher uses the normal graphics backend for `-Smoke`; prior null-backend runs stopped before mod activation. A bounded startup diagnostic can be repeated with `scripts/test_in_dusklight.ps1 -Variant hw -LoadSave 2 -Smoke`. It stops its own process after 20 seconds and captures stdout/stderr; it does not verify visuals. Dusklight still uses shared Aurora graphics caches despite `--user-dir`.

Primary references: [release-matched Link model assembly and hand/material slot access](https://github.com/TwilitRealm/dusklight/blob/40457c6adb381928e4b5fef6ed459ed291edd5e2/src/d/actor/d_a_alink_wolf.inc), [SuperBMD SHP1 layout](https://github.com/RenolY2/SuperBMD/blob/master/SuperBMDLib/source/BMD/SHP1.cs), [Aurora PipelineConfig layout](https://github.com/encounter/aurora/blob/3227d76c60e1e782ca576610bce61c9e7744d8be/lib/gx/pipeline.hpp) and the [official Dusklight overlay documentation](https://github.com/TwilitRealm/dusklight/blob/main/docs/modding.md).
