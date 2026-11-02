# Local practice checkpoints

Use `scripts/test_in_dusklight.ps1` for the packaged Link and Midna mods in an isolated profile. It loads slot 2 (Forest Temple, human Link in Hero's Clothes). `scripts/test_midna_mask.ps1` tests Midna independently using slot 1 (Faron Twilight, Wolf Link). Pass `-LoadSave 0` to use the title screen instead. See [DEVELOPMENT.md](DEVELOPMENT.md).

Existing practice saves are copied only when a test profile has no save yet; they are never overwritten. Autosave is disabled. Normal saves and ISO files remain unchanged. Dusklight still uses its shared graphics caches.

The optional `scripts/install_test_save.py` validates and installs Taka's checkpoint into local developer profiles. Source: [ZeldaSpeedRuns GameCube saves](https://www.zeldaspeedruns.com/tp/knowledge/savefiles-gcn), NTSC-U Bug-Limit pack, [original download](https://takarikka.github.io/files/TP%20NTSC%20U%20-%20Bug%20Limit.zip). Author notes remain in `work/downloaded-saves/bug-limit-saves.txt`. Saves are not included in this repository or the mod packages.

Pack SHA-256: `e49f46e3b2241e29b37e91fb9f6169f33bf97684618a28355d8670f601510cbd`.
Selected GCI SHA-256: `c808286fb1c3a6ae81a9639e717d962d695d17215c5cb07fcf1c6c36c221696d`.
The GCI is 32,832 bytes with game ID `GZ2E01`; primary/backup checksums and quest logs are validated before installation.
