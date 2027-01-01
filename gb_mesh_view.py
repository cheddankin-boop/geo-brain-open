"""Geometry-only wireframe overlay, independent of GUI."""
def mesh_edges(mesh, limit=30000):
    vertices,faces=mesh
    pairs=set()
    for a,b,c in faces:
        for i,j in ((a,b),(b,c),(c,a)):
            pairs.add((min(i,j),max(i,j)))
            if len(pairs)>limit:raise ValueError('Mesh exceeds preview edge limit')
    return tuple((vertices[i],vertices[j]) for i,j in sorted(pairs))
