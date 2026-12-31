"""Directional empirical semivariograms on a regular synthetic section."""
from collections import defaultdict
from math import isfinite

def directional_variogram(samples, axis, step, max_lag):
    if axis not in ("x", "z") or step <= 0 or max_lag < step:
        raise ValueError("Invalid direction or lag")
    points = {}
    for x,z,g in samples:
        if not all(map(isfinite,(x,z,g))) or (x,z) in points:
            raise ValueError("Nonfinite or duplicate sample")
        points[x,z] = g
    result = []
    for lag in range(step,max_lag+1,step):
        total = count = 0
        for (x,z),g in points.items():
            target = (x+lag,z) if axis == "x" else (x,z+lag)
            if target in points:
                total += (g-points[target])**2
                count += 1
        result.append({"lag_m":lag,"pairs":count,
                       "gamma":total/(2*count) if count else None})
    return result
