# Twilight Princess Fierce Deity mod project

The separate [Midna Majora's Mask prototype](MIDNA_MASK_PROTOTYPE.md) replaces her normal and shadow helmets and can run alongside Fierce Deity Link. Package: `dist/tp-midna-majora-mask.dusk`; isolated test: `scripts/test_midna_mask.ps1`. In-game visual acceptance remains pending.

The optional [double helix sword companion](SWORDS.md) replaces both normal and Master swords at their original lengths and removes both scabbards. Use **F1 > Mods > Fierce Deity - Sword Option > Double helix swords (no sheath)**, then restart the game to apply the choice. The HW test launchers include it and retain the saved checkbox value.

The local extraction -> Blender -> SuperBMD -> asset-only `.dusk` pipeline is built and passes offline validation. **The baseline milestone passed:** the user confirmed the magenta overlay and reported that the Blender roundtrip looked and behaved normally in game. This is user-observed acceptance, not an exhaustive action-by-action audit. The user selected **Hyrule Warriors: Definitive Edition**. A fitted prototype is built and passes independent conversion checks. The current HW build includes the [silver armor color correction](HW_COLORS.md). See [HW_PROTOTYPE.md](HW_PROTOTYPE.md) for the dedicated launcher and current runtime status.

This project lives at `C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity`. Source scripts and documentation are separate from ignored local tools, extracted game data, reports and bundles. Only scripts and documentation are tracked in Git; generated tools, assets, saves and bundles remain local and ignored.

The project was moved from `button-world-planning` on November 1, 2026. Original generated scenes are preserved in `work/pre-relocation-artifacts/`, and the original Python environment is retained in `.venv-before-relocation/`. The active environment and exports were rebuilt at this location. Historical runtime logs retain their original launch paths.

The source-only MM3D and Hyrule Warriors appearance comparison is documented in [MODEL_COMPARISON.md](MODEL_COMPARISON.md).

Current animated build: **v0.2.11**, the [2K comparison of the darker material/detail pass](TEXTURE_2K.md). Use `-OneKTextures` for the exact v0.2.10 1024 version. Older `-LighterTextures`, `-PreviousTextures` and `-OriginalTextures` comparisons remain available. Accepted geometry, wrists, hands, face and animations are preserved. Startup and offline checks passed; in-game 2K appearance/performance review remains pending.

## Ready to test

| Bundle in `dist/` | Purpose | Expected appearance |
| --- | --- | --- |
| `tp-link-hw.dusk` | First HW Fierce Deity prototype on TP's original rig | Full HW appearance in Hero's Clothes; fixed expression, rigid cap and open fingers |
| `tp-link-stock.dusk` | Byte-identical original model as an overlay | Normal Link; control for loading failures |
| `tp-link-marker.dusk` | Original model with only the embedded `al_upbody` image data changed | Magenta upper tunic; skirt, face and hat retain their normal colors |
| `tp-link-roundtrip.dusk` | Stock body geometry exported through Blender and rebuilt with SuperBMD | Normal Link; inspect deformation carefully |

Each baseline ZIP has exactly these two entries, with no outer project folder. The HW prototype has four model overlays, documented separately:

```text
mod.json
overlay/res/Object/Kmdl/archive/bmwr/al.bmd
```

The marker is a model overlay, rather than a Dolphin texture-pack override. Its `INF1`, `VTX1`, `EVP1`, `DRW1`, `JNT1`, `SHP1` and `MAT3` sections are byte-identical to stock. The original texture format, dimensions, headers and file size are retained. This isolates overlay-path testing from mesh conversion.

## Local tools and dependencies

Already configured; no additional installation is currently required:

| Dependency | Local setup |
| --- | --- |
| Dusklight | `C:\Users\Mitch\Documents\Dusklight\dusklight.exe`, v2.0.3, revision `40457c6adb381928e4b5fef6ed459ed291edd5e2` |
| DolphinTool | Existing `C:\Users\Mitch\Documents\Dolphin-x64\DolphinTool.exe`; supports extracting a single disc file |
| Python | Existing Thonny Python 3.14.4; separate `.venv/` in this project |
| Python packages | `Pillow==12.0.0`, `PyYAML==6.0.3`, `appdirs==1.4.4` |
| TP Model Helpers | Skilar's GameCube fork, commit `25014ae2fce7aa153893cde181d83d51f3b5d2d1`, in `vendor/tp-model-helpers/` |
| SuperBMD | RenolY2 release `v2.5.0` in `vendor/superbmd-2.5.0/`; executable reports internal version **2.4.9.0** |
| Blender | Portable **3.6.23**, build `e467db79ca8c`, in `vendor/blender-3.6.23-windows-x64/` |
| .NET Framework / native DLLs | Existing Windows runtime successfully runs SuperBMD; release ZIP includes Assimp and required native DLLs |

Blender 5.2.3 is installed through Steam, but its COLLADA operators are unavailable. It was left unchanged. The scripts explicitly use the portable version.

For a fresh setup or an idempotent dependency check:

```powershell
$project = 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity'
& "$project\scripts\bootstrap.ps1"
# On another PC, specify an installed Python 3.11+ executable:
# & "$project\scripts\bootstrap.ps1" -Python 'C:\path\to\python.exe'
```

The bootstrap verifies pinned ZIP hashes and the helpers commit. Blender's hash matches its published checksum; SuperBMD's hash records the downloaded release artifact. The pinned helpers fork includes `wwrando` as ordinary tracked files despite its stale `.gitmodules`. Its upstream source remains unmodified. Only the CLI import dependencies are installed; the old PySide2 GUI and randomizer are unnecessary.

Tools and their upstream licenses remain in `vendor/`, which is ignored by Git. Portable Blender plus its download takes substantial local disk space. No system-wide package or Blender add-on installation is needed.

## Source model and preservation

The configured source is the user's existing dump:

```text
D:\Roms and stuff for old consoles\ROMS-2\GC\Legend of Zelda, The - Twilight Princess (USA).iso
Game ID: GZ2E01; disc 0; revision 0
ISO SHA-256: fc61f6a288b31c91e345ea0d1067ddcb1ad2c70121fe939f3e1c466835321c44
```

Only `res/Object/Kmdl.arc` was extracted with DolphinTool. Its compressed size is 245,914 bytes. The RARC directory entry is **`archive/bmwr/al.bmd`**; `al.bmd` is 140,448 bytes with 35 joints, 18 shapes and 12 embedded textures. Its SHA-256 is `291975862d1abaaab53c755f8818fe97bc7e461f0e9e3ca00db4d277af0749f7`.

The file contains the Hero's Clothes **body**, rather than the entire visible character. `al_face.bmd`, `al_head.bmd`, `al_hands.bmd`, `al_bootsh.bmd` and equipment models are adjacent entries. This is why `reports/link-stock-preview.png` has no face or hair/hat. A future complete Fierce Deity replacement must handle these parts, attachment points, expressions and hand poses deliberately. Other outfit archives and animations remain untouched. The dump also contains `AlAnm.arc`, `Alink.arc`, `Bmdl.arc`, `Mmdl.arc`, `Wmdl.arc` and `Zmdl.arc`; do not follow the inherited Wind Waker `Link.arc` / `LkAnm.arc` instructions for this game.

The source ISO is opened only for reading. Its SHA-256 was checked after the build. Extracted originals are stored under `work/original/` and `work/dump/`; conversion output uses different directories. `pipeline.py extract` refuses to replace a different original model. `reports/source.json` records source hashes and archive paths. Extracted assets and `.dusk` files are ignored by Git and are for local testing.

## Reproduce the baseline

```powershell
$project = 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity'
$python = "$project\.venv\Scripts\python.exe"
$pipeline = "$project\scripts\pipeline.py"

foreach ($step in @('extract','export','blender','convert','validate')) {
    & $python $pipeline $step
    if ($LASTEXITCODE -ne 0) { throw "Failed: $step" }
}
foreach ($variant in @('stock','marker','roundtrip')) {
    & $python $pipeline build $variant
    if ($LASTEXITCODE -ne 0) { throw "Failed: $variant" }
}
& $python $pipeline verify
```

`extract` reads Dusklight's configured dump path. Alternatively pass `extract --iso 'D:\path\game.iso'` and, if needed, `--dolphin-tool 'C:\path\DolphinTool.exe'`. This baseline intentionally accepts only the verified USA GameCube game ID.

The underlying extraction command is:

```text
DolphinTool.exe extract -i <user.iso> -s res/Object/Kmdl.arc -o <project>/work/dump -q
```

The helpers' RARC/Yaz0 readers enumerate the actual archive tree. Yaz0 is decompressed where present, including individual models. The original archive is not repacked: Dusklight receives just the replacement member through its overlay mechanism.

SuperBMD extraction writes the DAE, PNG textures, material JSON and texture-header JSON together:

```text
SuperBMD.exe <project>/work/original/al.bmd <project>/work/stock-dae/al.dae
```

Keep those files together. Save the imported scene as `.blend` and reopen that file for subsequent work, avoiding repeated lossy DAE imports. The prepared scene is `work/blender/al.blend`.

Blender settings actually exercised with these pinned tools:

- Import COLLADA with **Keep Bind Info on**, custom normals on, auto-connect and find-chains off.
- Keep `skeleton_root`, all 35 bones, their names, order, parents and bind transforms. Keep mesh numbering `mesh-0` through `mesh-17`, material names, weights and UVs.
- Export COLLADA with **Z Forward**, **-Y Up**, **Apply Global Orientation off**, **Keep Bind Info on** and animations off. The script also triangulates and copies texture references.
- Do not apply arbitrary rotations, armature transforms or scale. The tested orientation preserves geometry numerically. Enabling Apply Global Orientation in this setup rotated the geometry incorrectly.

SuperBMD rebuild command:

```text
SuperBMD.exe <project>/work/blender/al-export.dae <project>/work/blender/al-raw.bmd -x <project>/work/stock-dae/al_tex_headers.json -m <project>/work/stock-dae/al_materials.json -t all --degeneratetri
```

These TP flags come from the TP-specific helper implementation. The generic SuperBMD README's advice is less specific. `--rotate` is unnecessary for this correctly oriented skeleton.

**Do not install the raw converter output.** TP helpers restore original `INF1` and `JNT1`. This project first verifies joint order, hierarchy, shape count and each shape's material assignment, then restores the original material-index order using MAT3's indirection table before copying those sections. Blindly copying `INF1` while materials are reordered can associate shapes with incorrect materials.

For this unchanged-stock geometry baseline, the final `al.bmd` also retains the original `TEX1` section to avoid CMPR recompression loss. The raw generated textures remain available in `al-raw.bmd`. **The baseline converter is deliberately unsuitable for new Fierce Deity textures or different material/shape layouts without adaptation.** The marker has its own narrowly scoped texture-encoding path.

## Validation evidence

`validate` independently exports the finished BMD back through SuperBMD. It compares per-shape vertex positions in both directions, inverse bind matrices keyed by bone name, the material JSON and texture headers. Building the roundtrip bundle requires a passing report for that exact BMD hash.

Observed results with this dump:

- 18 shapes, 35 joints, 244 draw-matrix entries; final model 152,224 bytes.
- Maximum position difference: approximately `0.000001` game units; tolerance `0.001`.
- Maximum inverse bind-matrix difference: approximately `0.00001`; tolerance `0.001`.
- Material JSON and texture-header JSON match exactly. Original `INF1`, `JNT1` and `TEX1` match byte-for-byte.
- ZIP integrity, manifest and exact overlay entry checks pass for all three bundles.
- Original ISO, archive and body model match their recorded SHA-256 hashes; Python dependency check passes.
- User confirmed magenta Link in the starting cutscene on November 1, 2026. The corresponding visible-run log, `reports/runtime-marker/dusklight-20261101-160102.log`, records `local.mitch.tp_link_marker` activation and registration of one overlay. This proves the marker overlay reaches the game; it does not validate the converted geometry.

Detailed generated evidence is in `reports/validation.json`, `reports/roundtrip.json`, `reports/marker.json`, `reports/bundle-*.json` and converter/Blender logs. A numerical bind-pose check cannot prove animated deformation, expressions or gameplay correctness. The subsequent user-observed roundtrip test passed; the log confirms slot 2 loaded and the 152,224-byte replacement model was read. Detailed per-action coverage was not recorded.

## Test in Dusklight

A progressed USA GameCube practice save is now installed in the three local test profiles. **Use slot 2, Forest Temple, for human Link in Hero's Clothes.** See [SAVE_TESTING.md](SAVE_TESTING.md) for the prepared launcher, source, validation, backups and reset instructions. Its in-game load is confirmed by the roundtrip log and the user's successful test.

The launcher uses separate **game settings, mods and saves** under `work/test-<variant>/` and logs under `reports/runtime-<variant>/`. It disables autosave and enables the selected mod in that test profile. Your normal config is read to obtain the ISO path. It does not install anything into the normal mods folder.

Dusklight 2.0.3 still opens its shared Aurora graphics caches even with `--user-dir`. The sandbox blocked those writes during one smoke attempt. A second 20-second attempt outside the sandbox produced no confirmation of mod registration. Neither smoke attempt counts as a successful in-game test. A subsequent visible marker test was confirmed by the user and its activation log. The optional `-Smoke` mode now uses the normal graphics backend for a bounded 20-second startup check and captures stdout/stderr. Earlier null-backend attempts stopped before mod activation. A startup check cannot verify appearance or gameplay.

Launch a visible test from PowerShell:

```powershell
$project = 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity'
& "$project\scripts\test_in_dusklight.ps1" -Variant marker
```

The prepared practice-save launcher uses `-LoadSave 2` with the installed Forest Temple save. If using your own Hero's Clothes save instead, `-CopySaves` copies the normal profile's USA save directory only when the test profile does not already have one; it deliberately refuses to overwrite existing test saves. No save files were found in the normal USA/Card A folder during initial setup. A new game in Ordon clothes will not visibly exercise this model.

Check these in order:

1. Run `-Variant stock`. Load human Link wearing Hero's Clothes. Confirm the game behaves normally.
2. Run `-Variant marker`. Confirm the upper tunic becomes magenta. This proves that the exact model overlay path is being used. If it stays green, inspect the Mod Manager, outfit, conflicting cosmetic mods and logs before judging the converter.
3. Run `-Variant roundtrip`. Check idle, walking, running, turning, sword swings, targeting, roll, climbing and an item interaction. Look for stretched limbs, missing shapes, wrong scale/rotation, broken hands or incorrect material rendering.
4. Change rooms/scenes and repeat a few actions. If anything appears cached, close and relaunch Dusklight. Confirm disabling the mod restores normal appearance after reload.
5. Record Dusklight version, outfit, scene, save and observed failures/passes. Only after the marker and roundtrip pass visual and animation checks should the full Fierce Deity conversion begin.

For a regular-profile test instead, copy **one bundle at a time** to `%APPDATA%\TwilitRealm\Dusklight\mods`, enable it in the in-game Mod Manager, and restart. Do not enable all three together: they replace the same file. Disable other Link/cosmetic replacements during comparison. Removing/disabling the bundle removes the overlay; the disc dump is unchanged. Dusklight documentation describes reloads on scene transitions, but a restart is the clearest baseline test.

## Sources and tool limitations

- [Official Dusklight modding documentation](https://github.com/TwilitRealm/dusklight/blob/main/docs/modding.md), especially asset-only bundles, archive-member overlays and load conflicts. A release-matched copy is saved locally in `vendor/dusklight-modding-2.0.3.md`.
- [Skilar's GameCube Model Helpers](https://github.com/skilarmbabcock/Twilight-Princess-Model-Helpers-Gamecube-Edition) and its `pack_models.py` / `unpack_models.py`. The README is inherited largely from Wind Waker and gives incorrect game archive examples for TP. The GUI is not needed for this baseline.
- [Gamma's original TP helpers](https://github.com/Sage-of-Mirrors/tp_model_helpers), whose `pack_models.py` explicitly identifies the TP `INF1`/`JNT1` requirement.
- [RenolY2 SuperBMD](https://github.com/RenolY2/SuperBMD) and [pinned release](https://github.com/RenolY2/SuperBMD/releases/tag/v2.5.0). Generic guidance warns about rigged strip behavior; use the TP helper flags and validate rather than substituting a different fork silently.
- [Portable Blender download](https://download.blender.org/release/Blender3.6/blender-3.6.23-windows-x64.zip) and [published checksums](https://download.blender.org/release/Blender3.6/blender-3.6.23.sha256).

The stock baseline remains asset-only. The HW test now has an optional native equipment attachment companion; see [HW_FITTING.md](HW_FITTING.md). No animation replacements, other-outfit conversion or normal-profile mod installation is included. The marker and user-observed roundtrip tests passed. The HW prototype and its limitations are documented in [HW_PROTOTYPE.md](HW_PROTOTYPE.md). Facial expressions, hand poses and cap/hair movement remain later work.

The separate v0.2.1 hand/face/cap test includes source-joint finger/thumb posing, corrected stray finger routing, restrained outer hair, a raised cap tail, rounder boots and the revised sheath attachment. Launch `scripts/test_progression_save.ps1 -Variant hw-animation`. See [HW_ANIMATION.md](HW_ANIMATION.md) for motion coverage, checks, build steps and remaining blinking/demo limitations.

The current animation/feedback variant also extracts the original `AlAnm.arc` as needed for restrained facial animation overlays. See [HW_ANIMATION.md](HW_ANIMATION.md) for the v0.2.7 item-get wrist correction and the accepted hand/expression pipeline.

The [BOTW/TOTK material study](BOTW_TOTK_STYLE_STUDY.md) proposes a later color/texture pass; it does not change the current test assets.

## Install Midna's Majora Mask on another machine

The player only needs `tp-midna-majora-mask.dusk`; Python, Blender, this repository,
and the development test launcher are not required. The tested setup is
**Dusklight 2.0.3 on Windows with the USA GameCube game dump (GZ2E01)**. Configure
Dusklight with your own game dump before installing the mod.

1. Copy `dist/tp-midna-majora-mask.dusk` from the build machine to the other
   machine using a USB drive or file transfer. Keep it as a `.dusk` file without
   extracting it.
2. Close Dusklight on the destination machine. Press **Win+R** and enter:

   ```text
   %APPDATA%\TwilitRealm\Dusklight\mods
   ```

   If the `mods` folder does not exist, create it inside the Dusklight user folder.
3. Place `tp-midna-majora-mask.dusk` in that folder.
4. Launch Dusklight, open **Mod Manager**, and enable
   **Midna's Majora Mask - Prototype**.
5. Restart Dusklight and load your save. The package replaces Midna's normal and
   shadow helmets and adds the masked HUD portrait. It can run alongside the
   separate Fierce Deity Link mod. Disable other mods replacing Midna's helmet
   or HUD portrait if they conflict.

To update, close Dusklight, replace the existing `.dusk` with the newer file,
and restart. To uninstall, disable the mod or remove its `.dusk`, then restart.
Your game dump and saves are not modified by installing the package.

Other desktop mod folders, from the [official modding documentation](https://github.com/TwilitRealm/dusklight/blob/main/docs/modding.md#asset-only-mods):

- Linux: `~/.local/share/TwilitRealm/Dusklight/mods`
- macOS: `~/Library/Application Support/TwilitRealm/Dusklight/mods`

Those platforms and other game regions remain untested for this mod. Special
cutscene helmets remain stock. See [MIDNA_MASK_PROTOTYPE.md](MIDNA_MASK_PROTOTYPE.md)
for scope and testing, and [MIDNA_RELEASE.md](MIDNA_RELEASE.md) for public-release
preparation. The built `.dusk` stays in the ignored `dist/` directory; source
commits do not upload or publish the downloadable package.
