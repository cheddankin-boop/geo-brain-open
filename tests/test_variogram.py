import unittest
from research.variogram import directional_variogram

class VariogramTests(unittest.TestCase):
    def test_linear(self):
        rows = [(0,0,0),(2,0,2),(4,0,4)]
        self.assertEqual(directional_variogram(rows,"x",2,4),
            [{"lag_m":2,"pairs":2,"gamma":2.0},
             {"lag_m":4,"pairs":1,"gamma":8.0}])
    def test_empty_direction(self):
        self.assertIsNone(directional_variogram([(0,0,1)],"z",2,2)[0]["gamma"])
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            directional_variogram([(0,0,1),(0,0,2)],"x",2,2)

if __name__ == "__main__":
    unittest.main()
