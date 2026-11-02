# Development and packaging

## Layout

- `packages/`: two installable `.dusk` files, combined download ZIP, installation notes and SHA-256 checksums. These outputs are tracked so a clone is directly usable.
- `assets/fierce-deity/`: the four accepted Link BMDs, 38 facial BCKs, two 2048 PNGs, optional sword/scabbard models, four icons, USA English messages and the Windows x64 DLL / Linux x86_64 shared library.
- `assets/midna/`: independent manifest, normal/shadow helmet models and HUD icon.
- `assets/manifest.json`: exact hashes and provenance of the accepted runtime artwork. `assets/fierce-deity/options.json` maps the nine sword overlays and two texture replacements.
- `native/fierce-deity/`: the combined native source. `native/runtime-probe/` is development-only and never ships in a release package.
- `scripts/`: retained asset builders, fitters, shared pose fixture, focused validators and test launchers. Superseded iteration experiments and historical docs were removed; Git history retains them.
- Ignored `vendor/`, `work/`, `dist/` and `reports/`: optional development tools, originals, source scenes, rollback builds, saves and generated evidence. They are not required to install or repackage.

## Repackage on another computer

Only Python 3's standard library is required. From the repository root:

```powershell
python scripts/package_mods.py
```

This validates every tracked artwork hash, builds both `.dusk` files, verifies their ZIP entries and creates `packages/fierce-deity-and-midna.zip`. It does not need local config, a venv, source archives, a game dump, Blender or the SDK. The tracked DLL and `.so` are used as-is. Native code targets Windows x64 and Linux x86_64 / Dusklight 2.0.3. The packager requires both libraries and validates their PE/ELF architecture before shipping. ZIP compression may differ between Python/zlib versions, so compare entry hashes when comparing builds from different systems. Midna's asset-only package is independently installable; other platform/region support remains untested.

The Link manifest keeps `local.mitch.tp_link_hw_animation` for update continuity. Its native service owns the saved `replaceSwords` and `use2KTextures` options and the settings UI. Dynamic overlays add/remove all nine sword resources together; runtime texture registrations control the two PNGs. The source texture hashes still describe 1024 CMPR data, while the replacement PNGs are 2048. PNGs live in `res/textures/`, outside auto-registered `textures/`, so disabling 2K really selects the embedded 1024 textures. Restart after option changes because the game caches assets.

The old standalone character, attachment, hair and sword packages are superseded. No Luau runtime or audit DLL is included. The original nine sword payloads and all 42 character overlays are copied without model, animation or shader changes. Midna's three overlays and manifest remain exact to v0.1.5.

## Rebuild the Windows native library

Use Visual Studio C++ x64 build tools, CMake/Ninja and clang-cl. The pinned SDK is Dusklight `40457c6adb381928e4b5fef6ed459ed291edd5e2`, Aurora `3227d76c60e1e782ca576610bce61c9e7744d8be`; the builder checks both. Its import library comes from the installed Dusklight 2.0.3 `sdk/windows-amd64.lib`.

```powershell
& .\scripts\build_fierce_deity.ps1 -ClangCl 'C:\path\to\clang-cl.exe'
```

The local environment already has these tools. The builder generates its optional-resource header from tracked JSON, builds one DLL, updates `assets/fierce-deity/lib/windows-amd64/mod.dll` and repackages both mods. It never installs into the normal profile. `scripts/build_runtime_probe.ps1` builds the separate read-only facial/hand audit when deeper diagnostics are needed; it is excluded from player packages.

## Rebuild the Linux x86_64 library

Use Linux x86_64, including Ubuntu WSL2, with CMake 3.26+, Ninja, a C++20 compiler, Git and Python 3. On Ubuntu, the build dependencies are `build-essential cmake ninja-build git python3`. No build tools are needed to install the committed packages on Steam Deck.

```bash
bash scripts/build_fierce_deity_linux.sh
```

The script checks the same SDK and Aurora pins as Windows, generates the optional-resource header, builds with the Linux compiler, updates `assets/fierce-deity/lib/linux-x86_64/mod.so`, and repackages both native libraries into one `.dusk`. A missing SDK checkout is fetched at the pinned revision. The existing Windows DLL remains unchanged. To choose another compiler, set `CXX` for this command.

