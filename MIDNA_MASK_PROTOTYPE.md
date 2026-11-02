# Midna's Majora Mask prototype

Standalone asset-only package: `dist/tp-midna-majora-mask.dusk`, version 0.1.5,
mod ID `local.mitch.tp_midna_majora_mask`. Built for the local USA GameCube dump
and Dusklight 2.0.3. It can be enabled alongside Fierce Deity Link because their
overlay paths differ. Disable other mods replacing Midna's helmet. See
[release preparation](MIDNA_RELEASE.md) for packaging and distribution research.

## Try it

From the repository's PowerShell terminal:

```powershell
& .\scripts\test_midna_mask.ps1
```

This opens a separate profile with this custom mod enabled and loads slot 1,
the existing Faron Twilight wolf practice checkpoint. It copies an existing
practice save on first setup, never overwrites that copy, and disables autosave.
Use `-LoadSave 0` for the title screen or `-LoadSave 2` for Forest Temple.
Normal-profile mods and saves are not changed. Dusklight still uses shared
Aurora graphics caches; the sandboxed smoke run logged cache initialization
warnings, while continuing through mod activation and resource loading.

For your usual profile, copy the `.dusk` to
`%APPDATA%\TwilitRealm\Dusklight\mods`, enable **Midna's Majora Mask - Prototype**
in Mod Manager, and restart. Enable the Fierce Deity packages independently.

## Scope

The package contains exactly four entries:

```text
mod.json
overlay/res/Object/Wmdl/archive/bmdr/md_mask.bmd
overlay/res/Object/Midna/archive/bmde/s_md_mask.bmd
overlay/res/Layout/main2D/main2d/timg/midona64.bti
```

The normal helmet uses the mask geometry and diffuse texture from HW Skull Kid.
v0.1.5 removes the eye emission added in v0.1.2, restoring the original single
lighting stage and diffuse texture rendering. The mask fit and latest masked
HUD portrait are retained. Alpha continues through the original material so
appearance/fade behavior is retained.
The shadow helmet uses the same geometry with its original shadow materials,
textures, material name, and appearance/texture-animation bindings retained.
The shadow form retains its original silhouette effect and does not receive
colored eye emission. The mask is rigidly weighted to the original `md_mask` joint. Both originals'
`INF1` and `JNT1` sections are retained byte-for-byte. Midna's body, ears, hair,
hands, abilities, voice and animations are not replaced. Her face remains behind
the mask. No code, scripts, dependencies or gameplay changes ship in the bundle.

The HUD portrait retains the original Midna sprite. A 60x60 front rendering of
the mask is composited at (8,18), with Midna at (6,0), on a 76x76 transparent
canvas. This aligns the eyes and covers her mouth while leaving her helmet
visible behind it. The complete portrait is normalized to 64x64, keeping the
lower spikes inside the existing HUD footprint. The mask has muted color, a charcoal outline and narrow weathered ivory rim
to match the stock portrait. It is encoded at the original 64x64 C8 format with transparency.
The existing pane, position, button label, alpha, pulse and layout remain intact.
The image generator returned no image; the shipped icon is produced entirely
from the local model by `render_midna_mask_icon.py` and `midna_mask_hud.py`.
Its editable scene is `work/midna-mask/hud-icon.blend`, source render is
`work/midna-mask/hud-render.png`, and final decoded image is
`reports/midna-mask-hud-icon.png`.

Special cutscene helmet models are outside this prototype. Those scenes can
show the original helmet. In-game lighting, clipping during head turns, wolf
riding, shadow transitions, warping, hair-hand abilities and cutscenes still
need a visual playtest. Disabling the package and restarting restores stock
assets; the source ISO is only opened for reading.

## Evidence

- `reports/midna-mask-preview.png`: Blender fitting preview; not an in-game screenshot.
- `reports/midna-mask-front.png` and `reports/midna-mask-side.png`: close fitting views.
- `reports/midna-mask-hud-comparison.png`: original portrait on the left, new
  masked Midna portrait on the right, enlarged without smoothing to inspect the native pixels.
- v0.1.3 changes only the HUD portrait and manifest relative to v0.1.2. Both BMD
  payloads, including the accepted fit and eye emission, remain byte-identical.
- v0.1.4 enlarges and lowers the HUD mask relative to Midna's portrait to align
  the eyes and cover the mouth. Both BMD payloads remain unchanged.
- v0.1.5 restores the pre-glow eye rendering. The extra eye texture and additive
  material stage are removed; the mask geometry, shadow model and HUD remain unchanged.
- v0.1.2's accepted geometry sections match v0.1.1 byte-for-byte. Only normal
  mask `MAT3`/`TEX1` change; the shadow BMD is byte-identical. Encoded emission
  pixels are confined to the inspected eye atlas island. The HUD BTI is decoded
  again after encoding to check its format, dimensions and transparent corners.
- v0.1.1 enlarges the mask from 36 to 50 units wide (39%) while retaining its
  original depth. Its rear edge moves from -13.8 to -7.8 in the body-world Y
  coordinate, closing the gap in the user's profile screenshot. Seven bind-pose
  viewing directions from -90 to +90 degrees show no uncovered visible eye face
  centroids in `reports/midna-mask-eye-coverage.json`. This samples the static
  geometry; animated in-game clipping still needs a visual check.
- `work/midna-mask/midna-mask-preview.blend`: editable preview scene.
- `reports/midna-mask-validation.json`: exact package/model hashes and source provenance.
- Both finished BMDs were independently exported through SuperBMD and compared
  against the fitted geometry in both directions. Maximum error was below
  0.000087 game units (tolerance 0.001); inverse bind matrices match stock within
  0.001. The normal material export matches the intended preset; the shadow
  material and texture sections match stock byte-for-byte.
- ZIP integrity, exact entry names, manifest and payload comparisons passed.
- v0.1.1's closer/larger fit was accepted by the user from in-game screenshots.
  v0.1.2 startup activates the package, registers all three overlays, and loads
  both replacement BMDs. The latest restored eye rendering and HUD portrait need an
  in-game visual check; the startup log does not identify individual HUD texture
  fetches.
- The initial v0.1.0 startup logs under `reports/runtime-midna-mask/` record mod activation,
  registration of two overlays, and loads of both replacement models at their
  built sizes (575,008-byte normal mask and 52,000-byte shadow mask). Resource
  loading is evidence of integration, not proof of correct appearance.

## Rebuild

Source: [HW Definitive Edition Skull Kid, submitted by Struggleton!](https://models.spriters-resource.com/nintendo_switch/hyrulewarriorsdefinitiveedition/asset/308356/).
Downloaded archive is local at `work/midna-mask/source/skull-kid-hw.zip` with
SHA-256 `8c1c161ab032541b550e32994f08155b08f8e3afe4746c5cd27103f23f4a36d0`.
Only faces rigidly weighted to source joint `b_0046` are extracted: 762 vertices,
1,138 source triangles. The fitted mask is 50 game units wide. Source game assets
and generated packages remain in ignored local directories.

```powershell
& .\.venv\Scripts\python.exe .\scripts\build_midna_mask.py
```

The builder uses the existing pinned Blender, SuperBMD and TP helpers. It reads
Dusklight's configured ISO path, extracts only `Wmdl.arc` and `Midna.arc` into its
own workspace, exports the originals, fits the mask, converts and validates both
models, renders the icon and encodes it using `main2D.arc`'s original portrait
header, then writes the independent `.dusk`. It does not rebuild or install Link.
