"""Minimum-curvature drill geometry and interval context. Coordinates ENU, metres."""
import bisect
import csv
import io
import math
import json
import os
import tempfile
from pathlib import Path
from collections import defaultdict, Counter
from dataclasses import dataclass
from gb_data_fusion import records, key, FusionProject

def number(raw, lo=-1e9, hi=1e9):
    value=float(raw)
    if not math.isfinite(value) or not lo<=value<=hi:raise ValueError('Invalid numeric field')
    return value

def direction(az,dip):
    a,d=map(math.radians,(az,dip))
    return (math.sin(a)*math.cos(d),math.cos(a)*math.cos(d),math.sin(d))

def dot(a,b):return sum(x*y for x,y in zip(a,b))
def angle(a,b):return math.acos(max(-1.,min(1.,dot(a,b))))
def displacement(a,b,length):
    theta=angle(a,b)
    if theta>math.pi-1e-7:raise ValueError('Ambiguous antipodal survey directions')
    ratio=1 if theta<1e-8 else 2*math.tan(theta/2)/theta
    return tuple(length*ratio*(x+y)/2 for x,y in zip(a,b))

@dataclass(frozen=True)
class Station:
    md: float
    azimuth: float
    dip: float

class Trajectory:
    def __init__(self,collar,stations):
        self.collar=tuple(collar);self.stations=tuple(stations)
        if len(self.collar)!=3 or not all(math.isfinite(x) and abs(x)<=1e9 for x in self.collar):raise ValueError('Invalid collar')
        if len(self.stations)<2 or self.stations[0].md!=0:raise ValueError('Survey requires zero station and positive end depth')
        for s in self.stations:
            if not all(map(math.isfinite,(s.md,s.azimuth,s.dip))) or not 0<=s.md<=1e7 or not 0<=s.azimuth<360 or not -90<=s.dip<=90:raise ValueError('Invalid survey station')
        self.depths=tuple(s.md for s in self.stations)
        if any(b<=a for a,b in zip(self.depths,self.depths[1:])):raise ValueError('Survey depths must strictly increase')
        self.vectors=tuple(direction(s.azimuth,s.dip) for s in self.stations)
        positions=[self.collar]
        for i in range(len(self.depths)-1):
            delta=displacement(self.vectors[i],self.vectors[i+1],self.depths[i+1]-self.depths[i])
            positions.append(tuple(x+y for x,y in zip(positions[-1],delta)))
        self.positions=tuple(positions)

    def point(self,md):
        if not math.isfinite(md) or not 0<=md<=self.depths[-1]:raise ValueError('Depth outside survey')
        i=bisect.bisect_right(self.depths,md)-1
        if md==self.depths[i]:return self.positions[i]
        a,b=self.vectors[i:i+2];theta=angle(a,b)
        f=(md-self.depths[i])/(self.depths[i+1]-self.depths[i])
        if theta<1e-8:v=a
        else:v=tuple((math.sin((1-f)*theta)*x+math.sin(f*theta)*y)/math.sin(theta) for x,y in zip(a,b))
        delta=displacement(a,v,md-self.depths[i])
        return tuple(x+y for x,y in zip(self.positions[i],delta))

@dataclass(frozen=True)
class Interval:
    start: float
    end: float
    label: str

def valid_interval(start,end):
    a,b=number(start,0,1e7),number(end,0,1e7)
    if b<=a:raise ValueError('Interval requires from < to')
    return a,b

def context(start,end,logs,*,fault=False):
    """Sweep clipped logs. Conflicts and unlogged lengths are separate."""
    cuts={start,end};events=defaultdict(Counter)
    for r in logs:
        a,b=max(start,r.start),min(end,r.end)
        if b>a:
            cuts.update((a,b));events[a][r.label]+=1;events[b][r.label]-=1
    counts=Counter();active=Counter();ordered=sorted(cuts)
    for a,b in zip(ordered,ordered[1:]):
        active.update(events[a])
        labels=[k for k,v in active.items() if v>0]
        label=labels[0] if len(labels)==1 else 'conflict' if labels else 'unknown'
        counts[label]+=b-a
    if fault:
        return {k:counts[k]/(end-start) for k in ('fz','no_fz','unknown','conflict')}
    return {k:v/(end-start) for k,v in sorted(counts.items())}

