# 2K resolution comparison — v0.2.11

The current build uses two **2048 × 2048 PNG replacement atlases**, derived from the exact decoded v0.2.10 darker textures. This is a controlled Lanczos upscale of the existing artwork, without repainting, sharpening or invented detail. Expect subtle smoothing in close views. The darker palette, armor and boot detailing, and corrected cap/head and armor/tunic texture boundaries are retained.

All four BMD models and all 38 facial BCK overlays are **byte-identical to v0.2.10**. Geometry, UVs, weights, materials, joints, hand poses, wrist work, expressions and native motion companions are unchanged.

## Compare in game

Close Dusklight between runs. The default animation test selects 2K:

```powershell
& 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity\scripts\test_progression_save.ps1' -Variant hw-animation
```

Append `-OneKTextures` to compare the exact v0.2.10 1024 build. Older comparisons remain available: `-LighterTextures` selects v0.2.9, `-PreviousTextures` selects v0.2.8 and `-OriginalTextures` selects v0.2.7. Select only one texture flag. The same mod ID and canonical profile filename prevent simultaneous versions. The isolated Forest Temple profile, autosave setting and saved sword option are retained.

The 2K bundle is `dist/tp-link-hw-animation-2k.dusk`, also copied to `dist/tp-link-hw-animation.dusk`. The 1024 control is `dist/tp-link-hw-animation-1k.dusk`; its original `tp-link-hw-animation-dark-textures.dusk` is preserved.

## Matched comparisons and validation

[Full body](reports/texture-pass-2048/comparison-full-neutral.png), [chest](reports/texture-pass-2048/comparison-chest-neutral.png), [warm lighting](reports/texture-pass-2048/comparison-full-warm.png), [back](reports/texture-pass-2048/comparison-back-neutral.png), [boots](reports/texture-pass-2048/comparison-boots-neutral.png) and [head side](reports/texture-pass-2048/comparison-head-side-neutral.png) compare actual decoded 1024 BMD textures on the left with the actual 2048 PNG replacements on the right. Geometry, camera, pose and lighting match. These Blender previews approximate the diffuse/additive material; native lighting, TEV behavior, bloom and fog still require in-game review. [Preview scope](reports/texture-pass-2048/preview-scope.json).

A 25-second Dusklight 2.0.3 startup check loaded slot 2, registered both texture replacements and all 42 asset overlays, loaded all four expected model sizes and audited 38 patched facial resources with zero stock/unknown entries. Hair and attachment hooks installed. Stderr was empty and no errors were logged. Only the test's own process was stopped. [Runtime evidence](reports/texture-pass-2048/runtime-check.json) and [offline preservation checks](reports/texture-pass-2048/validation.json) are stored locally. Registration and source-key checks passed; per-texture GPU upload dimensions, frame rate and memory residency were not instrumented. User visual acceptance is pending.

The package grows from **2.40 MiB to 9.87 MiB**. The two decoded RGBA8 base images total **32 MiB** of raw storage; this is an estimate for the images, not a measurement of total runtime/GPU memory or performance.

## Implementation and rebuild

Dusklight's asset-only `textures/` mechanism loads PNGs using their decoded dimensions. Filenames identify the original 1024 source images by exact XXH64 hash and GX format 14:

- `textures/tex1_1024x1024_96d65f4b29f2888f_14.png` — diffuse atlas shared by body, face, head and hands.
- `textures/tex1_1024x1024_4258217a9bcb53b2_14.png` — additive metal atlas shared by body and hands.

The filename's 1024 dimensions identify the source; both PNG payloads are 2048 square. No wildcard matches or changes to original eye-slot textures are used. Existing single-level mip behavior is retained. PNG loading uses RGBA8Unorm. Periodic Lanczos sampling respects the source Repeat wrap, including UVs outside the atlas.

The existing project venv includes pinned `xxhash==3.6.0` in addition to Pillow 12.0.0; no separate installation is needed on this machine. With the preserved v0.2.10 bundle present, run from the project root:

```powershell
& .\.venv\Scripts\python.exe scripts/build_hw_2k_textures.py
& .\vendor\blender-3.6.23-windows-x64\blender.exe -b --python scripts/render_hw_texture_pass.py -- 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity' 'reports/texture-pass-2048' 'work/texture-pass-2048'
```

Stop on a nonzero exit. The builder checks the pinned v0.2.10 SHA-256, validates all unchanged overlays and writes exact source/replacement hashes to the manifest. Older geometry/texture builders can overwrite the canonical output; run the 2K builder last. It changes `dist/` only, leaving a live test profile alone until the next launcher run. The generated manifest, images, bundle, editable comparison scene and reports remain ignored by Git; source and documentation are committed.

2K bundle SHA-256: `701c04279727285f92b98bc374c10ae6ebbf0663f5ed789714c61bf84e53a419`.
1024 control SHA-256: `a7d11d50e20df9984f96af2e3d89c8d18ca28ce28be94ba440ffa6ba678a6831`.
