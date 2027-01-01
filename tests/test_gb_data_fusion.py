import tempfile
import unittest
from pathlib import Path
from gb_data_fusion import FusionProject,grade,save_fusion,load_fusion,is_fusion

A='sample_id,kind,au,ag\n001,core,0,2\n1,core,<0.2,3\n001,channel,4,5\nP,core,,\nD,core,1,1\nD,core,2,2\nS,channel,3,4\nG,grab,9,10\n'
S='sample_id,kind,x,y,z\n001,core,0,0,0\n1,core,10,0,0\n001,channel,20,0,0\nD,core,30,0,0\nS,channel,40,0,0\nS,channel,41,0,0\nG,grab,50,0,0\n'

class FusionTests(unittest.TestCase):
    def setUp(self):self.p=FusionProject.from_csv(A,S)
    def test_counts(self):self.assertEqual(self.p.counts(),{'linked':4,'unlinked':1,'conflict':3})
    def test_zero_and_censor(self):
        self.assertEqual(self.p.points('core','Au'),[(0,0,0,0)])
        self.assertEqual(grade('<0.2').state,'censored')
        self.assertEqual(grade('').state,'missing')
    def test_elements_and_exact_ids(self):
        self.assertEqual(self.p.points('core','Ag'),[(0,0,0,2),(10,0,0,3)])
        self.assertEqual(self.p.points('channel','Au'),[(20,0,0,4)])
    def test_grab_never_modeled(self):
        with self.assertRaises(ValueError):self.p.points('grab','Au')
    def test_later_spatial(self):
        q=self.p.with_spatial(S+'P,core,60,0,0\n')
        self.assertEqual(q.counts()['unlinked'],0)
        self.assertEqual(q.points('core','Au'),self.p.points('core','Au'))
    def test_conflicts_no_averaging(self):
        self.assertEqual([x[3] for x in self.p.reconcile()].count('conflict'),3)
    def test_bad_rows(self):
        for v in ['NaN','-1','<0','Inf']:
            with self.assertRaises(ValueError):grade(v)
        with self.assertRaises(ValueError):FusionProject.from_csv(A,S+'B,core,nan,0,0\n')
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'p.json'
            save_fusion(path,self.p)
            self.assertTrue(is_fusion(path))
            self.assertEqual(load_fusion(path),self.p)
            with self.assertRaises(FileExistsError):save_fusion(path,self.p)
            self.assertEqual(load_fusion(path).assay_csv,A)
    def test_empty(self):
        p=FusionProject.from_csv('sample_id,kind,au,ag\n','sample_id,kind,x,y,z\n')
        self.assertEqual(p.points('core','Au'),[])
    def test_support_not_guessed(self):
        p=FusionProject.from_csv('sample_id,kind,au,ag\n01,core,3,4\n','sample_id,kind,x,y,z\n01,channel,1,2,3\n')
        self.assertEqual(p.counts()['unlinked'],1)
