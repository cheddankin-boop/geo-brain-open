import tempfile
import unittest
from pathlib import Path
from gb_app import read_csv, demo, estimates, idw, save_project, load_project

class PointPreviewTests(unittest.TestCase):
    def setUp(self):
        self.rows=read_csv('x,y,z,au\n0,0,0,0\n10,0,0,2\n')
    def test_zero(self):
        self.assertEqual(idw(self.rows,(0,0,0)),0)
    def test_midpoint(self):
        self.assertAlmostEqual(idw(self.rows,(5,0,0)),1)
    def test_coincident(self):
        self.assertEqual(idw(self.rows+[(0,0,0,4)],(0,0,0)),2)
    def test_grid_clipping(self):
        self.assertEqual(estimates(self.rows,6)[-1][:3],(8,0,0))
    def test_bad_csv(self):
        for s in ['x,y,z,au\n0,0,0,<0.2','x,y,z,au\n0,0,0,-1','x,y,z,au\n0,0,0,NaN']:
            with self.assertRaises(ValueError):read_csv(s)
    def test_grid_limit(self):
        with self.assertRaises(ValueError):estimates(demo(),1)
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'demo.json'
            save_project(p,self.rows)
            self.assertEqual(load_project(p),self.rows)
            with self.assertRaises(FileExistsError):save_project(p,demo())
            self.assertEqual(load_project(p),self.rows)
    def test_other_schema_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'old.json';p.write_text('{"schema":"other"}')
            with self.assertRaises(ValueError):load_project(p)
