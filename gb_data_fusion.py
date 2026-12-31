"""Lossless reconciliation of two explicitly mapped CSV sources (synthetic public examples only)."""
import csv
import io
import json
import math
import os
import re
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

MAX_BYTES=8*1024*1024
MAX_ROWS=20000
KINDS={'core','channel','grab'}

def read_text(path):
    path=Path(path)
    if path.stat().st_size>MAX_BYTES:raise ValueError('Input too large')
    return path.read_text(encoding='utf-8-sig')

@dataclass(frozen=True)
class Grade:
    state: str
    value: float|None

def grade(raw):
    s=raw.strip()
    if not s:return Grade('missing',None)
    censored=s.startswith('<')
    value=float(s[1:] if censored else s)
    if not math.isfinite(value) or not 0<=value<=1e9 or censored and value==0:
        raise ValueError('Invalid grade')
    return Grade('censored' if censored else 'measured',value)

def key(sample_id,kind):
    if not sample_id.strip() or sample_id!=sample_id.strip() or len(sample_id)>200:
        raise ValueError('Invalid sample ID: preserve exact text without surrounding whitespace')
    if kind not in KINDS:raise ValueError('Unknown sample kind')
    return sample_id,kind

def records(text,header):
    if not isinstance(text,str) or len(text.encode('utf-8'))>MAX_BYTES:raise ValueError('CSV too large')
    reader=csv.reader(io.StringIO(text.lstrip('\ufeff')),strict=True)
    if next(reader,[])!=header:raise ValueError('Expected header: '+','.join(header))
    result=[]
    for row in reader:
        if not row:continue
        if len(row)!=len(header) or len(result)>=MAX_ROWS:raise ValueError('Malformed or excessive CSV rows')
        result.append(tuple(row))
    return result

@dataclass(frozen=True)
class FusionProject:
    assay_csv: str
    spatial_csv: str
    assays: tuple
    spatial: tuple

    @classmethod
    def from_csv(cls,assay_csv,spatial_csv):
        assays=[]
        for sid,kind,au,ag in records(assay_csv,['sample_id','kind','au','ag']):
            assays.append((key(sid,kind),grade(au),grade(ag)))
        spatial=[]
        for sid,kind,x,y,z in records(spatial_csv,['sample_id','kind','x','y','z']):
            xyz=tuple(float(v) for v in (x,y,z))
            if not all(math.isfinite(v) and abs(v)<=1e9 for v in xyz):raise ValueError('Invalid XYZ')
            spatial.append((key(sid,kind),xyz))
        return cls(assay_csv,spatial_csv,tuple(assays),tuple(spatial))

    def reconcile(self):
        assays=Counter(a[0] for a in self.assays)
        spatial=defaultdict(list)
        for k,xyz in self.spatial:spatial[k].append(xyz)
        for k,au,ag in self.assays:
            matches=spatial[k]
            if assays[k]!=1 or len(matches)>1: status='conflict'
            elif not matches:status='unlinked'
            else:status='linked'
            yield k,au,ag,status,matches[0] if status=='linked' else None

    def counts(self):
        counts=dict.fromkeys(('linked','unlinked','conflict'),0)
        for _,_,_,status,_ in self.reconcile():counts[status]+=1
        return counts

    def points(self,kind,element):
        if kind not in {'core','channel'} or element not in {'Au','Ag'}:
            raise ValueError('Select a single core/channel support and Au/Ag')
        result=[]
        for k,au,ag,status,xyz in self.reconcile():
            g=au if element=='Au' else ag
            if k[1]==kind and status=='linked' and g.state=='measured':
                result.append((*xyz,g.value))
        return result

    def with_spatial(self,text):
        return self.from_csv(self.assay_csv,text)

def save_fusion(path,project):
    # Store both original source tables, including unlinked, duplicate and censored rows.
    path=Path(path)
    encoded=json.dumps({'schema':'gb-fusion-1','assays':project.assay_csv,'spatial':project.spatial_csv},ensure_ascii=False).encode('utf-8')
    if len(encoded)>4*MAX_BYTES:raise ValueError('Project too large')
    with tempfile.TemporaryDirectory(dir=path.parent,prefix='.gb-save-') as tmp:
        staged=Path(tmp)/'project'
        with staged.open('wb') as f:
            f.write(encoded);f.flush();os.fsync(f.fileno())
        os.link(staged,path) # same-volume atomic no-overwrite publication

def _read_project(path):
    path=Path(path)
    if path.stat().st_size>4*MAX_BYTES:raise ValueError('Project too large')
    data=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data,dict):raise ValueError('Invalid project')
    return data

def is_fusion(path):
    return _read_project(path).get('schema')=='gb-fusion-1'

def load_fusion(path):
    data=_read_project(path)
    if set(data)!={'schema','assays','spatial'} or data['schema']!='gb-fusion-1':raise ValueError('Unsupported fusion schema')
    return FusionProject.from_csv(data['assays'],data['spatial'])