class DrillProject:
    def __init__(self,collars,surveys,samples,lithology,faults):
        self.sources=(collars,surveys,samples,lithology,faults)
        cs={}
        for hole,x,y,z in records(collars,['hole_id','x','y','z']):
            key(hole,'core')
            if hole in cs:raise ValueError('Duplicate collar')
            cs[hole]=tuple(number(v) for v in (x,y,z))
        ss=defaultdict(list)
        for hole,md,az,dip in records(surveys,['hole_id','md','azimuth','dip']):
            if hole not in cs:raise ValueError('Survey without collar')
            ss[hole].append(Station(number(md,0,1e7),number(az,0,360),number(dip,-90,90)))
        self.trajectories={h:Trajectory(cs[h],sorted(st,key=lambda x:x.md)) for h,st in ss.items()}
        self.samples=[]
        for sid,hole,a,b in records(samples,['sample_id','hole_id','from','to']):
            key(sid,'core');key(hole,'core')
            self.samples.append((sid,hole,*valid_interval(a,b)))
        self.lith=self._logs(lithology,'lithology',None)
        self.faults=self._logs(faults,'state',{'fz','no_fz'})

    def _logs(self,text,field,allowed):
        result=defaultdict(list)
        for hole,a,b,label in records(text,['hole_id','from','to',field]):
            key(hole,'core');a,b=valid_interval(a,b)
            if not label.strip() or label in {'unknown','conflict'} or (allowed is not None and label not in allowed):raise ValueError('Invalid log label')
            result[hole].append(Interval(a,b,label))
        return result

    def rows(self):
        counts=Counter(s[0] for s in self.samples)
        for sid,hole,a,b in self.samples:
            t=self.trajectories.get(hole)
            status='conflict' if counts[sid]>1 else 'no_survey' if t is None else 'outside_survey' if b>t.depths[-1] else 'linked'
            xyz=t.point((a+b)/2) if status=='linked' else None
            yield {'sample_id':sid,'hole_id':hole,'from':a,'to':b,'status':status,'xyz':xyz,
                   'lithology':context(a,b,self.lith[hole]),'fault':context(a,b,self.faults[hole],fault=True)}

    def spatial_csv(self):
        out=io.StringIO();w=csv.writer(out,lineterminator='\n');w.writerow(['sample_id','kind','x','y','z'])
        for r in self.rows():
            if r['status']=='linked':w.writerow([r['sample_id'],'core',*r['xyz']])
        return out.getvalue()

    def fuse(self,assays,channel_spatial=None):
        # Drill coordinates replace only core spatial records. Never guess channel locations.
        generated=self.spatial_csv()
        if channel_spatial is not None:
            out=io.StringIO();w=csv.writer(out,lineterminator='\n')
            for row in records(channel_spatial,['sample_id','kind','x','y','z']):
                if row[1]=='core':raise ValueError('External core coordinates conflict with drill source')
                w.writerow(row)
            generated+=out.getvalue()
        return FusionProject.from_csv(assays,generated)

class DrillBundle:
    """Original input tables are preserved, not just calculated midpoints."""
    def __init__(self,assays,collars,surveys,samples,lithology,faults,channel_spatial=None):
        self.assays=assays;self.channel_spatial=channel_spatial
        self.drill=DrillProject(collars,surveys,samples,lithology,faults)
        self.fusion=self.drill.fuse(assays,channel_spatial)
    def data(self):
        return {'schema':'gb-drill-1','assays':self.assays,'tables':list(self.drill.sources),'channel_spatial':self.channel_spatial}

def save_drill(path,bundle):
    path=Path(path);encoded=json.dumps(bundle.data(),ensure_ascii=False).encode('utf-8')
    if len(encoded)>64*1024**2:raise ValueError('Drill project too large')
    with tempfile.TemporaryDirectory(dir=path.parent,prefix='.gb-drill-') as tmp:
        staged=Path(tmp)/'project'
        with staged.open('wb') as f:
            f.write(encoded);f.flush();os.fsync(f.fileno())
        os.link(staged,path)

def project_schema(path):
    path=Path(path)
    if path.stat().st_size>64*1024**2:raise ValueError('Project too large')
    data=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data,dict):raise ValueError('Invalid project')
    return data.get('schema')

def load_drill(path):
    if project_schema(path)!='gb-drill-1':raise ValueError('Invalid drill project schema')
    data=json.loads(Path(path).read_text(encoding='utf-8'))
    if set(data)!={'schema','assays','tables','channel_spatial'} or not isinstance(data['tables'],list) or len(data['tables'])!=5:
        raise ValueError('Invalid drill project tables')
    if not all(isinstance(s,str) for s in [data['assays'],*data['tables']]) or data['channel_spatial'] is not None and not isinstance(data['channel_spatial'],str):
        raise ValueError('Invalid drill project source types')
    return DrillBundle(data['assays'],*data['tables'],channel_spatial=data['channel_spatial'])
