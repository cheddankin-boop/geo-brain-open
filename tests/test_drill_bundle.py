import tempfile
import unittest
from pathlib import Path
from gb_drill import DrillBundle,save_drill,load_drill,project_schema
from test_gb_drill import A,C,S,P,L,F

class BundleTests(unittest.TestCase):
    def test_roundtrip(self):
        b=DrillBundle(A,C,S,P,L,F)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'project.json';save_drill(p,b)
            self.assertEqual(project_schema(p),'gb-drill-1')
            q=load_drill(p)
            self.assertEqual(q.data(),b.data())
            self.assertEqual(list(q.drill.rows()),list(b.drill.rows()))
            self.assertEqual(q.fusion.points('core','Au'),b.fusion.points('core','Au'))
            with self.assertRaises(FileExistsError):save_drill(p,b)
    def test_no_external_core(self):
        with self.assertRaises(ValueError):DrillBundle(A,C,S,P,L,F,'sample_id,kind,x,y,z\n001,core,1,2,3\n')
