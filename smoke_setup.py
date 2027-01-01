"""Check actual packaged setup, first launch and repeat-install refusal."""
import subprocess
import sys
import tempfile
from pathlib import Path
from gb_setup import LAUNCHER
from gb_app import demo, save_project, load_project

def smoke(setup):
    setup=Path(setup).resolve()
    with tempfile.TemporaryDirectory(prefix='gb-setup-smoke-') as tmp:
        root=Path(tmp);target=root/'installed';data=root/'projects';data.mkdir()
        project=data/'synthetic.json';save_project(project,demo());original=project.read_bytes()
        args=['--install-root',str(target),'--data-root',str(data)]
        def call(command,expected=0,contains=None):
            p=subprocess.run(command,capture_output=True,text=True,timeout=180,shell=False)
            if p.returncode!=expected or (contains and contains not in p.stdout):
                raise RuntimeError(f'{command}: {p.returncode}\n{p.stdout}\n{p.stderr}')
        call([str(setup),'--quiet',*args],contains='Installed:')
        launcher=str(target/LAUNCHER)
        call([launcher,*args,'--check'],contains='Verified release 0.1.0')
        call([launcher,*args,'--app-self-test'],contains='GeoBrainApp self-test OK')
        call([launcher,*args,'--app-gui-smoke'],contains='Desktop render smoke OK')
        call([str(setup),'--quiet',*args],expected=1)
        if project.read_bytes()!=original or load_project(project)!=demo():
            raise RuntimeError('Project changed')
        print('Setup smoke OK: installed, launched actual application, refused repeat install, preserved project')

if __name__=='__main__':smoke(sys.argv[1])
