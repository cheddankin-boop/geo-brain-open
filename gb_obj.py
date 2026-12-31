"""Strict geometry-only Wavefront OBJ triangle adapter; no external resources."""
import math

def read_obj(text):
    if len(text.encode('utf-8'))>8*1024*1024: raise ValueError('OBJ too large')
    vertices=[]; faces=[]
    for line in text.splitlines():
        fields=line.split('#',1)[0].split()
        if not fields: continue
        tag,*args=fields
        if tag=='v':
            if len(args)!=3 or len(vertices)>=100000: raise ValueError('Invalid vertex')
            p=tuple(map(float,args))
            if not all(math.isfinite(x) and abs(x)<=1e9 for x in p): raise ValueError('Invalid coordinates')
            vertices.append(p)
        elif tag=='f':
            if len(args)!=3 or len(faces)>=200000: raise ValueError('Only triangular faces supported')
            ids=[]
            for token in args:
                i=int(token)
                j=i-1 if i>0 else len(vertices)+i
                if i==0 or not 0<=j<len(vertices): raise ValueError('Invalid face index')
                ids.append(j)
            if len(set(ids))!=3: raise ValueError('Repeated face vertex')
            faces.append(tuple(ids))
        elif tag not in ('o','g','s'):
            raise ValueError('Unsupported OBJ record: '+tag)
    if not vertices or not faces: raise ValueError('Empty mesh')
    return tuple(vertices),tuple(faces)

def write_obj(mesh):
    vertices,faces=mesh
    text=''.join('v '+' '.join(format(x,'.17g') for x in p)+'\n' for p in vertices)
    text+=''.join('f '+' '.join(str(i+1) for i in f)+'\n' for f in faces)
    if read_obj(text)!=(tuple(map(tuple,vertices)),tuple(map(tuple,faces))): raise ValueError('Invalid mesh')
    return text
