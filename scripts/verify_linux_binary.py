"""Audit the Linux mod against the official host exports; requires Linux binutils."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import subprocess
from package_mods import ROOT, validate_native


def output(*args):
    return subprocess.check_output(args, text=True)


def symbols(path):
    rows = []
    for line in output('readelf', '--dyn-syms', '--wide', str(path)).splitlines():
        fields = line.split()
        if len(fields) >= 8 and fields[0].rstrip(':').isdigit():
            rows.append({'name': fields[7].split('@')[0], 'binding': fields[4], 'index': fields[6]})
    return rows


def audit(library, host):
    data = library.read_bytes()
    validate_native('lib/linux-x86_64/mod.so', data)
    rows = symbols(library)
    exports = {s['name'] for s in rows if s['index'] != 'UND'}
    required = {'mod_ctx', 'mod_meta', 'mod_initialize', 'mod_update', 'mod_shutdown'}
    if not required <= exports:
        raise ValueError('Missing mod entry points: ' + repr(required - exports))
    dynamic = output('readelf', '-d', str(library))
    dependencies = re.findall(r'\(NEEDED\).*?\[([^]]+)\]', dynamic)
    versions = sorted(set(re.findall(r'Name: (GLIBC_[0-9.]+)', output('readelf', '--version-info', str(library)))))
    # Only non-weak game imports must come from the host. Versioned libc calls
    # resolve through libc, not the game, and are audited separately above.
    undefined = {s['name'] for s in rows if s['index'] == 'UND' and s['binding'] != 'WEAK'}
    libc = {'strcmp', 'snprintf', '__stack_chk_fail'}
    host_exports = {s['name'] for s in symbols(host) if s['index'] != 'UND'}
    game_imports = undefined - libc
    missing = game_imports - host_exports
    if missing:
        raise ValueError('Game symbols missing from Linux host: ' + repr(sorted(missing)))
    # Force eager ELF relocation in the real host without starting graphics/gameplay.
    env = os.environ.copy()
    env.update(LD_PRELOAD=str(library.resolve()), LD_BIND_NOW='1')
    run = subprocess.run([str(host.resolve()), '--help'], env=env, capture_output=True, text=True, timeout=15)
    if run.returncode != 0 or 'Usage:' not in run.stdout:
        raise ValueError('Linux dynamic linker smoke failed: ' + run.stderr)
    return {'passed': True, 'linux_dynamic_linker_smoke_passed': True, 'library_sha256': hashlib.sha256(data).hexdigest(),
            'platform': 'linux-x86_64', 'entry_points': sorted(required),
            'needed_libraries': dependencies, 'glibc_versions': versions,
            'host_game_imports_resolved': sorted(game_imports),
            'host_sha256': hashlib.sha256(host.read_bytes()).hexdigest(),
            'limit': 'ELF/host-symbol validation; does not execute mod initialization, hooks or Steam Deck gameplay'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True, type=Path)
    args = parser.parse_args()
    report = audit(ROOT / 'assets/fierce-deity/lib/linux-x86_64/mod.so', args.host)
    folder = ROOT / 'reports'; folder.mkdir(exist_ok=True)
    (folder / 'linux-binary-validation.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
