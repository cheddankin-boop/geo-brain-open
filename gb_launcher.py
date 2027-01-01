"""Stable release launcher; a verified local release, no network or shell.
The manifest is an integrity inventory, not a publisher signature. Only stage
archives obtained from an authenticated release channel.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from gb_update_center import update_center

from gb_update_apply import ReleaseStore, safe_parts, sha256, version_key

ENTRY = 'GeoBrainApp.exe'
MANIFEST = 'release.json'


def verify_release(path, expected_version=None):
    root = Path(path)
    if root.is_symlink() or not root.is_dir():
        raise ValueError('Invalid release directory')
    manifest = root / MANIFEST
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError('Missing release manifest')
    data = json.loads(manifest.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or set(data) != {'version', 'entrypoint', 'files'}:
        raise ValueError('Invalid manifest')
    version_key(data['version'])
    if expected_version is not None and data['version'] != expected_version:
        raise ValueError('Release version mismatch')
    files = data['files']
    if data['entrypoint'] != ENTRY or not isinstance(files, dict) or ENTRY not in files:
        raise ValueError('Invalid entrypoint or inventory')
    actual = set()
    seen = set()
    for p in root.rglob('*'):
        if p.is_symlink() or (hasattr(p, 'is_junction') and p.is_junction()):
            raise ValueError('Linked release path')
        if not p.is_file():
            continue
        name = p.relative_to(root).as_posix()
        safe_parts(name)
        if name.casefold() in seen:
            raise ValueError('Case collision')
        seen.add(name.casefold())
        if name != MANIFEST:
            actual.add(name)
    if actual != set(files):
        raise ValueError('Release inventory mismatch')
    for name, digest in files.items():
        p = root.joinpath(*safe_parts(name))
        if not isinstance(digest, str) or sha256(p) != digest:
            raise ValueError('File digest mismatch: ' + name)
    return root / ENTRY


def disjoint(a, b):
    a, b = Path(a).resolve(), Path(b).resolve()
    if a == b or a in b.parents or b in a.parents:
        raise ValueError('Projects and installation must be separate')


def launch(install_root, data_root, *, runner=subprocess.run, diagnostic=None):
    if diagnostic not in (None, '--self-test', '--gui-smoke'):
        raise ValueError('Unsupported diagnostic mode')
    install_root, data_root = Path(install_root).resolve(), Path(data_root).resolve()
    disjoint(install_root, data_root)
    store = ReleaseStore(install_root)
    # Hold the update lock during application execution to prevent switching
    # releases under a running process; updater must run after application exits.
    with store.lock():
        version = store.read()['active']
        if version is None:
            raise ValueError('No active release')
        entry = verify_release(store.versions / version, version).resolve()
        data_root.mkdir(parents=True, exist_ok=True)
        env = os.environ.copy()
        env['GEO_BRAIN_DATA_DIR'] = str(data_root)
        env['GEO_BRAIN_VERSION'] = version
        env['GEO_BRAIN_MANAGED'] = '1'
        command = [str(entry)] + ([diagnostic] if diagnostic else [])
        return runner(command, cwd=str(entry.parent), env=env, shell=False, check=False).returncode


def main(argv=None):
    parser = argparse.ArgumentParser(description='GEO BRAIN stable launcher')
    base = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
    local = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / '.local' / 'share')))
    parser.add_argument('--install-root', type=Path, default=base)
    parser.add_argument('--data-root', type=Path, default=local / 'GEO BRAIN' / 'data')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='Verify active release without launching')
    mode.add_argument('--apply-local', type=Path, metavar='ZIP', help='Explicitly stage a trusted local release')
    mode.add_argument('--rollback', action='store_true', help='Explicitly restore previous version')
    mode.add_argument('--app-self-test', action='store_true', help='Run verified active application numerical diagnostic')
    mode.add_argument('--app-gui-smoke', action='store_true', help='Run verified active application window diagnostic')
    mode.add_argument('--update-center', action='store_true', help='Open update center without launching application')
    parser.add_argument('--version')
    parser.add_argument('--sha256')
    args = parser.parse_args(argv)
    try:
        disjoint(args.install_root, args.data_root)
        if args.apply_local is not None:
            if not args.version or not args.sha256:
                raise ValueError('Update requires --version and trusted --sha256')
            store = ReleaseStore(args.install_root)
            state = store.apply(args.apply_local, args.version, args.sha256,
                                lambda path: bool(verify_release(path, args.version)))
            print('Activated', state['active'])
            return 0
        if args.rollback:
            store = ReleaseStore(args.install_root)
            # Validate previous release under the same lock as pointer switch.
            with store.lock():
                state = store.read()
                previous = state['previous']
                if previous is None:
                    raise ValueError('No previous version to restore')
                verify_release(store.versions / previous, previous)
                store._write({'active': previous, 'previous': None})
            print('Restored', previous)
            return 0
        if args.check:
            store = ReleaseStore(args.install_root)
            with store.lock():
                version = store.read()['active']
                if version is None: raise ValueError('No active release')
                verify_release(store.versions / version, version)
            print('Verified release', version)
            return 0
        diagnostic = '--self-test' if args.app_self_test else '--gui-smoke' if args.app_gui_smoke else None
        if args.update_center:
            if not update_center(ReleaseStore(args.install_root), verify_release): return 0
        while True:
            code = launch(args.install_root, args.data_root, diagnostic=diagnostic)
            if code != 42 or diagnostic is not None: return code
            if not update_center(ReleaseStore(args.install_root), verify_release): return 0
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print('GEO BRAIN:', exc, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
