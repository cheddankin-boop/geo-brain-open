import unittest
from gb_drill import DrillProject,Interval
from gb_scene import partition,drill_segments,inside,clip_segment,blend,layer_color
from test_gb_drill import C,S,P,L,F

class SceneTests(unittest.TestCase):
    def test_partition(self):
        self.assertEqual(partition(10,[Interval(0,3,'fz'),Interval(2,5,'fz'),Interval(4,7,'no_fz')]),
                         [(0,4,'fz'),(4,5,'conflict'),(5,7,'no_fz'),(7,10,'unknown')])
    def test_clip_logs(self):
        self.assertEqual(partition(5,[Interval(3,10,'fz')]),[(0,3,'unknown'),(3,5,'fz')])
    def test_scene_layers(self):
        s=drill_segments(DrillProject(C,S,P,L,F))
        self.assertEqual({x.layer for x in s},{'trajectory','lithology','fault'})
        self.assertEqual({x.label for x in s if x.layer=='fault'},{'fz','no_fz','unknown','conflict'})
        self.assertTrue(all(x.hole=='H' for x in s))
    def test_limit(self):
        with self.assertRaises(ValueError):drill_segments(DrillProject(C,S,P,L,F),limit=1)
    def test_step(self):
        import math
        s=drill_segments(DrillProject(C,S,P,L,F),max_step=3)
        self.assertTrue(all(math.dist(x.a,x.b)<=3.00000001 for x in s))
    def test_section(self):
        self.assertEqual(clip_segment((0,0,0),(10,10,0),(0,2,4)),((2,2,0),(4,4,0)))
        self.assertEqual(clip_segment((10,10,0),(0,0,0),(0,2,4)),((4,4,0),(2,2,0)))
        self.assertIsNone(clip_segment((0,0,0),(0,10,0),(0,2,4)))
    def test_inside(self):
        self.assertTrue(inside((2,0,0),(0,2,4)))
        self.assertFalse(inside((5,0,0),(0,2,4)))
        self.assertTrue(inside((0,0,0),None))
    def test_colors(self):
        self.assertEqual(blend('#ffffff','#000000',.5),'#808080')
        self.assertEqual(blend('#ffffff','#123456',0),'#123456')
        self.assertNotEqual(layer_color('fault','fz'),layer_color('fault','unknown'))
