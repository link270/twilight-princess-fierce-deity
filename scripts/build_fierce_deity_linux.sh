#!/usr/bin/env bash
# Build Linux x86_64 with the pinned SDK, update the tracked SO, and repackage.
set -euo pipefail
project="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
sdk="$project/vendor/dusklight-sdk-2.0.3"
build="$project/work/fierce-deity-linux-build"
pin=40457c6adb381928e4b5fef6ed459ed291edd5e2
aurora_pin=3227d76c60e1e782ca576610bce61c9e7744d8be
if [[ "$(uname -s)" != Linux || "$(uname -m)" != x86_64 ]]; then
    printf '%s\n' 'This builder requires Linux x86_64 (including WSL2 x86_64).' >&2
    exit 1
fi
for tool in python3 cmake ninja git "${CXX:-c++}"; do
    command -v "$tool" >/dev/null || { printf 'Missing build tool: %s\n' "$tool" >&2; exit 1; }
done
if [[ ! -e "$sdk" ]]; then
    mkdir -p "$sdk"
    git -C "$sdk" init --quiet
    git -C "$sdk" fetch --depth 1 https://github.com/TwilitRealm/dusklight.git "$pin"
    git -C "$sdk" -c advice.detachedHead=false checkout FETCH_HEAD
fi
[[ "$(git -C "$sdk" rev-parse HEAD)" == "$pin" ]] || { printf '%s\n' 'Unexpected SDK revision; existing checkout retained.' >&2; exit 1; }
if [[ ! -e "$sdk/extern/aurora/include/dolphin" ]]; then
    git -C "$sdk" submodule update --init --depth 1 extern/aurora
fi
[[ "$(git -C "$sdk/extern/aurora" rev-parse HEAD)" == "$aurora_pin" ]] || { printf '%s\n' 'Unexpected Aurora SDK revision.' >&2; exit 1; }
python3 "$project/scripts/package_mods.py" --prepare-native
cmake -S "$project/native/fierce-deity" -B "$build" -G Ninja \
    -DCMAKE_CXX_COMPILER="${CXX:-c++}" -DCMAKE_BUILD_TYPE=Release
cmake --build "$build" --parallel 2
python3 "$project/scripts/package_mods.py" --update-native "$build/mods/tp_fierce_deity.dusk"
python3 "$project/scripts/package_mods.py"
