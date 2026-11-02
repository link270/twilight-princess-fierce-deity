Current build: **v0.2.10**. See [the darker material pass and boundary fixes](TEXTURE_DARK_PASS.md) for current launch flags, comparisons and validation. The v0.2.9 record below describes the preceding lighter candidate.

# Earlier v0.2.9 material and palette pass

The previous test build was v0.2.9 at 1024, with a more visible BOTW-inspired palette and Twilight Princess painted material detail. The prior v0.2.8 pass changed textures but kept the HW palette too closely; it was mainly a selective cleanup. It is preserved for A/B comparison. No 2K candidate has been made.

## Current appearance target

BOTW's pale blue cloth, even gray plate faces, dark blue-charcoal layers and muted taupe leather guide the colors. The HW silhouette and ornament remain. TP-style broad painted folds, leather creases, engraving and localized edge/seam wear provide surface detail. This does not copy BOTW cel-shading or its texture assets. Colors are art-directed approximations, not claimed extracted Nintendo swatches.

Reviewed game screenshots: [GameSpot BOTW inventory gallery](https://www.gamespot.com/articles/check-out-this-majoras-mask-armor-in-zelda-breath-/1100-6451319/) and [Zelda Universe outdoor screenshot](https://zeldauniverse.net/wp-content/uploads/2021/08/fiercedeityset2.jpg). These are secondary-hosted captures under different lighting. The earlier [BOTW/TOTK study](BOTW_TOTK_STYLE_STUDY.md) remains useful for TP material handling; its recommendation for only a small palette adjustment was too conservative for the user's intended change.

Compared with v0.2.8: cloth is lighter and icier blue, with less green; silver interiors have less bronze/purple mottling; trim is less orange; navy layers are more desaturated blue-charcoal; boots are taupe-brown rather than rusty brown; red bands are a muted dusty brick. Face, skin, hair, gems and emblem guards are retained, so their colors do not shift with the clothing repaint. Some original markings, plate edges and baked shading remain visible because their compressed blocks are protected.

## Matched comparisons

Left is v0.2.8; right is v0.2.9. Both use identical accepted geometry, pose, camera and lighting, with actual decoded CMPR BMD images:

- [Full body, neutral](reports/texture-pass-botw-1024/comparison-full-neutral.png)
- [Chest, neutral](reports/texture-pass-botw-1024/comparison-chest-neutral.png)
- [Back, neutral](reports/texture-pass-botw-1024/comparison-back-neutral.png)
- [Boots, neutral](reports/texture-pass-botw-1024/comparison-boots-neutral.png)
- [Full body, warm tint](reports/texture-pass-botw-1024/comparison-full-warm.png)

These are Blender material previews, not Dusklight screenshots. They follow the established encoded diffuse + RGB(0.60,0.68,0.78) additive metal convention before controlled lighting. Native TEV Scale_4, stage lighting, fog and bloom are not fully simulated. Final acceptance needs the game in warm outdoor light and a less saturated interior, including movement and normal gameplay distance.

## Launch and compare

Close Dusklight first, then run:

    & 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity\scripts\test_progression_save.ps1' -Variant hw-animation

The next launch copies v0.2.9 into the isolated Forest Temple test profile. An already running game keeps its prior package; this revision did not replace that profile or stop its process.

Append -PreviousTextures for v0.2.8 (left in the comparisons), or -OriginalTextures for v0.2.7 before either material pass. Use only one comparison flag at a time. Both preserve the same model ID, save profile and cosmetic companions. Omit both flags to restore v0.2.9. Autosave remains disabled; normal saves and ISO remain untouched. Graphics caches are shared by Dusklight.

## Preservation and checks

Only approved complete 4x4 CMPR blocks inside TEX1 are replaced. Protected face/skin/hair/gem decoded pixels and original compressed blocks remain exact. All other model sections, geometry, UVs, weights, joint/material/texture names, TEV settings, dimensions, mip counts and BMD sizes are unchanged from accepted v0.2.7. All 38 facial BCK files are byte-identical to v0.2.8 and v0.2.7. The head marker hw_frontback_hair_v1 is retained for the native hair hook. Wrist and grip work is unchanged.

The v0.2.9 offline checks and all five material previews pass inspection. A new Dusklight smoke run was deferred because the user's game is active. The prior v0.2.8 20-second startup and runtime asset audit are recorded separately; they do not claim runtime acceptance of v0.2.9. The next user launch provides that check.

Original source maps and work/hw-animation production scenes/models remain untouched. The frozen v0.2.7 bundle/scenes are in work/hw-texture-v027-baseline. The v0.2.8 bundle is dist/tp-link-hw-animation-before-botw-textures.dusk; v0.2.7 is dist/tp-link-hw-animation-before-textures.dusk. Previous v0.2.8 assets and comparisons remain under work/texture-pass-1024 and reports/texture-pass-1024.

## Assets and rebuild

Built-in image_gen edited a shader-composited atlas to make the final palette explicit. The 1254-square result is normalized to 1024. Integration preserves original identity/boundary blocks and splits the authored target across the existing diffuse/additive maps by shader inversion; uncompressed composite error is at most half a byte. This is arithmetic integration, not a procedural repaint or a change in shaders. Compression can alter fine detail. The material maps remain CMPR with one mip level; resolution is unchanged.

Final texture images: [000.png](work/texture-pass-botw-1024/000.png) and [002.png](work/texture-pass-botw-1024/002.png). [Verbatim prompt and output paths](work/texture-pass-botw-1024/imagegen-prompt.json), [integration manifest](work/texture-pass-botw-1024/manifest.json), [checks/hashes](reports/texture-pass-botw-1024/validation.json) and [preview scope](reports/texture-pass-botw-1024/preview-scope.json) are recorded. Editable preview: work/texture-pass-botw-1024/comparison.blend. Both dist/tp-link-hw-animation.dusk and dist/tp-link-hw-animation-botw-textures.dusk contain this candidate. No CLI image-generation API or new dependency was used.

With preserved baseline scenes, source maps, previous protection masks and generated art present, rebuild from the project root; stop on nonzero exit:

    & .\vendor\blender-3.6.23-windows-x64\blender.exe -b --python scripts/export_hw_texture_uvs.py -- 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity'
    & .\.venv\Scripts\python.exe scripts/build_hw_botw_texture_pass.py
    & .\vendor\blender-3.6.23-windows-x64\blender.exe -b --python scripts/render_hw_texture_pass.py -- 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity' 'reports/texture-pass-botw-1024' 'work/texture-pass-botw-1024'

The source-only scripts and documentation are tracked separately from ignored local art, dumps, generated tools and bundles. Rebuilding the older geometry or v0.2.8 texture script can replace the canonical bundle with an older version. Run the BOTW texture builder last for v0.2.9. Its baseline is frozen v0.2.7; future geometry changes require rebasing and validating that dependency explicitly.

After the palette/material treatment is accepted, make a separate 2048 candidate with useful authored detail and compare it at close and gameplay distances. Keep 1024 available and measure runtime load/memory behavior before choosing 2K.
