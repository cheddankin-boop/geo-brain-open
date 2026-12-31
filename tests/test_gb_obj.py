import unittest
from gb_obj import read_obj,write_obj

BASE='v 0 0 0\nv 1 0 0\nv 0 1 0\n'
class ObjTests(unittest.TestCase):
    def test_roundtrip(self):
        mesh=read_obj(BASE+'f 1 2 3\n')
        self.assertEqual(read_obj(write_obj(mesh)),mesh)
    def test_relative(self):
        self.assertEqual(read_obj(BASE+'f -3 -2 -1')[1],((0,1,2),))
    def test_invalid(self):
        for face in ('f 0 2 3','f 1 2 4','f 1 1 3','f 1 2 3 4','mtllib external.mtl','f 1/1 2/2 3/3'):
            with self.subTest(face=face),self.assertRaises(ValueError):read_obj(BASE+face)
    def test_nonfinite(self):
        with self.assertRaises(ValueError):read_obj(BASE+'v nan 0 0\nf 1 2 3')
