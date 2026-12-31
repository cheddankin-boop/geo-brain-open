"""Offline, per-user first-install bootstrap for GEO BRAIN Open development builds."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from gb_launcher import disjoint, verify_release
from gb_update_apply import ReleaseStore, sha256, version_key

LAUNCHER = 'GeoBrainLauncher.exe'

def install(bundle, target, data_root):
    bundle, target, data_root = map(lambda p: Path(p).resolve(), (bundle,target,data_root))
    disjoint(target,data_root)
    disjoint(bundle,target)
    if target.exists():
        raise FileExistsError('Installation destination already exists; use the updater instead')
    manifest = json.loads((bundle/'setup.json').read_text(encoding='utf-8'))
    if set(manifest) != {'version','launcher_sha256','release_sha256'}:
        raise ValueError('Invalid setup manifest')
    version=manifest['version']
    version_key(version)
    if sha256(bundle/LAUNCHER)!=manifest['launcher_sha256']:
        raise ValueError('Launcher checksum mismatch')
    target.parent.mkdir(parents=True,exist_ok=True)
    # Stage on the destination filesystem. Do not copy or modify project data.
    with tempfile.TemporaryDirectory(prefix='.gb-setup-',dir=target.parent) as tmp:
        stage=Path(tmp)/'application'
        stage.mkdir()
        shutil.copyfile(bundle/LAUNCHER,stage/LAUNCHER)
        if sha256(stage/LAUNCHER)!=manifest['launcher_sha256']:
            raise ValueError('Staged launcher checksum mismatch')
        store=ReleaseStore(stage)
        store.apply(bundle/'release.zip',version,manifest['release_sha256'],
                    lambda p: bool(verify_release(p,version)))
        if target.exists():
            raise FileExistsError('Installation destination already exists')
        # Windows rename refuses an existing target. POSIX is used only for tests.
        stage.rename(target)
    return target/LAUNCHER

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    local=Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.local'/'share')))
    p.add_argument('--install-root',type=Path,default=local/'Programs'/'GEO BRAIN Open')
    p.add_argument('--data-root',type=Path,default=local/'GEO BRAIN'/'data')
    p.add_argument('--quiet',action='store_true',help='Explicit unattended first installation')
    args=p.parse_args(argv)
    bundle=Path(getattr(sys,'_MEIPASS',Path(__file__).parent))/'setup_payload'
    root=None
    if not args.quiet:
        import tkinter as tk
        from tkinter import messagebox
        root=tk.Tk();root.withdraw()
        if not messagebox.askyesno('GEO BRAIN Open',
            'Установить GEO BRAIN Open для текущего пользователя?\nInstall GEO BRAIN Open for the current user?\n\n'+str(args.install_root),parent=root):
            root.destroy();return 0
    try:
        launcher=install(bundle,args.install_root,args.data_root)
        print('Installed:',launcher)
        if root:
            messagebox.showinfo('GEO BRAIN Open','Установлено / Installed:\n'+str(launcher),parent=root)
        return 0
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print('Setup:',exc,file=sys.stderr)
        if root: messagebox.showerror('GEO BRAIN Open',str(exc),parent=root)
        return 1
    finally:
        if root:root.destroy()

if __name__=='__main__':
    sys.exit(main())
