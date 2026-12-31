import tempfile
import unittest
from pathlib import Path
from gb_setup import install, LAUNCHER
from gb_launcher import ENTRY, verify_release
from prepare_setup import prepare

class SetupTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        dist=self.root/'dist';dist.mkdir()
        (dist/LAUNCHER).write_bytes(b'synthetic launcher')
        (dist/ENTRY).write_bytes(b'synthetic application')
        self.payload=self.root/'payload';prepare(dist,self.payload,'0.1.0')
        self.target=self.root/'installed'
        self.data=self.root/'projects';self.data.mkdir()
        (self.data/'project.json').write_bytes(b'original')
    def test_install(self):
        self.assertEqual(install(self.payload,self.target,self.data).resolve(),(self.target/LAUNCHER).resolve())
        self.assertEqual(verify_release(self.target/'versions'/'0.1.0','0.1.0').read_bytes(),b'synthetic application')
        self.assertEqual((self.data/'project.json').read_bytes(),b'original')
    def test_refuse_overwrite(self):
        install(self.payload,self.target,self.data)
        with self.assertRaises(FileExistsError):install(self.payload,self.target,self.data)
        self.assertEqual((self.target/LAUNCHER).read_bytes(),b'synthetic launcher')
    def test_bad_launcher(self):
        (self.payload/LAUNCHER).write_bytes(b'damaged')
        with self.assertRaises(ValueError):install(self.payload,self.target,self.data)
        self.assertFalse(self.target.exists())
    def test_bad_package(self):
        (self.payload/'release.zip').write_bytes(b'damaged')
        with self.assertRaises(ValueError):install(self.payload,self.target,self.data)
        self.assertFalse(self.target.exists())
    def test_disjoint(self):
        with self.assertRaises(ValueError):install(self.payload,self.data/'app',self.data)
        self.assertEqual((self.data/'project.json').read_bytes(),b'original')
