# Midna's Majora Mask: release preparation

Research checked November 1, 2026. Nothing has been uploaded or published.

## Current candidate

`dist/tp-midna-majora-mask.dusk` is already an installable asset-only mod. Its
root contains `mod.json`, two BMD overlays and one HUD BTI overlay, without an
outer project directory. It needs no Luau runtime, DLL, installer, Blender or
Python on a player's machine. Those tools are only build dependencies.

The source builder, fitting, icon rendering, validation and isolated launcher
are committed separately from the unfinished Link work. Generated assets and
packages remain ignored by Git. A source-code commit therefore does not itself
create a public download; the chosen distributable needs a separate release
attachment or catalog upload once distribution questions are resolved.

## Verified packaging requirements

[Official modding documentation](https://github.com/TwilitRealm/dusklight/blob/main/docs/modding.md#asset-only-mods)
specifies a ZIP renamed `.dusk`, with `mod.json` at its root and replacement
files under `overlay/`. We already meet that format. Keep the existing stable
ID, `local.mitch.tp_midna_majora_mask`, across updates unless deliberately
introducing a new mod identity.

For a polished listing, add a square PNG mod-manager icon and a roughly 3.5:1
banner at least 800 pixels wide. These are optional, not installation
requirements. Declare `icon` and `banner` in the manifest, and keep images in
the bundle's `res/` folder. A separate short install README, changelog, credits
and SHA-256 checksum should accompany the release. Do not bundle the repository,
ISO, saves, extracted archives, vendor tools or development profiles.

Players copy the `.dusk` into their Dusklight mods directory, enable it in Mod
Manager and restart. Official desktop locations are:

- Windows: `%APPDATA%\TwilitRealm\Dusklight\mods`
- Linux: `~/.local/share/TwilitRealm/Dusklight/mods`
- macOS: `~/Library/Application Support/TwilitRealm/Dusklight/mods`

Disabling the mod and restarting restores stock appearance. Existing Midna
helmet replacements and HUD portrait replacements can conflict; the later
overlay wins. Fierce Deity Link is independent.

## Distribution policy needs an answer first

The [Twilit Realm community guidelines](https://twilitrealm.dev/community-guidelines/)
say "No copyrighted content", require original work, and require appropriate
tagging of content made with AI tools. The current package contains an edited
HW Skull Kid mask and texture, TP model metadata/materials, and a composite of
TP's original HUD portrait. The submission credit to Struggleton! is provenance;
it does not establish permission to redistribute Nintendo/Koei Tecmo assets.

Before proposing the current bundle for the official catalog, ask its
maintainers whether this sort of edited game-asset mod is acceptable and what
permissions or distribution format they require. The public sign-in page does
not settle that question. Do not assume a different download host resolves it.

If complete edited assets are not acceptable, investigate a patch/build release
that derives required data locally from user-supplied source files, or replace
the borrowed assets with suitable original/authorized assets. A patch route
would need its own implementation and policy confirmation; it is not built or
automatically approved by using a patch format. The existing build script is a
developer workflow, not a polished player installer.

## Finishing and publishing sequence

1. Confirm the distribution approach with the catalog maintainers and document
   asset permissions/credits. Choose a license for original scripts separately
   from any third-party game assets; no license has been assigned here.
2. Review the final HUD composition and restored eye rendering in game. Check riding, head
   turns, warping and shadow transitions. Special cutscene models still retain
   stock helmets; disclose this limitation.
3. Advertise only tested compatibility: Windows, Dusklight 2.0.3, USA GameCube
   GZ2E01. No native code suggests portability, but macOS/Linux/mobile and other
   game regions remain untested. The SDK selects `LayoutRevo/main2DR.arc` for
   Wii HUD assets, so our `Layout/main2D.arc` icon override does not establish
   Wii compatibility.
4. Freeze a version, rebuild, verify the exact final payload and checksum, then
   prepare the install README, credits, changelog, icon/banner and actual in-game
   screenshots. Keep version 0.x if releasing as a preview with these limits.
5. For the official catalog, use the [publisher sign-in](https://twilitrealm.dev/account/sign-in/)
   with GitHub or Discord. The public page confirms publishing access, but the
   authenticated upload fields, review process and update controls have not
   been inspected. Select the relevant models/UI categorization and AI-use
   disclosure as supported by the form.
6. A direct downloadable release asset is another technical distribution route
   once asset redistribution is resolved. Use a distinct Midna release tag in
   this shared repository and attach the `.dusk` plus install notes/checksum;
   a separate repository is optional. Test the downloaded artifact through a
   clean player profile before announcing it.

The [official FAQ](https://twilitrealm.dev/faq/) also explains that players must
provide their own game dump. Neither the mod package nor its release should
include a full game image or substitute for that requirement.
