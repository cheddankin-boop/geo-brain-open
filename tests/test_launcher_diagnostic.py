"""Verify fixed diagnostic forwarding and project-directory isolation."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gb_launcher import launch, ENTRY, verify_release
from gb_release_pack import pack
from gb_update_apply import ReleaseStore

class LauncherDiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        build = self.root / 'build'
        build.mkdir()
        (build / ENTRY).write_bytes(b'synthetic executable placeholder')
        archive = self.root / 'release.zip'
        meta = pack(build, archive, '0.1.0', [ENTRY])
        self.install = self.root / 'install'
        self.data = self.root / 'data'
        ReleaseStore(self.install).apply(archive, '0.1.0', meta['sha256'], verify_release)
        self.calls = []
    def runner(self, command, **kwargs):
        self.calls.append((command, kwargs))
        return SimpleNamespace(returncode=0)
    def test_normal(self):
        self.assertEqual(launch(self.install, self.data, runner=self.runner), 0)
        self.assertEqual(len(self.calls[0][0]), 1)
    def test_numerical(self):
        launch(self.install, self.data, runner=self.runner, diagnostic='--self-test')
        cmd, kwargs = self.calls[0]
        self.assertEqual(cmd[1:], ['--self-test'])
        self.assertFalse(kwargs['shell'])
        self.assertEqual(kwargs['env']['GEO_BRAIN_VERSION'], '0.1.0')
        self.assertEqual(Path(kwargs['env']['GEO_BRAIN_DATA_DIR']), self.data.resolve())
    def test_gui(self):
        launch(self.install, self.data, runner=self.runner, diagnostic='--gui-smoke')
        self.assertEqual(self.calls[0][0][1:], ['--gui-smoke'])
    def test_reject_arbitrary_argument(self):
        with self.assertRaises(ValueError):
            launch(self.install, self.data, runner=self.runner, diagnostic='--other')
        self.assertFalse(self.calls)
    def test_corruption_blocks_launch(self):
        (self.install/'versions'/'0.1.0'/ENTRY).write_bytes(b'damaged')
        with self.assertRaises(ValueError):
            launch(self.install, self.data, runner=self.runner, diagnostic='--self-test')
        self.assertFalse(self.calls)
