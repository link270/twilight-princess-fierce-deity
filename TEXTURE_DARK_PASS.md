# Darker clean material pass — v0.2.10

The current 1024 build brings the palette back toward v0.2.8 while retaining the cleaner surface drawing from v0.2.9. It adds restrained plate scuffs/channel definition and richer brown boot grain, stitching, creases and edge wear. It is an intermediate darker treatment rather than a complete return to the original muddy textures. Face, hair, skin, gems, geometry and animation remain unchanged. This document records the 1024 pass; the subsequent [v0.2.11 2K comparison](TEXTURE_2K.md) is now the default. Append `-OneKTextures` to select this exact v0.2.10 build.

## Regressed texture edges

The texture integration had kept a narrow strip of the original pixels and whole CMPR blocks along boundaries. That old-color strip became conspicuous beside the repainted cloth, producing the sawtooth cap edge and the stepped border around the hanging crotch armor. These were texture regressions; the mesh and rig had not changed.

The hat has two parts: 536 moving-cap triangles in al_head and a 284-triangle fixed front band inside body al_ear_m. A solid-color render isolated both pieces and confirmed the boundary can look continuous without moving vertices. The replacement mask now includes both, with eight texels of nearest-interior padding at the actual cap UV perimeter. Padding only the moving piece did not address the front band.

The waist fix includes the complete replacement boundary around the two waist-plate islands and skirt panels, with four texels of mask extension. It keeps the shared abdomen construction guards intact. Existing face, hair, skin, gem and emblem guards remain protected. Cap padding duplicates existing interior texels; it does not reshape the cap or alter its native motion.

Both corrected boundaries are visibly continuous in the matched decoded-CMPR previews. Final moving gameplay review remains necessary.

## Compare

Left is the lighter v0.2.9; right is v0.2.10:

- [Full body](reports/texture-pass-dark-1024/comparison-full-neutral.png)
- [Hat/head edge](reports/texture-pass-dark-1024/comparison-head-side-neutral.png)
- [Armor, tunic and waist edge](reports/texture-pass-dark-1024/comparison-chest-neutral.png)
- [Boots](reports/texture-pass-dark-1024/comparison-boots-neutral.png)
- [Back](reports/texture-pass-dark-1024/comparison-back-neutral.png)
- [Warm tint](reports/texture-pass-dark-1024/comparison-full-warm.png)

These are matched Blender material previews using the actual decoded game textures. They do not reproduce every native light, TEV scaling, fog or bloom effect. The side fixture freezes the cap in its source pose; its tail position is not a change to in-game cap physics.

## Run

Close Dusklight, then run:

    & 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity\scripts\test_progression_save.ps1' -Variant hw-animation

For this historical 1024 pass, use -OneKTextures (v0.2.10). The current default is v0.2.11 2K. Append -LighterTextures for v0.2.9 (left in the previews), -PreviousTextures for the darker v0.2.8 palette reference, or -OriginalTextures for v0.2.7. Choose only one comparison flag. The flags select different files under one canonical mod filename/ID, so two character versions are never active together. All four selections were checked without modifying a live profile.

The existing Forest Temple test save, autosave setting and cosmetic/sword choices are retained. The final build is prepared in the isolated profile. Normal saves and ISO remain untouched; graphics caches are shared by Dusklight. No installation is required.

## Validation and preservation

The final v0.2.10 package passed a 20-second Dusklight 2.0.3 load test. All four BMDs loaded at their unchanged sizes. The runtime registered 42 overlays and confirmed all 38 expected patched facial BCKs, with zero stock/unknown audit entries. Hair and attachment hooks activated. The frozen run log and stderr are clean. The agent stopped only its own test process. [Runtime evidence](reports/texture-pass-dark-1024/runtime-check.json) and [offline checks/hashes](reports/texture-pass-dark-1024/validation.json) are saved.

Only TEX1 image data and the bundle manifest differ. All non-TEX1 model sections, vertices, UVs, weights, joints, materials and facial BCKs remain exact to the prior accepted geometry baseline. Texture dimensions, CMPR format, one-mip behavior, names, headers and model sizes remain unchanged. Protected decoded face/skin/hair/gem pixels are checked exact.

The lighter build is preserved at dist/tp-link-hw-animation-before-dark-textures.dusk; v0.2.8 remains dist/tp-link-hw-animation-before-botw-textures.dusk; v0.2.7 remains dist/tp-link-hw-animation-before-textures.dusk. Original assets and production Blender scenes remain untouched. This pass is preserved as dist/tp-link-hw-animation-1k.dusk and tp-link-hw-animation-dark-textures.dusk. The canonical dist/tp-link-hw-animation.dusk now selects v0.2.11 2K.

## Art, prompts and rebuild

Built-in image_gen supplied the darker material/detail edit and a surface cleanup. The candidate that shifted atlas islands was rejected. The selected edit is blended with the cleaner v0.2.9 art at 40% for cloth and 65% for other editable materials to keep the detail restrained. Outputs were 1254 square and normalized to 1024. Shader inversion splits the selected colors into the existing diffuse/additive pair, with at most half a byte of uncompressed composition error. No shader or dependency changed.

Final images: [000.png](work/texture-pass-dark-1024/000.png), [002.png](work/texture-pass-dark-1024/002.png). [Exact prompts, selection record and hashes](work/texture-pass-dark-1024/imagegen-prompts.json), [integration manifest](work/texture-pass-dark-1024/manifest.json), [preview scope](reports/texture-pass-dark-1024/preview-scope.json) and editable work/texture-pass-dark-1024/comparison.blend are preserved locally.

With the preserved baseline, surface-UV JSON, source maps, previous protection masks and generated art present, rebuild from the project root; stop on a nonzero exit:

    & .\.venv\Scripts\python.exe scripts/build_hw_dark_texture_pass.py
    & .\vendor\blender-3.6.23-windows-x64\blender.exe -b --python scripts/render_hw_texture_pass.py -- 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity' 'reports/texture-pass-dark-1024' 'work/texture-pass-dark-1024'

The builder derives its cap/front-band/waist masks from actual frozen UV triangles and promotes the final package to the canonical dist filename. If needed, scripts/export_hw_texture_uvs.py regenerates the surface-UV JSON from frozen Blender scenes. Rebuilding older texture or geometry scripts can overwrite the canonical bundle with an earlier version; run the selected texture builder last (the 2K builder for the current default). A future geometry change requires explicitly rebasing the frozen v0.2.7 dependency. Source scripts/docs are separate from ignored local art, game assets and generated packages.
