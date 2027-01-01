import unittest
from gb_obj import read_obj
from gb_mesh_view import mesh_edges

class MeshViewTests(unittest.TestCase):
    def test_shared_edge(self):
        mesh=read_obj('v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nf 1 2 3\nf 1 3 4\n')
        self.assertEqual(len(mesh_edges(mesh)),5)
        with self.assertRaises(ValueError):mesh_edges(mesh,limit=4)
    def test_triangle(self):
        mesh=read_obj('v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n')
        self.assertEqual(len(mesh_edges(mesh)),3)
