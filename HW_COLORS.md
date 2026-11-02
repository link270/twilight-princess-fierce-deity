# Fierce Deity color correction (HW 0.1.1)

The first HW prototype looked correct in the user's four in-game screenshots, but its chest read as dark bronze/brown. Reference artwork shows silver armor with gold borders, pale cloth, navy underclothes and brown boots:

- [Majora's Mask official artwork](https://zeldawiki.wiki/wiki/File:MM_Fierce_Deity_Link_Artwork.png), reproduced on Zelda Wiki and attributed there to Nintendo Assets Library.
- [Hyrule Warriors Fierce Deity promotional render](https://zeldawiki.wiki/wiki/File:HW_Young_Link_-_Fierce_Deity_Form.png), reproduced on Zelda Wiki. This retains the selected HW model's proportions and details.

The user's scene casts strong orange light over the ground, shield, skin and clothes. That warmth is expected to remain. The source diffuse atlas itself is also very dark on metal. Its separate `002.png` map contains the bright silver plate, engraved edges and bracer detail omitted by the base-only prototype. The exact original HW shader is not reverse engineered; the interpretation of this map as metal/specular response is an inference from its contents and the reference render.

## Current build and comparison

The normal HW test command now loads the corrected build:

```powershell
& 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity\scripts\test_progression_save.ps1' -Variant hw
```

To compare against the preserved original colors, close Dusklight and rerun with `-OriginalColors` appended. Both use the same isolated Forest Temple profile and the same mod ID; the launcher installs only the selected bundle as `tp-link-hw.dusk`. Relaunching without `-OriginalColors` restores the correction.

The original bundle is `dist/tp-link-hw-before-colors.dusk`. Its exact original body, materials, diffuse, Blender scene and validation reports are preserved in `work/hw-color-baseline/`. Original game files, downloaded source PNGs, and the three suppressed component models are unchanged.

`reports/hw-colors-before-after.png` shows the original on the left and the silver material on the right under identical neutral preview lighting. `reports/hw-colors-chest.png` is a closer view. These are Blender approximations using the actual decoded BMD maps and quantized material coefficients, not game captures. The editable preview is `work/hw-prototype/color-comparison.blend`.

The corrected mod passed a 20-second D3D12 startup check: four overlays registered, slot 2 loaded, and the replacement body was read without FATAL/ERROR log entries. See `reports/hw-color-correction.json` for the bundle hash and exact log. **The corrected colors still require the user's in-game comparison.** Check the chest and bracers from front/back, then compare in a shaded or more neutral location; lighting prevents pixel-perfect color matching to standalone art.

## Material implementation and preservation

`build_hw.py` now uses three TEV stages for `al_upbody_m`, `al_lowbody_m`, `al_armL_m`, `al_armR_m` and `al_arm_m`:

1. Sample the original diffuse.
2. Add `002.png` multiplied by RGB `(0.60, 0.68, 0.78)`, clamping the intermediate color. The blue-weighted gain keeps the metal cool while the source map retains warm gold edging.
3. Apply the original TP illumination, scale and tint register behavior.

This is a restrained approximation of the missing metallic color contribution, not a PBR or environment-reflection implementation. Other materials retain their prior shader. The face, boots and navy cloth retain their original palette. The metal map is sampled with the same UV set as the diffuse. No mesh, weight, joint, animation, gameplay or image painting changes are involved.

Only the body's **MAT3 and TEX1 sections differ** from the user-tested prototype. Every geometry/weight/rig section and all three component BMDs match byte-for-byte. The encoded diffuse image bytes also match. Both source PNG files are copied without modification; their archive provenance is verified. The normal map is unused.

Rebuild with the existing `scripts/build_hw.py convert`, `validate` and `build` commands. Render the comparison with portable Blender using `--python scripts/render_hw_colors.py -- <project>`. The converter now discards only its prior generated raw output before running: this SuperBMD release can return exit code zero on a material JSON error, so an old raw file must never be accepted as new output.

## Texture upscale assessment

Both source maps remain **1024x1024**. Restoring the original metal map recovers real source detail that was absent from the first material; it is not an upscale. No verified higher-resolution enhancement with UV seam and facial-marking fidelity has been produced in this pass. A simple enlargement adds pixels without recovering detail, and has not been substituted for a genuine detail improvement. A dedicated upscale pass is deferred, as the user allowed, until it can be reviewed independently from these color changes.
