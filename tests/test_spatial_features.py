"""Synthetic geometry regression tests; run with python -m unittest discover -s tests."""
import unittest
from research.spatial_features import triangle_distance, features

class SpatialTests(unittest.TestCase):
    triangle=((0,0,0),(4,0,0),(0,4,0))
    def test_interior_projection(self):
        self.assertAlmostEqual(triangle_distance((1,1,3),self.triangle),3)
    def test_outside_edge(self):
        self.assertAlmostEqual(triangle_distance((3,3,0),self.triangle),2**0.5)
    def test_vertex(self):
        self.assertAlmostEqual(triangle_distance((-3,-4,0),self.triangle),5)
    def test_degenerate(self):
        self.assertAlmostEqual(triangle_distance((1,2,0),((0,0,0),(2,0,0),(2,0,0))),2)
    def test_missing_surface(self):
        self.assertEqual(features((1,1,3),{"fault":[self.triangle],"contact":[]}),{"fault":3,"contact":None})
    def test_invalid_point(self):
        with self.assertRaises(ValueError):
            triangle_distance((float("nan"),0,0),self.triangle)

if __name__=="__main__":
    unittest.main()
