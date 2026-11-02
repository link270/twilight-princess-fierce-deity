# Fierce Deity Link and Midna's Majora Mask

## Install

1. Download and extract [fierce-deity-and-midna.zip](packages/fierce-deity-and-midna.zip), or download the two `.dusk` files below using GitHub's **Download raw file** button.
2. Close Dusklight. Copy the `.dusk` files you want into `%APPDATA%\TwilitRealm\Dusklight\mods` on Windows, or `~/.local/share/TwilitRealm/Dusklight/mods` on Linux / Steam Deck. Keep them as `.dusk` files; do not extract their contents.
3. Start Dusklight, open **F1 > Mods**, enable **Fierce Deity Link** and/or **Midna's Majora Mask - Prototype**, then restart the game.

| Package | Contents |
| --- | --- |
| [tp-fierce-deity.dusk](packages/tp-fierce-deity.dusk) | Fierce Deity Link, animated face/hands/hair/cap, attachment fixes, optional helix swords and 2K textures |
| [tp-midna-majora-mask.dusk](packages/tp-midna-majora-mask.dusk) | Midna's mask and matching HUD portrait; independently enabled |

**Options:** under **F1 > Mods > Fierce Deity Link**, toggle **Double helix swords (no sheath)** or **2K textures**. Both start enabled and are saved. Turn swords off to restore the original swords, sheaths, menu icons and English names. Turn 2K off to use the embedded 1024 textures with the same colors. Restart the game after changing either option.

**Updating from the earlier test builds:** remove or disable the old Fierce Deity animation/static character, equipment attachment, hair-motion, runtime-audit and standalone Sword Option packages. Install only `tp-fierce-deity.dusk` for Link and his optional swords. This package includes the Windows and Linux native libraries; it needs no Luau Support or separate companion mods. Re-select your sword preference in its options. Midna remains a separate package and can run alongside it.

Includes native builds for **Windows x64 and Linux x86_64 (Steam Deck)**, targeting **Dusklight 2.0.3 and USA GameCube Twilight Princess (GZ2E01)**. On Steam Deck, copy the files in Desktop Mode and use the native Linux x86_64 Dusklight AppImage. The same `.dusk` automatically selects its platform library. The Linux binary is compiled and checked against the official host exports; actual Steam Deck gameplay testing remains pending. Other platforms, Dusklight versions, game regions and Wii assets are untested. You still need your own supported game dump. Neither mod changes attacks, damage or saves.

Link replaces **Hero's Clothes**; Wolf Link and other outfits remain stock. Special cutscene models may remain stock. Minor hat/back clipping and residual sword-wrist distortion remain. The 2K option upscales the accepted darker artwork without newly painted detail. Midna replaces the normal/shadow helmet and HUD portrait while preserving her original body and eye rendering. Avoid other mods replacing these same models or icons. Disable a mod and restart to restore the original appearance.

The `.dusk` files, required models, textures, icons, text assets and both native libraries are **committed to this repository**. A clone or downloaded repository ZIP includes everything needed to install and repackage these mods on another computer. Blender, Python and the development tools are not needed to play. [Checksums](packages/SHA256SUMS.txt) verify the two packages.

## Development

See [DEVELOPMENT.md](DEVELOPMENT.md) for packaging, native builds, asset editing and validation, and [CREDITS.md](CREDITS.md) for asset/tool attribution. Installation files are in `packages/`; editable runtime assets are in `assets/`. Extracted game dumps, source archives, vendor tools, saves and test profiles stay local and ignored.
