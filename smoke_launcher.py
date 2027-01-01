"""Exercise the launcher CLI on synthetic release fixtures, never run fixture EXEs."""
import subprocess
import sys
import tempfile
from pathlib import Path

from gb_release_pack import pack
from gb_launcher import ENTRY


def smoke(command):
    if not command:
        raise ValueError('Provide a launcher command')
    with tempfile.TemporaryDirectory(prefix='gb-smoke-') as tmp:
        root = Path(tmp)
        build = root / 'build'
        build.mkdir()
        install = root / 'install'
        data = root / 'data'
        data.mkdir()
        project = data / 'synthetic.gb.json'
        original = b'{"synthetic":true}'
        project.write_bytes(original)
        args = ['--install-root', str(install), '--data-root', str(data)]

        def call(*extra, expected=0):
            result = subprocess.run([*command, *args, *extra], capture_output=True,
                                    text=True, timeout=60, shell=False)
            if result.returncode != expected:
                raise RuntimeError(f'Unexpected return code {result.returncode}: {result.stderr}')
            return result.stdout.strip()

        for version in ('0.1.0', '0.2.0'):
            (build / ENTRY).write_bytes(('synthetic fixture ' + version).encode())
            archive = root / (version + '.zip')
            meta = pack(build, archive, version, [ENTRY])
            call('--apply-local', str(archive), '--version', version,
                 '--sha256', meta['sha256'])
            if call('--check') != 'Verified release ' + version:
                raise RuntimeError('Wrong active release')
        call('--rollback')
        if call('--check') != 'Verified release 0.1.0':
            raise RuntimeError('Rollback did not restore old version')
        if project.read_bytes() != original:
            raise RuntimeError('Project changed')
        (install / 'versions' / '0.1.0' / ENTRY).write_bytes(b'corrupted')
        call('--check', expected=1)
    print('Launcher smoke: install, update, rollback, project preservation, tamper rejection OK')


if __name__ == '__main__':
    smoke(sys.argv[1:])
