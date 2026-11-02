# Optional Fierce Deity double helix swords

Version **0.1.3** names the normal version **Helix Sword** and the upgraded version **Master Helix Sword**. The existing checkbox also switches English menu labels, item-get messages, descriptions, and explicit named references in story dialogue. It covers all 11 such messages in the configured USA English message archives, including the light-infused upgrade's label. Generic phrases such as "your sword" retain their wording. Other languages are not changed. Restart after toggling to reload cached text.

`scripts/build_sword_texts.py` scans the extracted `res/Msgus` archives and adds one reversible `zel_00.bmg` overlay. It preserves message IDs, attributes, control commands, and all flow/lookup sections; only the 11 affected string offsets and appended replacement text change. The longer names have adjusted line breaks in four descriptions/dialogue sentences. `reports/sword-text-validation.json` lists every before/after message and source archive hash. Both models and all icons retain their v0.1.2 bytes. The shipped BMGs have stale file-length fields and may omit final-section padding; the parser preserves their actual flow/lookup bytes and updates the resulting file length.

The bundle validates the exact menu label IDs (397, 398 and 430), all nine toggle targets, unchanged model/icon bytes and an idempotent text patch. The v0.1.3 script activated and the separate Master Sword checkpoint loaded successfully; evidence is in `reports/sword-text-bundle-validation.json` and `reports/runtime-sword-names/`. Visual checks of the longer menu labels and dialogue remain pending.

Version **0.1.2** adds matching helix sword icons for both swords in the equipment screen and item details/HUD. They are transparent 48×48 renders of the actual replacement meshes, with a slightly brighter blue/green Master Sword icon. The existing sword checkbox enables or removes all four icon overlays along with the models. Restart the game after changing it. The accepted v0.1.1 sword models and glow are unchanged.

Version **0.1.1** gives the Master Sword a restrained blue/green color boost and faint light-independent glow. The normal sword retains the accepted finish. The effect adds texture-colored emission rather than a particle aura or a light cast onto the environment. Only the Master Sword's `MAT3` section changes; both sword textures, all geometry, both hidden sheaths and the menu script remain byte-identical to v0.1.0. Scope proof is in `reports/swords-master-glow-scope.json`.

`dist/tp-fd-swords.dusk` adds **Fierce Deity - Sword Option** to Dusklight's Mods menu. Open it with **F1 → Mods → Fierce Deity - Sword Option** and change **Double helix swords (no sheath)**. The option defaults to on and persists across launches. The HW and HW-animation test launchers include it and preserve the saved checkbox value.

**Restart the game after changing the option.** TP caches its equipment models; removing or adding the overlays does not replace model data that has already been loaded. With the option off, subsequent loads use the original swords and scabbards. The character appearance is independently controlled by its existing mod.

When enabled, the ordinary sword and Master Sword each use the MM3D double helix sword. Each replacement matches its original sword's blade-root coordinate, tip coordinate and overall longitudinal extent. The Master Sword version remains slightly longer than the ordinary version. Both scabbards are invisible, and the exposed sword remains visible on Link's back. The wooden sword, attack animations, damage, collision/reach parameters, sword trails and gameplay code are not changed.

## Source and implementation

The already downloaded `work/source-candidates/mm3d.zip` contains `Fierce Deity Link.dae` and `link_demon_swor.png`. The selected `nodes_34_` mesh contains 131 triangles, all assigned to the source sword joint. The build verifies the archive SHA-256 and exact source DAE/texture bytes against the archive. Source provenance is in `MODEL_COMPARISON.md` and `reports/source-candidates.json`. The 64×128 sword texture is retained at its source resolution and converted to CMPR. No new source download is required.

The fitted swords retain the original one-joint rigs, two shape slots, material names/order, and byte-identical `INF1`/`JNT1`. TP hides blade material 0 when stowed. The complete replacement therefore occupies the always-visible grip material slot; a tiny triangle inside the handle keeps the original blade slot valid. This allows the exposed double helix blade to appear on the back. The original sheath models retain their structures, materials and textures, with only their display-list primitive bytes replaced by GX NOPs.

The companion contains no static `overlay/` entries. Its Luau script registers these nine overlays when the checkbox is on and removes them when it is off or the companion is disabled:

