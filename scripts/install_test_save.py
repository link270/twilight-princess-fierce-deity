"""Install Taka's Forest Temple practice checkpoint into local test profiles only."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
URL = "https://takarikka.github.io/files/TP%20NTSC%20U%20-%20Bug%20Limit.zip"
PACK_SHA = "e49f46e3b2241e29b37e91fb9f6169f33bf97684618a28355d8670f601510cbd"
MEMBER = "TP NTSC U - Bug Limit/[01] Faron Twilight, FT, Diababa.gci"
GCI_SHA = "c808286fb1c3a6ae81a9639e717d962d695d17215c5cb07fcf1c6c36c221696d"
FILENAME = "01-GZ2E-gczelda2.gci"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect(data):
    if len(data) != 0x8040 or data[:6] != b"GZ2E01":
        raise ValueError("Expected a 4-block USA GameCube Twilight Princess GCI")
    if data[8:40].split(b"\0")[0] != b"gczelda2" or struct.unpack_from(">H", data, 0x38)[0] != 4:
        raise ValueError("Unexpected GCI directory metadata")
    for block in (0x4040, 0x6040):
        if data[block:block+8] != bytes.fromhex("0000000000000006"):
            raise ValueError("Unexpected save data version")
        for index in range(3):
            start = block + 8 + index * 0xA94
            payload = data[start:start+0xA94-8]
            # Match mDoMemCdRWm_CalcCheckSumGameData in the installed Dusklight source.
            checksum = ((sum(payload) & 0xFFFFFFFF) << 32) | (sum(~x for x in payload) & 0xFFFFFFFF)
            if checksum != struct.unpack_from(">Q", data, start+0xA94-8)[0]:
                raise ValueError(f"Quest log checksum failed: block {block:x}, slot {index+1}")
    if data[0x4040:0x6040] != data[0x6040:0x8040]:
        raise ValueError("Primary and backup save blocks differ")
    slots = []
    for index, label in enumerate(("Faron Twilight", "Forest Temple", "Diababa")):
        start = 0x4048 + index * 0xA94
        slots.append({
            "slot": index+1, "checkpoint": label,
            "player_name": data[start+0x1B4:start+0x1C4].split(b"\0")[0].decode("ascii"),
            "stage": data[start+0x58:start+0x60].split(b"\0")[0].decode("ascii"),
            "room": data[start+0x61], "spawn": data[start+0x60],
            "clothes": hex(data[start+0x13]), "sword": hex(data[start+0x14]),
            "transform_status": data[start+0x1E],
        })
    selected = slots[1]
    if (selected["stage"], selected["clothes"], selected["sword"], selected["transform_status"]) != (
            "D_MN05", "0x2f", "0x28", 0):
        raise ValueError("Slot 2 is not the expected human Hero's Clothes checkpoint")
    return slots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant', choices=('stock','marker','roundtrip','hw','hw-animation'), nargs='+',
                        default=['stock','marker','roundtrip'])
    variants = parser.parse_args().variant
    result = subprocess.run([
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
        "if (Get-Process -Name dusklight -ErrorAction SilentlyContinue) { exit 1 }"
    ], capture_output=True)
    if result.returncode:
        raise RuntimeError("Close Dusklight before installing or resetting the test save")
    folder = ROOT / "work/downloaded-saves"
    folder.mkdir(parents=True, exist_ok=True)
    pack = folder / "tp-ntsc-u-bug-limit.zip"
    if not pack.exists():
        with urlopen(URL, timeout=30) as response:
            downloaded = response.read(4 * 1024 * 1024 + 1)
        if sha(downloaded) != PACK_SHA:
            raise ValueError("Downloaded save pack does not match the pinned checksum")
        pack.write_bytes(downloaded)
    if sha(pack.read_bytes()) != PACK_SHA:
        raise ValueError("Save pack checksum mismatch")
    with ZipFile(pack) as archive:
        data = archive.read(MEMBER)
        author_notes = archive.read("TP NTSC U - Bug Limit/saves.txt")
    if sha(data) != GCI_SHA:
        raise ValueError("Selected GCI checksum mismatch")
    slots = inspect(data)
    (folder / "forest-temple-original.gci").write_bytes(data)
    (folder / "bug-limit-saves.txt").write_bytes(author_notes)
    installations = []
    for variant in variants:
        target = ROOT / f"work/test-{variant}/profile/USA/Card A" / FILENAME
        target.parent.mkdir(parents=True, exist_ok=True)
        backup = None
        if target.exists() and target.read_bytes() != data:
            old_data = target.read_bytes()
            backup = ROOT / f"work/save-backups/{variant}/{sha(old_data)}" / FILENAME
            backup.parent.mkdir(parents=True, exist_ok=True)
            if backup.exists() and backup.read_bytes() != old_data:
                raise ValueError("Existing backup has different content")
            if not backup.exists():
                shutil.copy2(target, backup)
        target.write_bytes(data)
        if sha(target.read_bytes()) != GCI_SHA:
            raise ValueError("Installed save differs from source")
        inspect(target.read_bytes())
        installations.append({"variant": variant, "path": str(target),
                              "backup_this_run": str(backup) if backup else None})
    report = {"source_page": "https://www.zeldaspeedruns.com/tp/knowledge/savefiles-gcn",
              "download_url": URL, "author": "Taka", "pack_date": "2019-12-02",
              "pack_sha256": PACK_SHA, "member": MEMBER, "gci_sha256": GCI_SHA,
              "bytes": len(data), "recommended_slot": 2, "slots": slots,
              "six_quest_log_checksums_valid": True, "backup_block_identical": True,
              "installations": installations, "in_game_load_verified": False}
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    (reports / ("save-setup.json" if variants == ["stock","marker","roundtrip"] else "save-setup-"+"-".join(variants)+".json")).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
