import unittest
from research.validation import validate_section

class ValidationTests(unittest.TestCase):
    def test_holdout(self):
        result = validate_section([(0,0,1),(8,0,5),(16,0,9)])
        self.assertEqual(result["drillholes"], 3)
        self.assertEqual(result["samples"], 3)
        self.assertEqual(result["mae"], 4)
        self.assertEqual(result["rmse"], 4)
        self.assertAlmostEqual(result["bias"], -4/3)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            validate_section([(0,0,1),(0,0,2),(8,0,3)])

    def test_missing_depth(self):
        with self.assertRaises(ValueError):
            validate_section([(0,0,1),(8,2,3)])

    def test_single_hole(self):
        with self.assertRaises(ValueError):
            validate_section([(0,0,1)])

    def test_invalid_grade(self):
        with self.assertRaises(ValueError):
            validate_section([(0,0,-1),(8,0,3)])
