# OBJ geometry adapter / Адаптер каркасов OBJ

Independent standard-library implementation. Supports XYZ vertices, triangular faces, positive and relative negative indices, comments and ignored object/group/smoothing labels. Rejects external materials, textures, normals, polygons and forward references. No CRS or units inferred; caller must establish these explicitly. Round-trip preserves geometry and winding, not metadata. No GUI integration or vendor-specific compatibility claimed. Synthetic tests only. Run `python -m unittest discover -s tests -p test_gb_obj.py`.
