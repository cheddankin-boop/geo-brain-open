import math
import unittest
from gb_drill import Station,Trajectory,Interval,context,DrillProject

C='hole_id,x,y,z\nH,100,200,300\n'
S='hole_id,md,azimuth,dip\nH,0,90,-30\nH,100,90,-30\n'
P='sample_id,hole_id,from,to\n001,H,0,10\n002,H,90,110\n003,X,0,10\nD,H,10,20\nD,H,20,30\n'
L='hole_id,from,to,lithology\nH,0,4,sandstone\nH,4,8,intrusion\n'
F='hole_id,from,to,state\nH,0,3,fz\nH,2,5,fz\nH,4,7,no_fz\n'
A='sample_id,kind,au,ag\n001,core,0,2\n002,core,4,5\n003,core,3,4\nD,core,5,6\n'

class DrillTests(unittest.TestCase):
    def test_straight(self):
        t=Trajectory((0,0,0),[Station(0,90,-30),Station(100,90,-30)])
        for actual,expected in zip(t.point(40),(20*math.sqrt(3),0,-20)):
            self.assertAlmostEqual(actual,expected)
    def test_vertical(self):
        t=Trajectory((1,2,3),[Station(0,0,-90),Station(10,180,-90)])
        for a,b in zip(t.point(10),(1,2,-7)):self.assertAlmostEqual(a,b)
    def test_curved_analytic(self):
        t=Trajectory((0,0,0),[Station(0,0,0),Station(100,90,0)])
        r=200/math.pi
        for md in (25,50,100):
            theta=md*math.pi/200
            for a,b in zip(t.point(md),(r*(1-math.cos(theta)),r*math.sin(theta),0)):
                self.assertAlmostEqual(a,b,places=8)
    def test_azimuth_wrap(self):
        t=Trajectory((0,0,0),[Station(0,350,0),Station(100,10,0)])
        self.assertAlmostEqual(t.point(100)[0],0,places=8)
        self.assertGreater(t.point(100)[1],98)
    def test_no_extrapolation(self):
        t=Trajectory((0,0,0),[Station(0,0,0),Station(10,0,0)])
        for md in (-1,11,float('nan')):
            with self.assertRaises(ValueError):t.point(md)
    def test_bad_station(self):
        for st in ([Station(1,0,0),Station(10,0,0)],[Station(0,0,0),Station(0,0,0)],[Station(0,0,0),Station(10,180,0)]):
            with self.assertRaises(ValueError):Trajectory((0,0,0),st)
    def test_fault_union_and_conflict(self):
        p=DrillProject(C,S,P,L,F)
        r=list(p.rows())[0]
        self.assertEqual(r['fault'],{'fz':.4,'no_fz':.2,'unknown':.3,'conflict':.1})
        self.assertEqual(r['lithology'],{'intrusion':.4,'sandstone':.4,'unknown':.2})
    def test_unknown_not_absent(self):
        self.assertEqual(context(0,10,[],fault=True)['unknown'],1)
        self.assertEqual(context(0,10,[Interval(0,10,'no_fz')],fault=True)['no_fz'],1)
    def test_statuses(self):
        self.assertEqual([r['status'] for r in DrillProject(C,S,P,L,F).rows()],['linked','outside_survey','no_survey','conflict','conflict'])
    def test_fusion(self):
        p=DrillProject(C,S,P,L,F)
        f=p.fuse(A)
        self.assertEqual(f.counts(),{'linked':1,'unlinked':3,'conflict':0})
        self.assertEqual(f.points('core','Au')[0][3],0)
        self.assertEqual(f.points('core','Ag')[0][3],2)
        self.assertIn('001,core',p.spatial_csv())
    def test_channel(self):
        p=DrillProject(C,S,P,L,F)
        f=p.fuse(A+'001,channel,4,5\n','sample_id,kind,x,y,z\n001,channel,1,2,3\n')
        self.assertEqual(f.points('channel','Au'),[(1,2,3,4)])
    def test_invalid_input(self):
        with self.assertRaises(ValueError):DrillProject(C+C.splitlines()[1]+'\n',S,P,L,F)
        with self.assertRaises(ValueError):DrillProject(C,S,P+'Z,H,10,5\n',L,F)
        with self.assertRaises(ValueError):DrillProject(C,S,P,L,F+'H,1,3,maybe\n')
