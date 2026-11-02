# Fierce Deity source model comparison

The baseline model pipeline passed the user's in-game check. This comparison evaluates appearance before choosing a source to fit to Twilight Princess's skeleton. These are actual downloaded models rendered in Blender; neither has been converted into a TP character replacement.

## Compare

- `reports/candidate-comparison/full-body.png`: MM3D on the left; Hyrule Warriors on the right.
- `reports/candidate-comparison/face-armor.png`: a closer front view of the same pair.
- `reports/candidate-comparison/source-comparison.blend`: editable preview scene.
- `reports/candidate-comparison/inspection.json`: measured preview geometry, source bones and texture dimensions.

Both are shown at equal overall height with an orthographic front camera, the same studio lighting and the same display color settings. Their original rest poses differ (MM3D arms lowered; Hyrule Warriors arms extended). The source models were not proportionally fitted to TP. Preview shading is not Dusklight's final material/lighting behavior. MM3D's sword, bottle and alternate hand meshes are omitted from the preview; the script records exactly which meshes are hidden. The N64 original was not included in this pass because the user's preference narrowed to MM3D or a more detailed model.

| Candidate | Visible preview triangles | Source rig bones | Preview diffuse textures | Appearance observations |
| --- | ---: | ---: | --- | --- |
| Majora's Mask 3D | 2,330 | 24 | Mostly 128x128, with smaller facial maps | Broader face and eyes, more angular silhouette, saturated teal/blue accents |
| Hyrule Warriors: Definitive Edition | 15,609 | 131 | 1024x1024 atlas | Finer face/hair geometry, smoother shapes and more detailed armor/cloth textures |

Counts describe this preview selection, not a finished TP model or a final performance budget. TP's baseline body uses 35 joints. Both candidates will need fitting and weighting to the retained TP skeleton, plus a plan for the separate body/head/face/hands. The Hyrule Warriors source contains substantially more geometry; its material and mesh budget will need review during conversion. White eyes and markings are visible in both source previews.

## Sources

- [MM3D Fierce Deity Link](https://models.spriters-resource.com/3ds/thelegendofzeldamajorasmask3d/asset/351752/), uploaded by MasterPengo. The archive includes DAE/OBJ and textures. Local original: `work/source-candidates/mm3d.zip`.
- [Hyrule Warriors: Definitive Edition Young Link collection](https://models.spriters-resource.com/nintendo_switch/hyrulewarriorsdefinitiveedition/asset/308355/), uploaded by Struggleton!. Its `Young Link/Fierce Deity Link/` folder contains the Fierce Deity model and textures. Only that folder was extracted. Local original: `work/source-candidates/hyrule-warriors.zip`.

The ordinary browser downloads succeeded after the host blocked the command-line request. Source archive SHA-256 hashes and original page URLs are recorded in `reports/source-candidates.json`. Models, textures and renders remain local under ignored directories and have not been uploaded to GitHub. The uploader names identify the source submissions, not ownership of Nintendo/Koei Tecmo's game assets.

The Skilar-derived N64-color TP mod was also located, but it replaces Magic Armor and is advertised under a NoDerivatives license. It was not used or modified for these previews. The downloaded MM3D and Hyrule Warriors source meshes give a clearer comparison of the user's two preferred visual directions.

## Reproduce the preview

After placing the downloaded DAE files and PNG textures in the prepared `work/source-candidates/mm3d/` and `work/source-candidates/hyrule-warriors/` folders:

```powershell
$project = 'C:\Users\Mitch\Documents\repos\twilight-princess-fierce-deity'
& "$project\vendor\blender-3.6.23-windows-x64\blender.exe" -b --factory-startup --python-exit-code 1 --python "$project\scripts\compare_candidates.py" -- $project
```

Selected on November 1, 2026: **Hyrule Warriors: Definitive Edition**, per the user. The first TP-rigged prototype and testing instructions are in [HW_PROTOTYPE.md](HW_PROTOTYPE.md). An in-game A/B comparison requires fitting and weighting both candidates; the appearance previews avoid doing that work before a direction is selected.
