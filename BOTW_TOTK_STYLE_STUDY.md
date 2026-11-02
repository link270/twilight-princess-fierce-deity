# BOTW / TOTK Fierce Deity material study

Research/proposal only — 2026-11-01. No texture, model, build script, shader, bundle, or installation was changed by this study. Preserve the accepted HW silhouette, proportions, UVs, topology, rig and animation work. Texture clarity and fit with Twilight Princess take priority over small palette differences.

## Recommendation

Keep the current palette's structure and HW ornament. Selectively repaint the busiest islands so silver plates, cloth, navy layers and leather each have a distinct, readable surface. Aim for BOTW/TOTK's clear material separation with TP's painted folds, seams and restrained wear. Use cool silver-gray with blue-white highlights, pale blue-gray/off-white cloth, dark navy and muted brown leather. Avoid turning the whole suit bright white or applying a cyan wash.

The first candidate should stay at 1024×1024 and retain the current TEV setup. Clean the diffuse and additive metal contribution together. Slightly more wear than the inspected BOTW/TOTK screenshots should mean localized contact wear and dirt, not more all-over noise.

## References and limits

Official Nintendo sources were checked first:

- [Nintendo BOTW amiibo compatibility page](https://www.nintendo.com/jp/hardware/amiibo/game/zelda/index.html): official context for the Majora's Mask Link figure; the inspected page does not provide a useful close-up of the Fierce Deity set.
- [Nintendo Link (Majora's Mask) amiibo page](https://www.nintendo.com/us/amiibo/detail/link-majoras-mask-amiibo-the-legend-of-zelda-series/): official figure/product context, not a Fierce Deity material reference. Its figure image was a placeholder in the inspected browser view.
- The legacy [official Zelda amiibo page](https://zelda.nintendo.com/amiibo/) could not be fetched reliably. No claim below depends on seeing an unavailable official image.

Detailed visual evidence therefore comes from explicitly labeled secondary-hosted game captures, viewed directly in the browser:

- **BOTW:** [GameSpot's June 30, 2017 gallery](https://www.gamespot.com/articles/check-out-this-majoras-mask-armor-in-zelda-breath-/1100-6451319/), especially its [full-set inventory screenshot](https://gamespot.com/a/uploads/original/1534/15343359/3255389-2017062710224058.jpg). Full-body front/three-quarter view includes boots, gloves and cap.
- **TOTK:** [3DJuegos' June 6, 2023 guide](https://www.3djuegos.com/juegos/the-legend-of-zelda-tears-of-the-kingdom/guias-y-trucos/como-conseguir-set-armadura-espada-fiera-deidad-zelda-tears-of-the-kingdom), especially the [outdoor full-set lead screenshot](https://i.blogs.es/87ae1e/zelda-totk-set-fiera-deidad-portada/1200_900.jpeg). Useful for chest, upper-arm cloth, bracers and their broad contrast.

These are rendered game images, not extracted base-color maps. Both show silver/gray armor, yellow-gold borders, pale cyan/blue-gray cloth, very dark blue layers, muted red straps and brown leather. The TOTK outdoor plate looks darker than some BOTW inventory plate faces; different lighting, viewing angles and cel-shading prevent treating that as an asset-palette change. There is no verified claim that the two games' texture values are identical. Fine weave, leather grain, hidden back-island treatment and exact base colors cannot be recovered confidently from these screenshots.

## What the local assets actually do

Inspected `HW_COLORS.md`, current v0.2.6 `HW_ANIMATION.md`, `scripts/build_hw.py`, `scripts/build_hw_animation.py`, `scripts/fit_hw.py`, `scripts/fit_hw_components.py`, `scripts/render_hw_colors.py`, source `model.dae`, and both actual atlases:

- `work/source-candidates/hyrule-warriors/000.png`: 1024×1024 RGBA, fully opaque. Pale cool cloth, very dark bronze/brown armor base, bright gold edges, navy islands, warm brown leather, strongly painted light/shadow and granular surface variation.
- `002.png`: same size and opacity. Bright silver chest/abdomen/bracer detail, engraved edges and gold borders; also faint colored content outside metal. Its original HW shader meaning remains an inference. In this project it is explicitly an **additive color/detail map**, not a working roughness or physically based metalness input.
- On metal-enabled materials, stage 1 reads diffuse; stage 2 adds `002` with gain RGB `(0.60, 0.68, 0.78)` and clamps; stage 3 applies native raster lighting/tint/register behavior. The inherited `al_upbody_m` stage also uses `Scale_4`. Approximate pre-light composite is `clamp(D + gain × M)`; the final scene is not that composite alone.
- The stages operate on texture-encoded values; the existing comparison renderer deliberately models that arithmetic before its display conversion. A generic linear/PBR preview is not an equivalent validation.
- Body includes metal treatment on upper/lower body and arm materials; animation extends it to body A hands and all alternate hand materials. A material can contain several surface types, so metal-only cleanup requires **UV island masks**, not just a material-name or global hue selection. Faint nonmetal content in `002` can add unwanted tint/brightness where those body materials sample it.
- The source normal map is unused. Painting roughness or normals alone would have no effect in the current shader. No environment reflection or view-dependent specular system is implemented by this metal stage.
- Texture headers inherit Repeat wrapping and linear filtering and set CMPR, `MipMap=0`; no mip chain is authored for these atlases. The source DAE has negative V coordinates, relying on wrapping. Preserve UVs and derive masks with the actual wrapped sampling convention.
- Source copying and archive hashes deliberately protect originals. Fit/convert currently recopy `000`/`002`; hand editing generated outputs would be overwritten. A later authorized art pass needs separately named derivative inputs and explicit routing. Current body validation requires 1024×1024 CMPR, so 2048 is not a drop-in change.
- Head atlas name `hw_frontback_hair_v1` gates the hair-motion companion; retain it. Preserve the face's first fourteen stock texture slots and animation indices. The same atlas content is embedded in body, head, face and hand outputs, so texture candidates must stay synchronized across components.

## TP texture comparison

Viewed actual stock `work/stock-dae/al_upbody.png` (256×128), `al_skirt.png` (64×32), `al_boots.png` and `al_belts.png` (128×128), `al_gauntletL.png` (32×64), and `al_inner.png` (16×64).

TP's tunic uses broad soft fold shading, deliberate seams/stitching and subdued cloth variation. Boots and belts have selected creases, outlined construction and softened edge highlights; leather is not uniformly covered in sharp grain. The tiny chain-mail strip has a distinct repeated structure appropriate to that material. These observations support purposeful painted detail, not flattening everything into solid cel-shaded fills or borrowing chain mail for the FD undersuit.

The HW atlas already has ample total pixels relative to these stock textures, although island area and screen coverage differ. Its busiest fabric/leather mottling and strong baked highlight bands can look coarse or wet when enlarged. The useful improvement is cleaner drawing and material scale, not an assertion that stock TP requires photographic microdetail or a larger texture.

## Material targets

All hex values below are **suggested neutral art swatches**, not measured Nintendo colors, literal texel replacements, or final in-game output promises. Judge them through the encoded diffuse-plus-metal composition and TP lighting.

| Surface | Observed reference and current HW issue | Restrained proposed treatment | Suggested mid / light / recess |
| --- | --- | --- | --- |
| Silver plates | Reference plate faces read medium gray/silver with lighter ridges; HW `002` already supplies silver but has busy mottling and baked glints. | Calm plate interiors, readable engraved grooves, narrow cool highlights. Preserve HW plate divisions and ornament; no white fill or extra global blue gain. | `#909EA7` / `#D8E0E1` / `#4C5B64` |
| Gold borders/emblems | Warm yellow-gold separates clearly from plate gray; current HW has brighter orange/yellow flecks. | Muted antique gold, tidy border widths, limited light on exposed edges; warmer than silver without bronze spreading over plates. | `#AD8B45` / `#D4BA70` / `#6C562D` |
| Tunic, sleeves, skirt, cap | References read pale blue-gray/cyan; HW cloth is close but has dense grain and silvery streaks. | Off-white blue-gray body, broad cloth folds, low-contrast fine weave. Keep cloth softer and more matte-looking than plate using painted contrast. | `#CAD5D1` / `#E0E5DE` / `#8EA3A5` |
| Navy undersuit / glove fabric | References retain very dark navy; current HW has gritty bright speckling in dark islands. | Preserve blue identity in shade, simplify noisy areas, retain large stretch folds and glove construction. | `#202E42` / `#3E5062` / `#111A28` |
| Boots, belts, leather | BOTW full-body shot reads muted brown with lighter cuff/edge details; current HW has broad shiny brown wrinkles. | Worn brown with selected compression creases and soft edge abrasion; reduced slick highlight streaks and grain contrast. | `#5C4439` / `#92715A` / `#332B27` |
| Red straps and blue gems | Both references retain red bracer/shoulder accents; HW blue gems are brighter and more saturated. | Preserve muted red bands and HW gem locations; tighten edges, restrain cyan-white hot spots. Do not invent emission. | red `#7C3E3C`; blue `#387D9D`, light `#86B5C3` |
| Hair, face and markings | White/silver hair, blue forehead mark and dark red cheek marks carry identity. HW has dense hair streaks. | Preserve accepted face and marking shapes exactly. Optional later hair cleanup groups strands into larger locks and retains subdued fine strands. Face recolor is not necessary for the material pass. | hair `#D3D8D2`, shadow `#839393`; existing skin/marking palette retained |

## Per-island repaint plan

The following top-left image coordinates are **rough visual locators in the 1024 atlas**, not finished masks. Several mesh UV ranges overlap or span multiple islands. Before painting, project actual triangle coverage, separate connected UV islands, identify shared/mirrored areas and inspect a labeled checker on the unchanged model. Mask by surface within those polygons; rectangles or hue thresholds alone will hit neighboring surfaces.

| Atlas group / locator | Mask and work |
| --- | --- |
| Main chest, abdomen, collar and plate faces: central/lower field, approximately x 0–740, y 390–920; emblem/border submasks nested within it | Work on `000` and `002` together. Redraw grooves and bevel transitions, remove isolated noisy white/brown patches, keep broad form shading. Separate silver interiors from gold trim, gems, navy folds and empty background. Target cleaner **combined** color, not two independently bright maps. Keep relief painted rather than adding unsupported normal detail. |
| Bracer/cuff rectangular bands: right upper x 850–1020, y 255–345 and right bottom x 740–1024, y 880–1024 | Distinct silver segments, red strap, dark joints and leather/lining masks. Clean repeated panel rhythm without duplicating unique wear identically. Preserve dark separations after CMPR; match body A cuffs and all alternate hand states. |
| Pale cloth: left vertical panel x 0–110, y 440–780; lower flared panels x 0–740, y 845–985; cap lobe top-center/right approximately x 515–845, y 0–330 | Confirm actual surface assignments with UV overlay; retain fold direction and seam alignment. Repaint broad folds with controlled gradients, replace random grain with faint organized weave. Cap and body cloth should share material language; do not copy the green-looking cloth content of `002` into the head diffuse. |
| Navy islands: top right below palms, large right-center/lower rectangle, narrow bottom strips, and central ribbed strip | Preserve boundaries and dominant folds. Reduce high-frequency light speckling; separate cloth from adjacent glove leather and metal. Where a metal-enabled body material touches these UVs, check and restrain the additive map there too. |
| Brown boot/strap islands: large folded brown area right-center approximately x 740–1020, y 345–625; long strap/buckle islands around x 590–780 | Replace broad glossy streaks with a few coherent ankle/vamp compression folds; selected leather grain and seam definition. Add soft toe/heel/cuff abrasion only where the actual model places those texels. Retain existing HW construction and decorative shapes. |
| Gloves/palms top right; skin/face top left; hair blocks upper-left/center | Lock skin and face-mark masks during body cleanup. Split glove fabric/leather from metal cuff despite proximity. Hair is a separate optional polish pass. Never denoise face, tattoos, eye slot content or hair boundaries globally. |

Use a layered derivative containing material IDs, preserved construction, broad fold shading, surface grain, wear, and padding. Keep `000` and `002` at exact matching UV positions. Do not repaint duplicated/mirrored seam partners independently without checking how their repeated marks read on the model. No generated image pass is needed now; any later generated material detail would require manual UV-aware placement and redraw, especially around symbols, seams and faces.

## Wear and detail scale

Start with clean, legible large forms. Add a little more age than the game references at plausible contact points: metal groove bottoms and overlap joints, bracer raised edges, gold border corners, cloth hems/underarms/belt contact, boot soles/toes/heels and ankle folds. Keep chest centers, symbols, face and most pale cloth clear. Avoid all-over brown staining, hard black AO outlines and white scratch confetti.

At 1024, trial sparse painted edge nicks around 1–3 texels wide and selected scuffs around 3–8 texels; use broader, softer grime where forms meet. These are starting scales, not mandated marks. Different islands have different texel density: compare equal physical areas on the model before choosing weave/grain frequency. Fine grain should disappear gracefully at gameplay distance. Broad folds and seams should remain; a visible checkerboard weave or sparkling grain means it is too coarse/high contrast.

## Two quality tiers and validation

**Tier 1 — recommended:** selective manual cleanup/repaint at the existing 1024 size and CMPR format. Reuse real source construction and UV layout; preserve the shader initially. Review one chest/bracer/cloth/boot sample before expanding to all islands. Stop when these read cleaner at gameplay scale and close-up, with no material-boundary or seam regressions.

**Tier 2 — optional:** authored 2048 derivatives after Tier 1 has a visible success. Add genuinely redrawn seam edges, controlled weave, leather creases and metal engraving only where screen coverage warrants it; simple resampling or AI sharpening is not new detail. Larger maps require an explicit validation change and runtime measurements. At CMPR's 4 bits/pixel, each unmipped 1024 map is about 512 KiB; 2048 is about 2 MiB. The diffuse-plus-metal pair rises from about 1 to 4 MiB per embedding, before other textures/overhead. Multiple model components embed copies; do not assume a measured engine memory budget. Keep format, mip behavior and resolution experiments separate from the first art judgment.

For either later art candidate:

1. Preserve source hashes; store derivatives separately with a manifest. Freeze the accepted geometry/UV/weights and wrist work. Record all affected component hashes. With unchanged material settings, expect texture-only TEX1 differences; if material changes become necessary, document MAT3 changes separately.
2. Preview the actual composited pair using the existing encoded-value/clamp convention. Inspect silver/gold separation and clipped highlights before scene lighting; keep the existing gain fixed for the first comparison so texture quality is assessable.
3. Encode and decode the **actual CMPR result**, then compare it against the uncompressed candidate on the mesh. CMPR works in small color blocks: sharp gold/silver, red/silver and skin/dark boundaries, thin engravings and noisy highlights need special attention. Slightly wider intentional forms can survive better than added speckle.
4. Build island edge dilation from the real masks where unused gutter exists; start by inspecting 4–8 texels of safe padding at 1024. Do not expand over a live neighbor or alter UVs to force padding. Source coverage comes close to atlas edges, so inspect Repeat-boundary bleed as well as internal seams. At 2048 double corresponding padding; if insufficient gutter exists, resolve locally and verify rather than blindly filling a rectangle.
5. Keep current filter/mip settings for Tier 1. No mipmaps plus fine detail can shimmer; view moving camera/character at near, normal and distant play ranges. A mip/filter experiment would be a separate pipeline task with its own acceptance check.
6. In Dusklight use matched camera, pose and exposure: neutral/shaded daylight, warm Forest Temple/item-get lighting, cool shade/night and moving close-up. Capture front/back, underarms, collar, waist, cap/hair, cuff/hand variants and boots. Include at least two torso rotations so painted highlights do not read as wet fixed reflections. Compare against stock TP material treatment in the same scene.
7. The v0.2.6 item-get screenshot is a strong warm-light stress test, not a base-color swatch: cloth, skin, ground and armor all receive warm light. Avoid compensating it with excessive cyan. Final acceptance needs clean gray/silver in neutral light, warm response that still distinguishes gold, readable navy in shade, quiet cloth and leather, no new seams/bleed/shimmer, unchanged face identity and unchanged geometry/animation.

## Priorities, risks and remaining art choices

Priority: **(1)** reduce noise and excessive baked glints on silver/cloth, **(2)** clean bracer boundaries and leather folds, **(3)** make small palette adjustments after neutral-light review, **(4)** add sparse purposeful wear, **(5)** consider hair/2048 only if useful.

Main risks are brightening both maps into a clipped composite, globally tinting nonmetal pixels through `002`, CMPR damage to thin multicolor borders, visible shared-UV repetition, and making this suit much sharper than TP's surroundings. Texture painting cannot resolve geometry-driven wrist stretching, silhouette facets or physical specular response.

Only a few manual art decisions remain: choose the neutral plate midpoint from a gray-silver pair of swatches; choose how blue-gray versus off-white the pale cloth should read; approve one close-up contact-wear sample. None requires changing the current model or applying colors during this research pass.