The Linux v0.3.1 build uses GCC 13.3 on Ubuntu 24.04 x86_64. ELF inspection found only `libc.so.6`, with required versions GLIBC 2.2.5 and 2.4; it does not require a separate libstdc++ download. Entry points and required game symbols are checked against the verified official Dusklight v2.0.3 Linux AppImage executable with:

```bash
python3 scripts/verify_linux_binary.py --host /path/to/extracted/AppRun
```

This requires `readelf` from binutils. It checks ELF exports and forces eager dynamic linking of the `.so` in the official host using `--help`. It does not call mod initialization or run gameplay. The local WSL graphics test reached only the null-backend UI: Dusklight rejects the available software Vulkan adapter before activating mods. Actual Linux mod initialization, visual motion, option interaction and Steam Deck performance still need an on-device test. Local evidence: `reports/linux-binary-validation.json`.

## Asset editing

Installation and repackaging are self-contained. Recreating models from the original ripped meshes is a separate developer workflow using local source archives/game data and the pinned Blender 3.6.23, SuperBMD 2.5.0 and TP helper checkout. Run `scripts/bootstrap.ps1` for those portable tools and pinned Python dependencies. Blender 5.x lacks the required COLLADA workflow here.

The retained chain is `build_hw_animation.py` -> `fit_hw.py` / `fit_hw_components.py` -> hand, head, neck and item-wrist refiners -> `validate_hw.py` / `validate_hw_components.py`. The accepted 1024 artwork is produced by `build_hw_dark_texture_pass.py`, using the prior texture builders and frozen geometry/UV inputs; `build_hw_2k_textures.py` makes the controlled upscale. `render_hw_texture_pass.py` uses the shared `native_pose_fixture.py` for matched previews. These asset-authoring scripts still write development outputs to `dist/`; they do not overwrite the tracked release assets. Review changes, deliberately copy approved payloads to `assets/`, update the hash manifest, then repackage.

`build_swords.py` builds and validates sword resources under `work/swords/`, including the four icons and English messages. `build_midna_mask.py` builds the independent mask and HUD assets. They need their local source archives to author assets, but those archives are unnecessary for using the committed final payloads. The original 1024/2K packages and source scenes remain local for rollback.

## Tests

```powershell
# Both installed packages in an isolated profile, Forest Temple slot 2:
& .\scripts\test_in_dusklight.ps1
# Bounded loading check; defaults to 20 seconds:
& .\scripts\test_in_dusklight.ps1 -Smoke
# Explicit option checks (saved in the isolated profile):
& .\scripts\test_in_dusklight.ps1 -StockSwords -OneKTextures -Smoke
& .\scripts\test_in_dusklight.ps1 -StockSwords:$false -OneKTextures:$false -Smoke
# Independent Midna test, slot 1 Faron Twilight:
& .\scripts\test_midna_mask.ps1
```

Close other Dusklight instances first. Test launchers never overwrite an existing save. They copy a prepared checkpoint only on first setup, disable autosave and leave the normal profile unchanged. Graphics caches are shared by Dusklight. The optional practice save installer uses Taka's [NTSC-U Bug-Limit pack](https://www.zeldaspeedruns.com/tp/knowledge/savefiles-gcn), verifies its checksum and writes only local test profiles. Saves are not shipped.

The final release validation records go under `reports/release-*`. Test all four combinations of swords and texture resolution; verify that only the two intended custom packages activate alongside Dusklight's bundled defaults, all four Link models load, expected optional overlays/replacements register, both cosmetic hooks initialize, and errors/stderr remain clear. Midna is validated separately and for coexistence. ZIP/hash checks prove payload preservation; startup checks cannot replace visual review of motion, grip contact, option UI or performance. Minor cap clipping and accepted sword-wrist distortion remain outside this packaging pass.

The packaging gate passed the four sword/texture combinations, independent Midna activation, exact accepted binary payload checks and an isolated clean-copy repackage. Native hook registration passed and the attachment callback was observed. The hair callback's guarded update log was not observed during the bounded hidden tests, so hair motion and the settings panel remain interactive review items; the accepted driver logic is retained. See `reports/release-runtime-validation.json` and `reports/release-portability.json` for local evidence.
