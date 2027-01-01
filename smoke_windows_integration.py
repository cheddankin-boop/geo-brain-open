"""Exercise the actual compiled launcher and desktop binary together.
Two package versions deliberately contain the same compiled desktop binary;
this tests release mechanics, not application migration or feature upgrades.
"""
import argparse
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path
from gb_launcher import ENTRY
from gb_release_pack import pack
from gb_app import demo, save_project, load_project

def smoke(launcher, app):
    launcher, app = Path(launcher).resolve(), Path(app).resolve()
    if not launcher.is_file() or not app.is_file():
        raise ValueError('Both compiled Windows executables are required')
    with tempfile.TemporaryDirectory(prefix='gb-integrated-') as tmp:
        root=Path(tmp)
        install=root/'install'; install.mkdir()
        data=root/'projects'; data.mkdir()
        build=root/'build'; build.mkdir()
        shutil.copyfile(launcher,install/'GeoBrainLauncher.exe')
        shutil.copyfile(app,build/ENTRY)
        project=data/'synthetic.json'
        save_project(project,demo())
        digest=hashlib.sha256(project.read_bytes()).hexdigest()
        def verify_project():
            if hashlib.sha256(project.read_bytes()).hexdigest()!=digest or load_project(project)!=demo():
                raise RuntimeError('Project changed')
        cmd=[str(install/'GeoBrainLauncher.exe'),'--install-root',str(install),'--data-root',str(data)]
        def call(*args, expected=0, contains=None):
            p=subprocess.run([*cmd,*args],capture_output=True,text=True,timeout=120,shell=False)
            if p.returncode!=expected or (contains and contains not in p.stdout):
                raise RuntimeError(f'{args}: exit {p.returncode}; stdout={p.stdout}; stderr={p.stderr}')
            print('PASS',args[0],contains or '',flush=True)
        for version in ('0.1.0','0.2.0'):
            archive=root/(version+'.zip')
            meta=pack(build,archive,version,[ENTRY])
            call('--apply-local',str(archive),'--version',version,'--sha256',meta['sha256'],contains='Activated '+version)
            call('--check',contains='Verified release '+version)
            call('--app-self-test',contains='GeoBrainApp self-test OK')
            call('--app-gui-smoke',contains='Desktop render smoke OK')
            verify_project()
        call('--rollback',contains='Restored 0.1.0')
        call('--app-self-test',contains='GeoBrainApp self-test OK')
        verify_project()
        (install/'versions'/'0.1.0'/ENTRY).write_bytes(b'corrupted')
        call('--app-self-test',expected=1)
        verify_project()
        print('Integrated Windows smoke passed: both binaries, two package versions, rollback, project preservation, tamper rejection',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('launcher'); p.add_argument('app')
    a=p.parse_args(); smoke(a.launcher,a.app)