| Disc archive member | Replacement |
| --- | --- |
| `/res/Object/Alink/archive/bmwr/al_swa.bmd` | Normal double helix sword |
| `/res/Object/Alink/archive/bmwe/al_swm.bmd` | Master-length double helix sword |
| `/res/Object/Alink/archive/bmwr/al_poda.bmd` | Invisible normal scabbard |
| `/res/Object/Alink/archive/bmwe/al_podm.bmd` | Invisible Master Sword scabbard |
| `/res/Layout/clctres/clctres/timg/tt_kokirinoken_s3_tc.bti` | Normal sword equipment icon |
| `/res/Layout/clctres/clctres/timg/ni_mastersword_48.bti` | Master Sword equipment icon |
| `/res/Layout/itemicon/archive/timg/tt_kokirinoken_s3_tc.bti` | Normal sword item-details/HUD icon |
| `/res/Layout/itemicon/archive/timg/ni_mastersword_48.bti` | Master Sword item-details/HUD icon |
| `/res/Msgus/bmgres/bmgres/zel_00.bmg` | English names, descriptions, item-get and named dialogue references |

It requires Dusklight's bundled **Luau Support** (`dev.twilitrealm.luau@1.0`). The isolated test launcher copies that existing runtime into the test mods directory. The saved setting is `mod.local_mitch_tp__fd__swords.replaceSwords`. Neither the build nor the test launcher modifies the normal profile's configuration or mods.

## Build and test

From the project directory:

```powershell
& .venv/Scripts/python.exe scripts/build_swords.py
& scripts/test_progression_save.ps1 -Variant hw-animation
```

The build reuses the extracted `Alink.arc`, portable Blender 3.6.23 and SuperBMD already in the project. It writes only the new sword work directory, reports and companion bundle. It does not rebuild the character, hand, face, hair or attachment companions.

The icon build also extracts `clctres.arc` and `itemicon.arc` from the configured ISO into `work/sword-icons/dump/`. Only the two named sword textures in each archive are overlaid. Their native C8 format, palette format, 48×48 size and single mip level are retained; each encoded resource fits the game's `0xC00` item-texture buffer. The surrounding layouts and other icons are untouched. `scripts/render_sword_icons.py` renders the native editable 3D assets; `scripts/build_sword_icons.py` encodes and independently decodes the BTIs. Decoded previews are `work/sword-icons/al_swa-decoded.png` and `work/sword-icons/al_swm-decoded.png`.

Icon validation and bundle scope evidence are in `reports/sword-icons-validation.json` and `reports/sword-icons-bundle-validation.json`. The v0.1.2 startup activated the script and visual inspection confirmed the new Master Sword HUD icon. Equipment-screen and item-details icon routes are traced to their original archive members; a full equipment-screen visual check remains pending.

Independent BMD reimports validate all visible triangles, positions, UVs and rigid joint weights. The decoded normal sword tip is `99.669495`; the decoded Master Sword tip is `119.514008`, matching the originals exactly. Maximum measured position differences from the fitted scenes are below `0.000306` game units. Both sheath display-list primitive regions are verified to contain only NOPs.

Runtime verification on November 1, 2026 confirmed:

- The script activates and both replacement sword models are loaded at 12,352 bytes each.
- The menu panel builds and its checkbox changes from On to Off without script errors.
- The off value is saved and preserved by the test launcher on the following startup.
- The following startup loads the original normal sword at 11,808 bytes and original Master Sword at 22,720 bytes.
- Visual inspection shows the exposed double helix sword on Link's back when enabled, and the original sword/scabbard restored after restarting with it disabled.

Evidence: `reports/swords-validation.json`, `reports/swords-geometry-validation.json`, `reports/swords-runtime-validation.json`, `reports/bundle-swords.json`, `reports/runtime-hw-animation/dusklight-20261101-222133.log`, `reports/runtime-swords-menu/dusklight-20261101-222924.log`, and `reports/runtime-hw-animation/dusklight-20261101-223051.log`. Decoded-model previews are `reports/sword-al_swa.png` and `reports/sword-al_swm.png`. Offline normal/charged hand-contact previews for both swords are in `reports/sword-grip-check/`. The test checkbox was restored to On after verifying restoration.

The v0.1.1 Master finish also loaded and rendered at the post-Master Sword checkpoint from the already downloaded practice-save pack in a separate `work/test-sword-glow/` profile. The read-only equipment audit confirmed `sword=al_swm`; the replacement was 12,416 bytes. Evidence: `reports/runtime-sword-glow/dusklight-20261101-225013.log`. The standard practice save still equips the normal sword. Workbench geometry previews do not evaluate the game's TEV glow/tint stages.

Live combat coverage is still pending. Grip and animation clipping should be checked during normal play, especially charged spins, mounted attacks, and drawing/stowing around the shield. Startup logs contain host WMI/graphics-cache access errors in this sandbox; the game and sword option nevertheless loaded and rendered. These host errors are not counted as mod failures.
