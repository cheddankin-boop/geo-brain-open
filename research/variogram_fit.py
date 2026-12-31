"""Weighted grid-search fit of theoretical semivariograms."""
from math import exp, isfinite

def shape(model, h, a):
    t = h/a
    if model == "spherical":
        return 1.5*t-0.5*t**3 if t < 1 else 1.0
    if model == "exponential":
        return 1-exp(-3*t)
    if model == "gaussian":
        return 1-exp(-3*t*t)
    raise ValueError("Unknown model")

def fit(rows):
    data = [(r["lag_m"],r["gamma"],r["pairs"]) for r in rows
            if r["gamma"] is not None and r["pairs"] > 0]
    if len(data)<3 or any(not all(map(isfinite,(h,g,w))) or h<=0 or g<0 for h,g,w in data):
        raise ValueError("Need at least three valid positive lags")
    scale=max(g for h,g,w in data)
    lo=min(h for h,g,w in data)
    hi=max(h for h,g,w in data)
    results=[]
    for model in ("spherical","exponential","gaussian"):
        best=None
        for i in range(1,41):
            a=lo+(2*hi-lo)*(i-1)/39
            for j in range(11):
                nugget=scale*j/10
                for k in range(21):
                    partial=2*scale*k/20
                    mse=sum(w*(g-nugget-partial*shape(model,h,a))**2 for h,g,w in data)/sum(w for h,g,w in data)
                    if best is None or mse<best["weighted_mse"]:
                        best=dict(model=model,nugget=nugget,partial_sill=partial,sill=nugget+partial,range_m=a,weighted_mse=mse)
        results.append(best)
    return sorted(results,key=lambda r:r["weighted_mse"])
