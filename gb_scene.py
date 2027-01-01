"""Bounded drill-scene geometry; all segments are measured-depth logs, not surfaces."""
import hashlib
import math
from collections import Counter, defaultdict
from dataclasses import dataclass

@dataclass(frozen=True)
class Segment:
    hole: str
    layer: str
    label: str
    a: tuple
    b: tuple

def partition(depth, logs):
    """Union equal overlapping labels, flag incompatible labels, retain gaps."""
    cuts={0.,depth};events=defaultdict(Counter)
    for r in logs:
        a,b=max(0.,r.start),min(depth,r.end)
        if b>a:
            cuts.update((a,b));events[a][r.label]+=1;events[b][r.label]-=1
    active=Counter();out=[];cuts=sorted(cuts)
    for a,b in zip(cuts,cuts[1:]):
        active.update(events[a])
        labels=[k for k,v in active.items() if v>0]
        label=labels[0] if len(labels)==1 else 'conflict' if labels else 'unknown'
        if out and out[-1][2]==label:out[-1]=(out[-1][0],b,label)
        else:out.append((a,b,label))
    return out

def drill_segments(project,max_step=5.,limit=120000):
    if not math.isfinite(max_step) or max_step<=0:raise ValueError('Invalid render step')
    out=[]
    for hole,t in project.trajectories.items():
        end=t.depths[-1]
        for layer,ranges in [('trajectory',[(0,end,'survey')]),('lithology',partition(end,project.lith[hole])),('fault',partition(end,project.faults[hole]))]:
            for a,b,label in ranges:
                # Include survey stations so sharp changes cannot disappear.
                import bisect
                cuts=[a,*t.depths[bisect.bisect_right(t.depths,a):bisect.bisect_left(t.depths,b)],b]
                for lo,hi in zip(cuts,cuts[1:]):
                    n=max(1,math.ceil((hi-lo)/max_step))
                    if len(out)+n>limit:raise ValueError('Scene exceeds segment limit; use a smaller project')
                    p=t.point(lo)
                    for i in range(1,n+1):
                        q=t.point(hi if i==n else lo+(hi-lo)*i/n)
                        out.append(Segment(hole,layer,label,p,q));p=q
    return tuple(out)

def inside(p,section):
    if section is None:return True
    axis,lo,hi=section
    return lo<=p[axis]<=hi

def clip_segment(a,b,section):
    if section is None:return a,b
    axis,lo,hi=section
    delta=b[axis]-a[axis]
    if delta==0:return (a,b) if inside(a,section) else None
    t0,t1=sorted(((lo-a[axis])/delta,(hi-a[axis])/delta))
    t0=max(0.,t0);t1=min(1.,t1)
    if t0>t1:return None
    return tuple(x+t0*(y-x) for x,y in zip(a,b)),tuple(x+t1*(y-x) for x,y in zip(a,b))

def layer_color(layer,label):
    if label=='unknown':return '#8895a4'
    if label=='conflict':return '#e36ddd'
    if layer=='trajectory':return '#829db6'
    if layer=='fault':return {'fz':'#ff7160','no_fz':'#53c89d'}[label]
    palette=('#d4ad75','#9b8ddd','#73b9ca','#bb916f','#9bbb76','#d6a1ac')
    return palette[int(hashlib.sha256(label.encode()).hexdigest()[:8],16)%len(palette)]

def blend(fg,bg,alpha):
    if not math.isfinite(alpha) or not 0<=alpha<=1:raise ValueError('Invalid opacity')
    rgb=lambda s:tuple(int(s[i:i+2],16) for i in (1,3,5))
    return '#'+''.join(f'{round(a*alpha+b*(1-alpha)):02x}' for a,b in zip(rgb(fg),rgb(bg)))
