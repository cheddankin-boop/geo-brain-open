import csv
import tempfile
import unittest
from pathlib import Path
from research.demo import export_demo

class DemoTests(unittest.TestCase):
    def test_reproducibility_and_schema(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d)/"a.csv", Path(d)/"b.csv"
            count = export_demo(a, seed=42, spacing=8)
            self.assertEqual(count, export_demo(b, seed=42, spacing=8))
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with a.open(encoding="utf-8", newline="") as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows[0], ["x_m", "depth_m", "au_g_t"])
            self.assertEqual(len(rows), count+1)
            self.assertTrue(all(float(row[2]) >= 0 for row in rows[1:]))

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"existing.csv"
            p.write_text("keep", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                export_demo(p)
            self.assertEqual(p.read_text(encoding="utf-8"), "keep")

    def test_invalid_spacing(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"invalid.csv"
            with self.assertRaises(ValueError):
                export_demo(p, spacing=7)
            self.assertFalse(p.exists())
