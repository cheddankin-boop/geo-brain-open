"""Distances in metres to triangulated geological surfaces."""
from math import sqrt, isfinite

def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def add(a,b,t): return tuple(x+t*y for x,y in zip(a,b))
def norm(a): return sqrt(dot(a,a))

def point(v):
    v=tuple(v)
    if len(v)!=3 or not all(map(isfinite,v)):
        raise ValueError("Expected finite XYZ")
    return v

def segment_distance(p,a,b):
    d=sub(b,a)
    q=dot(d,d)
    t=max(0,min(1,dot(sub(p,a),d)/q)) if q else 0
    return norm(sub(p,add(a,d,t)))

def triangle_distance(p, triangle):
    p=point(p)
    a,b,c=map(point,triangle)
    u,v,w=sub(b,a),sub(c,a),sub(p,a)
    uu,vv,uv=dot(u,u),dot(v,v),dot(u,v)
    det=uu*vv-uv*uv
    if det>1e-14*uu*vv:
        s=(vv*dot(w,u)-uv*dot(w,v))/det
        t=(uu*dot(w,v)-uv*dot(w,u))/det
        if s>=0 and t>=0 and s+t<=1:
            return norm(sub(p,add(add(a,u,s),v,t)))
    return min(segment_distance(p,a,b),segment_distance(p,b,c),
               segment_distance(p,c,a))

def features(xyz, surfaces):
    """surfaces maps feature names to triangle iterables.
    Empty surfaces return None, never a fabricated zero distance.
    """
    xyz=point(xyz)
    return {name:min((triangle_distance(xyz,t) for t in triangles),
                     default=None) for name,triangles in surfaces.items()}
